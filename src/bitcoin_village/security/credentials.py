"""Fail-closed, scope-separated credential-file loading."""

from __future__ import annotations

import errno
import os
import re
import stat
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Final, TypeVar

from pydantic import BaseModel, ConfigDict, SecretStr, ValidationError

MAX_CREDENTIAL_FILE_BYTES: Final = 64 * 1024
SIMULATOR_CREDENTIAL_FIELDS: Final = frozenset({"OPENROUTER_API_KEY"})
BITCOIN_GATEWAY_CREDENTIAL_FIELDS: Final = frozenset(
    {"BITCOIN_CORE_RPC_USER", "BITCOIN_CORE_RPC_PASSWORD"}
)
_ALL_CREDENTIAL_FIELDS: Final = (
    SIMULATOR_CREDENTIAL_FIELDS | BITCOIN_GATEWAY_CREDENTIAL_FIELDS
)
_SAFE_FIELD_RE = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
_SAFE_LOCATION_LABELS: Final = frozenset(
    {"simulator-credentials", "bitcoin-gateway-credentials", "<credential-file>"}
)
_PLACEHOLDER_RE = re.compile(
    r"^(?:<[^>]+>|change(?:me|-me)|replace(?:me|-me)|your[-_].+|"
    r"example|placeholder|todo|x{3,})$",
    re.IGNORECASE,
)
_INTERPOLATION_RE = re.compile(r"(?:\$\(|\$\{|\$[A-Za-z_]|`)")

_MODEL_CONFIG = ConfigDict(
    strict=True,
    frozen=True,
    extra="forbid",
    hide_input_in_errors=True,
)


@dataclass(frozen=True, slots=True)
class SecurityPlatformCapabilities:
    platform: str
    effective_uid: int
    descriptor_relative_open: bool
    path_descriptors: bool
    nofollow: bool
    unix_permissions: bool


class CredentialSecurityError(RuntimeError):
    """Base class whose text contains only safe machine metadata."""

    def __init__(
        self,
        code: str,
        *,
        field: str | None = None,
        safe_location: str | None = None,
        required_mode: int | None = None,
    ) -> None:
        self.code = code
        self.field = field if field in _ALL_CREDENTIAL_FIELDS else None
        self.safe_location = (
            safe_location
            if safe_location in _SAFE_LOCATION_LABELS
            else "<redacted-location>"
            if safe_location is not None
            else None
        )
        self.required_mode = required_mode
        parts = [f"credential security failure ({code})"]
        if self.field is not None:
            parts.append(f"field={self.field}")
        if self.safe_location is not None:
            parts.append(f"location={self.safe_location}")
        if required_mode is not None:
            parts.append(f"required_mode={required_mode:04o}")
        super().__init__("; ".join(parts))

    def __repr__(self) -> str:
        return f"{type(self).__name__}(code={self.code!r})"


class UnsupportedSecurityPlatformError(CredentialSecurityError):
    pass


class InsecureCredentialPathError(CredentialSecurityError):
    pass


class CredentialParseError(CredentialSecurityError):
    pass


class SimulatorCredentialsV1(BaseModel):
    model_config = _MODEL_CONFIG

    OPENROUTER_API_KEY: SecretStr


class BitcoinGatewayCredentialsV1(BaseModel):
    model_config = _MODEL_CONFIG

    BITCOIN_CORE_RPC_USER: SecretStr
    BITCOIN_CORE_RPC_PASSWORD: SecretStr


CredentialModel = TypeVar(
    "CredentialModel", SimulatorCredentialsV1, BitcoinGatewayCredentialsV1
)


def require_supported_security_platform() -> SecurityPlatformCapabilities:
    """Prove that the approved Linux/POSIX primitives are available."""

    if not sys.platform.startswith("linux") or os.name != "posix":
        raise UnsupportedSecurityPlatformError("linux_posix_required")
    if sys.version_info[:2] != (3, 12):
        raise UnsupportedSecurityPlatformError("python_3_12_required")

    required_constants = ("O_PATH", "O_NOFOLLOW")
    if any(
        not isinstance(getattr(os, member, None), int)
        or getattr(os, member) == 0
        for member in required_constants
    ):
        raise UnsupportedSecurityPlatformError("required_posix_primitive_missing")
    required_functions = ("close", "fstat", "geteuid", "open", "read")
    if any(not callable(getattr(os, member, None)) for member in required_functions):
        raise UnsupportedSecurityPlatformError("required_posix_primitive_missing")
    if not hasattr(os, "supports_dir_fd") or os.open not in os.supports_dir_fd:
        raise UnsupportedSecurityPlatformError("descriptor_relative_open_unavailable")
    if any(
        not callable(getattr(stat, member, None))
        for member in ("S_ISDIR", "S_ISLNK", "S_ISREG")
    ):
        raise UnsupportedSecurityPlatformError("file_type_checks_unavailable")
    if not hasattr(os.stat_result, "st_uid") or not hasattr(os.stat_result, "st_mode"):
        raise UnsupportedSecurityPlatformError("ownership_or_mode_metadata_unavailable")

    try:
        effective_uid = os.geteuid()
    except (AttributeError, OSError):
        raise UnsupportedSecurityPlatformError("effective_uid_unavailable") from None
    if not isinstance(effective_uid, int) or effective_uid < 0:
        raise UnsupportedSecurityPlatformError("effective_uid_unverifiable")

    return SecurityPlatformCapabilities(
        platform=sys.platform,
        effective_uid=effective_uid,
        descriptor_relative_open=True,
        path_descriptors=True,
        nofollow=True,
        unix_permissions=True,
    )


