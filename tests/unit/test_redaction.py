from __future__ import annotations

import io
import logging
import secrets
from dataclasses import dataclass

import pytest
from pydantic import BaseModel, ConfigDict, SecretStr

from bitcoin_village.security.redaction import (
    CYCLIC_REDACTED,
    REDACTED,
    REDACTION_FAILED,
    UNSUPPORTED_REDACTED,
    Redactor,
    format_sanitized_trace,
    install_sanitizing_logging,
    sanitize_exception,
    sanitize_headers,
)
from bitcoin_village.security.secret_scan import (
    SecretLeakError,
    SecretRegistry,
    SecretScanner,
)


def _synthetic(label: str) -> str:
    return f"synthetic-{label}-{secrets.token_hex(16)}"


def _registry(secret: str, key: bytes | None = None) -> SecretRegistry:
    registry = SecretRegistry(key or secrets.token_bytes(32))
    registry.register("registered", SecretStr(secret))
    return registry


@dataclass(frozen=True)
class SecretBearingDataclass:
    visible: str
    password: str


class SecretBearingModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    visible: str
    api_key: SecretStr


def test_registry_uses_keyed_fingerprints_without_plaintext() -> None:
    secret = _synthetic("fingerprint")
    first = _registry(secret, b"a" * 32).register("second", SecretStr(secret))
    second = _registry(secret, b"b" * 32).register("second", SecretStr(secret))

    assert first.digest != second.digest
    assert secret not in repr(first)
    assert secret not in first.digest


def test_scanner_finds_registered_secret_recursively_with_safe_metadata() -> None:
    secret = _synthetic("recursive")
    registry = _registry(secret)
    value = {
        "visible": ["prefix " + secret, ("safe", secret)],
        "nested": {"message": secret},
    }

    result = SecretScanner().scan(value, registry)

    assert result.clean is False
    assert result.matches
    assert all(match.category == "registered" for match in result.matches)
    assert all(secret not in repr(match) for match in result.matches)
    assert all(len(match.fingerprint.digest) == 64 for match in result.matches)


def test_scanner_handles_dataclasses_pydantic_models_and_exceptions() -> None:
    secret = _synthetic("objects")
    registry = _registry(secret)
    model = SecretBearingModel(visible="safe", api_key=SecretStr(secret))
    dataclass_value = SecretBearingDataclass(visible="safe", password=secret)
    exception = RuntimeError("failure", secret)

    result = SecretScanner().scan(
        {"model": model, "dataclass": dataclass_value, "exception": exception},
        registry,
    )

    assert result.clean is False
    assert {"api_key", "password", "registered"}.intersection(result.categories)
    assert secret not in repr(result)


@pytest.mark.parametrize(
    "value",
    [
        lambda: "sk-" + "or-v1-" + secrets.token_urlsafe(24),
        lambda: "Authorization: Bearer " + _synthetic("authorization"),
        lambda: "BITCOIN_CORE_RPC_" + "PASSWORD=" + _synthetic("rpc"),
        lambda: "c" + "A" * 51,
        lambda: "tprv" + "B" * 40,
        lambda: "passphrase: " + _synthetic("passphrase"),
        lambda: "mnemonic: " + " ".join("syntheticword" for _ in range(12)),
        lambda: "https://user:"
        + _synthetic("url-password")
        + "@example.invalid/path?api_key="
        + _synthetic("query"),
    ],
)
def test_context_specific_patterns_detect_generated_values(value: object) -> None:
    generated = value()
    registry = SecretRegistry(secrets.token_bytes(32))

    result = SecretScanner().scan(generated, registry)

    assert result.clean is False
    assert generated not in repr(result)


def test_arbitrary_scientific_text_is_not_classified_by_length_or_entropy() -> None:
    text = (
        "A deterministic simulator can preserve structural transaction evidence "
        "without claiming that a heuristic score is an anonymity probability."
    )

    result = SecretScanner().scan(text, SecretRegistry(secrets.token_bytes(32)))

    assert result.clean is True


def test_require_clean_raises_sanitized_exception() -> None:
    secret = _synthetic("require-clean")
    registry = _registry(secret)

    with pytest.raises(SecretLeakError) as caught:
        SecretScanner().require_clean({"message": secret}, registry)

    assert secret not in str(caught.value)
    assert secret not in repr(caught.value)
    assert "registered" in str(caught.value)


def test_redactor_preserves_container_shape_without_mutating_source() -> None:
    secret = _synthetic("shape")
    registry = _registry(secret)
    source = {
        "visible": ["before " + secret, {"password": secret}],
        "tuple": (secret, "safe"),
    }

    sanitized = Redactor().sanitize(source, registry)

    assert isinstance(sanitized, dict)
    assert isinstance(sanitized["visible"], list)
    assert isinstance(sanitized["tuple"], tuple)
    assert sanitized["visible"][0] == "before " + REDACTED
    assert sanitized["visible"][1]["password"] == REDACTED
    assert sanitized["tuple"][0] == REDACTED
    assert source["visible"][0].endswith(secret)


