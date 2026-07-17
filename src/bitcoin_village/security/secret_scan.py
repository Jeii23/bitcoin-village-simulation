"""Structure-aware secret detection that never reports matched plaintext."""

from __future__ import annotations

import hashlib
import hmac
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, fields, is_dataclass
from typing import Any, Final
from urllib.parse import SplitResult, unquote_to_bytes, urlsplit

from pydantic import BaseModel, SecretStr

_SAFE_CATEGORY_RE = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")
_SAFE_LOCATION_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]{0,63}$")
_HTTP_URL_START_RE = re.compile(r"https?://", re.IGNORECASE)
MAX_URL_CANONICALIZATION_ROUNDS: Final = 4
_MAX_NESTED_URL_DEPTH: Final = 3
_MAX_URL_COMPONENT_CHARS: Final = 64 * 1024
_MAX_EMBEDDED_URL_CANDIDATES: Final = 64
_MAX_EMBEDDED_URL_CHARS: Final = 64 * 1024
_HEX_DIGITS: Final = frozenset("0123456789abcdefABCDEF")
_EMBEDDED_URL_HARD_BOUNDARIES: Final = frozenset(
    {'"', "'", "<", ">", "`", "\\", "{", "}"}
)
_EMBEDDED_URL_TRAILING_PUNCTUATION: Final = frozenset(".,;:!?")
_SENSITIVE_KEYS = frozenset(
    {
        "access_token",
        "api_key",
        "apikey",
        "authorization",
        "authorization_token",
        "bearer_token",
        "client_secret",
        "cookie",
        "mnemonic",
        "openrouter_api_key",
        "passphrase",
        "password",
        "private_key",
        "proxy_authorization",
        "rpc_password",
        "rpc_user",
        "seed",
        "token",
        "wallet_backup",
        "wallet_passphrase",
    }
)


def _normalize_key(value: str) -> str:
    separated = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", value)
    return re.sub(r"[^a-z0-9]+", "_", separated.casefold()).strip("_")


def is_sensitive_key(value: str) -> bool:
    normalized = _normalize_key(value)
    if normalized in _SENSITIVE_KEYS:
        return True
    return normalized.endswith(
        ("_api_key", "_password", "_passphrase", "_private_key", "_token")
    )


@dataclass(frozen=True, slots=True)
class _PatternRule:
    rule_id: str
    category: str
    regex: re.Pattern[str]
    secret_group: int = 0


_PATTERN_RULES = (
    _PatternRule(
        "authorization-header-v1",
        "authorization",
        re.compile(
            r"(?i)\b(?:authorization|proxy[-_ ]authorization)\s*[:=]\s*"
            r"(?:bearer\s+)?([^\s,;]+)"
        ),
        1,
    ),
    _PatternRule(
        "openrouter-key-v1",
        "openrouter_api_key",
        re.compile(r"\bsk-or-v1-[A-Za-z0-9_-]{16,}\b"),
    ),
    _PatternRule(
        "credential-assignment-v1",
        "credential_assignment",
        re.compile(
            r"(?i)\b(?:OPENROUTER_API_KEY|BITCOIN_CORE_RPC_USER|"
            r"BITCOIN_CORE_RPC_PASSWORD|API_KEY|PASSWORD|PASSPHRASE|TOKEN)"
            r"\s*=\s*([^\s\"'<>]{4,})"
        ),
        1,
    ),
    _PatternRule(
        "sensitive-query-v1",
        "sensitive_query_parameter",
        re.compile(
            r"(?i)(?:[?&](?:api[_-]?key|access[_-]?token|token|password|"
            r"passphrase|authorization)=)([^&#\s]+)"
        ),
        1,
    ),
    _PatternRule(
        "wif-private-key-v1",
        "private_key",
        re.compile(r"\b(?:[5KL][1-9A-HJ-NP-Za-km-z]{50,51}|[c9][1-9A-HJ-NP-Za-km-z]{50,51})\b"),
    ),
    _PatternRule(
        "extended-private-key-v1",
        "private_key",
        re.compile(r"\b(?:xprv|tprv)[1-9A-HJ-NP-Za-km-z]{20,}\b"),
    ),
    _PatternRule(
        "labelled-seed-v1",
        "seed_or_mnemonic",
        re.compile(
            r"(?i)\b(?:seed|mnemonic)\s*[:=]\s*"
            r"([^\n,;]{12,256})"
        ),
        1,
    ),
    _PatternRule(
        "labelled-passphrase-v1",
        "passphrase",
        re.compile(r"(?i)\bpassphrase\s*[:=]\s*([^\s,;]{4,})"),
        1,
    ),
)