def _raise_path_error(
    code: str, safe_location: str, *, required_mode: int | None = None
) -> None:
    raise InsecureCredentialPathError(
        code,
        safe_location=safe_location,
        required_mode=required_mode,
    )


def _path_descriptor_flags() -> int:
    return os.O_PATH | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)


def _opened_metadata(fd: int, code: str, safe_location: str) -> os.stat_result:
    try:
        return os.fstat(fd)
    except OSError:
        raise InsecureCredentialPathError(
            code, safe_location=safe_location
        ) from None


def _verify_opened_directory_component(
    fd: int, safe_location: str
) -> os.stat_result:
    metadata = _opened_metadata(
        fd, "directory_metadata_unavailable", safe_location
    )
    if stat.S_ISLNK(metadata.st_mode):
        _raise_path_error("directory_symlink_forbidden", safe_location)
    if not stat.S_ISDIR(metadata.st_mode):
        _raise_path_error("path_component_not_directory", safe_location)
    return metadata


def _open_directory_without_symlinks(path: Path, safe_location: str) -> int:
    directory = path.parent
    if ".." in directory.parts:
        _raise_path_error("path_traversal_forbidden", safe_location)

    flags = _path_descriptor_flags()
    absolute = directory.is_absolute()
    start = Path("/") if absolute else Path(".")
    try:
        current_fd = os.open(start, flags)
    except OSError:
        raise InsecureCredentialPathError(
            "directory_open_failed", safe_location=safe_location
        ) from None

    try:
        _verify_opened_directory_component(current_fd, safe_location)
        parts = directory.parts[1:] if absolute else directory.parts
        for part in parts:
            if part in {"", "."}:
                continue
            if part == ".." or "/" in part or "\x00" in part:
                _raise_path_error("path_traversal_forbidden", safe_location)
            try:
                next_fd = os.open(part, flags, dir_fd=current_fd)
            except OSError:
                raise InsecureCredentialPathError(
                    "directory_open_failed", safe_location=safe_location
                ) from None
            try:
                _verify_opened_directory_component(next_fd, safe_location)
            except BaseException:
                os.close(next_fd)
                raise
            os.close(current_fd)
            current_fd = next_fd
        return current_fd
    except BaseException:
        os.close(current_fd)
        raise


def _verify_secret_directory(
    fd: int, safe_location: str, effective_uid: int
) -> None:
    metadata = _verify_opened_directory_component(fd, safe_location)
    if metadata.st_uid != effective_uid:
        _raise_path_error("secret_directory_wrong_owner", safe_location)
    if stat.S_IMODE(metadata.st_mode) != 0o700:
        _raise_path_error(
            "secret_directory_wrong_mode", safe_location, required_mode=0o700
        )


def _verify_file(fd: int, safe_location: str, effective_uid: int) -> int:
    metadata = _opened_metadata(
        fd, "credential_metadata_unavailable", safe_location
    )
    if stat.S_ISLNK(metadata.st_mode):
        _raise_path_error("credential_symlink_forbidden", safe_location)
    if not stat.S_ISREG(metadata.st_mode):
        _raise_path_error("credential_not_regular_file", safe_location)
    if metadata.st_uid != effective_uid:
        _raise_path_error("credential_file_wrong_owner", safe_location)
    if stat.S_IMODE(metadata.st_mode) != 0o600:
        _raise_path_error(
            "credential_file_wrong_mode", safe_location, required_mode=0o600
        )
    if metadata.st_nlink != 1:
        _raise_path_error("credential_file_link_count", safe_location)
    if metadata.st_size < 0 or metadata.st_size > MAX_CREDENTIAL_FILE_BYTES:
        _raise_path_error("credential_file_too_large", safe_location)
    return metadata.st_size


