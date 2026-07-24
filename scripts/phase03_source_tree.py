#!/usr/bin/env python3
"""Immutable staged-tree inventory, export, and commit equality gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import tarfile
import sys
from pathlib import Path, PurePosixPath
from typing import Final, Iterable, Sequence

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
_OID_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
ALLOWED_RUNTIME_PATHS: Final = frozenset(
    {
        ".dockerignore",
        ".gitignore",
        "compose.yaml",
        "docker/bitcoin-core/healthcheck.sh",
        "docker/bitcoin-gateway/Dockerfile",
        "pyproject.toml",
        "requirements.gateway.lock",
        "scenarios/bootstrap/closed_supply_150m_v1.yaml",
        "scripts/gateway_dependency_artifact.py",
        "scripts/phase02_core_gate.py",
        "scripts/phase03_gateway_gate.py",
        "scripts/phase03_provisioning_secret.py",
        "scripts/phase03_source_tree.py",
        "src/bitcoin_village/bitcoin_gateway/__init__.py",
        "src/bitcoin_village/bitcoin_gateway/api.py",
        "src/bitcoin_village/bitcoin_gateway/audit.py",
        "src/bitcoin_village/bitcoin_gateway/auth.py",
        "src/bitcoin_village/bitcoin_gateway/bootstrap.py",
        "src/bitcoin_village/bitcoin_gateway/config.py",
        "src/bitcoin_village/bitcoin_gateway/core_rpc.py",
        "src/bitcoin_village/bitcoin_gateway/errors.py",
        "src/bitcoin_village/bitcoin_gateway/keys.py",
        "src/bitcoin_village/bitcoin_gateway/manifest.py",
        "src/bitcoin_village/bitcoin_gateway/schemas.py",
        "src/bitcoin_village/bitcoin_gateway/service.py",
        "src/bitcoin_village/bitcoin_gateway/state.py",
        "tests/e2e/test_phase03_bootstrap.py",
        "tests/integration/test_bitcoin_core_compose.py",
        "tests/integration/test_gateway_compose.py",
        "tests/security/test_bitcoin_core_isolation.py",
        "tests/security/test_gateway_isolation.py",
        "tests/security/test_secret_hygiene.py",
        "tests/unit/test_gateway_api.py",
        "tests/unit/test_gateway_bootstrap.py",
        "tests/unit/test_gateway_config.py",
        "tests/unit/test_gateway_core_rpc.py",
        "tests/unit/test_gateway_keys.py",
        "tests/unit/test_gateway_manifest.py",
        "tests/unit/test_gateway_source_identity.py",
        "tests/unit/test_gateway_state.py",
        "tests/unit/test_phase02_core_gate.py",
    }
)
REQUIRED_RUNTIME_PATHS: Final = ALLOWED_RUNTIME_PATHS - {".gitignore"}


class SourceTreeError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _git(
    arguments: Sequence[str],
    *,
    input_bytes: bytes | None = None,
) -> bytes:
    try:
        result = subprocess.run(
            ["git", *arguments],
            cwd=REPOSITORY_ROOT,
            input=input_bytes,
            capture_output=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        raise SourceTreeError("git_operation_failed") from None
    if result.returncode != 0:
        raise SourceTreeError("git_operation_failed")
    return result.stdout


def _decode_path(raw: bytes) -> str:
    try:
        value = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise SourceTreeError("source_path_invalid") from None
    pure = PurePosixPath(value)
    if (
        not value
        or pure.is_absolute()
        or ".." in pure.parts
        or value.startswith(".git/")
        or "\x00" in value
    ):
        raise SourceTreeError("source_path_invalid")
    return value


def inspect_staged_paths(implementation_base: str) -> list[dict[str, str]]:
    if not _OID_RE.fullmatch(implementation_base):
        raise SourceTreeError("implementation_base_invalid")
    head = _git(["rev-parse", "HEAD"]).decode("ascii").strip()
    if head != implementation_base:
        raise SourceTreeError("implementation_base_mismatch")
    unstaged = _git(["diff", "--name-only", "-z"]).split(b"\x00")
    if any(item for item in unstaged):
        raise SourceTreeError("unstaged_source_forbidden")
    untracked = _git(
        ["ls-files", "--others", "--exclude-standard", "-z"]
    ).split(b"\x00")
    if any(item for item in untracked):
        raise SourceTreeError("untracked_source_forbidden")
    raw = _git(["diff", "--cached", "--name-status", "-z"])
    fields = raw.split(b"\x00")
    records: list[dict[str, str]] = []
    position = 0
    while position < len(fields) and fields[position]:
        status_value = fields[position].decode("ascii", errors="strict")
        position += 1
        if status_value not in {"A", "M"} or position >= len(fields):
            raise SourceTreeError("staged_status_forbidden")
        path = _decode_path(fields[position])
        position += 1
        records.append({"status": status_value, "path": path})
    paths = {record["path"] for record in records}
    if not REQUIRED_RUNTIME_PATHS <= paths or not paths <= ALLOWED_RUNTIME_PATHS:
        raise SourceTreeError("staged_path_set_invalid")
    if len(paths) != len(records):
        raise SourceTreeError("staged_path_duplicate")
    return records


def write_tree() -> str:
    value = _git(["write-tree"]).decode("ascii").strip()
    if not _OID_RE.fullmatch(value):
        raise SourceTreeError("source_tree_oid_invalid")
    return value


def _tree_entries(tree_oid: str) -> list[tuple[str, str, str, bytes]]:
    if not _OID_RE.fullmatch(tree_oid):
        raise SourceTreeError("source_tree_oid_invalid")
    raw = _git(["ls-tree", "-r", "-z", "--full-tree", tree_oid])
    entries: list[tuple[str, str, str, bytes]] = []
    casefolded: set[str] = set()
    for item in raw.split(b"\x00"):
        if not item:
            continue
        try:
            metadata, raw_path = item.split(b"\t", 1)
            mode_raw, type_raw, oid_raw = metadata.split(b" ", 2)
            mode = mode_raw.decode("ascii")
            object_type = type_raw.decode("ascii")
            oid = oid_raw.decode("ascii")
        except (ValueError, UnicodeDecodeError):
            raise SourceTreeError("source_tree_entry_invalid") from None
        path = _decode_path(raw_path)
        if (
            object_type != "blob"
            or mode not in {"100644", "100755"}
            or not _OID_RE.fullmatch(oid)
        ):
            raise SourceTreeError("source_tree_entry_forbidden")
        folded = path.casefold()
        if folded in casefolded:
            raise SourceTreeError("source_tree_case_collision")
        casefolded.add(folded)
        entries.append((path, mode, oid, raw_path))
    entries.sort(key=lambda entry: entry[3])
    return entries


def source_inventory(tree_oid: str) -> tuple[dict[str, object], bytes, str]:
    records: list[dict[str, object]] = []
    for path, mode, oid, _raw_path in _tree_entries(tree_oid):
        raw = _git(["cat-file", "blob", oid])
        declared_size = _git(["cat-file", "-s", oid]).decode("ascii").strip()
        if not declared_size.isdecimal() or int(declared_size) != len(raw):
            raise SourceTreeError("source_blob_size_mismatch")
        records.append(
            {
                "path": path,
                "mode": mode,
                "blob_oid": oid,
                "byte_length": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    inventory = {
        "schema_version": "phase03-source-inventory-v1",
        "source_tree_oid": tree_oid,
        "entries": records,
    }
    canonical = json.dumps(
        inventory,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    digest = "sha256:" + hashlib.sha256(canonical).hexdigest()
    return inventory, canonical, digest


def write_inventory(path: Path, canonical: bytes) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    metadata = os.lstat(path.parent)
    if (
        not stat.S_ISDIR(metadata.st_mode)
        or stat.S_ISLNK(metadata.st_mode)
        or stat.S_IMODE(metadata.st_mode) != 0o700
    ):
        raise SourceTreeError("source_inventory_destination_invalid")
    temporary = path.with_name(f".{path.name}.part")
    try:
        temporary.unlink(missing_ok=True)
        descriptor = os.open(
            temporary,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
        try:
            os.write(descriptor, canonical + b"\n")
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        os.replace(temporary, path)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise SourceTreeError("source_inventory_write_failed") from None


def _safe_extract(tree_oid: str, destination: Path) -> None:
    if os.path.lexists(destination):
        raise SourceTreeError("source_export_destination_exists")
    destination.mkdir(mode=0o700, parents=True)
    archive_raw = _git(["archive", "--format=tar", tree_oid])
    temporary_archive = destination.parent / f".{destination.name}.tar"
    try:
        descriptor = os.open(
            temporary_archive,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
        try:
            os.write(descriptor, archive_raw)
        finally:
            os.close(descriptor)
        with tarfile.open(temporary_archive, mode="r:") as archive:
            seen: set[str] = set()
            for member in archive.getmembers():
                path = _decode_path(member.name.encode("utf-8"))
                if path in seen or not (member.isfile() or member.isdir()):
                    raise SourceTreeError("source_archive_member_forbidden")
                seen.add(path)
                target = destination / path
                resolved_parent = target.parent.resolve()
                if destination.resolve() != resolved_parent and destination.resolve() not in resolved_parent.parents:
                    raise SourceTreeError("source_archive_path_escape")
                if member.isdir():
                    target.mkdir(mode=0o755, parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
                source = archive.extractfile(member)
                if source is None:
                    raise SourceTreeError("source_archive_member_invalid")
                raw = source.read(member.size + 1)
                if len(raw) != member.size:
                    raise SourceTreeError("source_archive_member_invalid")
                descriptor = os.open(
                    target,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                    0o755 if member.mode & 0o111 else 0o644,
                )
                try:
                    os.write(descriptor, raw)
                finally:
                    os.close(descriptor)
    except (OSError, tarfile.TarError):
        raise SourceTreeError("source_export_failed") from None
    finally:
        temporary_archive.unlink(missing_ok=True)


def _export_inventory(destination: Path, tree_oid: str) -> dict[str, object]:
    entries: list[dict[str, object]] = []
    casefolded: set[str] = set()
    for path in sorted(
        (item for item in destination.rglob("*") if item.is_file()),
        key=lambda item: item.relative_to(destination).as_posix().encode("utf-8"),
    ):
        metadata = os.lstat(path)
        if not stat.S_ISREG(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode):
            raise SourceTreeError("source_export_member_forbidden")
        relative = path.relative_to(destination).as_posix()
        if relative.casefold() in casefolded:
            raise SourceTreeError("source_tree_case_collision")
        casefolded.add(relative.casefold())
        raw = path.read_bytes()
        oid = _git(["hash-object", "--stdin"], input_bytes=raw).decode("ascii").strip()
        entries.append(
            {
                "path": relative,
                "mode": "100755" if metadata.st_mode & 0o111 else "100644",
                "blob_oid": oid,
                "byte_length": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    return {
        "schema_version": "phase03-source-inventory-v1",
        "source_tree_oid": tree_oid,
        "entries": entries,
    }


def export_tree(tree_oid: str, destination: Path) -> dict[str, object]:
    expected, canonical, digest = source_inventory(tree_oid)
    _safe_extract(tree_oid, destination)
    observed = _export_inventory(destination, tree_oid)
    observed_canonical = json.dumps(
        observed,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    if observed_canonical != canonical or observed != expected:
        raise SourceTreeError("source_export_inventory_mismatch")
    forbidden = (
        destination / ".git",
        destination / ".tools",
        destination / "secrets",
    )
    if any(os.path.lexists(path) for path in forbidden):
        raise SourceTreeError("source_export_private_path")
    return {
        "source_tree_oid": tree_oid,
        "source_inventory_sha256": digest,
        "entry_count": len(expected["entries"]),
        "export_directory": os.fspath(destination.resolve()),
        "export_equal": True,
    }


def prepare(
    implementation_base: str,
    export_directory: Path,
    inventory_output: Path | None = None,
) -> dict[str, object]:
    staged = inspect_staged_paths(implementation_base)
    tree_oid = write_tree()
    _inventory, _canonical, digest = source_inventory(tree_oid)
    if inventory_output is not None:
        write_inventory(inventory_output, _canonical)
    exported = export_tree(tree_oid, export_directory)
    return {
        "schema_version": "phase03-source-preparation-v1",
        "implementation_base_commit": implementation_base,
        "source_tree_oid": tree_oid,
        "source_inventory_sha256": digest,
        "staged_paths": staged,
        "export": exported,
    }


def verify_commit_tree(commit: str, expected_tree: str) -> dict[str, object]:
    if not _OID_RE.fullmatch(commit) or not _OID_RE.fullmatch(expected_tree):
        raise SourceTreeError("commit_identity_invalid")
    actual = _git(["rev-parse", f"{commit}^{{tree}}"]).decode("ascii").strip()
    if actual != expected_tree:
        raise SourceTreeError("implementation_commit_tree_mismatch")
    return {
        "commit": commit,
        "commit_tree": actual,
        "source_tree_oid": expected_tree,
        "equal": True,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    prepare_parser = subparsers.add_parser("prepare")
    prepare_parser.add_argument("--implementation-base", required=True)
    prepare_parser.add_argument("--export-directory", type=Path, required=True)
    prepare_parser.add_argument("--inventory-output", type=Path, required=True)
    inventory_parser = subparsers.add_parser("inventory")
    inventory_parser.add_argument("--tree-oid", required=True)
    export_parser = subparsers.add_parser("export")
    export_parser.add_argument("--tree-oid", required=True)
    export_parser.add_argument("--destination", type=Path, required=True)
    verify_parser = subparsers.add_parser("verify-commit")
    verify_parser.add_argument("--commit", required=True)
    verify_parser.add_argument("--tree-oid", required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        if arguments.command == "prepare":
            result = prepare(
                arguments.implementation_base,
                arguments.export_directory,
                arguments.inventory_output,
            )
        elif arguments.command == "inventory":
            inventory, _canonical, digest = source_inventory(arguments.tree_oid)
            result = {
                "source_tree_oid": arguments.tree_oid,
                "source_inventory_sha256": digest,
                "entry_count": len(inventory["entries"]),
            }
        elif arguments.command == "export":
            result = export_tree(arguments.tree_oid, arguments.destination)
        else:
            result = verify_commit_tree(arguments.commit, arguments.tree_oid)
    except SourceTreeError as error:
        print(json.dumps({"status": "error", "code": error.code}, sort_keys=True))
        return 1
    print(json.dumps({"status": "ok", "result": result}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