@dataclass(frozen=True, slots=True)
class SecretFingerprint:
    category: str
    digest: str


@dataclass(frozen=True, slots=True)
class SecretMatch:
    category: str
    location: str
    rule_id: str
    fingerprint: SecretFingerprint


@dataclass(frozen=True, slots=True)
class SecretScanResult:
    matches: tuple[SecretMatch, ...]

    @property
    def clean(self) -> bool:
        return not self.matches

    @property
    def categories(self) -> tuple[str, ...]:
        return tuple(sorted({match.category for match in self.matches}))


@dataclass(frozen=True, slots=True)
class _SecretIssue:
    category: str
    rule_id: str
    material: str | bytes
    offset: int = 0


@dataclass(frozen=True, slots=True)
class _CanonicalUrlComponent:
    variants: tuple[str, ...]
    failure_rule: str | None


@dataclass(frozen=True, slots=True)
class _UrlComponentInspection:
    variants: tuple[str, ...]
    issues: tuple[_SecretIssue, ...]

    @property
    def clean(self) -> bool:
        return not self.issues


@dataclass(frozen=True, slots=True)
class _UrlCandidate:
    start: int
    end: int
    failure_rule: str | None


@dataclass(frozen=True, slots=True)
class _UrlCandidateExtraction:
    candidates: tuple[_UrlCandidate, ...]
    overflow_start: int | None


class SecretLeakError(RuntimeError):
    """A safe exception containing findings metadata but no plaintext."""

    def __init__(self, result: SecretScanResult) -> None:
        self.result = result
        categories = ",".join(result.categories) or "unknown"
        super().__init__(
            f"secret scan rejected value; findings={len(result.matches)}; "
            f"categories={categories}"
        )

    def __repr__(self) -> str:
        return f"SecretLeakError(findings={len(self.result.matches)})"


class SecretRegistry:
    """Run-local registry using keyed HMAC fingerprints."""

    __slots__ = ("__key", "__values")

    def __init__(self, fingerprint_key: bytes) -> None:
        if not isinstance(fingerprint_key, bytes) or len(fingerprint_key) < 16:
            raise ValueError("fingerprint key must contain at least 16 bytes")
        self.__key = bytes(fingerprint_key)
        self.__values: dict[str, str] = {}

    def __repr__(self) -> str:
        return f"SecretRegistry(entries={len(self.__values)})"

    def register(self, label: str, value: SecretStr) -> SecretFingerprint:
        if not _SAFE_CATEGORY_RE.fullmatch(label):
            raise ValueError("secret label must be a safe category identifier")
        if not isinstance(value, SecretStr):
            raise TypeError("registry values must use SecretStr")
        plaintext = value.get_secret_value()
        if not plaintext:
            raise ValueError("empty secrets cannot be registered")
        self.__values[label] = plaintext
        return self.fingerprint(label, plaintext)

    def fingerprint(self, category: str, plaintext: str) -> SecretFingerprint:
        return self.fingerprint_bytes(
            category, plaintext.encode("utf-8", errors="surrogatepass")
        )

    def fingerprint_bytes(
        self, category: str, material: bytes
    ) -> SecretFingerprint:
        if not isinstance(material, bytes):
            raise TypeError("fingerprint material must be bytes")
        safe_category = category if _SAFE_CATEGORY_RE.fullmatch(category) else "secret"
        digest = hmac.new(
            self.__key,
            safe_category.encode("utf-8") + b"\0" + material,
            hashlib.sha256,
        ).hexdigest()
        return SecretFingerprint(category=safe_category, digest=digest)

    def _registered_items(self) -> tuple[tuple[str, str], ...]:
        return tuple(self.__values.items())


def structural_text_is_safe(text: str, registry: SecretRegistry) -> bool:
    """Return true only when registered and recognizable secrets are absent."""

    if not isinstance(text, str):
        return False
    return (
        not _direct_secret_issues(text, registry)
        and not _inspect_urls_in_text(text, registry, nested_depth=0)
    )


def _safe_location_segment(
    key: object, index: int, registry: SecretRegistry
) -> str:
    if (
        isinstance(key, str)
        and _SAFE_LOCATION_KEY_RE.fullmatch(key)
        and structural_text_is_safe(key, registry)
    ):
        return f".{key}"
    return f"[key:{index}]"


