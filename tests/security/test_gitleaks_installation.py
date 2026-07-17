from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import secrets
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GATE_SCRIPT = PROJECT_ROOT / "scripts" / "gitleaks_gate.py"
VERSION_FILE = PROJECT_ROOT / ".gitleaks-version"
CONFIG_FILE = PROJECT_ROOT / ".gitleaks.toml"
PRE_COMMIT_CONFIG = PROJECT_ROOT / ".pre-commit-config.yaml"
EXPECTED_VERSION = "8.30.0"
CANARY_RULE_ID = "bitcoin-village-gitleaks-canary-v1"


def _run_gate(mode: str, *, stdin: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, os.fspath(GATE_SCRIPT), mode],
        cwd=PROJECT_ROOT,
        env={
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "PYTHONPATH": os.fspath(PROJECT_ROOT / "src"),
        },
        input=stdin,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=180,
    )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def test_pinned_binary_version_and_installation_provenance_match() -> None:
    assert VERSION_FILE.read_text(encoding="ascii") == EXPECTED_VERSION + "\n"
    binary = PROJECT_ROOT / ".tools" / "gitleaks" / EXPECTED_VERSION / "gitleaks"
    record_path = binary.parent / "installation.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    completed = subprocess.run(
        [os.fspath(binary), "version"],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=30,
    )

    assert completed.returncode == 0
    assert completed.stdout.decode("utf-8").strip() == EXPECTED_VERSION
    assert record["version"] == EXPECTED_VERSION
    assert record["archive_sha256_expected"] == record["archive_sha256_computed"]
    assert record["binary_sha256"] == _sha256(binary)
    assert record["architecture"] == "linux_x64"
    assert "/releases/download/v8.30.0/" in record["installation_source"]
    assert "/releases/download/v8.30.0/" in record["checksum_manifest_source"]
    assert "8.30.1" not in json.dumps(record, sort_keys=True)


def test_mandatory_directory_and_stdin_canaries_and_controls_pass() -> None:
    completed = _run_gate("canary")

    assert completed.returncode == 0
    assert completed.stderr == b""
    assert re.search(rb"BVS_CANARY_[A-F0-9]{32}", completed.stdout) is None
    result = json.loads(completed.stdout)
    canary = result["canary"]
    assert result["status"] == "pass"
    assert result["version"] == EXPECTED_VERSION
    assert canary == {
        "directory_control_status": 0,
        "directory_finding_status": 1,
        "plaintext_absent": True,
        "rule_id": CANARY_RULE_ID,
        "stdin_control_status": 0,
        "stdin_finding_status": 1,
    }


def test_gitleaks_config_extends_defaults_without_broad_allowlist() -> None:
    config = tomllib.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    rules = {rule["id"]: rule for rule in config["rules"]}

    assert config["extend"]["useDefault"] is True
    assert CANARY_RULE_ID in rules
    assert rules[CANARY_RULE_ID]["secretGroup"] == 1
    assert "allowlist" not in config
    assert "allowlists" not in config
    assert not (PROJECT_ROOT / ".gitleaksignore").exists()


def test_private_key_rule_detects_generated_wif_without_hash_false_positive(
    tmp_path: Path,
) -> None:
    binary = PROJECT_ROOT / ".tools" / "gitleaks" / EXPECTED_VERSION / "gitleaks"
    synthetic_wif = "c" + "A" * 51
    leaky = tmp_path / "leaky"
    clean = tmp_path / "clean"
    leaky.mkdir()
    clean.mkdir()
    (leaky / "fixture.txt").write_text(synthetic_wif + "\n", encoding="utf-8")
    synthetic_hash = secrets.token_hex(32)
    (clean / "fixture.txt").write_text(synthetic_hash + "\n", encoding="utf-8")
    report = tmp_path / "wif-report.json"
    base_arguments = [
        os.fspath(binary),
        "dir",
        "--config",
        os.fspath(CONFIG_FILE),
        "--enable-rule",
        "bitcoin-village-private-key-v1",
        "--redact=100",
        "--report-format=json",
        "--exit-code=1",
        "--no-banner",
        "--no-color",
        "--ignore-gitleaks-allow",
    ]
    finding = subprocess.run(
        [*base_arguments, "--report-path", os.fspath(report), os.fspath(leaky)],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=60,
    )

    assert finding.returncode == 1
    report_bytes = report.read_bytes()
    assert synthetic_wif.encode("ascii") not in finding.stdout
    assert synthetic_wif.encode("ascii") not in finding.stderr
    assert synthetic_wif.encode("ascii") not in report_bytes
    findings = json.loads(report_bytes)
    assert any(
        item["RuleID"] == "bitcoin-village-private-key-v1"
        and item["Secret"] == "REDACTED"
        for item in findings
    )

    clean_report = tmp_path / "clean-report.json"
    control = subprocess.run(
        [*base_arguments, "--report-path", os.fspath(clean_report), os.fspath(clean)],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=60,
    )

    assert control.returncode == 0
    assert not clean_report.exists() or json.loads(clean_report.read_bytes()) == []


def test_pre_commit_uses_local_gate_and_same_native_binary(tmp_path: Path) -> None:
    content = PRE_COMMIT_CONFIG.read_text(encoding="utf-8")
    completed = subprocess.run(
        [sys.executable, "-m", "pre_commit", "validate-config", os.fspath(PRE_COMMIT_CONFIG)],
        cwd=PROJECT_ROOT,
        env={
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "PYTHONPATH": os.fspath(PROJECT_ROOT / "src"),
            "PRE_COMMIT_HOME": os.fspath(tmp_path / "pre-commit-home"),
        },
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=60,
    )

    assert completed.returncode == 0
    assert "repo: local" in content
    assert "scripts/gitleaks_gate.py staged" in content
    assert "language: system" in content
    assert "docker" not in content.casefold()
    assert "http://" not in content
    assert "https://" not in content


def test_gate_rejects_prohibited_or_malformed_version_pin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    specification = importlib.util.spec_from_file_location("phase_one_gitleaks_gate", GATE_SCRIPT)
    assert specification is not None and specification.loader is not None
    module = importlib.util.module_from_spec(specification)
    sys.modules[specification.name] = module
    specification.loader.exec_module(module)
    wrong_version = tmp_path / ".gitleaks-version"
    wrong_version.write_text("8.30." + "1\n", encoding="ascii")
    monkeypatch.setattr(module, "VERSION_FILE", wrong_version)

    with pytest.raises(module.GateError) as caught:
        module._read_selected_version()

    assert caught.value.code == "unexpected_version_pin"


def test_canary_artifacts_are_temporary_and_never_committed() -> None:
    tracked = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    ).stdout.split(b"\0")

    assert all(b"canary" not in path.lower() for path in tracked if path)
    assert all(not path.name.startswith("bitcoin-village-gitleaks-canary-") for path in PROJECT_ROOT.iterdir())
