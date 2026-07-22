#!/usr/bin/env python3
"""Pinned, canary-first Gitleaks gate with plaintext-safe output."""

from __future__ import annotations

import hashlib
import json
import os
import re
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
PRIVATE_KEY_RULE_ID = "bitcoin-village-private-key-v1"
SCAN_TIMEOUT_SECONDS = 120
MAX_SEMANTIC_FILE_BYTES = 8 * 1024 * 1024
MAX_SEMANTIC_TOTAL_BYTES = 512 * 1024 * 1024
MAX_SEMANTIC_FILES = 20_000
_BASE58_ALPHABET = b"123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_BASE58_VALUES = {value: position for position, value in enumerate(_BASE58_ALPHABET)}
_SECP256K1_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
_EXTENDED_PRIVATE_VERSIONS = {
    bytes.fromhex("0488ade4"): "xprv",
    bytes.fromhex("04358394"): "tprv",
}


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
    semantic_contexts: int
    semantic_findings: int
    semantic_kinds: int
    semantic_plaintext_absent: bool


@dataclass(frozen=True, slots=True)
class SemanticFinding:
    kind: str
    source: str
    byte_offset: int
    line: int

    def report_record(self) -> dict[str, object]:
        return {
            "Description": "Semantically valid Bitcoin private key material",
            "File": self.source,
            "Kind": self.kind,
            "Match": "REDACTED",
            "RuleID": PRIVATE_KEY_RULE_ID,
            "Secret": "REDACTED",
            "StartLine": self.line,
        }


def _encode_base58check(payload: bytes) -> bytes:
    checksum = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    raw = payload + checksum
    leading = len(raw) - len(raw.lstrip(b"\0"))
    numeric = int.from_bytes(raw, "big")
    encoded = bytearray()
    while numeric:
        numeric, remainder = divmod(numeric, 58)
        encoded.append(_BASE58_ALPHABET[remainder])
    encoded.extend(b"1" * leading)
    encoded.reverse()
    return bytes(encoded)