def _sensitive_category(key: str) -> str:
    normalized = _normalize_key(key)
    return normalized if normalized in _SENSITIVE_KEYS else "sensitive_value"


def _pattern_findings(text: str) -> tuple[tuple[_PatternRule, str, int, int], ...]:
    findings: list[tuple[_PatternRule, str, int, int]] = []
    for rule in _PATTERN_RULES:
        for match in rule.regex.finditer(text):
            plaintext = match.group(rule.secret_group)
            start, end = match.span(rule.secret_group)
            if plaintext:
                findings.append((rule, plaintext, start, end))

    return tuple(findings)


def _direct_secret_issues(
    text: str, registry: SecretRegistry
) -> tuple[_SecretIssue, ...]:
    issues: list[_SecretIssue] = []
    for label, plaintext in registry._registered_items():
        offset = text.find(plaintext)
        while offset >= 0:
            issue = _SecretIssue(
                category=label,
                rule_id="registered-secret-v1",
                material=plaintext,
                offset=offset,
            )
            if issue not in issues:
                issues.append(issue)
            offset = text.find(plaintext, offset + max(1, len(plaintext)))
    for rule, plaintext, start, _end in _pattern_findings(text):
        issue = _SecretIssue(
            category=rule.category,
            rule_id=rule.rule_id,
            material=plaintext,
            offset=start,
        )
        if issue not in issues:
            issues.append(issue)
    return tuple(issues)


def _strict_percent_decode(value: str) -> tuple[str | None, str | None]:
    index = 0
    while index < len(value):
        if value[index] != "%":
            index += 1
            continue
        if (
            index + 2 >= len(value)
            or value[index + 1] not in _HEX_DIGITS
            or value[index + 2] not in _HEX_DIGITS
        ):
            return None, "url-invalid-percent-encoding-v1"
        index += 3
    try:
        decoded_bytes = unquote_to_bytes(value)
    except (UnicodeError, ValueError):
        return None, "url-percent-decoding-failed-v1"
    try:
        return decoded_bytes.decode("utf-8", errors="strict"), None
    except UnicodeDecodeError:
        return None, "url-decoded-non-utf8-v1"


def _canonicalize_url_component(
    value: str, *, plus_as_space: bool = False
) -> _CanonicalUrlComponent:
    if len(value) > _MAX_URL_COMPONENT_CHARS:
        return _CanonicalUrlComponent(
            variants=(value,), failure_rule="url-component-too-large-v1"
        )

    variants = [value]
    current = value
    for round_index in range(MAX_URL_CANONICALIZATION_ROUNDS):
        candidate = (
            current.replace("+", " ")
            if plus_as_space and round_index == 0
            else current
        )
        if "%" not in candidate:
            if candidate != current and candidate not in variants:
                variants.append(candidate)
            return _CanonicalUrlComponent(tuple(variants), None)
        decoded, failure_rule = _strict_percent_decode(candidate)
        if failure_rule is not None or decoded is None:
            return _CanonicalUrlComponent(tuple(variants), failure_rule)
        if decoded == current:
            return _CanonicalUrlComponent(tuple(variants), None)
        if decoded not in variants:
            variants.append(decoded)
        current = decoded

    if "%" not in current:
        return _CanonicalUrlComponent(tuple(variants), None)
    decoded, failure_rule = _strict_percent_decode(current)
    if failure_rule is not None or decoded is None:
        return _CanonicalUrlComponent(tuple(variants), failure_rule)
    if decoded != current:
        return _CanonicalUrlComponent(
            tuple(variants), "url-canonicalization-limit-v1"
        )
    return _CanonicalUrlComponent(tuple(variants), None)


def _security_url(text: str) -> SplitResult | None:
    try:
        parsed = urlsplit(text)
    except ValueError:
        return None
    if not parsed.scheme or not parsed.netloc:
        return None
    return parsed


def _is_embedded_url_hard_boundary(character: str) -> bool:
    return (
        character.isspace()
        or ord(character) < 0x20
        or character in _EMBEDDED_URL_HARD_BOUNDARIES
    )


