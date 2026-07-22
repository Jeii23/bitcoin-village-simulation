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
    signature_created: int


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
        signature_created=1783447108,
    ),
    RequiredSigner(
        name="fanquake",
        key_path="docker/bitcoin-core/trusted-builders/fanquake.gpg",
        source_sha256="d9d6d89f5d9da0811ed94469f790d5bd0e185b7ee678e7ca7b3121995ded3d26",
        primary_fingerprint="E777299FC265DD04793070EB944D35F9AC3DB76A",
        signing_fingerprint="CFB16E21C950F67FA95E558F2EEB9F5CC09526C1",
        signature_created=1783498928,
    ),
    RequiredSigner(
        name="Sjors",
        key_path="docker/bitcoin-core/trusted-builders/Sjors.gpg",
        source_sha256="f7d0c746d69686302cb8465bddd4faf2e1930a22785dfc98c6f0cd149d0cfb13",
        primary_fingerprint="ED9BDF7AD6A55E232E84524257FF9BDBCC301009",
        signing_fingerprint="ED9BDF7AD6A55E232E84524257FF9BDBCC301009",
        signature_created=1783448308,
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


def _isolated_gpg_arguments(
    executable: str, homedir: Path, arguments: Sequence[str]
) -> list[str]:
    return [
        executable,
        "--homedir",
        os.fspath(homedir),
        "--no-options",
        *arguments,
    ]


def _run_gpg(arguments: Sequence[str]) -> subprocess.CompletedProcess[str]:
    command = list(arguments)
    try:
        homedir_index = command.index("--homedir") + 1
        homedir = Path(command[homedir_index])
    except (ValueError, IndexError):
        raise ArtifactError("gpg_isolation_missing") from None
    if "--no-options" not in command:
        raise ArtifactError("gpg_isolation_missing")
    try:
        metadata = os.lstat(homedir)
    except OSError:
        raise ArtifactError("gpg_homedir_invalid") from None
    if not stat.S_ISDIR(metadata.st_mode) or stat.S_IMODE(metadata.st_mode) != 0o700:
        raise ArtifactError("gpg_homedir_invalid")
    environment = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "LC_ALL": "C",
        "GNUPGHOME": os.fspath(homedir),
    }
    try:
        return subprocess.run(
            command,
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
    with tempfile.TemporaryDirectory(prefix="bvs-bitcoin-core-gpg-inspect-") as temporary:
        homedir = Path(temporary)
        os.chmod(homedir, 0o700)
        result = runner(
            _isolated_gpg_arguments(
                "gpg",
                homedir,
                [
                    "--batch",
                    "--quiet",
                    "--with-colons",
                    "--import-options",
                    "show-only",
                    "--import",
                    os.fspath(key_path),
                ],
            )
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
        "KEYEXPIRED",
        "SIGEXPIRED",
        "BADARMOR",
        "NODATA",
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
        with tempfile.TemporaryDirectory(prefix="bvs-bitcoin-core-gpg-verify-") as temporary:
            homedir = Path(temporary)
            os.chmod(homedir, 0o700)
            imported = runner(
                _isolated_gpg_arguments(
                    "gpg",
                    homedir,
                    [
                        "--batch",
                        "--quiet",
                        "--no-autostart",
                        "--no-auto-check-trustdb",
                        "--no-auto-key-retrieve",
                        "--auto-key-locate",
                        "clear",
                        "--import",
                        os.fspath(key_path),
                    ],
                )
            )
            if imported.returncode != 0:
                raise ArtifactError("builder_key_import_failed")
            result = runner(
                _isolated_gpg_arguments(
                    "gpg",
                    homedir,
                    [
                        "--batch",
                        "--quiet",
                        "--no-autostart",
                        "--no-auto-check-trustdb",
                        "--no-auto-key-retrieve",
                        "--auto-key-locate",
                        "clear",
                        "--faked-system-time",
                        f"{signer.signature_created}!",
                        "--status-fd",
                        "1",
                        "--verify",
                        os.fspath(signature_bundle),
                        os.fspath(manifest),
                    ],
                )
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
        if matching[0][2] != str(signer.signature_created):
            raise ArtifactError("required_signature_time_mismatch")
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


def _require_directory_chain(path: Path, *, create: bool) -> None:
    absolute = path.absolute()
    current = Path(absolute.anchor)
    for component in absolute.parts[1:]:
        current /= component
        try:
            metadata = os.lstat(current)
        except FileNotFoundError:
            if not create:
                return
            try:
                os.mkdir(current, mode=0o700)
                metadata = os.lstat(current)
            except OSError:
                raise ArtifactError("cache_path_invalid") from None
        except OSError:
            raise ArtifactError("cache_path_invalid") from None
        if not stat.S_ISDIR(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode):
            raise ArtifactError("cache_path_invalid")


def _quarantine_entry(cache_root: Path, entry: Path) -> Path | None:
    root = cache_root.resolve()
    candidate = entry.absolute()
    try:
        parent = candidate.parent.resolve(strict=True)
    except OSError:
        raise ArtifactError("cache_quarantine_boundary_invalid") from None
    if candidate == root or (parent != root and root not in parent.parents):
        raise ArtifactError("cache_quarantine_boundary_invalid")
    if not os.path.lexists(candidate):
        return None
    quarantine = root / "quarantine" / VERSION
    try:
        quarantine.mkdir(mode=0o700, parents=True, exist_ok=True)
        metadata = os.lstat(quarantine)
    except OSError:
        raise ArtifactError("cache_quarantine_failed") from None
    if not stat.S_ISDIR(metadata.st_mode) or quarantine.is_symlink():
        raise ArtifactError("cache_quarantine_failed")
    relative = candidate.relative_to(root)
    token = hashlib.sha256(relative.as_posix().encode("utf-8")).hexdigest()[:16]
    stem = re.sub(r"[^A-Za-z0-9._-]", "_", relative.as_posix())
    destination = quarantine / f"{stem}.{token}.invalid"
    suffix = 0
    while os.path.lexists(destination):
        suffix += 1
        destination = quarantine / f"{stem}.{token}.{suffix}.invalid"
    try:
        os.rename(candidate, destination)
    except OSError:
        raise ArtifactError("cache_quarantine_failed") from None
    return destination


_MANIFEST_CACHE_ERRORS: Final = frozenset(
    {
        "manifest_encoding_invalid",
        "manifest_line_invalid",
        "manifest_duplicate_filename",
        "manifest_empty",
        "manifest_checksum_mismatch",
    }
)
_SIGNATURE_CACHE_ERRORS: Final = frozenset(
    {
        "required_signature_invalid",
        "required_signature_missing_or_ambiguous",
        "required_signature_time_mismatch",
        "validsig_record_malformed",
    }
)
_ARCHIVE_CACHE_ERRORS: Final = frozenset(
    {
        "archive_unavailable",
        "archive_checksum_mismatch",
        "archive_invalid",
        "archive_member_limit",
        "archive_path_unsafe",
        "archive_root_unexpected",
        "archive_duplicate_member",
        "archive_member_type_forbidden",
        "archive_special_mode_forbidden",
        "archive_size_invalid",
        "archive_expanded_size_limit",
        "required_binary_missing",
        "archive_binary_unavailable",
        "archive_binary_size_mismatch",
    }
)


def _recover_invalid_artifact_entry(
    cache_root: Path, release: Path, spec: ArtifactSpec, code: str
) -> Path | None:
    if code in _MANIFEST_CACHE_ERRORS:
        return _quarantine_entry(cache_root, release / "SHA256SUMS")
    if code in _SIGNATURE_CACHE_ERRORS:
        return _quarantine_entry(cache_root, release / "SHA256SUMS.asc")
    if code in _ARCHIVE_CACHE_ERRORS:
        return _quarantine_entry(cache_root, release / spec.archive_name)
    if code == "manifest_unavailable" and os.path.lexists(release / "SHA256SUMS"):
        return _quarantine_entry(cache_root, release / "SHA256SUMS")
    if code == "signature_bundle_unavailable" and os.path.lexists(
        release / "SHA256SUMS.asc"
    ):
        return _quarantine_entry(cache_root, release / "SHA256SUMS.asc")
    return None


def _read_bounded(path: Path, maximum: int, code: str) -> bytes:
    try:
        metadata = os.lstat(path)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or metadata.st_nlink != 1
            or metadata.st_size <= 0
            or metadata.st_size > maximum
        ):
            raise ArtifactError(code)
        data = path.read_bytes()
    except ArtifactError:
        raise
    except OSError:
        raise ArtifactError(code) from None
    if len(data) != metadata.st_size:
        raise ArtifactError(code)
    return data


def _sha256_bounded_regular(path: Path, maximum: int, code: str) -> str:
    try:
        metadata = os.lstat(path)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or metadata.st_nlink != 1
            or metadata.st_size <= 0
            or metadata.st_size > maximum
        ):
            raise ArtifactError(code)
        digest = hashlib.sha256()
        read = 0
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                read += len(chunk)
                if read > maximum:
                    raise ArtifactError(code)
                digest.update(chunk)
    except ArtifactError:
        raise
    except OSError:
        raise ArtifactError(code) from None
    if read != metadata.st_size:
        raise ArtifactError(code)
    return digest.hexdigest()


def _verify_release(
    spec: ArtifactSpec, release: Path, *, repository_root: Path = REPOSITORY_ROOT
) -> dict[str, object]:
    manifest = release / "SHA256SUMS"
    signatures = release / "SHA256SUMS.asc"
    archive = release / spec.archive_name
    manifest_raw = _read_bounded(manifest, MAX_MANIFEST_BYTES, "manifest_unavailable")
    entries = parse_manifest(manifest_raw)
    if entries.get(spec.archive_name) != spec.checksum:
        raise ArtifactError("manifest_checksum_mismatch")
    _read_bounded(signatures, MAX_SIGNATURE_BYTES, "signature_bundle_unavailable")
    signature_records = verify_required_signatures(
        manifest, signatures, repository_root=repository_root
    )
    archive_checksum = _sha256_bounded_regular(
        archive, MAX_ARCHIVE_BYTES, "archive_unavailable"
    )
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
        "manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
        "signature_bundle_sha256": hashlib.sha256(
            _read_bounded(signatures, MAX_SIGNATURE_BYTES, "signature_bundle_unavailable")
        ).hexdigest(),
        "guix_sigs_commit": GUIX_SIGS_COMMIT,
        "required_signatures": list(signature_records),
        "offline_verified": True,
    }
    return metadata


