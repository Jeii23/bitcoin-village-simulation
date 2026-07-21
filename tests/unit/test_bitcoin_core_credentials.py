from __future__ import annotations

import hashlib
import hmac
import os
import stat
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import bitcoin_core_credentials as credentials  # noqa: E402

SYNTHETIC_PASSWORD = "A" * 43
SYNTHETIC_SALT_BYTES = bytes(range(16))


def _initialize(path: Path) -> credentials.CredentialSetMetadata:
    return credentials.initialize_credentials(
        path,
        token_factory=lambda: SYNTHETIC_PASSWORD,
        random_bytes=lambda size: SYNTHETIC_SALT_BYTES if size == 16 else b"",
    )


def test_atomic_initialization_publishes_one_coherent_owner_only_pair(
    tmp_path: Path,
) -> None:
    destination = tmp_path / "secrets"
    metadata = _initialize(destination)
    assert metadata.coherent is True
    assert metadata.username == "bitcoin_gateway"
    assert stat.S_IMODE(destination.stat().st_mode) == 0o700
    gateway = destination / credentials.GATEWAY_FILENAME
    verifier = destination / credentials.RPCAUTH_FILENAME
    assert stat.S_IMODE(gateway.stat().st_mode) == 0o600
    assert stat.S_IMODE(verifier.stat().st_mode) == 0o600
    assert gateway.stat().st_nlink == verifier.stat().st_nlink == 1
    assert credentials.verify_credentials(destination).coherent is True


def test_generated_verifier_uses_core_hmac_algorithm(tmp_path: Path) -> None:
    destination = tmp_path / "secrets"
    _initialize(destination)
    salt = SYNTHETIC_SALT_BYTES.hex()
    expected = hmac.new(
        salt.encode(), SYNTHETIC_PASSWORD.encode(), hashlib.sha256
    ).hexdigest()
    verifier = (destination / credentials.RPCAUTH_FILENAME).read_text(encoding="ascii")
    assert verifier == f"rpcauth=bitcoin_gateway:{salt}${expected}\n"


def test_existing_empty_secure_directory_is_exchanged_atomically(
    tmp_path: Path,
) -> None:
    destination = tmp_path / "secrets"
    destination.mkdir(mode=0o700)
    _initialize(destination)
    assert {path.name for path in destination.iterdir()} == {
        credentials.GATEWAY_FILENAME,
        credentials.RPCAUTH_FILENAME,
    }
    assert credentials.verify_credentials(destination).coherent is True


def test_existing_or_partial_pair_is_never_overwritten(tmp_path: Path) -> None:
    destination = tmp_path / "secrets"
    destination.mkdir(mode=0o700)
    partial = destination / credentials.GATEWAY_FILENAME
    partial.write_text("synthetic-existing\n", encoding="ascii")
    partial.chmod(0o600)
    before = partial.read_bytes()
    with pytest.raises(credentials.CredentialSetError, match="credential_set_already_exists"):
        _initialize(destination)
    assert partial.read_bytes() == before
    assert not (destination / credentials.RPCAUTH_FILENAME).exists()


def test_atomic_publication_failure_leaves_no_target_or_partial_pair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    destination = tmp_path / "secrets"

    def fail_publish(_staging: Path, _target: Path) -> None:
        raise credentials.CredentialSetError("synthetic_publish_failure")

    monkeypatch.setattr(credentials, "_publish_directory", fail_publish)
    with pytest.raises(credentials.CredentialSetError, match="synthetic_publish_failure"):
        _initialize(destination)
    assert not destination.exists()
    assert not list(tmp_path.glob(".secrets.phase02-*"))


def test_pair_mismatch_fails_without_disclosing_material(tmp_path: Path) -> None:
    destination = tmp_path / "secrets"
    _initialize(destination)
    verifier = destination / credentials.RPCAUTH_FILENAME
    original = verifier.read_text(encoding="ascii")
    verifier.write_text(original[:-2] + ("0" if original[-2] != "0" else "1") + "\n", encoding="ascii")
    verifier.chmod(0o600)
    with pytest.raises(credentials.CredentialSetError) as captured:
        credentials.verify_credentials(destination)
    message = str(captured.value)
    assert SYNTHETIC_PASSWORD not in message
    assert original.strip() not in message


@pytest.mark.parametrize("mode", [0o644, 0o640, 0o400])
def test_verifier_mode_is_enforced(tmp_path: Path, mode: int) -> None:
    destination = tmp_path / "secrets"
    _initialize(destination)
    verifier = destination / credentials.RPCAUTH_FILENAME
    verifier.chmod(mode)
    with pytest.raises(credentials.CredentialSetError, match="rpcauth_mode_invalid"):
        credentials.verify_credentials(destination)


def test_verifier_symlink_is_rejected(tmp_path: Path) -> None:
    destination = tmp_path / "secrets"
    _initialize(destination)
    verifier = destination / credentials.RPCAUTH_FILENAME
    target = tmp_path / "target"
    target.write_bytes(verifier.read_bytes())
    target.chmod(0o600)
    verifier.unlink()
    verifier.symlink_to(target)
    with pytest.raises(credentials.CredentialSetError, match="rpcauth_symlink_forbidden"):
        credentials.verify_credentials(destination)


def test_cli_is_silent_for_success_and_failure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    destination = tmp_path / "secrets"
    monkeypatch.setattr(credentials, "_resolve_cli_directory", lambda _raw: destination)
    assert credentials.main(["init", "--secrets-dir", "secrets"]) == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""
    assert credentials.main(["verify", "--secrets-dir", "wrong"]) == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""
    assert credentials.main(["init", "--bad", "secrets"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_real_cli_path_is_closed_to_repository_secrets() -> None:
    with pytest.raises(credentials.CredentialSetError, match="credential_directory_forbidden"):
        credentials._resolve_cli_directory("../outside")