def _trim_url_candidate_end(text: str, start: int, end: int) -> int:
    segment = text[start:end]
    opening_counts = {
        "(": segment.count("("),
        "[": segment.count("["),
    }
    closing_counts = {
        ")": segment.count(")"),
        "]": segment.count("]"),
    }
    closing_pairs = {")": "(", "]": "["}

    while end > start:
        terminal = text[end - 1]
        if terminal in _EMBEDDED_URL_TRAILING_PUNCTUATION:
            end -= 1
            continue
        opening = closing_pairs.get(terminal)
        if (
            opening is not None
            and closing_counts[terminal] > opening_counts[opening]
        ):
            closing_counts[terminal] -= 1
            end -= 1
            continue
        break
    return end


def _find_url_candidates(text: str) -> _UrlCandidateExtraction:
    candidates: list[_UrlCandidate] = []
    consumed_until = 0
    for match in _HTTP_URL_START_RE.finditer(text):
        if match.start() < consumed_until:
            continue
        if len(candidates) >= _MAX_EMBEDDED_URL_CANDIDATES:
            return _UrlCandidateExtraction(
                candidates=tuple(candidates),
                overflow_start=match.start(),
            )

        raw_end = match.end()
        while raw_end < len(text) and not _is_embedded_url_hard_boundary(
            text[raw_end]
        ):
            raw_end += 1
        candidate_end = max(
            match.end(),
            _trim_url_candidate_end(text, match.start(), raw_end),
        )
        candidate_text = text[match.start() : candidate_end]
        failure_rule: str | None = None
        if raw_end - match.start() > _MAX_EMBEDDED_URL_CHARS:
            failure_rule = "embedded-url-too-large-v1"
        elif _security_url(candidate_text) is None:
            failure_rule = "embedded-url-ambiguous-boundary-v1"
        candidates.append(
            _UrlCandidate(
                start=match.start(),
                end=candidate_end,
                failure_rule=failure_rule,
            )
        )
        consumed_until = raw_end

    if not candidates and _security_url(text) is not None:
        failure_rule = (
            "embedded-url-too-large-v1"
            if len(text) > _MAX_EMBEDDED_URL_CHARS
            else None
        )
        candidates.append(
            _UrlCandidate(
                start=0,
                end=len(text),
                failure_rule=failure_rule,
            )
        )
    return _UrlCandidateExtraction(
        candidates=tuple(candidates), overflow_start=None
    )


def _raw_query_fields(query: str) -> tuple[tuple[str, str, bool], ...]:
    if not query:
        return ()
    fields: list[tuple[str, str, bool]] = []
    for field in query.split("&"):
        key, separator, value = field.partition("=")
        fields.append((key, value, bool(separator)))
    return tuple(fields)


def _append_unique_issue(
    issues: list[_SecretIssue], issue: _SecretIssue
) -> None:
    if issue not in issues:
        issues.append(issue)


def _inspect_url_component(
    value: str,
    registry: SecretRegistry,
    *,
    plus_as_space: bool = False,
    nested_depth: int = 0,
) -> _UrlComponentInspection:
    canonical = _canonicalize_url_component(
        value, plus_as_space=plus_as_space
    )
    issues: list[_SecretIssue] = []
    if canonical.failure_rule is not None:
        _append_unique_issue(
            issues,
            _SecretIssue(
                category="opaque_url_component",
                rule_id=canonical.failure_rule,
                material=value,
            ),
        )

    for variant in canonical.variants:
        for issue in _direct_secret_issues(variant, registry):
            _append_unique_issue(issues, issue)
        nested_candidates = _find_url_candidates(variant)
        if (
            not nested_candidates.candidates
            and nested_candidates.overflow_start is None
        ):
            continue
        if nested_depth >= _MAX_NESTED_URL_DEPTH:
            _append_unique_issue(
                issues,
                _SecretIssue(
                    category="opaque_url_component",
                    rule_id="url-nesting-limit-v1",
                    material=value,
                ),
            )
            continue
        for _suffix, issue in _inspect_urls_in_text(
            variant,
            registry,
            nested_depth=nested_depth + 1,
        ):
            _append_unique_issue(issues, issue)
    return _UrlComponentInspection(
        variants=canonical.variants,
        issues=tuple(issues),
    )