def verify_offline(architecture: str, cache_root: Path) -> dict[str, object]:
    spec = artifact_spec(architecture)
    release = _release_directory(cache_root)
    _require_directory_chain(cache_root, create=False)
    try:
        _require_directory_chain(release, create=False)
    except ArtifactError:
        if os.path.lexists(release):
            _quarantine_entry(cache_root, release)
        raise
    try:
        return _verify_release(spec, release)
    except ArtifactError as exc:
        _recover_invalid_artifact_entry(cache_root, release, spec, exc.code)
        raise


def _publish_verified_file(cache_root: Path, source: Path, destination: Path) -> None:
    if os.path.lexists(destination):
        try:
            source_metadata = os.lstat(source)
            destination_metadata = os.lstat(destination)
        except OSError:
            raise ArtifactError("cache_publish_failed") from None
        if (
            stat.S_ISREG(source_metadata.st_mode)
            and source_metadata.st_nlink == 1
            and stat.S_ISREG(destination_metadata.st_mode)
            and destination_metadata.st_nlink == 1
            and sha256_file(source) == sha256_file(destination)
        ):
            source.unlink()
            return
        _quarantine_entry(cache_root, destination)
    try:
        os.rename(source, destination)
    except OSError:
        raise ArtifactError("cache_publish_failed") from None