def _decode_base58check(candidate: bytes) -> bytes | None:
    if not candidate or len(candidate) > 128:
        return None
    numeric = 0
    try:
        for value in candidate:
            numeric = numeric * 58 + _BASE58_VALUES[value]
    except KeyError:
        return None
    leading = len(candidate) - len(candidate.lstrip(b"1"))
    decoded = numeric.to_bytes((numeric.bit_length() + 7) // 8, "big")
    raw = b"\0" * leading + decoded
    if len(raw) < 5:
        return None
    payload, checksum = raw[:-4], raw[-4:]
    expected = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    if not secrets.compare_digest(checksum, expected):
        return None
    return payload


def _private_key_kind(candidate: bytes) -> str | None:
    payload = _decode_base58check(candidate)
    if payload is None:
        return None
    if len(candidate) in {51, 52} and payload[:1] in {b"\x80", b"\xef"}:
        compressed = len(payload) == 34 and payload[-1:] == b"\x01"
        if len(payload) == 33:
            compressed = False
            scalar_bytes = payload[1:]
        elif compressed:
            scalar_bytes = payload[1:-1]
        else:
            return None
        scalar = int.from_bytes(scalar_bytes, "big")
        if not 1 <= scalar < _SECP256K1_ORDER:
            return None
        network = "mainnet" if payload[0] == 0x80 else "testnet"
        form = "compressed" if compressed else "uncompressed"
        return f"wif-{network}-{form}"
    if len(candidate) == 111 and len(payload) == 78:
        kind = _EXTENDED_PRIVATE_VERSIONS.get(payload[:4])
        key_data = payload[45:]
        if kind is None or len(key_data) != 33 or key_data[:1] != b"\0":
            return None
        scalar = int.from_bytes(key_data[1:], "big")
        if not 1 <= scalar < _SECP256K1_ORDER:
            return None
        return kind
    return None


def semantic_private_key_findings(
    data: bytes, *, source: str
) -> list[SemanticFinding]:
    findings: list[SemanticFinding] = []
    start: int | None = None
    for position in range(len(data) + 1):
        value = data[position] if position < len(data) else None
        if value is not None and value in _BASE58_VALUES:
            if start is None:
                start = position
            continue
        if start is not None:
            candidate = data[start:position]
            if 51 <= len(candidate) <= 111:
                kind = _private_key_kind(candidate)
                if kind is not None:
                    findings.append(
                        SemanticFinding(
                            kind=kind,
                            source=source,
                            byte_offset=start,
                            line=data.count(b"\n", 0, start) + 1,
                        )
                    )
            start = None
    return findings


def _semantic_canary_values() -> tuple[bytes, ...]:
    scalar = hashlib.sha256(b"bitcoin-village-phase02-private-key-canary").digest()
    chain_code = hashlib.sha256(b"bitcoin-village-phase02-chain-code-canary").digest()
    values = [
        _encode_base58check(prefix + scalar + suffix)
        for prefix in (b"\x80", b"\xef")
        for suffix in (b"", b"\x01")
    ]
    for version in _EXTENDED_PRIVATE_VERSIONS:
        payload = version + b"\0" + b"\0" * 4 + b"\0" * 4 + chain_code + b"\0" + scalar
        values.append(_encode_base58check(payload))
    return tuple(values)


def _write_semantic_report(path: Path, findings: list[SemanticFinding]) -> None:
    path.write_text(
        json.dumps(
            [finding.report_record() for finding in findings],
            ensure_ascii=True,
            sort_keys=True,
        ),
        encoding="utf-8",
    )


def _run_semantic_canary(directory: Path) -> tuple[int, int, int, bool]:
    values = _semantic_canary_values()
    contexts = (
        b"%s",
        b" %s ",
        b"=%s,",
        b":%s;",
        b'"%s"',
        b"'%s'",
        b"(%s)",
        b"[%s]",
        b"{%s}",
        b"<%s>",
        b"\n%s\n",
        b"\t%s\t",
        b"prefix-%s-suffix",
    )
    findings: list[SemanticFinding] = []
    plaintexts: list[bytes] = []
    for value in values:
        for context in contexts:
            payload = context % value
            plaintexts.append(value)
            observed = semantic_private_key_findings(payload, source="semantic-canary")
            if len(observed) != 1:
                raise GateError("private_key_canary_not_detected")
            findings.extend(observed)
    report = directory / "semantic-private-key-canary.json"
    _write_semantic_report(report, findings)
    report_bytes = report.read_bytes()
    if any(value in report_bytes for value in plaintexts):
        raise GateError("private_key_canary_plaintext_exposed")
    clean_controls = [
        hashlib.sha256(b"bitcoin-village-clean-control").hexdigest().encode("ascii"),
        *(path.read_bytes() for path in sorted((PROJECT_ROOT / "docker/bitcoin-core/trusted-builders").glob("*.gpg"))),
    ]
    if any(
        semantic_private_key_findings(value, source="semantic-clean-control")
        for value in clean_controls
    ):
        raise GateError("private_key_canary_clean_control_failed")
    kinds = {finding.kind for finding in findings}
    if kinds != {
        "wif-mainnet-compressed",
        "wif-mainnet-uncompressed",
        "wif-testnet-compressed",
        "wif-testnet-uncompressed",
        "xprv",
        "tprv",
    }:
        raise GateError("private_key_canary_kind_coverage_failed")
    return len(contexts), len(findings), len(kinds), True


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

        (
            semantic_contexts,
            semantic_findings,
            semantic_kinds,
            semantic_plaintext_absent,
        ) = _run_semantic_canary(temp_path)

    return CanaryResult(
        directory_finding_status=directory_result.status,
        stdin_finding_status=stdin_result.status,
        directory_control_status=directory_control.status,
        stdin_control_status=stdin_control.status,
        rule_id=CANARY_RULE_ID,
        plaintext_absent=True,
        semantic_contexts=semantic_contexts,
        semantic_findings=semantic_findings,
        semantic_kinds=semantic_kinds,
        semantic_plaintext_absent=semantic_plaintext_absent,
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


def _semantic_directory_findings(path: Path) -> list[SemanticFinding]:
    if path.is_symlink() or not path.is_dir():
        raise GateError("semantic_scan_target_invalid")
    findings: list[SemanticFinding] = []
    file_count = 0
    member_count = 0
    total = 0
    try:
        candidates = path.rglob("*")
    except OSError as exc:
        raise GateError("semantic_scan_read_failed") from exc
    iterator = iter(candidates)
    while True:
        try:
            candidate = next(iterator)
        except StopIteration:
            break
        except OSError as exc:
            raise GateError("semantic_scan_read_failed") from exc
        member_count += 1
        if member_count > MAX_SEMANTIC_FILES * 2:
            raise GateError("semantic_scan_member_limit")
        if candidate.is_symlink():
            raise GateError("semantic_scan_symlink_forbidden")
        if candidate.is_dir():
            continue
        if not candidate.is_file():
            raise GateError("semantic_scan_member_forbidden")
        file_count += 1
        if file_count > MAX_SEMANTIC_FILES:
            raise GateError("semantic_scan_file_limit")
        try:
            size = candidate.stat().st_size
        except OSError as exc:
            raise GateError("semantic_scan_read_failed") from exc
        if size > MAX_SEMANTIC_FILE_BYTES:
            raise GateError("semantic_scan_file_size_limit")
        total += size
        if total > MAX_SEMANTIC_TOTAL_BYTES:
            raise GateError("semantic_scan_total_size_limit")
        try:
            raw = candidate.read_bytes()
        except OSError as exc:
            raise GateError("semantic_scan_read_failed") from exc
        relative = candidate.relative_to(path).as_posix()
        findings.extend(semantic_private_key_findings(raw, source=relative))
    return findings


def _semantic_history_findings() -> list[SemanticFinding]:
    raw_objects = _git_output(["rev-list", "--objects", "--all"])
    object_ids: list[str] = []
    seen: set[str] = set()
    for line in raw_objects.splitlines():
        raw_identifier = line.split(b" ", 1)[0]
        try:
            identifier = raw_identifier.decode("ascii", errors="strict")
        except UnicodeDecodeError as exc:
            raise GateError("git_object_invalid") from exc
        if not re.fullmatch(r"[0-9a-f]{40,64}", identifier):
            raise GateError("git_object_invalid")
        if identifier not in seen:
            seen.add(identifier)
            object_ids.append(identifier)
    if len(object_ids) > MAX_SEMANTIC_FILES:
        raise GateError("semantic_scan_file_limit")
    findings: list[SemanticFinding] = []
    total = 0
    blob_count = 0
    for identifier in object_ids:
        kind = _git_output(["cat-file", "-t", identifier]).strip()
        if kind != b"blob":
            continue
        blob_count += 1
        if blob_count > MAX_SEMANTIC_FILES:
            raise GateError("semantic_scan_file_limit")
        size_raw = _git_output(["cat-file", "-s", identifier]).strip()
        try:
            size = int(size_raw.decode("ascii", errors="strict"), 10)
        except (UnicodeDecodeError, ValueError):
            raise GateError("git_object_invalid") from None
        if size < 0 or size > MAX_SEMANTIC_FILE_BYTES:
            raise GateError("semantic_scan_file_size_limit")
        total += size
        if total > MAX_SEMANTIC_TOTAL_BYTES:
            raise GateError("semantic_scan_total_size_limit")
        blob = _git_output(["cat-file", "blob", identifier])
        if len(blob) != size:
            raise GateError("git_object_invalid")
        findings.extend(
            semantic_private_key_findings(
                blob, source=f"git-object-{identifier[:12]}"
            )
        )
    return findings


def _require_semantic_clean(
    findings: list[SemanticFinding], report_path: Path
) -> None:
    if not findings:
        return
    _write_semantic_report(report_path, findings)
    raise GateError("bitcoin_private_material_detected")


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
        _require_semantic_clean(
            _semantic_directory_findings(snapshot),
            temp_path / "semantic-report.json",
        )


def scan_history() -> None:
    run_installation_canary()
    binary = _verify_installation()
    with tempfile.TemporaryDirectory(prefix="bitcoin-village-gitleaks-history-") as temp:
        report = Path(temp) / "report.json"
        result = _run(
            _scan_arguments(binary, "git", report, PROJECT_ROOT, history=True)
        )
        _require_clean_result(result, report)
        _require_semantic_clean(
            _semantic_history_findings(), Path(temp) / "semantic-report.json"
        )


def scan_directory(path: Path) -> None:
    run_installation_canary()
    binary = _verify_installation()
    with tempfile.TemporaryDirectory(prefix="bitcoin-village-gitleaks-directory-") as temp:
        report = Path(temp) / "report.json"
        result = _run(_scan_arguments(binary, "dir", report, path))
        _require_clean_result(result, report)
        _require_semantic_clean(
            _semantic_directory_findings(path), Path(temp) / "semantic-report.json"
        )


def scan_stdin(data: bytes) -> None:
    run_installation_canary()
    binary = _verify_installation()
    with tempfile.TemporaryDirectory(prefix="bitcoin-village-gitleaks-stdin-") as temp:
        report = Path(temp) / "report.json"
        result = _run(
            _scan_arguments(binary, "stdin", report), input_bytes=data
        )
        _require_clean_result(result, report)
        findings = semantic_private_key_findings(data, source="stdin")
        _require_semantic_clean(findings, Path(temp) / "semantic-report.json")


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
