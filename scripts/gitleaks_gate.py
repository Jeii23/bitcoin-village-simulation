#!/usr/bin/env python3
"""Pinned, canary-first Gitleaks gate with plaintext-safe output."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = PROJECT_ROOT / ".gitleaks-version"
CONFIG_FILE = PROJECT_ROOT / ".gitleaks.toml"
EXPECTED_VERSION = "8.30.0"
CANARY_RULE_ID = "bitcoin-village-gitleaks-canary-v1"
SCAN_TIMEOUT_SECONDS = 120


class GateError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(f"gitleaks gate failed ({code})")

    def __repr__(self) -> str:
        return f"GateError(code={self.code!r})"


@dataclass(frozen=True, slots=True)
class ProcessResult:
    status: int
    stdout: bytes
    stderr: bytes


@dataclass(frozen=True, slots=True)
class CanaryResult:
    directory_finding_status: int
    stdin_finding_status: int
    directory_control_status: int
    stdin_control_status: int
    rule_id: str
    plaintext_absent: bool


def _read_selected_version() -> str:
    try:
        content = VERSION_FILE.read_text(encoding="ascii")
    except (OSError, UnicodeError) as exc:
        raise GateError("version_file_unavailable") from exc
    if content != EXPECTED_VERSION + "\n":
        raise GateError("unexpected_version_pin")
    return EXPECTED_VERSION


def _binary_path() -> Path:
    version = _read_selected_version()
    return PROJECT_ROOT / ".tools" / "gitleaks" / version / "gitleaks"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as exc:
        raise GateError("binary_checksum_unavailable") from exc
    return digest.hexdigest()


def _safe_environment() -> dict[str, str]:
    return {
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
    }


def _run(
    arguments: list[str], *, input_bytes: bytes | None = None
) -> ProcessResult:
    try:
        completed = subprocess.run(
            arguments,
            cwd=PROJECT_ROOT,
            env=_safe_environment(),
            input=input_bytes,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=SCAN_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GateError("scanner_execution_failed") from exc
    return ProcessResult(
        status=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )


def _verify_installation() -> Path:
    binary = _binary_path()
    record_path = binary.parent / "installation.json"
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise GateError("scanner_binary_missing")
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise GateError("installation_record_invalid") from exc
    required = {
        "version",
        "archive_sha256_expected",
        "archive_sha256_computed",
        "binary_sha256",
        "installation_source",
        "checksum_manifest_source",
    }
    if not isinstance(record, dict) or required.difference(record):
        raise GateError("installation_record_incomplete")
    if record["version"] != EXPECTED_VERSION:
        raise GateError("installation_record_version_mismatch")
    if record["archive_sha256_expected"] != record["archive_sha256_computed"]:
        raise GateError("archive_checksum_mismatch")
    if record["binary_sha256"] != _sha256(binary):
        raise GateError("binary_checksum_mismatch")
    official_prefix = (
        "https://github.com/gitleaks/gitleaks/releases/download/v8.30.0/"
    )
    if not str(record["installation_source"]).startswith(official_prefix):
        raise GateError("installation_source_unapproved")
    if not str(record["checksum_manifest_source"]).startswith(official_prefix):
        raise GateError("checksum_source_unapproved")

    version_result = _run([os.fspath(binary), "version"])
    version_output = (version_result.stdout + version_result.stderr).decode(
        "utf-8", errors="replace"
    )
    if version_result.status != 0 or EXPECTED_VERSION not in version_output:
        raise GateError("scanner_version_mismatch")
    if "8.30.1" in version_output:
        raise GateError("prohibited_scanner_version")
    return binary


def _scan_arguments(
    binary: Path,
    mode: str,
    report_path: Path,
    target: Path | None = None,
    *,
    history: bool = False,
) -> list[str]:
    arguments = [
        os.fspath(binary),
        mode,
        "--config",
        os.fspath(CONFIG_FILE),
        "--redact=100",
        "--report-format=json",
        "--report-path",
        os.fspath(report_path),
        "--exit-code=1",
        "--no-banner",
        "--no-color",
        "--ignore-gitleaks-allow",
    ]
    if history:
        arguments.append("--log-opts=--all")
    if target is not None:
        arguments.append(os.fspath(target))
    return arguments


def _load_report(path: Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    try:
        raw = path.read_bytes()
        if not raw.strip():
            return []
        parsed = json.loads(raw)
    except (OSError, json.JSONDecodeError) as exc:
        raise GateError("scanner_report_invalid") from exc
    if not isinstance(parsed, list) or not all(
        isinstance(finding, dict) for finding in parsed
    ):
        raise GateError("scanner_report_shape_invalid")
    return parsed


def _assert_plaintext_absent(
    plaintext: bytes,
    result: ProcessResult,
    report_path: Path,
) -> None:
    report_bytes = report_path.read_bytes() if report_path.exists() else b""
    generated_portion = plaintext.removeprefix(b"BVS_CANARY_")
    for sensitive_value in (plaintext, generated_portion):
        if (
            sensitive_value in result.stdout
            or sensitive_value in result.stderr
            or sensitive_value in report_bytes
        ):
            raise GateError("canary_plaintext_exposed")


def _assert_canary_report(report_path: Path) -> None:
    findings = _load_report(report_path)
    matching = [
        finding for finding in findings if finding.get("RuleID") == CANARY_RULE_ID
    ]
    if not matching:
        raise GateError("canary_rule_not_reported")
    for finding in matching:
        secret_field = finding.get("Secret")
        if secret_field not in {None, "", "REDACTED"}:
            raise GateError("canary_report_not_fully_redacted")
        match_field = finding.get("Match")
        if isinstance(match_field, str) and "REDACTED" not in match_field:
            raise GateError("canary_match_not_fully_redacted")


def run_installation_canary() -> CanaryResult:
    binary = _verify_installation()
    canary = ("BVS_CANARY_" + secrets.token_hex(16).upper()).encode("ascii")
    clean = b"phase one clean negative control\n"
    with tempfile.TemporaryDirectory(prefix="bitcoin-village-gitleaks-canary-") as temp:
        temp_path = Path(temp)
        leaky_directory = temp_path / "leaky"
        clean_directory = temp_path / "clean"
        leaky_directory.mkdir(mode=0o700)
        clean_directory.mkdir(mode=0o700)
        (leaky_directory / "fixture.txt").write_bytes(b"value=" + canary + b"\n")
        (clean_directory / "fixture.txt").write_bytes(clean)

        directory_report = temp_path / "directory-finding.json"
        directory_result = _run(
            _scan_arguments(binary, "dir", directory_report, leaky_directory)
        )
        if directory_result.status != 1:
            raise GateError("canary_directory_status")
        _assert_plaintext_absent(canary, directory_result, directory_report)
        _assert_canary_report(directory_report)

        stdin_report = temp_path / "stdin-finding.json"
        stdin_result = _run(
            _scan_arguments(binary, "stdin", stdin_report), input_bytes=canary + b"\n"
        )
        if stdin_result.status != 1:
            raise GateError("canary_stdin_status")
        _assert_plaintext_absent(canary, stdin_result, stdin_report)
        _assert_canary_report(stdin_report)

        directory_control_report = temp_path / "directory-control.json"
        directory_control_report.write_text(
            '[{"RuleID":"stale-negative-control"}]', encoding="utf-8"
        )
        directory_control = _run(
            _scan_arguments(
                binary, "dir", directory_control_report, clean_directory
            )
        )
        if directory_control.status != 0 or _load_report(directory_control_report):
            raise GateError("canary_directory_control_failed")

        stdin_control_report = temp_path / "stdin-control.json"
        stdin_control_report.write_text(
            '[{"RuleID":"stale-negative-control"}]', encoding="utf-8"
        )
        stdin_control = _run(
            _scan_arguments(binary, "stdin", stdin_control_report), input_bytes=clean
        )
        if stdin_control.status != 0 or _load_report(stdin_control_report):
            raise GateError("canary_stdin_control_failed")

    return CanaryResult(
        directory_finding_status=directory_result.status,
        stdin_finding_status=stdin_result.status,
        directory_control_status=directory_control.status,
        stdin_control_status=stdin_control.status,
        rule_id=CANARY_RULE_ID,
        plaintext_absent=True,
    )


def _git_output(arguments: list[str]) -> bytes:
    result = _run(["git", *arguments])
    if result.status != 0:
        raise GateError("git_snapshot_failed")
    return result.stdout


def _safe_relative_path(raw: bytes) -> Path:
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise GateError("git_path_invalid") from exc
    path = Path(text)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise GateError("git_path_unsafe")
    return path


def _working_tree_snapshot(destination: Path) -> None:
    output = _git_output(["ls-files", "-co", "--exclude-standard", "-z"])
    for raw_path in output.split(b"\0"):
        if not raw_path:
            continue
        relative = _safe_relative_path(raw_path)
        source = PROJECT_ROOT / relative
        if source.is_symlink() or not source.is_file():
            raise GateError("repository_snapshot_non_regular_file")
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def _staged_snapshot(destination: Path) -> None:
    output = _git_output(
        ["diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"]
    )
    for raw_path in output.split(b"\0"):
        if not raw_path:
            continue
        relative = _safe_relative_path(raw_path)
        blob = _git_output(["show", f":{relative.as_posix()}"])
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob)


def _require_clean_result(result: ProcessResult, report_path: Path) -> None:
    if result.status == 1:
        raise GateError("secret_finding_detected")
    if result.status != 0:
        raise GateError("scanner_nonstandard_status")
    if _load_report(report_path):
        raise GateError("clean_status_with_findings")


def scan_repository_snapshot(*, staged: bool = False) -> None:
    run_installation_canary()
    binary = _verify_installation()
    prefix = "bitcoin-village-gitleaks-staged-" if staged else "bitcoin-village-gitleaks-repository-"
    with tempfile.TemporaryDirectory(prefix=prefix) as temp:
        temp_path = Path(temp)
        snapshot = temp_path / "snapshot"
        snapshot.mkdir(mode=0o700)
        if staged:
            _staged_snapshot(snapshot)
        else:
            _working_tree_snapshot(snapshot)
        report = temp_path / "report.json"
        result = _run(_scan_arguments(binary, "dir", report, snapshot))
        _require_clean_result(result, report)


def scan_history() -> None:
    run_installation_canary()
    binary = _verify_installation()
    with tempfile.TemporaryDirectory(prefix="bitcoin-village-gitleaks-history-") as temp:
        report = Path(temp) / "report.json"
        result = _run(
            _scan_arguments(binary, "git", report, PROJECT_ROOT, history=True)
        )
        _require_clean_result(result, report)


def scan_directory(path: Path) -> None:
    run_installation_canary()
    binary = _verify_installation()
    with tempfile.TemporaryDirectory(prefix="bitcoin-village-gitleaks-directory-") as temp:
        report = Path(temp) / "report.json"
        result = _run(_scan_arguments(binary, "dir", report, path))
        _require_clean_result(result, report)


def scan_stdin(data: bytes) -> None:
    run_installation_canary()
    binary = _verify_installation()
    with tempfile.TemporaryDirectory(prefix="bitcoin-village-gitleaks-stdin-") as temp:
        report = Path(temp) / "report.json"
        result = _run(
            _scan_arguments(binary, "stdin", report), input_bytes=data
        )
        _require_clean_result(result, report)


def _success_payload(mode: str, canary: CanaryResult | None = None) -> str:
    payload: dict[str, object] = {
        "findings": 0,
        "mode": mode,
        "status": "pass",
        "version": EXPECTED_VERSION,
    }
    if canary is not None:
        payload["canary"] = asdict(canary)
    return json.dumps(payload, ensure_ascii=True, sort_keys=True)


def main(arguments: list[str]) -> int:
    if not arguments:
        raise GateError("mode_required")
    mode = arguments[0]
    if mode == "canary" and len(arguments) == 1:
        result = run_installation_canary()
        print(_success_payload(mode, result))
        return 0
    if mode == "repository" and len(arguments) == 1:
        scan_repository_snapshot()
    elif mode == "staged" and len(arguments) == 1:
        scan_repository_snapshot(staged=True)
    elif mode == "history" and len(arguments) == 1:
        scan_history()
    elif mode == "directory" and len(arguments) == 2:
        scan_directory(Path(arguments[1]))
    elif mode == "stdin" and len(arguments) == 1:
        scan_stdin(sys.stdin.buffer.read())
    else:
        raise GateError("invalid_arguments")
    print(_success_payload(mode))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except GateError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1) from None