def acquire(architecture: str, cache_root: Path) -> dict[str, object]:
    spec = artifact_spec(architecture)
    release = _release_directory(cache_root)
    _require_directory_chain(cache_root, create=True)
    try:
        _require_directory_chain(release, create=True)
    except ArtifactError:
        if os.path.lexists(release):
            _quarantine_entry(cache_root, release)
            _require_directory_chain(release, create=True)
        else:
            raise
    try:
        return verify_offline(spec.architecture, cache_root)
    except ArtifactError as exc:
        recoverable = (
            _MANIFEST_CACHE_ERRORS
            | _SIGNATURE_CACHE_ERRORS
            | _ARCHIVE_CACHE_ERRORS
            | {
                "manifest_unavailable",
                "signature_bundle_unavailable",
                "artifact_read_failed",
            }
        )
        if exc.code not in recoverable:
            raise
    staging = release / f".acquire-{spec.architecture}"
    if os.path.lexists(staging):
        _quarantine_entry(cache_root, staging)
    try:
        staging.mkdir(mode=0o700)
        _download(MANIFEST_URL, staging / "SHA256SUMS", maximum=MAX_MANIFEST_BYTES)
        _download(
            SIGNATURE_URL,
            staging / "SHA256SUMS.asc",
            maximum=MAX_SIGNATURE_BYTES,
        )
        _download(
            f"{RELEASE_ROOT}/{spec.archive_name}",
            staging / spec.archive_name,
            maximum=MAX_ARCHIVE_BYTES,
        )
        _verify_release(spec, staging)
    except BaseException:
        if os.path.lexists(staging):
            _quarantine_entry(cache_root, staging)
        raise
    for filename in ("SHA256SUMS", "SHA256SUMS.asc", spec.archive_name):
        _publish_verified_file(cache_root, staging / filename, release / filename)
    try:
        staging.rmdir()
    except OSError:
        raise ArtifactError("cache_publish_failed") from None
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
        except ArtifactError as exc:
            if exc.code in _ARCHIVE_CACHE_ERRORS:
                _quarantine_entry(cache_root, archive_path)
            raise
        except (tarfile.TarError, OSError):
            _quarantine_entry(cache_root, archive_path)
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
                valid_existing = False
            else:
                valid_existing = stat.S_ISDIR(
                    final_metadata.st_mode
                ) and stat.S_ISDIR(existing_metadata.st_mode)
                if valid_existing:
                    for name in expected_names:
                        path = existing / name
                        try:
                            path_metadata = os.lstat(path)
                        except OSError:
                            valid_existing = False
                            break
                        if (
                            not stat.S_ISREG(path_metadata.st_mode)
                            or path_metadata.st_nlink != 1
                            or stat.S_IMODE(path_metadata.st_mode) != 0o555
                            or sha256_file(path) != prepared[name]
                        ):
                            valid_existing = False
                            break
            if valid_existing:
                shutil.rmtree(temporary)
            else:
                _quarantine_entry(cache_root, final_directory)
                os.rename(temporary, final_directory)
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
    candidate = Path(
        os.path.abspath(REPOSITORY_ROOT / raw if not Path(raw).is_absolute() else raw)
    )
    allowed = Path(os.path.abspath(REPOSITORY_ROOT / ".tools" / "bitcoin-core"))
    if candidate != allowed:
        raise ArtifactError("cache_root_forbidden")
    _require_directory_chain(candidate, create=False)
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
