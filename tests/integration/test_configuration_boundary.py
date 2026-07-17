from __future__ import annotations

import io
import logging
import os
import secrets
import subprocess
from pathlib import Path

import pytest
from pydantic import ValidationError

from bitcoin_village.config import (
    ScenarioConfigV1,
    load_scenario_config,
    scenario_config_hash,
)
from bitcoin_village.security.credentials import (
    CredentialParseError,
    load_bitcoin_gateway_credentials,
    load_simulator_credentials,
)
from bitcoin_village.security.redaction import install_sanitizing_logging
from bitcoin_village.security.secret_scan import SecretRegistry

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROFILES = PROJECT_ROOT / "scenarios" / "profiles"


def _synthetic(label: str) -> str:
    return f"synthetic-{label}-{secrets.token_hex(16)}"


def _write_secure(path: Path, content: str) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.parent.chmod(0o700)
    path.write_text(content, encoding="utf-8")
    path.chmod(0o600)


def test_tracked_profiles_load_independently_with_stable_nonsecret_hashes() -> None:
    configs = {
        path.stem: load_scenario_config(path)
        for path in sorted(PROFILES.glob("*.yaml"))
    }
    hashes = {name: scenario_config_hash(config) for name, config in configs.items()}

    assert set(configs) == {"private_v1", "public_v1", "research_v1"}
    assert len(set(hashes.values())) == 3
    assert all(len(value) == 64 for value in hashes.values())
    assert all("API_KEY" not in config.model_dump_json() for config in configs.values())
    assert all("RPC_PASSWORD" not in config.model_dump_json() for config in configs.values())


def test_explicit_scope_loaders_do_not_merge_environment_or_workspace_dotenv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    explicit = _synthetic("explicit-simulator")
    process_value = _synthetic("process-environment")
    workspace_value = _synthetic("workspace-dotenv")
    credential_path = tmp_path / "secrets" / "simulator.env"
    _write_secure(
        credential_path,
        "OPENROUTER_" + "API_KEY=" + explicit + "\n",
    )
    (tmp_path / ".env").write_text(
        "OPENROUTER_" + "API_KEY=" + workspace_value + "\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("OPENROUTER_API_KEY", process_value)
    monkeypatch.chdir(tmp_path)

    credentials = load_simulator_credentials(credential_path)

    assert credentials.OPENROUTER_API_KEY.get_secret_value() == explicit
    assert process_value not in credentials.model_dump_json()
    assert workspace_value not in credentials.model_dump_json()


def test_simulator_and_gateway_scopes_load_only_their_explicit_files(
    tmp_path: Path,
) -> None:
    simulator = _synthetic("simulator")
    rpc_user = _synthetic("rpc-user")
    rpc_password = _synthetic("rpc-password")
    simulator_path = tmp_path / "secrets" / "simulator.env"
    gateway_path = tmp_path / "secrets" / "bitcoin-gateway.env"
    _write_secure(
        simulator_path,
        "OPENROUTER_" + "API_KEY=" + simulator + "\n",
    )
    _write_secure(
        gateway_path,
        "BITCOIN_CORE_RPC_"
        + "USER="
        + rpc_user
        + "\nBITCOIN_CORE_RPC_"
        + "PASSWORD="
        + rpc_password
        + "\n",
    )

    simulator_credentials = load_simulator_credentials(simulator_path)
    gateway_credentials = load_bitcoin_gateway_credentials(gateway_path)

    assert simulator_credentials.OPENROUTER_API_KEY.get_secret_value() == simulator
    assert gateway_credentials.BITCOIN_CORE_RPC_USER.get_secret_value() == rpc_user
    assert (
        gateway_credentials.BITCOIN_CORE_RPC_PASSWORD.get_secret_value()
        == rpc_password
    )
    assert not hasattr(simulator_credentials, "BITCOIN_CORE_RPC_PASSWORD")
    assert not hasattr(gateway_credentials, "OPENROUTER_API_KEY")


def test_shared_mixed_scope_file_is_rejected_without_value_disclosure(
    tmp_path: Path,
) -> None:
    simulator = _synthetic("mixed-simulator")
    rpc_user = _synthetic("mixed-user")
    rpc_password = _synthetic("mixed-password")
    mixed = tmp_path / "secrets" / "mixed.env"
    _write_secure(
        mixed,
        "OPENROUTER_"
        + "API_KEY="
        + simulator
        + "\nBITCOIN_CORE_RPC_"
        + "USER="
        + rpc_user
        + "\nBITCOIN_CORE_RPC_"
        + "PASSWORD="
        + rpc_password
        + "\n",
    )

    for loader in (load_simulator_credentials, load_bitcoin_gateway_credentials):
        with pytest.raises(CredentialParseError) as caught:
            loader(mixed)
        assert caught.value.code == "cross_scope_credential"
        for value in (simulator, rpc_user, rpc_password):
            assert value not in str(caught.value)


def test_scenario_models_cannot_serialize_or_accept_credentials() -> None:
    public_path = PROFILES / "public_v1.yaml"
    config = load_scenario_config(public_path)
    payload = config.model_dump(mode="json")
    payload["security"]["credentials"] = {
        "OPENROUTER_API_KEY": _synthetic("forbidden")
    }

    with pytest.raises(ValidationError):
        ScenarioConfigV1.model_validate(payload)

    serialized = config.model_dump_json()
    assert "credentials" not in serialized
    assert "OPENROUTER" not in serialized
    assert "BITCOIN_CORE" not in serialized


def test_logging_exception_boundary_removes_synthetic_values() -> None:
    secret = _synthetic("integration-log")
    registry = SecretRegistry(secrets.token_bytes(32))
    from pydantic import SecretStr

    registry.register("integration", SecretStr(secret))
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    logger = logging.getLogger("configuration-boundary-" + secrets.token_hex(8))
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    install_sanitizing_logging(logger, registry)

    try:
        raise ValueError("boundary failure " + secret)
    except ValueError:
        logger.exception("provider value=%s", secret)

    output = stream.getvalue()
    assert secret not in output
    assert "[REDACTED]" in output
    assert "frame locals omitted" in output


@pytest.mark.parametrize(
    ("path", "ignored"),
    [
        (".env", True),
        (".env.local", True),
        ("secrets/simulator.env", True),
        ("secrets/bitcoin-gateway.env", True),
        ("runs/example/state.jsonl", True),
        ("wallets/example.wallet", True),
        ("snapshots/day-1.bak", True),
        ("artifact.psbt", True),
        ("gitleaks-report.json", True),
        (".env.example", False),
        (".env.bitcoin-gateway.example", False),
        ("scenarios/profiles/public_v1.yaml", False),
        ("src/bitcoin_village/security/redaction.py", False),
    ],
)
def test_gitignore_behavior_matches_security_policy(path: str, ignored: bool) -> None:
    completed = subprocess.run(
        ["git", "check-ignore", "-q", "--no-index", path],
        cwd=PROJECT_ROOT,
        env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    assert (completed.returncode == 0) is ignored


def test_example_files_are_tracked_candidates_and_placeholder_only() -> None:
    simulator_example = (PROJECT_ROOT / ".env.example").read_text(encoding="utf-8")
    gateway_example = (PROJECT_ROOT / ".env.bitcoin-gateway.example").read_text(
        encoding="utf-8"
    )

    assert "<openrouter-api-key>" in simulator_example
    assert "<bitcoin-core-rpc-user>" in gateway_example
    assert "<bitcoin-core-rpc-password>" in gateway_example
    assert simulator_example.count("=") == 1
    assert gateway_example.count("=") == 2