def _read_verified_file(path: Path, safe_location: str) -> bytes:
    capabilities = require_supported_security_platform()
    if "\x00" in os.fspath(path) or path.name in {"", ".", ".."}:
        _raise_path_error("invalid_credential_path", safe_location)
    if ".." in path.parts:
        _raise_path_error("path_traversal_forbidden", safe_location)

    directory_fd = _open_directory_without_symlinks(path, safe_location)
    try:
        _verify_secret_directory(
            directory_fd, safe_location, capabilities.effective_uid
        )
        file_flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
        file_flags |= getattr(os, "O_NONBLOCK", 0)
        try:
            file_fd = os.open(path.name, file_flags, dir_fd=directory_fd)
        except OSError as exc:
            code = (
                "credential_symlink_forbidden"
                if exc.errno == errno.ELOOP
                else "credential_open_failed"
            )
            raise InsecureCredentialPathError(
                code, safe_location=safe_location
            ) from None
        try:
            expected_size = _verify_file(
                file_fd, safe_location, capabilities.effective_uid
            )
            chunks: list[bytes] = []
            total = 0
            while True:
                try:
                    chunk = os.read(file_fd, min(8192, MAX_CREDENTIAL_FILE_BYTES + 1 - total))
                except OSError:
                    raise InsecureCredentialPathError(
                        "credential_read_failed", safe_location=safe_location
                    ) from None
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > MAX_CREDENTIAL_FILE_BYTES:
                    _raise_path_error("credential_file_too_large", safe_location)
            if total != expected_size:
                _raise_path_error(
                    "credential_file_changed_during_read", safe_location
                )
            return b"".join(chunks)
        finally:
            os.close(file_fd)
    finally:
        os.close(directory_fd)


def _is_placeholder(value: str) -> bool:
    compact = value.strip()
    return bool(_PLACEHOLDER_RE.fullmatch(compact))


def _parse_credential_assignments(
    raw: bytes, allowed_fields: frozenset[str]
) -> dict[str, SecretStr]:
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise CredentialParseError("invalid_utf8") from None
    if "\x00" in text:
        raise CredentialParseError("nul_byte_forbidden")

    parsed: dict[str, SecretStr] = {}
    for line_number, line in enumerate(text.splitlines(), start=1):
        del line_number  # Values and raw source positions never enter errors.
        if not line.strip():
            continue
        if line.startswith("#"):
            continue
        if line.startswith("export "):
            raise CredentialParseError("export_syntax_forbidden")
        if "=" not in line:
            raise CredentialParseError("malformed_assignment")
        name, _, value = line.partition("=")
        if not _SAFE_FIELD_RE.fullmatch(name):
            raise CredentialParseError("invalid_field_name")
        if name in parsed:
            raise CredentialParseError("duplicate_assignment", field=name)
        if name not in allowed_fields:
            code = "cross_scope_credential" if name in _ALL_CREDENTIAL_FIELDS else "unknown_credential"
            raise CredentialParseError(code, field=name)
        if not value:
            raise CredentialParseError("empty_credential", field=name)
        if value != value.strip():
            raise CredentialParseError("credential_whitespace_forbidden", field=name)
        if value.startswith(("'", '"')) or value.endswith(("'", '"')):
            raise CredentialParseError("quoted_value_forbidden", field=name)
        if _INTERPOLATION_RE.search(value):
            raise CredentialParseError("interpolation_forbidden", field=name)
        if _is_placeholder(value):
            raise CredentialParseError("placeholder_forbidden", field=name)
        parsed[name] = SecretStr(value)

    missing = allowed_fields.difference(parsed)
    if missing:
        raise CredentialParseError("required_credential_missing", field=sorted(missing)[0])
    return parsed


def _load_credentials(
    path: Path,
    model_type: type[CredentialModel],
    allowed_fields: frozenset[str],
    safe_location: str,
) -> CredentialModel:
    raw = _read_verified_file(Path(path), safe_location)
    values = _parse_credential_assignments(raw, allowed_fields)
    try:
        return model_type.model_validate(values)
    except ValidationError:
        raise CredentialParseError("credential_schema_rejected") from None


def load_simulator_credentials(path: Path) -> SimulatorCredentialsV1:
    return _load_credentials(
        path,
        SimulatorCredentialsV1,
        SIMULATOR_CREDENTIAL_FIELDS,
        "simulator-credentials",
    )


def load_bitcoin_gateway_credentials(path: Path) -> BitcoinGatewayCredentialsV1:
    return _load_credentials(
        path,
        BitcoinGatewayCredentialsV1,
        BITCOIN_GATEWAY_CREDENTIAL_FIELDS,
        "bitcoin-gateway-credentials",
    )


__all__ = [
    "BitcoinGatewayCredentialsV1",
    "CredentialParseError",
    "CredentialSecurityError",
    "InsecureCredentialPathError",
    "SecurityPlatformCapabilities",
    "SimulatorCredentialsV1",
    "UnsupportedSecurityPlatformError",
    "load_bitcoin_gateway_credentials",
    "load_simulator_credentials",
    "require_supported_security_platform",
]
