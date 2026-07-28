from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT / "scripts"))

import phase03_gateway_gate as gate  # noqa: E402
import phase03_provisioning_secret as provisioning  # noqa: E402
from bitcoin_village.bitcoin_gateway.core_rpc import CoreOperation  # noqa: E402
from bitcoin_village.security import load_bitcoin_gateway_credentials  # noqa: E402


def _passphrase_fd(value: bytes) -> tuple[int, int]:
    read_fd, write_fd = os.pipe()
    os.write(write_fd, value)
    os.close(write_fd)
    return read_fd, write_fd


def test_provisioning_artifact_is_a_strict_encrypted_pipe_boundary(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    directory = tmp_path / "secrets"
    directory.mkdir(mode=0o700)
    os.chmod(directory, 0o700)
    artifact = directory / "phase03-provisioning-root.gpg"
    monkeypatch.setattr(provisioning, "SECRETS_DIRECTORY", directory)
    monkeypatch.setattr(provisioning, "ARTIFACT_PATH", artifact)
    passphrase = b"phase" + b"-three-synthetic-unlock"

    read_fd, _write_fd = _passphrase_fd(passphrase)
    try:
        record = provisioning.initialize_artifact(read_fd)
    finally:
        os.close(read_fd)
    assert record["cipher"] == "AES256"
    assert record["s2k_mode"] == 3
    assert record["s2k_digest"] == "SHA512"
    assert record["s2k_count"] == 65_011_712
    assert artifact.stat().st_mode & 0o777 == 0o600
    assert {path.name for path in directory.iterdir()} == {artifact.name}

    read_fd, _write_fd = _passphrase_fd(passphrase)
    try:
        root = provisioning.decrypt_artifact(read_fd)
    finally:
        os.close(read_fd)
    try:
        assert len(root) == 32
        assert bytes(root) not in artifact.read_bytes()
    finally:
        for index in range(len(root)):
            root[index] = 0
        root.clear()

    wrong_fd, _write_fd = _passphrase_fd(b"different-synthetic-unlock")
    try:
        with pytest.raises(
            provisioning.ProvisioningSecretError,
            match="provisioning_unlock_failed",
        ):
            provisioning.decrypt_artifact(wrong_fd)
    finally:
        os.close(wrong_fd)

    duplicate_fd, _write_fd = _passphrase_fd(passphrase)
    try:
        with pytest.raises(
            provisioning.ProvisioningSecretError,
            match="provisioning_artifact_exists",
        ):
            provisioning.initialize_artifact(duplicate_fd)
    finally:
        os.close(duplicate_fd)

    raw_artifact = artifact.read_bytes()
    artifact.chmod(0o640)
    with pytest.raises(
        provisioning.ProvisioningSecretError,
        match="provisioning_artifact_invalid",
    ):
        provisioning.verify_artifact()
    artifact.chmod(0o600)

    hard_link = directory / "phase03-provisioning-root-linked.gpg"
    os.link(artifact, hard_link)
    try:
        with pytest.raises(
            provisioning.ProvisioningSecretError,
            match="provisioning_artifact_invalid",
        ):
            provisioning.verify_artifact()
    finally:
        hard_link.unlink()

    original = directory / "phase03-provisioning-root-original.gpg"
    artifact.rename(original)
    artifact.symlink_to(original.name)
    try:
        with pytest.raises(
            provisioning.ProvisioningSecretError,
            match="provisioning_artifact_invalid",
        ):
            provisioning.verify_artifact()
    finally:
        artifact.unlink()
        original.rename(artifact)

    artifact.write_bytes(raw_artifact[:32])
    with pytest.raises(
        provisioning.ProvisioningSecretError,
        match="provisioning_artifact_invalid",
    ):
        provisioning.verify_artifact()
    artifact.write_bytes(raw_artifact + b"trailing-garbage")
    with pytest.raises(
        provisioning.ProvisioningSecretError,
        match="provisioning_artifact_policy_invalid",
    ):
        provisioning.verify_artifact()
    artifact.write_bytes(raw_artifact)
    assert provisioning.verify_artifact()["policy_id"] == provisioning.POLICY_ID


def test_passphrase_delivery_rejects_non_pipe_and_malformed_input(
    tmp_path: Path,
) -> None:
    regular = tmp_path / "passphrase"
    regular.write_bytes(b"synthetic-regular-file-input")
    regular_fd = os.open(regular, os.O_RDONLY)
    try:
        with pytest.raises(
            provisioning.ProvisioningSecretError,
            match="passphrase_fd_invalid",
        ):
            provisioning._read_passphrase_fd(regular_fd)
    finally:
        os.close(regular_fd)

    for payload in (b"", b"line\nbreak", b"nul\x00byte", b"x" * 1025):
        read_fd, _write_fd = _passphrase_fd(payload)
        try:
            with pytest.raises(
                provisioning.ProvisioningSecretError,
                match="passphrase_invalid",
            ):
                provisioning._read_passphrase_fd(read_fd)
        finally:
            os.close(read_fd)


def test_gpg_passphrase_is_absent_from_argv_and_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = bytearray(b"synthetic-pipe-only-passphrase")
    captured: dict[str, object] = {}

    def fake_run(
        command: list[str],
        **kwargs: object,
    ) -> subprocess.CompletedProcess[bytes]:
        captured["command"] = command
        captured["environment"] = kwargs["env"]
        captured["pass_fds"] = kwargs["pass_fds"]
        return subprocess.CompletedProcess(command, 0, b"", b"")

    monkeypatch.setattr(provisioning.subprocess, "run", fake_run)
    result = provisioning._gpg_with_passphrase(
        secret,
        ["--version"],
        stdin=None,
    )
    serialized = repr(captured).encode()
    assert result.returncode == 0
    assert bytes(secret) not in serialized
    assert captured["pass_fds"]


def test_gateway_rpc_and_http_surfaces_are_closed_at_phase4() -> None:
    allowed = {operation.value for operation in CoreOperation}
    for forbidden in {
        "sendtoaddress",
        "sendmany",
        "fundrawtransaction",
        "walletcreatefundedpsbt",
        "dumpprivkey",
        "dumpwallet",
        "sethdseed",
        "importprivkey",
    }:
        assert forbidden not in allowed

    production = ROOT / "src/bitcoin_village"
    core_client_importers = {
        path.relative_to(ROOT).as_posix()
        for path in production.rglob("*.py")
        if "CoreRpcClient" in path.read_text(encoding="utf-8")
    }
    assert core_client_importers == {
        "src/bitcoin_village/bitcoin_gateway/actor_adoption.py",
        "src/bitcoin_village/bitcoin_gateway/actor_wallets.py",
        "src/bitcoin_village/bitcoin_gateway/api.py",
        "src/bitcoin_village/bitcoin_gateway/bootstrap.py",
        "src/bitcoin_village/bitcoin_gateway/core_rpc.py",
        "src/bitcoin_village/bitcoin_gateway/service.py",
    }
    assert not (production / "events").exists()
    assert not (production / "economy").exists()
    assert not (production / "agents").exists()

    api = (production / "bitcoin_gateway/api.py").read_text(encoding="utf-8")
    for forbidden in ("/rpc", "/debug", "/wallet", "do_CONNECT", "do_TRACE"):
        assert forbidden not in api
    actor_api = (production / "bitcoin_gateway/actor_api.py").read_text(
        encoding="utf-8"
    )
    for forbidden in (
        "createpsbt",
        "walletprocesspsbt",
        "finalizepsbt",
        "sendrawtransaction",
        "generatetoaddress",
        "/rpc",
        "/debug",
    ):
        assert forbidden not in actor_api


def test_compose_has_no_provisioning_mount_host_port_or_unreviewed_network() -> None:
    compose = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
    serialized = json.dumps(compose, sort_keys=True)
    assert "phase03-provisioning-root.gpg" not in serialized
    assert "/var/run/docker.sock" not in serialized
    assert "network_mode\": \"host" not in serialized
    assert "\"ports\"" not in serialized
    assert "OPENROUTER_API_KEY" not in serialized
    assert set(compose["networks"]) == {"bitcoin_rpc", "gateway_api"}
    assert set(compose["services"]["bitcoin-core"]["networks"]) == {"bitcoin_rpc"}


@pytest.mark.phase3_docker
def test_gateway_image_and_docker_metadata_contain_no_credentials_or_private_input() -> None:
    architecture = gate.native_architecture()
    image = gate.gateway_image_tag(architecture)
    credentials = load_bitcoin_gateway_credentials(
        gate.DEFAULT_SECRETS_DIRECTORY / "bitcoin-gateway.env"
    )
    username = credentials.BITCOIN_CORE_RPC_USER.get_secret_value()
    password = credentials.BITCOIN_CORE_RPC_PASSWORD.get_secret_value()
    surfaces = [
        gate._docker(["history", "--no-trunc", image]).stdout,
        gate._docker(["image", "inspect", image]).stdout,
        json.dumps(gate._read_state("build"), sort_keys=True).encode(),
    ]
    password_bytes = password.encode()
    for surface in surfaces:
        assert password_bytes not in surface
        assert b"phase03-provisioning-root.gpg" not in surface
        assert b"OPENROUTER_API_KEY" not in surface

    result = gate._docker(
        [
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--entrypoint",
            "python",
            image,
            "-c",
            (
                "import os;"
                "assert os.geteuid()==10001;"
                "assert not os.path.exists('/run/secrets/bitcoin-gateway.env');"
                "assert not os.path.exists('/var/run/docker.sock')"
            ),
        ],
        check=False,
    )
    assert result.returncode == 0