def test_redactor_sanitizes_models_dataclasses_headers_and_urls() -> None:
    secret = _synthetic("structured")
    registry = _registry(secret)
    model = SecretBearingModel(visible="safe", api_key=SecretStr(secret))
    data = SecretBearingDataclass(visible="safe", password=secret)
    url = "https://user:" + secret + "@example.invalid/path?token=" + secret

    sanitized_model = Redactor().sanitize(model, registry)
    sanitized_data = Redactor().sanitize(data, registry)
    sanitized_headers = sanitize_headers(
        {"Authorization": "Bearer " + secret, "X-Visible": "safe"}, registry
    )
    sanitized_url = Redactor().sanitize(url, registry)

    assert sanitized_model == {"visible": "safe", "api_key": REDACTED}
    assert sanitized_data == {"visible": "safe", "password": REDACTED}
    assert sanitized_headers == {"Authorization": REDACTED, "X-Visible": "safe"}
    assert secret not in sanitized_url
    assert REDACTED in sanitized_url


def test_cycles_are_replaced_without_recursion_failure() -> None:
    cyclic: list[object] = []
    cyclic.append(cyclic)

    sanitized = Redactor().sanitize(cyclic, SecretRegistry(secrets.token_bytes(32)))

    assert sanitized == [CYCLIC_REDACTED]


def test_unsupported_object_never_uses_unsafe_repr() -> None:
    class UnsafeRepresentation:
        called = False

        def __repr__(self) -> str:
            type(self).called = True
            raise AssertionError("unsafe repr invoked")

    value = UnsafeRepresentation()

    sanitized = Redactor().sanitize(value, SecretRegistry(secrets.token_bytes(32)))

    assert sanitized == UNSUPPORTED_REDACTED
    assert UnsafeRepresentation.called is False


def test_sanitizer_failure_replaces_complete_value() -> None:
    class FailingRedactor(Redactor):
        def _sanitize(self, value: object, registry: SecretRegistry, seen: set[int]) -> object:
            raise RuntimeError("synthetic sanitizer failure")

    sanitized = FailingRedactor().sanitize(
        {"safe": "value"}, SecretRegistry(secrets.token_bytes(32))
    )

    assert sanitized == REDACTION_FAILED


def test_exception_sanitization_never_calls_raw_str_or_repr() -> None:
    secret = _synthetic("exception")
    registry = _registry(secret)

    class UnsafeException(RuntimeError):
        def __str__(self) -> str:
            raise AssertionError("raw exception string invoked")

        def __repr__(self) -> str:
            raise AssertionError("raw exception repr invoked")

    exception = UnsafeException("failure contains " + secret)

    sanitized = sanitize_exception(exception, registry)

    assert sanitized.exception_type == "UnsafeException"
    assert secret not in sanitized.message
    assert REDACTED in sanitized.message


def test_traceback_contains_metadata_but_never_locals_or_secret() -> None:
    secret = _synthetic("trace")
    registry = _registry(secret)

    def raise_with_local() -> None:
        local_secret = secret
        assert local_secret
        raise ValueError("synthetic trace failure " + local_secret)

    try:
        raise_with_local()
    except ValueError as exception:
        trace = format_sanitized_trace(exception, registry)
    else:  # pragma: no cover - defensive test structure
        raise AssertionError("expected synthetic exception")

    assert "raise_with_local" in trace
    assert "line" in trace
    assert "frame locals omitted" in trace
    assert "local_secret" not in trace
    assert secret not in trace
    assert REDACTED in trace


def test_logging_filter_sanitizes_message_args_extras_and_exception() -> None:
    secret = _synthetic("logging")
    registry = _registry(secret)
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s %(context)s"))
    logger = logging.getLogger("bitcoin-village-test-" + secrets.token_hex(8))
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    install_sanitizing_logging(logger, registry)

    try:
        raise RuntimeError("synthetic log exception " + secret)
    except RuntimeError:
        logger.exception(
            "request failed value=%s",
            secret,
            extra={"context": {"authorization": "Bearer " + secret}},
        )

    output = stream.getvalue()
    assert secret not in output
    assert REDACTED in output
    assert "Sanitized traceback" in output
    assert "frame locals omitted" in output


def test_logging_installation_is_idempotent() -> None:
    logger = logging.getLogger("bitcoin-village-idempotent-" + secrets.token_hex(8))
    logger.handlers.clear()
    logger.propagate = False
    registry = SecretRegistry(secrets.token_bytes(32))

    install_sanitizing_logging(logger, registry)
    filter_count = len(logger.filters)
    install_sanitizing_logging(logger, registry)

    assert len(logger.filters) == filter_count