def _inspect_url(
    text: str, registry: SecretRegistry, *, nested_depth: int
) -> tuple[tuple[str, _SecretIssue], ...]:
    parsed = _security_url(text)
    if parsed is None:
        return ()
    located: list[tuple[str, _SecretIssue]] = []

    def add_component_issues(
        suffix: str, inspection: _UrlComponentInspection
    ) -> None:
        for issue in inspection.issues:
            candidate = (suffix, issue)
            if candidate not in located:
                located.append(candidate)

    if "@" in parsed.netloc:
        userinfo = parsed.netloc.rsplit("@", 1)[0]
        issue = _SecretIssue(
            category="url_userinfo",
            rule_id="url-userinfo-v1",
            material=userinfo or "userinfo-present",
        )
        located.append(("[url.userinfo]", issue))
        add_component_issues(
            "[url.userinfo]",
            _inspect_url_component(
                userinfo, registry, nested_depth=nested_depth
            ),
        )

    authority = parsed.netloc.rsplit("@", 1)[-1]
    add_component_issues(
        "[url.authority]",
        _inspect_url_component(
            authority, registry, nested_depth=nested_depth
        ),
    )

    for index, segment in enumerate(parsed.path.split("/")):
        if not segment:
            continue
        add_component_issues(
            f"[url.path:{index}]",
            _inspect_url_component(
                segment, registry, nested_depth=nested_depth
            ),
        )

    for index, (key, value, has_equals) in enumerate(
        _raw_query_fields(parsed.query)
    ):
        key_inspection = _inspect_url_component(
            key,
            registry,
            plus_as_space=True,
            nested_depth=nested_depth,
        )
        add_component_issues(f"[url.query:{index}.key]", key_inspection)
        value_inspection = _inspect_url_component(
            value,
            registry,
            plus_as_space=True,
            nested_depth=nested_depth,
        )
        add_component_issues(
            f"[url.query:{index}.value]", value_inspection
        )
        if has_equals and value and any(
            is_sensitive_key(variant) for variant in key_inspection.variants
        ):
            material = (
                value_inspection.variants[-1]
                if value_inspection.clean
                else value
            )
            candidate = (
                f"[url.query:{index}.value]",
                _SecretIssue(
                    category="sensitive_query_parameter",
                    rule_id="url-sensitive-query-v1",
                    material=material,
                ),
            )
            if candidate not in located:
                located.append(candidate)

    if parsed.fragment:
        add_component_issues(
            "[url.fragment]",
            _inspect_url_component(
                parsed.fragment, registry, nested_depth=nested_depth
            ),
        )
    return tuple(located)


def _inspect_urls_in_text(
    text: str, registry: SecretRegistry, *, nested_depth: int
) -> tuple[tuple[str, _SecretIssue], ...]:
    extraction = _find_url_candidates(text)
    located: list[tuple[str, _SecretIssue]] = []
    for index, candidate in enumerate(extraction.candidates):
        candidate_location = f"[url:{index}]"
        if candidate.failure_rule is not None:
            located.append(
                (
                    candidate_location,
                    _SecretIssue(
                        category="opaque_url_candidate",
                        rule_id=candidate.failure_rule,
                        material="embedded-url-candidate",
                    ),
                )
            )
            continue
        candidate_text = text[candidate.start : candidate.end]
        for suffix, issue in _inspect_url(
            candidate_text, registry, nested_depth=nested_depth
        ):
            item = (candidate_location + suffix, issue)
            if item not in located:
                located.append(item)

    if extraction.overflow_start is not None:
        located.append(
            (
                "[url:overflow]",
                _SecretIssue(
                    category="opaque_url_candidate",
                    rule_id="embedded-url-candidate-limit-v1",
                    material="embedded-url-candidate-limit",
                ),
            )
        )
    return tuple(located)


