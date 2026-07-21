#!/usr/bin/env python3
"""Acquire and verify the closed Bitcoin Core 30.3 Phase 2 artifact set."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Final, Iterable, Sequence
from urllib.parse import urlsplit

SCHEMA_VERSION: Final = "phase02-result-v1"
VERSION: Final = "30.3"
REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
RELEASE_ROOT: Final = "https://bitcoincore.org/bin/bitcoin-core-30.3"
MANIFEST_URL: Final = f"{RELEASE_ROOT}/SHA256SUMS"
SIGNATURE_URL: Final = f"{RELEASE_ROOT}/SHA256SUMS.asc"
GUIX_SIGS_COMMIT: Final = "11fb5156a16f27d71b61d18e23c5ffeb29cc6ee1"
MAX_MANIFEST_BYTES: Final = 256 * 1024
MAX_SIGNATURE_BYTES: Final = 4 * 1024 * 1024
MAX_ARCHIVE_BYTES: Final = 100 * 1024 * 1024
MAX_ARCHIVE_MEMBERS: Final = 512
MAX_EXTRACTED_BYTES: Final = 500 * 1024 * 1024
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_FINGERPRINT_RE = re.compile(r"^[0-9A-F]{40}$")
_MANIFEST_LINE_RE = re.compile(r"^([0-9a-f]{64})  ([A-Za-z0-9][A-Za-z0-9._+-]{0,127})$")


@dataclass(frozen=True, slots=True)
class ArtifactSpec:
    architecture: str
    host_alias: str
    docker_platform: str
    archive_name: str
    checksum: str


@dataclass(frozen=True, slots=True)
class RequiredSigner:
    name: str
    key_path: str
    source_sha256: str
    primary_fingerprint: str
    signing_fingerprint: str


ARTIFACTS: Final = {
    "amd64": ArtifactSpec(
        architecture="amd64",
        host_alias="x86_64",
        docker_platform="linux/amd64",
        archive_name="bitcoin-30.3-x86_64-linux-gnu.tar.gz",
        checksum="4753cd70416c629a2090503e8545a3c05e94a0f5037f8fb97b4c35c6e1afee0e",
    ),
    "arm64": ArtifactSpec(
        architecture="arm64",
        host_alias="aarch64",
        docker_platform="linux/arm64/v8",
        archive_name="bitcoin-30.3-aarch64-linux-gnu.tar.gz",
        checksum="a4687d825d8afa62b7b04dd6f3e53ac6bb1d12d8377979c27423c6746eca52f2",
    ),
}

REQUIRED_SIGNERS: Final = (
    RequiredSigner(
        name="achow101",
        key_path="docker/bitcoin-core/trusted-builders/achow101.gpg",
        source_sha256="1b31ab2e336d5ee44dd4d9f5703ad4445798fcee3b1352ab75afa145e737224a",
        primary_fingerprint="152812300785C96444D3334D17565732E08E5E41",
        signing_fingerprint="152812300785C96444D3334D17565732E08E5E41",
    ),
    RequiredSigner(
        name="fanquake",
        key_path="docker/bitcoin-core/trusted-builders/fanquake.gpg",
        source_sha256="d9d6d89f5d9da0811ed94469f790d5bd0e185b7ee678e7ca7b3121995ded3d26",
        primary_fingerprint="E777299FC265DD04793070EB944D35F9AC3DB76A",
        signing_fingerprint="CFB16E21C950F67FA95E558F2EEB9F5CC09526C1",
    ),
    RequiredSigner(
        name="Sjors",
        key_path="docker/bitcoin-core/trusted-builders/Sjors.gpg",
        source_sha256="f7d0c746d69686302cb8465bddd4faf2e1930a22785dfc98c6f0cd149d0cfb13",
        primary_fingerprint="ED9BDF7AD6A55E232E84524257FF9BDBCC301009",
        signing_fingerprint="ED9BDF7AD6A55E232E84524257FF9BDBCC301009",
    ),
)


class ArtifactError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class _ClosedRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, allowed_host: str) -> None:
        self.allowed_host = allowed_host
        super().__init__()

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        parsed = urlsplit(newurl)
        if parsed.scheme != "https" or parsed.hostname != self.allowed_host:
            raise ArtifactError("redirect_host_forbidden")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def normalize_architecture(value: str) -> str:
    mapping = {
        "amd64": "amd64",
        "x86_64": "amd64",
        "arm64": "arm64",
        "aarch64": "arm64",
    }
    try:
        return mapping[value]
    except (KeyError, TypeError):
        raise ArtifactError("unsupported_architecture") from None


def artifact_spec(value: str) -> ArtifactSpec:
    return ARTIFACTS[normalize_architecture(value)]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError:
        raise ArtifactError("artifact_read_failed") from None
    return digest.hexdigest()


def _atomic_write_json(path: Path, value: object) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    payload = (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()
    temporary = path.with_name(f".{path.name}.part")
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "wb", closefd=False) as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(fd)
        os.replace(temporary, path)
    except OSError:
        try:
            temporary.unlink()
        except OSError:
            pass
        raise ArtifactError("metadata_write_failed") from None


def _download(url: str, destination: Path, *, maximum: int) -> None:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != "bitcoincore.org":
        raise ArtifactError("artifact_source_forbidden")
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.part")
    try:
        temporary.unlink(missing_ok=True)
        opener = urllib.request.build_opener(_ClosedRedirectHandler(parsed.hostname))
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "bitcoin-village-phase02/1"},
            method="GET",
        )
        with opener.open(request, timeout=30) as response:
            final = urlsplit(response.geturl())
            if final.scheme != "https" or final.hostname != parsed.hostname:
                raise ArtifactError("redirect_host_forbidden")
            fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            total = 0
            try:
                with os.fdopen(fd, "wb", closefd=False) as handle:
                    while True:
                        chunk = response.read(min(1024 * 1024, maximum + 1 - total))
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > maximum:
                            raise ArtifactError("artifact_too_large")
                        handle.write(chunk)
                    handle.flush()
                    os.fsync(handle.fileno())
            finally:
                os.close(fd)
        if total == 0:
            raise ArtifactError("artifact_empty")
        os.replace(temporary, destination)
    except ArtifactError:
        raise
    except (OSError, urllib.error.URLError, TimeoutError):
        raise ArtifactError("artifact_download_failed") from None


def parse_manifest(raw: bytes) -> dict[str, str]:
    try:
        text = raw.decode("ascii", errors="strict")
    except UnicodeDecodeError:
        raise ArtifactError("manifest_encoding_invalid") from None
    entries: dict[str, str] = {}
    for line in text.splitlines():
        match = _MANIFEST_LINE_RE.fullmatch(line)
        if match is None:
            raise ArtifactError("manifest_line_invalid")
        checksum, filename = match.groups()
        if filename in entries:
            raise ArtifactError("manifest_duplicate_filename")
        entries[filename] = checksum
    if not entries:
        raise ArtifactError("manifest_empty")
    return entries


def _run_gpg(arguments: Sequence[str]) -> subprocess.CompletedProcess[str]:
    environment = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LC_ALL": "C"}
    try:
        return subprocess.run(
            list(arguments),
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
            env=environment,
        )
    except (OSError, subprocess.SubprocessError):
        raise ArtifactError("gpg_execution_failed") from None


def inspect_key_fingerprints(
    key_path: Path,
    *,
    runner=_run_gpg,
) -> tuple[str, frozenset[str]]:
    result = runner(
        [
            "gpg",
            "--batch",
            "--no-options",
            "--with-colons",
            "--import-options",
            "show-only",
            "--import",
            os.fspath(key_path),
        ]
    )
    if result.returncode != 0:
        raise ArtifactError("builder_key_invalid")
    primary: list[str] = []
    all_fingerprints: set[str] = set()
    awaiting_primary = False
    for line in result.stdout.splitlines():
        fields = line.split(":")
        record = fields[0] if fields else ""
        if record == "pub":
            awaiting_primary = True
        elif record == "sub":
            awaiting_primary = False
        elif record == "fpr" and len(fields) > 9:
            fingerprint = fields[9]
            if not _FINGERPRINT_RE.fullmatch(fingerprint):
                raise ArtifactError("builder_key_fingerprint_invalid")
            all_fingerprints.add(fingerprint)
            if awaiting_primary:
                primary.append(fingerprint)
                awaiting_primary = False
    if len(primary) != 1:
        raise ArtifactError("builder_key_ambiguous")
    return primary[0], frozenset(all_fingerprints)


def parse_gpg_status(status_text: str) -> tuple[tuple[str, str, str], ...]:
    valid: list[tuple[str, str, str]] = []
    fatal_records = {
        "BADSIG",
        "REVKEYSIG",
        "EXPKEYSIG",
        "EXPSIG",
        "KEYREVOKED",
        "BADARMOR",
        "NODATA",
        "FAILURE",
    }
    for line in status_text.splitlines():
        if not line.startswith("[GNUPG:] "):
            continue
        fields = line[len("[GNUPG:] ") :].split()
        if not fields:
            continue
        record = fields[0]
        if record in fatal_records:
            raise ArtifactError("required_signature_invalid")
        if record != "VALIDSIG":
            continue
        arguments = fields[1:]
        if len(arguments) < 9:
            raise ArtifactError("validsig_record_malformed")
        signing = arguments[0]
        primary = arguments[-1] if _FINGERPRINT_RE.fullmatch(arguments[-1]) else signing
        creation = arguments[2] if len(arguments) > 2 and arguments[2].isdigit() else "0"
        if not _FINGERPRINT_RE.fullmatch(signing) or not _FINGERPRINT_RE.fullmatch(primary):
            raise ArtifactError("validsig_record_malformed")
        valid.append((signing, primary, creation))
    return tuple(valid)


def verify_required_signatures(
    manifest: Path,
    signature_bundle: Path,
    *,
    repository_root: Path = REPOSITORY_ROOT,
    runner=_run_gpg,
) -> tuple[dict[str, str], ...]:
    records: list[dict[str, str]] = []
    for signer in REQUIRED_SIGNERS:
        key_path = repository_root / signer.key_path
        if sha256_file(key_path) != signer.source_sha256:
            raise ArtifactError("builder_key_hash_mismatch")
        primary, fingerprints = inspect_key_fingerprints(key_path, runner=runner)
        if primary != signer.primary_fingerprint:
            raise ArtifactError("builder_primary_fingerprint_mismatch")
        if signer.signing_fingerprint not in fingerprints:
            raise ArtifactError("builder_signing_fingerprint_missing")
        with tempfile.TemporaryDirectory(prefix="bvs-bitcoin-core-keyring-") as temporary:
            keyring = Path(temporary) / "trustedkeys.gpg"
            dearmor = runner(
                [
                    "gpg",
                    "--batch",
                    "--no-options",
                    "--dearmor",
                    "--output",
                    os.fspath(keyring),
                    os.fspath(key_path),
                ]
            )
            if dearmor.returncode != 0 or not keyring.is_file():
                raise ArtifactError("builder_key_dearmor_failed")
            result = runner(
                [
                    "gpgv",
                    "--status-fd",
                    "1",
                    "--keyring",
                    os.fspath(keyring),
                    os.fspath(signature_bundle),
                    os.fspath(manifest),
                ]
            )
        valid = parse_gpg_status(result.stdout)
        matching = [
            item
            for item in valid
            if item[0] == signer.signing_fingerprint
            and item[1] == signer.primary_fingerprint
        ]
        if len(matching) != 1 or len(valid) != 1:
            raise ArtifactError("required_signature_missing_or_ambiguous")
        records.append(
            {
                "name": signer.name,
                "source_sha256": signer.source_sha256,
                "primary_fingerprint": signer.primary_fingerprint,
                "signing_fingerprint": signer.signing_fingerprint,
                "signature_created": matching[0][2],
                "status": "valid",
            }
        )
    return tuple(records)


def _release_directory(cache_root: Path) -> Path:
    return cache_root / VERSION


def _read_bounded(path: Path, maximum: int, code: str) -> bytes:
    try:
        data = path.read_bytes()
    except OSError:
        raise ArtifactError(code) from None
    if not data or len(data) > maximum:
        raise ArtifactError(code)
    return data


def verify_offline(architecture: str, cache_root: Path) -> dict[str, object]:
    spec = artifact_spec(architecture)
    release = _release_directory(cache_root)
    manifest = release / "SHA256SUMS"
    signatures = release / "SHA256SUMS.asc"
    archive = release / spec.archive_name
    manifest_raw = _read_bounded(manifest, MAX_MANIFEST_BYTES, "manifest_unavailable")
    _read_bounded(signatures, MAX_SIGNATURE_BYTES, "signature_bundle_unavailable")
    entries = parse_manifest(manifest_raw)
    if entries.get(spec.archive_name) != spec.checksum:
        raise ArtifactError("manifest_checksum_mismatch")
    signature_records = verify_required_signatures(manifest, signatures)
    archive_checksum = sha256_file(archive)
    if archive_checksum != spec.checksum:
        raise ArtifactError("archive_checksum_mismatch")
    metadata: dict[str, object] = {
        "version": VERSION,
        "architecture": spec.architecture,
        "release_directory": RELEASE_ROOT,
        "manifest_url": MANIFEST_URL,
        "signature_url": SIGNATURE_URL,
        "archive_url": f"{RELEASE_ROOT}/{spec.archive_name}",
        "archive": spec.archive_name,
        "archive_sha256_expected": spec.checksum,
        "archive_sha256_computed": archive_checksum,
        "manifest_sha256": sha256_file(manifest),
        "signature_bundle_sha256": sha256_file(signatures),
        "guix_sigs_commit": GUIX_SIGS_COMMIT,
        "required_signatures": list(signature_records),
        "offline_verified": True,
    }
    return metadata


def acquire(architecture: str, cache_root: Path) -> dict[str, object]:
    spec = artifact_spec(architecture)
    release = _release_directory(cache_root)
    release.mkdir(mode=0o700, parents=True, exist_ok=True)
    _download(MANIFEST_URL, release / "SHA256SUMS", maximum=MAX_MANIFEST_BYTES)
    _download(SIGNATURE_URL, release / "SHA256SUMS.asc", maximum=MAX_SIGNATURE_BYTES)
    manifest_raw = _read_bounded(
        release / "SHA256SUMS", MAX_MANIFEST_BYTES, "manifest_unavailable"
    )
    entries = parse_manifest(manifest_raw)
    if entries.get(spec.archive_name) != spec.checksum:
        raise ArtifactError("manifest_checksum_mismatch")
    verify_required_signatures(release / "SHA256SUMS", release / "SHA256SUMS.asc")
    _download(
        f"{RELEASE_ROOT}/{spec.archive_name}",
        release / spec.archive_name,
        maximum=MAX_ARCHIVE_BYTES,
    )
    metadata = verify_offline(spec.architecture, cache_root)
    _atomic_write_json(release / "artifact.json", metadata)
    return metadata


def _validated_members(archive: tarfile.TarFile) -> dict[str, tarfile.TarInfo]:
    members: dict[str, tarfile.TarInfo] = {}
    total = 0
    expected_root = f"bitcoin-{VERSION}"
    for index, member in enumerate(archive.getmembers(), start=1):
        if index > MAX_ARCHIVE_MEMBERS:
            raise ArtifactError("archive_member_limit")
        pure = PurePosixPath(member.name)
        if pure.is_absolute() or ".." in pure.parts or not pure.parts:
            raise ArtifactError("archive_path_unsafe")
        if pure.parts[0] != expected_root:
            raise ArtifactError("archive_root_unexpected")
        normalized = pure.as_posix()
        if normalized in members:
            raise ArtifactError("archive_duplicate_member")
        if member.issym() or member.islnk() or member.isdev() or member.isfifo():
            raise ArtifactError("archive_member_type_forbidden")
        if not (member.isdir() or member.isfile()):
            raise ArtifactError("archive_member_type_forbidden")
        if member.mode & 0o7000:
            raise ArtifactError("archive_special_mode_forbidden")
        if member.size < 0:
            raise ArtifactError("archive_size_invalid")
        total += member.size
        if total > MAX_EXTRACTED_BYTES:
            raise ArtifactError("archive_expanded_size_limit")
        members[normalized] = member
    return members


def _write_selected_binary(
    archive: tarfile.TarFile, member: tarfile.TarInfo, destination: Path
) -> None:
    source = archive.extractfile(member)
    if source is None:
        raise ArtifactError("archive_binary_unavailable")
    temporary = destination.with_name(f".{destination.name}.part")
    digest = hashlib.sha256()
    written = 0
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o500)
        try:
            with os.fdopen(fd, "wb", closefd=False) as target:
                while True:
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > member.size:
                        raise ArtifactError("archive_binary_size_mismatch")
                    digest.update(chunk)
                    target.write(chunk)
                target.flush()
                os.fsync(target.fileno())
        finally:
            os.close(fd)
        if written != member.size or written == 0:
            raise ArtifactError("archive_binary_size_mismatch")
        os.chmod(temporary, 0o555)
        os.replace(temporary, destination)
    except ArtifactError:
        temporary.unlink(missing_ok=True)
        raise
    except OSError:
        temporary.unlink(missing_ok=True)
        raise ArtifactError("prepared_context_write_failed") from None


def prepare_context(architecture: str, cache_root: Path) -> dict[str, object]:
    spec = artifact_spec(architecture)
    metadata = verify_offline(spec.architecture, cache_root)
    release = _release_directory(cache_root)
    archive_path = release / spec.archive_name
    final_directory = release / f"linux-{spec.architecture}"
    expected_names = ("bitcoind", "bitcoin-cli")
    temporary = Path(
        tempfile.mkdtemp(prefix=f".linux-{spec.architecture}.", dir=release)
    )
    try:
        binary_directory = temporary / "bin"
        binary_directory.mkdir(mode=0o700)
        try:
            with tarfile.open(archive_path, mode="r:gz") as archive:
                members = _validated_members(archive)
                for name in expected_names:
                    member_name = f"bitcoin-{VERSION}/bin/{name}"
                    member = members.get(member_name)
                    if member is None or not member.isfile():
                        raise ArtifactError("required_binary_missing")
                    _write_selected_binary(archive, member, binary_directory / name)
        except (tarfile.TarError, OSError):
            raise ArtifactError("archive_invalid") from None
        os.chmod(binary_directory, 0o755)
        os.chmod(temporary, 0o755)
        prepared = {
            name: sha256_file(binary_directory / name) for name in expected_names
        }
        if final_directory.exists() or final_directory.is_symlink():
            try:
                final_metadata = os.lstat(final_directory)
                existing = final_directory / "bin"
                existing_metadata = os.lstat(existing)
            except OSError:
                raise ArtifactError("prepared_context_incomplete") from None
            if not stat.S_ISDIR(final_metadata.st_mode) or not stat.S_ISDIR(
                existing_metadata.st_mode
            ):
                raise ArtifactError("prepared_context_incomplete")
            for name in expected_names:
                path = existing / name
                try:
                    path_metadata = os.lstat(path)
                except OSError:
                    raise ArtifactError("prepared_context_incomplete") from None
                if (
                    not stat.S_ISREG(path_metadata.st_mode)
                    or path_metadata.st_nlink != 1
                    or stat.S_IMODE(path_metadata.st_mode) != 0o555
                    or sha256_file(path) != prepared[name]
                ):
                    raise ArtifactError("prepared_context_mismatch")
            shutil.rmtree(temporary)
        else:
            os.rename(temporary, final_directory)
    except BaseException:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    result = {
        **metadata,
        "safe_extraction": True,
        "cache_inventory": [
            "SHA256SUMS",
            "SHA256SUMS.asc",
            spec.archive_name,
            f"linux-{spec.architecture}/bin/bitcoin-cli",
            f"linux-{spec.architecture}/bin/bitcoind",
        ],
        "prepared_binaries": prepared,
    }
    _atomic_write_json(release / "artifact.json", result)
    return result


def _resolve_cli_cache(raw: str) -> Path:
    candidate = (REPOSITORY_ROOT / raw).resolve() if not Path(raw).is_absolute() else Path(raw).resolve()
    allowed = (REPOSITORY_ROOT / ".tools" / "bitcoin-core").resolve()
    if candidate != allowed:
        raise ArtifactError("cache_root_forbidden")
    return candidate


def result_object(
    operation: str,
    status: str,
    code: str,
    *,
    architecture: str | None,
    details: dict[str, object] | None = None,
) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "operation": operation,
        "status": status,
        "code": code,
        "project_name": None,
        "architecture": architecture,
        "details": details or {},
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(add_help=True)
    subparsers = parser.add_subparsers(dest="operation", required=True)
    for operation in ("acquire", "verify-offline", "prepare-context"):
        command = subparsers.add_parser(operation)
        command.add_argument("--architecture", choices=("amd64", "arm64"), required=True)
        command.add_argument("--cache-root", required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    operation = "unknown"
    architecture: str | None = None
    try:
        arguments = build_parser().parse_args(argv)
        operation = arguments.operation
        architecture = normalize_architecture(arguments.architecture)
        cache_root = _resolve_cli_cache(arguments.cache_root)
        if operation == "acquire":
            details = acquire(architecture, cache_root)
        elif operation == "verify-offline":
            details = verify_offline(architecture, cache_root)
        elif operation == "prepare-context":
            details = prepare_context(architecture, cache_root)
        else:
            raise ArtifactError("operation_forbidden")
        print(json.dumps(result_object(operation, "ok", "ok", architecture=architecture, details=details), sort_keys=True))
        return 0
    except ArtifactError as exc:
        print(json.dumps(result_object(operation, "error", exc.code, architecture=architecture), sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
