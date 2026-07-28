#!/usr/bin/env python3
"""Immutable staged-tree inventory, export, and commit equality gate for Phase 4."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tarfile
from pathlib import Path, PurePosixPath
from typing import Final, Sequence

sys.dont_write_bytecode = True
REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
_OID_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
ALLOWED_CHANGED_PATHS: Final = frozenset(
    {
        ".dockerignore",
        ".gitignore",
        "compose.yaml",
        "docker/bitcoin-gateway/Dockerfile",
        "pyproject.toml",
        "scenarios/wallets/actor_wallet_isolation_v1.yaml",
        "scripts/phase03_gateway_gate.py",
        "scripts/phase04_actor_wallet_gate.py",
        "scripts/phase04_source_tree.py",
        "src/bitcoin_village/bitcoin_gateway/__init__.py",
        "src/bitcoin_village/bitcoin_gateway/actor_adoption.py",
        "src/bitcoin_village/bitcoin_gateway/actor_api.py",
        "src/bitcoin_village/bitcoin_gateway/actor_auth.py",
        "src/bitcoin_village/bitcoin_gateway/actor_wallets.py",
        "src/bitcoin_village/bitcoin_gateway/api.py",
        "src/bitcoin_village/bitcoin_gateway/core_rpc.py",
        "src/bitcoin_village/bitcoin_gateway/errors.py",
        "src/bitcoin_village/bitcoin_gateway/keys.py",
        "src/bitcoin_village/bitcoin_gateway/service.py",
        "src/bitcoin_village/bitcoin_gateway/wallet_repository.py",
        "src/bitcoin_village/bitcoin_gateway/wallet_schemas.py",
        "tests/e2e/test_phase04_actor_wallets.py",
        "tests/integration/test_actor_wallet_gateway.py",
        "tests/integration/test_gateway_compose.py",
        "tests/security/test_actor_wallet_isolation.py",
        "tests/security/test_gateway_isolation.py",
        "tests/unit/test_actor_auth.py",
        "tests/unit/test_actor_wallet_config.py",
        "tests/unit/test_actor_wallet_repository.py",
        "tests/unit/test_actor_wallet_schemas.py",
        "tests/unit/test_actor_wallet_service.py",
        "tests/unit/test_gateway_core_rpc.py",
        "tests/unit/test_phase02_core_gate.py",
    }
)
REQUIRED_CHANGED_PATHS: Final = ALLOWED_CHANGED_PATHS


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
    path = PurePosixPath(value)
    if (
        not value
        or path.is_absolute()
        or ".." in path.parts
        or value == ".git"
        or value.startswith(".git/")
        or "\x00" in value
    ):
        raise SourceTreeError("source_path_invalid")
    return value


def inspect_staged_paths(implementation_base: str) -> list[dict[str, str]]:
    if not _OID_RE.fullmatch(implementation_base):
        raise SourceTreeError("implementation_base_invalid")
    if _git(["rev-parse", "HEAD"]).decode("ascii").strip() != implementation_base:
        raise SourceTreeError("implementation_base_mismatch")
    if any(_git(["diff", "--name-only", "-z"]).split(b"\x00")):
        raise SourceTreeError("unstaged_source_forbidden")
    if any(
        _git(["ls-files", "--others", "--exclude-standard", "-z"]).split(b"\x00")
    ):
        raise SourceTreeError("untracked_source_forbidden")
    fields = _git(["diff", "--cached", "--name-status", "-z"]).split(b"\x00")
    records: list[dict[str, str]] = []
    position = 0
    while position < len(fields) and fields[position]:
        try:
            status_value = fields[position].decode("ascii", errors="strict")
        except UnicodeDecodeError:
            raise SourceTreeError("staged_status_forbidden") from None
        position += 1
        if status_value not in {"A", "M"} or position >= len(fields):
            raise SourceTreeError("staged_status_forbidden")
        records.append(
            {
                "status": status_value,
                "path": _decode_path(fields[position]),
            }
        )
        position += 1
    paths = {item["path"] for item in records}
    if (
        paths != REQUIRED_CHANGED_PATHS
        or not paths <= ALLOWED_CHANGED_PATHS
        or len(paths) != len(records)
    ):
        raise SourceTreeError("staged_path_set_invalid")
    return records


def write_tree() -> str:
    tree = _git(["write-tree"]).decode("ascii").strip()
    if not _OID_RE.fullmatch(tree):
        raise SourceTreeError("source_tree_oid_invalid")
    return tree


def _tree_entries(tree_oid: str) -> list[tuple[str, str, str, bytes]]:
    if not _OID_RE.fullmatch(tree_oid):
        raise SourceTreeError("source_tree_oid_invalid")
    entries: list[tuple[str, str, str, bytes]] = []
    casefolded: set[str] = set()
    for item in _git(["ls-tree", "-r", "-z", "--full-tree", tree_oid]).split(
        b"\x00"
    ):
        if not item:
            continue
        try:
            metadata, raw_path = item.split(b"\t", 1)
            raw_mode, raw_type, raw_oid = metadata.split(b" ", 2)
            mode = raw_mode.decode("ascii")
            object_type = raw_type.decode("ascii")
            oid = raw_oid.decode("ascii")
        except (ValueError, UnicodeDecodeError):
            raise SourceTreeError("source_tree_entry_invalid") from None
        path = _decode_path(raw_path)
        if (
            object_type != "blob"
            or mode not in {"100644", "100755"}
            or not _OID_RE.fullmatch(oid)
            or path.casefold() in casefolded
        ):
            raise SourceTreeError("source_tree_entry_forbidden")
        casefolded.add(path.casefold())
        entries.append((path, mode, oid, raw_path))
    entries.sort(key=lambda entry: entry[3])
    return entries


def source_inventory(tree_oid: str) -> tuple[dict[str, object], bytes, str]:
    records: list[dict[str, object]] = []
    for path, mode, oid, _raw_path in _tree_entries(tree_oid):
        raw = _git(["cat-file", "blob", oid])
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
        "schema_version": "phase04-source-inventory-v1",
        "source_tree_oid": tree_oid,
        "entries": records,
    }
    canonical = json.dumps(
        inventory,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")
    return (
        inventory,
        canonical,
        "sha256:" + hashlib.sha256(canonical).hexdigest(),
    )


def write_inventory(path: Path, canonical: bytes) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    temporary = path.with_name(f".{path.name}.phase04-new")
    if os.path.lexists(temporary) or os.path.lexists(path):
        raise SourceTreeError("source_inventory_destination_exists")
    try:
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


def export_tree(tree_oid: str, destination: Path) -> dict[str, object]:
    expected, canonical, digest = source_inventory(tree_oid)
    if os.path.lexists(destination):
        raise SourceTreeError("source_export_destination_exists")
    destination.mkdir(mode=0o700, parents=True)
    archive_path = destination.parent / f".{destination.name}.phase04.tar"
    try:
        archive_path.write_bytes(_git(["archive", "--format=tar", tree_oid]))
        with tarfile.open(archive_path, "r:") as archive:
            for member in archive.getmembers():
                path = _decode_path(member.name.encode("utf-8"))
                if not (member.isfile() or member.isdir()):
                    raise SourceTreeError("source_archive_member_forbidden")
                target = destination / path
                resolved_parent = target.parent.resolve()
                root = destination.resolve()
                if resolved_parent != root and root not in resolved_parent.parents:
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
        archive_path.unlink(missing_ok=True)
    observed_records: list[dict[str, object]] = []
    for path in sorted(
        (item for item in destination.rglob("*") if item.is_file()),
        key=lambda item: item.relative_to(destination).as_posix().encode("utf-8"),
    ):
        metadata = os.lstat(path)
        if not stat.S_ISREG(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode):
            raise SourceTreeError("source_export_member_forbidden")
        raw = path.read_bytes()
        relative = path.relative_to(destination).as_posix()
        observed_records.append(
            {
                "path": relative,
                "mode": "100755" if metadata.st_mode & 0o111 else "100644",
                "blob_oid": _git(
                    ["hash-object", "--stdin"], input_bytes=raw
                ).decode("ascii").strip(),
                "byte_length": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    observed = {
        "schema_version": "phase04-source-inventory-v1",
        "source_tree_oid": tree_oid,
        "entries": observed_records,
    }
    observed_canonical = json.dumps(
        observed,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")
    if observed != expected or observed_canonical != canonical:
        raise SourceTreeError("source_export_inventory_mismatch")
    for private in (".git", ".tools", "secrets", "wallets"):
        if os.path.lexists(destination / private):
            raise SourceTreeError("source_export_private_path")
    return {
        "source_tree_oid": tree_oid,
        "source_inventory_sha256": digest,
        "entry_count": len(observed_records),
        "export_equal": True,
    }


def prepare(
    implementation_base: str,
    export_directory: Path,
    inventory_output: Path,
) -> dict[str, object]:
    staged = inspect_staged_paths(implementation_base)
    tree = write_tree()
    _inventory, canonical, digest = source_inventory(tree)
    write_inventory(inventory_output, canonical)
    exported = export_tree(tree, export_directory)
    return {
        "schema_version": "phase04-source-preparation-v1",
        "implementation_base_commit": implementation_base,
        "source_tree_oid": tree,
        "source_inventory_sha256": digest,
        "staged_paths": staged,
        "export": exported,
    }


def verify_commit_tree(commit: str, tree_oid: str) -> dict[str, object]:
    if not _OID_RE.fullmatch(commit) or not _OID_RE.fullmatch(tree_oid):
        raise SourceTreeError("commit_identity_invalid")
    actual = _git(["rev-parse", f"{commit}^{{tree}}"]).decode("ascii").strip()
    if actual != tree_oid:
        raise SourceTreeError("implementation_commit_tree_mismatch")
    return {
        "commit": commit,
        "commit_tree": actual,
        "source_tree_oid": tree_oid,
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
        sys.stdout.write(
            json.dumps(
                result,
                ensure_ascii=True,
                separators=(",", ":"),
                sort_keys=True,
            )
            + "\n"
        )
        return 0
    except SourceTreeError as error:
        sys.stderr.write(error.code + "\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
