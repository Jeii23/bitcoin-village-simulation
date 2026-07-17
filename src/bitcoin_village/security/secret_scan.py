"""Structure-aware secret detection that never reports matched plaintext."""

from __future__ import annotations

import hashlib
import hmac
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, fields, is_dataclass
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from pydantic import BaseModel, SecretStr

_SAFE_CATEGORY_RE = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")
_SAFE_LOCATION_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]{0,63}$")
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
    if any(
        plaintext and plaintext in text
        for _label, plaintext in registry._registered_items()
    ):
        return False
    return not _pattern_findings(text)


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

    try:
        parsed = urlsplit(text)
    except ValueError:
        parsed = None
    if parsed is not None and parsed.scheme and parsed.netloc:
        if parsed.username is not None or parsed.password is not None:
            material = ":".join(
                part for part in (parsed.username, parsed.password) if part is not None
            )
            if material:
                rule = _PatternRule(
                    "url-userinfo-v1", "url_userinfo", re.compile(r"$^"), 0
                )
                findings.append((rule, material, 0, len(material)))
        for key, value in parse_qsl(parsed.query, keep_blank_values=True):
            if is_sensitive_key(key) and value:
                rule = _PatternRule(
                    "url-sensitive-query-v1",
                    "sensitive_query_parameter",
                    re.compile(r"$^"),
                    0,
                )
                findings.append((rule, value, 0, len(value)))
    return tuple(findings)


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
            for label, plaintext in registry._registered_items():
                offset = text.find(plaintext)
                while offset >= 0:
                    add_match(label, f"{location}@{offset}", "registered-secret-v1", plaintext)
                    offset = text.find(plaintext, offset + max(1, len(plaintext)))
            for rule, plaintext, start, _end in _pattern_findings(text):
                add_match(rule.category, f"{location}@{start}", rule.rule_id, plaintext)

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
    "SecretFingerprint",
    "SecretLeakError",
    "SecretMatch",
    "SecretRegistry",
    "SecretScanResult",
    "SecretScanner",
    "is_sensitive_key",
    "structural_text_is_safe",
]
