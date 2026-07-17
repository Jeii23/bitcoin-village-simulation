from __future__ import annotations

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GATE_SCRIPT = PROJECT_ROOT / "scripts" / "gitleaks_gate.py"


def _run_gate(mode: str) -> dict[str, object]:
    completed = subprocess.run(
        [sys.executable, os.fspath(GATE_SCRIPT), mode],
        cwd=PROJECT_ROOT,
        env={
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "PYTHONPATH": os.fspath(PROJECT_ROOT / "src"),
        },
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=240,
    )
    assert completed.returncode == 0, completed.stderr.decode("utf-8", errors="replace")
    assert completed.stderr == b""
    return json.loads(completed.stdout)


def test_canary_first_repository_snapshot_scan_is_clean() -> None:
    result = _run_gate("repository")

    assert result == {
        "findings": 0,
        "mode": "repository",
        "status": "pass",
        "version": "8.30.0",
    }


def test_canary_first_complete_history_scan_is_clean() -> None:
    result = _run_gate("history")

    assert result == {
        "findings": 0,
        "mode": "history",
        "status": "pass",
        "version": "8.30.0",
    }


def test_no_inline_suppression_baseline_or_broad_allowlist_exists() -> None:
    config = tomllib.loads((PROJECT_ROOT / ".gitleaks.toml").read_text(encoding="utf-8"))
    suppression_marker = "gitleaks:" + "allow"
    source_files = [
        *PROJECT_ROOT.glob("*.toml"),
        *PROJECT_ROOT.glob("*.yaml"),
        *PROJECT_ROOT.glob("src/**/*.py"),
        *PROJECT_ROOT.glob("scripts/**/*.py"),
        *PROJECT_ROOT.glob("tests/**/*.py"),
    ]

    assert not (PROJECT_ROOT / ".gitleaksignore").exists()
    assert not (PROJECT_ROOT / "gitleaks-baseline.json").exists()
    assert "allowlist" not in config
    assert "allowlists" not in config
    assert all(
        suppression_marker not in path.read_text(encoding="utf-8")
        for path in source_files
    )


def test_security_modules_do_not_import_legacy_agent_or_network_clients() -> None:
    source = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted((PROJECT_ROOT / "src").glob("**/*.py"))
    )

    assert "bitcoin-agent-project" not in source
    assert "bitcoin_ai_agent" not in source
    assert "python-dotenv" not in source
    assert "pydantic-settings" not in source
    assert "requests" not in source
    assert "httpx" not in source
    assert "urllib.request" not in source


@pytest.mark.parametrize(
    "forbidden_path",
    [
        "compose.yaml",
        "Dockerfile",
        "docker",
        "wallets",
        "migrations",
        "src/bitcoin_village/bitcoin_gateway",
        "src/bitcoin_village/economy",
        "src/bitcoin_village/agents",
        "src/bitcoin_village/persistence",
    ],
)
def test_phase_two_and_runtime_surfaces_do_not_exist(forbidden_path: str) -> None:
    assert not (PROJECT_ROOT / forbidden_path).exists()


def test_examples_have_only_comments_blank_lines_and_exact_placeholders() -> None:
    expected = {
        ".env.example": {
            "OPENROUTER_API_KEY": "<openrouter-api-key>",
        },
        ".env.bitcoin-gateway.example": {
            "BITCOIN_CORE_RPC_USER": "<bitcoin-core-rpc-user>",
            "BITCOIN_CORE_RPC_PASSWORD": "<bitcoin-core-rpc-password>",
        },
    }
    for filename, expected_assignments in expected.items():
        assignments: dict[str, str] = {}
        for line in (PROJECT_ROOT / filename).read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#"):
                continue
            assert "=" in line
            name, value = line.split("=", 1)
            assignments[name] = value
        assert assignments == expected_assignments


def test_ignored_tool_installation_record_contains_no_credential_fields() -> None:
    record_path = (
        PROJECT_ROOT
        / ".tools"
        / "gitleaks"
        / "8.30.0"
        / "installation.json"
    )
    record = json.loads(record_path.read_text(encoding="utf-8"))
    serialized = json.dumps(record, sort_keys=True).casefold()

    assert "api_key" not in serialized
    assert "rpc_password" not in serialized
    assert "passphrase" not in serialized
    assert "private_key" not in serialized
    assert "mnemonic" not in serialized
