#!/usr/bin/env python3
"""Create and verify the atomic Phase 2 Bitcoin Core RPC credential set."""

from __future__ import annotations

import ctypes
import errno
import hashlib
import hmac
import os
import re
import secrets as stdlib_secrets
import shutil
import stat
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Final, Sequence

from bitcoin_village.security import (
    load_bitcoin_gateway_credentials,
    require_supported_security_platform,
)

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
GATEWAY_FILENAME: Final = "bitcoin-gateway.env"
RPCAUTH_FILENAME: Final = "bitcoin-core-rpcauth.conf"
RPC_USERNAME: Final = "bitcoin_gateway"
MAX_RPCAUTH_BYTES: Final = 4096
_RPCAUTH_RE = re.compile(
    r"^rpcauth=([a-z][a-z0-9_]{0,31}):([0-9a-f]{32})\$([0-9a-f]{64})\n?$"
)
_PASSWORD_RE = re.compile(r"^[A-Za-z0-9_-]{32,128}$")
_AT_FDCWD: Final = -100
_RENAME_EXCHANGE: Final = 2


class CredentialSetError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class CredentialSetMetadata:
    username: str
    gateway_mode: int
    rpcauth_mode: int
    coherent: bool


def _canonical_rpcauth(username: str, password: str, salt: str) -> str:
    digest = hmac.new(
        salt.encode("utf-8"), password.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return f"rpcauth={username}:{salt}${digest}\n"


def _fsync_directory(path: Path) -> None:
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        raise CredentialSetError("directory_sync_failed") from None


def _write_exclusive(path: Path, payload: bytes) -> None:
    try:
        fd = os.open(
            path,
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        try:
            with os.fdopen(fd, "wb", closefd=False) as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(fd)
    except OSError:
        raise CredentialSetError("credential_stage_write_failed") from None


def _verify_directory(path: Path, *, require_empty: bool = False) -> None:
    capabilities = require_supported_security_platform()
    try:
        metadata = os.lstat(path)
    except OSError:
        raise CredentialSetError("credential_directory_unavailable") from None
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISDIR(metadata.st_mode):
        raise CredentialSetError("credential_directory_type_invalid")
    if metadata.st_uid != capabilities.effective_uid:
        raise CredentialSetError("credential_directory_owner_invalid")
    if stat.S_IMODE(metadata.st_mode) != 0o700:
        raise CredentialSetError("credential_directory_mode_invalid")
    if require_empty:
        try:
            if any(path.iterdir()):
                raise CredentialSetError("credential_directory_not_empty")
        except OSError:
            raise CredentialSetError("credential_directory_unavailable") from None


def _secure_read_rpcauth(path: Path) -> str:
    capabilities = require_supported_security_platform()
    try:
        fd = os.open(
            path,
            os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0),
        )
    except OSError as exc:
        code = "rpcauth_symlink_forbidden" if exc.errno == errno.ELOOP else "rpcauth_open_failed"
        raise CredentialSetError(code) from None
    try:
        metadata = os.fstat(fd)
        if not stat.S_ISREG(metadata.st_mode):
            raise CredentialSetError("rpcauth_not_regular")
        if metadata.st_uid != capabilities.effective_uid:
            raise CredentialSetError("rpcauth_owner_invalid")
        if stat.S_IMODE(metadata.st_mode) != 0o600:
            raise CredentialSetError("rpcauth_mode_invalid")
        if metadata.st_nlink != 1:
            raise CredentialSetError("rpcauth_link_count_invalid")
        if metadata.st_size <= 0 or metadata.st_size > MAX_RPCAUTH_BYTES:
            raise CredentialSetError("rpcauth_size_invalid")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, min(1024, MAX_RPCAUTH_BYTES + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_RPCAUTH_BYTES:
                raise CredentialSetError("rpcauth_size_invalid")
            chunks.append(chunk)
        if total != metadata.st_size:
            raise CredentialSetError("rpcauth_changed_during_read")
    except OSError:
        raise CredentialSetError("rpcauth_read_failed") from None
    finally:
        os.close(fd)
    try:
        return b"".join(chunks).decode("ascii", errors="strict")
    except UnicodeDecodeError:
        raise CredentialSetError("rpcauth_encoding_invalid") from None


def verify_credentials(secrets_directory: Path) -> CredentialSetMetadata:
    directory = Path(secrets_directory)
    _verify_directory(directory)
    gateway_path = directory / GATEWAY_FILENAME
    rpcauth_path = directory / RPCAUTH_FILENAME
    try:
        gateway = load_bitcoin_gateway_credentials(gateway_path)
    except Exception:
        raise CredentialSetError("gateway_credentials_invalid") from None
    rpcauth = _secure_read_rpcauth(rpcauth_path)
    match = _RPCAUTH_RE.fullmatch(rpcauth)
    if match is None:
        raise CredentialSetError("rpcauth_format_invalid")
    username, salt, expected = match.groups()
    gateway_username = gateway.BITCOIN_CORE_RPC_USER.get_secret_value()
    password = gateway.BITCOIN_CORE_RPC_PASSWORD.get_secret_value()
    if username != RPC_USERNAME or gateway_username != RPC_USERNAME:
        raise CredentialSetError("credential_username_mismatch")
    computed = hmac.new(
        salt.encode("utf-8"), password.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(computed, expected):
        raise CredentialSetError("credential_pair_mismatch")
    gateway_metadata = os.stat(gateway_path, follow_symlinks=False)
    rpcauth_metadata = os.stat(rpcauth_path, follow_symlinks=False)
    return CredentialSetMetadata(
        username=RPC_USERNAME,
        gateway_mode=stat.S_IMODE(gateway_metadata.st_mode),
        rpcauth_mode=stat.S_IMODE(rpcauth_metadata.st_mode),
        coherent=True,
    )


def _rename_exchange(first: Path, second: Path) -> None:
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        renameat2 = libc.renameat2
    except (AttributeError, OSError):
        raise CredentialSetError("atomic_directory_exchange_unavailable") from None
    renameat2.argtypes = [
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_uint,
    ]
    renameat2.restype = ctypes.c_int
    result = renameat2(
        _AT_FDCWD,
        os.fsencode(first),
        _AT_FDCWD,
        os.fsencode(second),
        _RENAME_EXCHANGE,
    )
    if result != 0:
        raise CredentialSetError("atomic_directory_exchange_failed")


def _publish_directory(staging: Path, target: Path) -> None:
    parent = target.parent
    if not target.exists():
        try:
            os.rename(staging, target)
        except OSError:
            raise CredentialSetError("atomic_credential_publication_failed") from None
        _fsync_directory(parent)
        return
    _verify_directory(target, require_empty=True)
    _rename_exchange(staging, target)
    _fsync_directory(parent)
    try:
        staging.rmdir()
    except OSError:
        raise CredentialSetError("retired_empty_directory_cleanup_failed") from None


def initialize_credentials(
    secrets_directory: Path,
    *,
    token_factory: Callable[[], str] | None = None,
    random_bytes: Callable[[int], bytes] | None = None,
) -> CredentialSetMetadata:
    require_supported_security_platform()
    target = Path(secrets_directory)
    parent = target.parent
    if target.name in {"", ".", ".."} or ".." in target.parts:
        raise CredentialSetError("credential_directory_path_invalid")
    try:
        parent_metadata = os.lstat(parent)
    except OSError:
        raise CredentialSetError("credential_parent_unavailable") from None
    if stat.S_ISLNK(parent_metadata.st_mode) or not stat.S_ISDIR(parent_metadata.st_mode):
        raise CredentialSetError("credential_parent_invalid")
    if target.exists():
        _verify_directory(target)
        present = {entry.name for entry in target.iterdir()}
        if GATEWAY_FILENAME in present or RPCAUTH_FILENAME in present:
            raise CredentialSetError("credential_set_already_exists")
        if present:
            raise CredentialSetError("credential_directory_not_empty")

    create_token = token_factory or (lambda: stdlib_secrets.token_urlsafe(32))
    create_random = random_bytes or os.urandom
    password = create_token()
    salt = create_random(16).hex()
    if not _PASSWORD_RE.fullmatch(password) or not re.fullmatch(r"[0-9a-f]{32}", salt):
        raise CredentialSetError("generated_credential_invalid")
    user_variable = "BITCOIN_CORE_RPC_" + "USER"
    password_variable = "BITCOIN_CORE_RPC_" + "PASSWORD"
    gateway_payload = (
        f"{user_variable}={RPC_USERNAME}\n"
        f"{password_variable}={password}\n"
    ).encode("ascii")
    rpcauth_payload = _canonical_rpcauth(RPC_USERNAME, password, salt).encode("ascii")

    staging = Path(tempfile.mkdtemp(prefix=f".{target.name}.phase02-", dir=parent))
    published = False
    try:
        os.chmod(staging, 0o700)
        _write_exclusive(staging / GATEWAY_FILENAME, gateway_payload)
        _write_exclusive(staging / RPCAUTH_FILENAME, rpcauth_payload)
        _fsync_directory(staging)
        metadata = verify_credentials(staging)
        _publish_directory(staging, target)
        published = True
        return verify_credentials(target) if metadata.coherent else metadata
    finally:
        if not published:
            shutil.rmtree(staging, ignore_errors=True)


def _resolve_cli_directory(raw: str) -> Path:
    raw_path = Path(raw)
    candidate = (
        (REPOSITORY_ROOT / raw_path).resolve()
        if not raw_path.is_absolute()
        else raw_path.resolve()
    )
    expected = (REPOSITORY_ROOT / "secrets").resolve()
    if candidate != expected:
        raise CredentialSetError("credential_directory_forbidden")
    return candidate


def _parse_arguments(argv: Sequence[str]) -> tuple[str, str]:
    if len(argv) != 3 or argv[0] not in {"init", "verify"} or argv[1] != "--secrets-dir":
        raise CredentialSetError("arguments_invalid")
    if not argv[2]:
        raise CredentialSetError("arguments_invalid")
    return argv[0], argv[2]


def main(argv: Sequence[str] | None = None) -> int:
    try:
        operation, raw_directory = _parse_arguments(tuple(argv or sys.argv[1:]))
        directory = _resolve_cli_directory(raw_directory)
        if operation == "init":
            initialize_credentials(directory)
        else:
            verify_credentials(directory)
        return 0
    except BaseException:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
