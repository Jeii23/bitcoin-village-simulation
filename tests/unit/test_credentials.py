from __future__ import annotations

import os
import secrets
import stat
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import pytest

from bitcoin_village.security import credentials as credential_module
from bitcoin_village.security.credentials import (
    CredentialParseError,
    InsecureCredentialPathError,
    UnsupportedSecurityPlatformError,
    load_bitcoin_gateway_credentials,
    load_simulator_credentials,
    require_supported_security_platform,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _synthetic(label: str) -> str:
    return f"synthetic-{label}-{secrets.token_hex(16)}"


def _secure_file(tmp_path: Path, content: bytes, name: str = "credentials.env") -> Path:
    directory = tmp_path / "secrets"
    directory.mkdir(mode=0o700, parents=True)
    directory.chmod(0o700)
    path = directory / name
    path.write_bytes(content)
    path.chmod(0o600)
    return path


def _simulator_assignment(value: str) -> bytes:
    return ("OPENROUTER_" + "API_KEY=" + value + "\n").encode("utf-8")


def _gateway_assignments(user: str, password: str) -> bytes:
    return (
        "BITCOIN_CORE_RPC_"
        + "USER="
        + user
        + "\nBITCOIN_CORE_RPC_"
        + "PASSWORD="
        + password
        + "\n"
    ).encode("utf-8")


def test_supported_platform_capabilities_are_explicit() -> None:
    capabilities = require_supported_security_platform()

    assert capabilities.platform.startswith("linux")
    assert capabilities.effective_uid == os.geteuid()
    assert capabilities.descriptor_relative_open is True
    assert capabilities.path_descriptors is True
    assert capabilities.nofollow is True
    assert capabilities.unix_permissions is True


def test_load_simulator_credentials_from_explicit_secure_file(tmp_path: Path) -> None:
    value = _synthetic("simulator")
    path = _secure_file(tmp_path, _simulator_assignment(value), "simulator.env")

    credentials = load_simulator_credentials(path)

    assert credentials.OPENROUTER_API_KEY.get_secret_value() == value
    assert value not in repr(credentials)
    assert value not in credentials.model_dump_json()
    assert "**********" in credentials.model_dump_json()


def test_load_gateway_credentials_from_disjoint_secure_file(tmp_path: Path) -> None:
    user = _synthetic("rpc-user")
    password = _synthetic("rpc-password")
    path = _secure_file(
        tmp_path, _gateway_assignments(user, password), "bitcoin-gateway.env"
    )

    credentials = load_bitcoin_gateway_credentials(path)

    assert credentials.BITCOIN_CORE_RPC_USER.get_secret_value() == user
    assert credentials.BITCOIN_CORE_RPC_PASSWORD.get_secret_value() == password
    assert user not in repr(credentials)
    assert password not in credentials.model_dump_json()


@pytest.mark.parametrize(
    ("content_factory", "expected_code"),
    [
        (lambda: b"", "required_credential_missing"),
        (lambda: b"# comment only\n", "required_credential_missing"),
        (lambda: _simulator_assignment(""), "empty_credential"),
        (
            lambda: _simulator_assignment("<openrouter-api-key>"),
            "placeholder_forbidden",
        ),
        (
            lambda: _simulator_assignment("change-me"),
            "placeholder_forbidden",
        ),
        (
            lambda: _simulator_assignment(_synthetic("duplicate-one"))
            + _simulator_assignment(_synthetic("duplicate-two")),
            "duplicate_assignment",
        ),
        (
            lambda: b"export " + _simulator_assignment(_synthetic("export")),
            "export_syntax_forbidden",
        ),
        (lambda: b"OPENROUTER_" + b"API_KEY\n", "malformed_assignment"),
        (lambda: b"lowercase=synthetic-value\n", "invalid_field_name"),
        (lambda: b"UNKNOWN_FIELD=synthetic-value\n", "unknown_credential"),
        (
            lambda: _gateway_assignments(
                _synthetic("cross-user"), _synthetic("cross-password")
            ),
            "cross_scope_credential",
        ),
        (
            lambda: _simulator_assignment("${SYNTHETIC_VALUE}"),
            "interpolation_forbidden",
        ),
        (
            lambda: _simulator_assignment("$(synthetic-command)"),
            "interpolation_forbidden",
        ),
        (
            lambda: _simulator_assignment("`synthetic-command`"),
            "interpolation_forbidden",
        ),
        (
            lambda: _simulator_assignment("'" + _synthetic("quoted") + "'"),
            "quoted_value_forbidden",
        ),
        (
            lambda: _simulator_assignment(_synthetic("whitespace") + " "),
            "credential_whitespace_forbidden",
        ),
        (
            lambda: _simulator_assignment(_synthetic("multiline"))
            + b"continued-line\n",
            "malformed_assignment",
        ),
        (lambda: b"  # not-a-comment\n", "malformed_assignment"),
    ],
)
def test_strict_parser_rejects_unsafe_or_ambiguous_input(
    tmp_path: Path,
    content_factory: Callable[[], bytes],
    expected_code: str,
) -> None:
    path = _secure_file(tmp_path, content_factory())

    with pytest.raises(CredentialParseError) as caught:
        load_simulator_credentials(path)

    assert caught.value.code == expected_code
    assert "synthetic-value" not in str(caught.value)


def test_invalid_utf8_is_rejected_without_raw_content(tmp_path: Path) -> None:
    path = _secure_file(
        tmp_path, b"OPENROUTER_" + b"API_KEY=" + b"\xff\xfe\n"
    )

    with pytest.raises(CredentialParseError) as caught:
        load_simulator_credentials(path)

    assert caught.value.code == "invalid_utf8"
    assert "\\xff" not in str(caught.value)


def test_arbitrary_unknown_field_name_is_not_echoed(tmp_path: Path) -> None:
    field_secret = "SYNTHETIC_SECRET_FIELD_" + secrets.token_hex(12).upper()
    path = _secure_file(tmp_path, f"{field_secret}=value\n".encode("utf-8"))

    with pytest.raises(CredentialParseError) as caught:
        load_simulator_credentials(path)

    assert caught.value.code == "unknown_credential"
    assert caught.value.field is None
    assert field_secret not in str(caught.value)


def test_oversized_file_is_rejected_before_parsing(tmp_path: Path) -> None:
    content = _simulator_assignment("x" * (64 * 1024))
    path = _secure_file(tmp_path, content)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(path)

    assert caught.value.code == "credential_file_too_large"


def test_scope_mixing_is_rejected_by_both_loaders(tmp_path: Path) -> None:
    simulator = _synthetic("sim")
    user = _synthetic("user")
    password = _synthetic("password")
    path = _secure_file(
        tmp_path,
        _simulator_assignment(simulator) + _gateway_assignments(user, password),
    )

    with pytest.raises(CredentialParseError) as simulator_error:
        load_simulator_credentials(path)
    with pytest.raises(CredentialParseError) as gateway_error:
        load_bitcoin_gateway_credentials(path)

    assert simulator_error.value.code == "cross_scope_credential"
    assert gateway_error.value.code == "cross_scope_credential"
    for secret in (simulator, user, password):
        assert secret not in str(simulator_error.value)
        assert secret not in str(gateway_error.value)


@pytest.mark.parametrize("file_mode", [0o640, 0o644, 0o660, 0o400, 0o600 | stat.S_ISUID])
def test_insecure_file_modes_are_rejected(tmp_path: Path, file_mode: int) -> None:
    path = _secure_file(tmp_path, _simulator_assignment(_synthetic("mode")))
    path.chmod(file_mode)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(path)

    assert caught.value.code == "credential_file_wrong_mode"
    assert caught.value.required_mode == 0o600


@pytest.mark.parametrize("directory_mode", [0o750, 0o755, 0o770, 0o700 | stat.S_ISGID])
def test_insecure_directory_modes_are_rejected(
    tmp_path: Path, directory_mode: int
) -> None:
    path = _secure_file(tmp_path, _simulator_assignment(_synthetic("directory")))
    path.parent.chmod(directory_mode)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(path)

    assert caught.value.code == "secret_directory_wrong_mode"
    assert caught.value.required_mode == 0o700


def test_credential_file_symlink_is_rejected_before_content_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = _secure_file(tmp_path, _simulator_assignment(_synthetic("symlink")), "real.env")
    symlink = real.parent / "simulator.env"
    symlink.symlink_to(real.name)
    read_called = False

    def forbidden_read(_fd: int, _length: int) -> bytes:
        nonlocal read_called
        read_called = True
        raise AssertionError("credential content read through a file symlink")

    monkeypatch.setattr(credential_module.os, "read", forbidden_read)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(symlink)

    assert caught.value.code == "credential_symlink_forbidden"
    assert read_called is False


def test_secret_directory_symlink_is_rejected(tmp_path: Path) -> None:
    real_directory = tmp_path / "real-secrets"
    real_directory.mkdir(mode=0o700)
    real_directory.chmod(0o700)
    credential = real_directory / "simulator.env"
    credential.write_bytes(_simulator_assignment(_synthetic("directory-symlink")))
    credential.chmod(0o600)
    linked_directory = tmp_path / "linked-secrets"
    linked_directory.symlink_to(real_directory, target_is_directory=True)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(linked_directory / "simulator.env")

    assert caught.value.code == "directory_symlink_forbidden"


def test_intermediate_directory_symlink_is_rejected(tmp_path: Path) -> None:
    real_parent = tmp_path / "real-parent"
    credential = _secure_file(
        real_parent,
        _simulator_assignment(_synthetic("intermediate-directory-symlink")),
        "simulator.env",
    )
    linked_parent = tmp_path / "linked-parent"
    linked_parent.symlink_to(real_parent, target_is_directory=True)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(
            linked_parent / credential.parent.name / credential.name
        )

    assert caught.value.code == "directory_symlink_forbidden"


def test_nested_directory_symlink_component_is_rejected(tmp_path: Path) -> None:
    real_nested = tmp_path / "real-nested"
    credential = _secure_file(
        real_nested / "deeper",
        _simulator_assignment(_synthetic("nested-directory-symlink")),
        "simulator.env",
    )
    outer = tmp_path / "outer"
    outer.mkdir()
    hop = outer / "hop"
    hop.symlink_to(real_nested, target_is_directory=True)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(
            hop / "deeper" / credential.parent.name / credential.name
        )

    assert caught.value.code == "directory_symlink_forbidden"


def test_path_descriptor_walk_rejects_symlink_when_directory_nofollow_is_broken(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    capabilities = require_supported_security_platform()
    real_directory = tmp_path / "real-secrets"
    credential = _secure_file(
        real_directory,
        _simulator_assignment(_synthetic("simulated-directory-nofollow")),
        "simulator.env",
    )
    linked_directory = tmp_path / "linked-secrets"
    linked_directory.symlink_to(credential.parent, target_is_directory=True)
    real_open = os.open

    def directory_nofollow_bug(
        path: str | bytes | os.PathLike[str] | os.PathLike[bytes],
        flags: int,
        mode: int = 0o777,
        *,
        dir_fd: int | None = None,
    ) -> int:
        if flags & os.O_DIRECTORY and flags & os.O_NOFOLLOW:
            flags &= ~os.O_NOFOLLOW
        return real_open(path, flags, mode, dir_fd=dir_fd)

    vulnerable_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    vulnerable_fd = directory_nofollow_bug(linked_directory, vulnerable_flags)
    try:
        assert stat.S_ISDIR(os.fstat(vulnerable_fd).st_mode)
    finally:
        os.close(vulnerable_fd)

    monkeypatch.setattr(
        credential_module,
        "require_supported_security_platform",
        lambda: capabilities,
    )
    monkeypatch.setattr(credential_module.os, "open", directory_nofollow_bug)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(linked_directory / credential.name)

    assert caught.value.code == "directory_symlink_forbidden"


def test_directory_symlink_rejection_happens_before_content_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_directory = tmp_path / "real-secrets"
    credential = _secure_file(
        real_directory,
        _simulator_assignment(_synthetic("no-read-before-rejection")),
        "simulator.env",
    )
    linked_directory = tmp_path / "linked-secrets"
    linked_directory.symlink_to(credential.parent, target_is_directory=True)
    read_called = False

    def forbidden_read(_fd: int, _length: int) -> bytes:
        nonlocal read_called
        read_called = True
        raise AssertionError("credential content read before path rejection")

    monkeypatch.setattr(credential_module.os, "read", forbidden_read)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(linked_directory / credential.name)

    assert caught.value.code == "directory_symlink_forbidden"
    assert read_called is False


def test_fifo_is_rejected_without_blocking(tmp_path: Path) -> None:
    directory = tmp_path / "secrets"
    directory.mkdir(mode=0o700)
    directory.chmod(0o700)
    fifo = directory / "simulator.env"
    os.mkfifo(fifo, mode=0o600)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(fifo)

    assert caught.value.code == "credential_not_regular_file"


def test_hard_linked_credential_file_is_rejected(tmp_path: Path) -> None:
    path = _secure_file(tmp_path, _simulator_assignment(_synthetic("hardlink")))
    os.link(path, path.parent / "second.env")

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(path)

    assert caught.value.code == "credential_file_link_count"


def test_wrong_file_owner_metadata_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _secure_file(tmp_path, _simulator_assignment(_synthetic("owner")))
    real_fstat = os.fstat

    def wrong_file_owner(fd: int) -> object:
        metadata = real_fstat(fd)
        if stat.S_ISREG(metadata.st_mode):
            return SimpleNamespace(
                st_mode=metadata.st_mode,
                st_uid=metadata.st_uid + 1,
                st_nlink=metadata.st_nlink,
                st_size=metadata.st_size,
            )
        return metadata

    monkeypatch.setattr(credential_module.os, "fstat", wrong_file_owner)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(path)

    assert caught.value.code == "credential_file_wrong_owner"


def test_post_open_non_regular_type_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _secure_file(tmp_path, _simulator_assignment(_synthetic("race")))
    real_fstat = os.fstat

    def changed_type(fd: int) -> object:
        metadata = real_fstat(fd)
        if stat.S_ISREG(metadata.st_mode):
            return SimpleNamespace(
                st_mode=stat.S_IFIFO | 0o600,
                st_uid=metadata.st_uid,
                st_nlink=metadata.st_nlink,
                st_size=metadata.st_size,
            )
        return metadata

    monkeypatch.setattr(credential_module.os, "fstat", changed_type)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(path)

    assert caught.value.code == "credential_not_regular_file"


def test_path_traversal_is_rejected(tmp_path: Path) -> None:
    unsafe = tmp_path / "secrets" / ".." / "simulator.env"

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(unsafe)

    assert caught.value.code == "path_traversal_forbidden"


def test_unsupported_platform_fails_before_path_access(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    missing = tmp_path / "does-not-exist" / "simulator.env"
    monkeypatch.setattr(credential_module.sys, "platform", "darwin")

    with pytest.raises(UnsupportedSecurityPlatformError) as caught:
        load_simulator_credentials(missing)

    assert caught.value.code == "linux_posix_required"
    assert "does-not-exist" not in str(caught.value)


def test_missing_nofollow_primitive_fails_before_path_access(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    missing = tmp_path / "does-not-exist" / "simulator.env"
    monkeypatch.delattr(credential_module.os, "O_NOFOLLOW")

    with pytest.raises(UnsupportedSecurityPlatformError) as caught:
        load_simulator_credentials(missing)

    assert caught.value.code == "required_posix_primitive_missing"


def test_missing_path_descriptor_primitive_fails_before_content_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _secure_file(
        tmp_path, _simulator_assignment(_synthetic("missing-path-descriptor"))
    )
    read_called = False

    def forbidden_read(_fd: int, _length: int) -> bytes:
        nonlocal read_called
        read_called = True
        raise AssertionError("credential content read on unsupported platform")

    monkeypatch.delattr(credential_module.os, "O_PATH")
    monkeypatch.setattr(credential_module.os, "read", forbidden_read)

    with pytest.raises(UnsupportedSecurityPlatformError) as caught:
        load_simulator_credentials(path)

    assert caught.value.code == "required_posix_primitive_missing"
    assert read_called is False


def test_arbitrary_credential_filename_is_never_an_error_location(
    tmp_path: Path,
) -> None:
    filename_secret = "syntheticFilename" + secrets.token_hex(16)
    path = _secure_file(
        tmp_path,
        _simulator_assignment(_synthetic("filename-location")),
        filename_secret,
    )
    path.chmod(0o644)

    with pytest.raises(InsecureCredentialPathError) as caught:
        load_simulator_credentials(path)

    assert caught.value.code == "credential_file_wrong_mode"
    assert caught.value.safe_location == "simulator-credentials"
    assert filename_secret not in str(caught.value)
    assert filename_secret not in repr(caught.value)


def test_examples_are_mode_0644_and_remain_loader_invalid(tmp_path: Path) -> None:
    for example_name in (".env.example", ".env.bitcoin-gateway.example"):
        example = PROJECT_ROOT / example_name
        assert stat.S_IMODE(example.stat().st_mode) == 0o644
        secure_copy = _secure_file(
            tmp_path / example_name.removeprefix("."),
            example.read_bytes(),
            example_name,
        )
        loader = (
            load_simulator_credentials
            if example_name == ".env.example"
            else load_bitcoin_gateway_credentials
        )
        with pytest.raises(CredentialParseError) as caught:
            loader(secure_copy)
        assert caught.value.code == "placeholder_forbidden"