class SecretScanner:
    def scan(self, value: object, registry: SecretRegistry) -> SecretScanResult:
        matches: list[SecretMatch] = []
        seen_objects: set[int] = set()

        def add_match(
            category: str,
            location: str,
            rule_id: str,
            material: str | bytes,
        ) -> None:
            fingerprint = (
                registry.fingerprint_bytes(category, material)
                if isinstance(material, bytes)
                else registry.fingerprint(category, material)
            )
            candidate = SecretMatch(
                category=fingerprint.category,
                location=location,
                rule_id=rule_id,
                fingerprint=fingerprint,
            )
            if candidate not in matches:
                matches.append(candidate)

        def scan_text(text: str, location: str) -> None:
            for issue in _direct_secret_issues(text, registry):
                add_match(
                    issue.category,
                    f"{location}@{issue.offset}",
                    issue.rule_id,
                    issue.material,
                )
            for suffix, issue in _inspect_urls_in_text(
                text, registry, nested_depth=0
            ):
                add_match(
                    issue.category,
                    f"{location}{suffix}@{issue.offset}",
                    issue.rule_id,
                    issue.material,
                )

        def visit(current: object, location: str) -> None:
            if current is None or isinstance(current, (bool, int, float)):
                return
            if isinstance(current, SecretStr):
                plaintext = current.get_secret_value()
                if plaintext:
                    add_match("secretstr", location, "secretstr-value-v1", plaintext)
                return
            if isinstance(current, str):
                scan_text(current, location)
                return
            if isinstance(current, (bytes, bytearray, memoryview)):
                raw = bytes(current)
                try:
                    scan_text(raw.decode("utf-8", errors="strict"), location)
                except UnicodeDecodeError:
                    add_match(
                        "opaque_binary",
                        location,
                        "undecodable-bytes-v1",
                        raw,
                    )
                return

            identity = id(current)
            if identity in seen_objects:
                return
            seen_objects.add(identity)

            if isinstance(current, Mapping):
                for index, (key, child) in enumerate(current.items()):
                    key_location = f"{location}[key:{index}]"
                    if isinstance(key, str):
                        scan_text(key, key_location)
                    else:
                        visit(key, key_location)
                    child_location = location + _safe_location_segment(
                        key, index, registry
                    )
                    if isinstance(key, str) and is_sensitive_key(key):
                        if isinstance(child, SecretStr):
                            material = child.get_secret_value()
                        elif isinstance(child, str):
                            material = child
                        elif isinstance(child, (bytes, bytearray, memoryview)):
                            material = bytes(child)
                        else:
                            material = "structured-sensitive-value"
                        add_match(
                            _sensitive_category(key),
                            child_location,
                            "sensitive-key-v1",
                            material,
                        )
                        continue
                    visit(child, child_location)
                return

            if isinstance(current, BaseModel):
                for index, field_name in enumerate(type(current).model_fields):
                    child = getattr(current, field_name)
                    scan_text(field_name, f"{location}[field:{index}]")
                    child_location = location + _safe_location_segment(
                        field_name, index, registry
                    )
                    if is_sensitive_key(field_name):
                        if isinstance(child, SecretStr):
                            material = child.get_secret_value()
                        elif isinstance(child, str):
                            material = child
                        else:
                            material = "structured-sensitive-value"
                        add_match(
                            _sensitive_category(field_name),
                            child_location,
                            "sensitive-model-field-v1",
                            material,
                        )
                    else:
                        visit(child, child_location)
                return

            if is_dataclass(current) and not isinstance(current, type):
                for index, field in enumerate(fields(current)):
                    child = getattr(current, field.name)
                    scan_text(field.name, f"{location}[field:{index}]")
                    child_location = location + _safe_location_segment(
                        field.name, index, registry
                    )
                    if is_sensitive_key(field.name):
                        material = child if isinstance(child, str) else "structured-sensitive-value"
                        add_match(
                            _sensitive_category(field.name),
                            child_location,
                            "sensitive-dataclass-field-v1",
                            material,
                        )
                    else:
                        visit(child, child_location)
                return

            if isinstance(current, BaseException):
                try:
                    arguments = object.__getattribute__(current, "args")
                except BaseException:
                    return
                visit(arguments, location + ".args")
                return

            if isinstance(current, Sequence) and not isinstance(
                current, (str, bytes, bytearray)
            ):
                for index, child in enumerate(current):
                    visit(child, f"{location}[{index}]")
                return
            if isinstance(current, (set, frozenset)):
                for index, child in enumerate(current):
                    visit(child, f"{location}[{index}]")

        visit(value, "$")
        matches.sort(
            key=lambda match: (
                match.location,
                match.rule_id,
                match.category,
                match.fingerprint.digest,
            )
        )
        return SecretScanResult(matches=tuple(matches))

    def require_clean(self, value: object, registry: SecretRegistry) -> None:
        result = self.scan(value, registry)
        if not result.clean:
            raise SecretLeakError(result)


__all__ = [
    "MAX_URL_CANONICALIZATION_ROUNDS",
    "SecretFingerprint",
    "SecretLeakError",
    "SecretMatch",
    "SecretRegistry",
    "SecretScanResult",
    "SecretScanner",
    "is_sensitive_key",
    "structural_text_is_safe",
]
