from __future__ import annotations

import io
import logging
import secrets
from collections.abc import Callable

import pytest
from pydantic import SecretStr

from bitcoin_village.security.redaction import (
    REDACTED,
    Redactor,
    install_sanitizing_logging,
    sanitize_headers,
)
from bitcoin_village.security.secret_scan import (
    MAX_URL_CANONICALIZATION_ROUNDS,
    SecretLeakError,
    SecretRegistry,
    SecretScanResult,
    SecretScanner,
)


def _synthetic(label: str) -> str:
    return f"synthetic-{label}-{secrets.token_hex(16)}"


def _registry(secret: str) -> SecretRegistry:
    registry = SecretRegistry(secrets.token_bytes(32))
    registry.register("registered", SecretStr(secret))
    return registry


def _percent_encode_all(value: str, rounds: int = 1) -> str:
    encoded = value
    for _round in range(rounds):
        encoded = "".join(f"%{byte:02X}" for byte in encoded.encode("utf-8"))
    return encoded


def _assert_url_rejected_and_redacted(
    url: str,
    registry: SecretRegistry,
    *forbidden: str,
) -> tuple[SecretScanResult, str]:
    result = SecretScanner().scan(url, registry)
    assert result.clean is False
    assert result.matches
    for value in forbidden:
        assert value not in repr(result)
        assert all(value not in match.location for match in result.matches)

    with pytest.raises(SecretLeakError) as caught:
        SecretScanner().require_clean(url, registry)
    for value in forbidden:
        assert value not in str(caught.value)
        assert value not in repr(caught.value)

    sanitized = Redactor().sanitize(url, registry)
    assert isinstance(sanitized, str)
    for value in forbidden:
        assert value not in sanitized
    return result, sanitized


def test_registered_secret_encoded_once_in_non_sensitive_query_value() -> None:
    secret = _synthetic("query-once")
    encoded = _percent_encode_all(secret)
    url = f"https://example.invalid/search?value={encoded}"
    assert secret not in url

    result, sanitized = _assert_url_rejected_and_redacted(
        url, _registry(secret), secret, encoded
    )

    assert "registered" in result.categories
    assert sanitized == f"https://example.invalid/search?value={REDACTED}"


def test_registered_secret_encoded_multiple_times_is_bounded_and_rejected() -> None:
    secret = _synthetic("query-repeated")
    encoded = _percent_encode_all(secret, rounds=3)
    url = f"https://example.invalid/search?redirect={encoded}"
    assert secret not in url

    result, sanitized = _assert_url_rejected_and_redacted(
        url, _registry(secret), secret, encoded
    )

    assert "registered" in result.categories
    assert sanitized.endswith(f"?redirect={REDACTED}")


def test_encoded_recognizable_provider_key_in_non_sensitive_query_value() -> None:
    recognizable = "sk-" + "or-v1-" + secrets.token_urlsafe(24)
    encoded = _percent_encode_all(recognizable)
    url = f"https://example.invalid/callback?value={encoded}"
    registry = SecretRegistry(secrets.token_bytes(32))
    assert recognizable not in url

    result, sanitized = _assert_url_rejected_and_redacted(
        url, registry, recognizable, encoded
    )

    assert "openrouter_api_key" in result.categories
    assert sanitized.endswith(f"?value={REDACTED}")


def test_encoded_registered_secret_in_query_name_uses_placeholder() -> None:
    secret = _synthetic("query-name")
    encoded = _percent_encode_all(secret)
    url = f"https://example.invalid/search?{encoded}=visible"

    result, sanitized = _assert_url_rejected_and_redacted(
        url, _registry(secret), secret, encoded
    )

    assert "registered" in result.categories
    assert sanitized.endswith(f"?redacted_query_0={REDACTED}")


@pytest.mark.parametrize(
    ("url_factory", "expected_suffix"),
    [
        (
            lambda encoded: f"https://example.invalid/before/{encoded}/after",
            f"/before/{REDACTED}/after",
        ),
        (
            lambda encoded: f"https://example.invalid/path#{encoded}",
            f"/path#{REDACTED}",
        ),
    ],
)
def test_encoded_registered_secret_in_path_or_fragment_is_rejected(
    url_factory: Callable[[str], str], expected_suffix: str
) -> None:
    secret = _synthetic("component")
    encoded = _percent_encode_all(secret)
    url = url_factory(encoded)

    result, sanitized = _assert_url_rejected_and_redacted(
        url, _registry(secret), secret, encoded
    )

    assert "registered" in result.categories
    assert sanitized.endswith(expected_suffix)


def test_encoded_registered_secret_in_user_information_is_rejected() -> None:
    secret = _synthetic("userinfo")
    encoded = _percent_encode_all(secret)
    url = f"https://{encoded}:visible@example.invalid/path"

    result, sanitized = _assert_url_rejected_and_redacted(
        url, _registry(secret), secret, encoded
    )

    assert {"registered", "url_userinfo"}.issubset(result.categories)
    assert sanitized == f"https://{REDACTED}@example.invalid/path"


def test_encoded_registered_secret_in_authority_uses_safe_placeholder() -> None:
    secret = _synthetic("authority")
    encoded = _percent_encode_all(secret)
    url = f"https://{encoded}.example.invalid/path"

    result, sanitized = _assert_url_rejected_and_redacted(
        url, _registry(secret), secret, encoded
    )

    assert "registered" in result.categories
    assert sanitized == "https://redacted.invalid/path"


def test_encoded_nested_url_in_header_and_mapping_is_rejected() -> None:
    secret = _synthetic("nested-url")
    encoded_secret = _percent_encode_all(secret)
    inner = f"https://inner.invalid/callback?value={encoded_secret}"
    outer = (
        "https://outer.invalid/continue?redirect="
        + _percent_encode_all(inner)
    )
    value = {"transport": {"headers": {"X-Redirect": outer}}}
    registry = _registry(secret)

    result = SecretScanner().scan(value, registry)
    assert result.clean is False
    assert all(secret not in match.location for match in result.matches)
    with pytest.raises(SecretLeakError):
        SecretScanner().require_clean(value, registry)

    sanitized = Redactor().sanitize(value, registry)
    sanitized_headers = sanitize_headers({"X-Redirect": outer}, registry)
    for output in (repr(sanitized), repr(sanitized_headers)):
        assert secret not in output
        assert encoded_secret not in output
        assert _percent_encode_all(inner) not in output


@pytest.mark.parametrize(
    ("encoded", "expected_rule"),
    [
        ("%GG", "url-invalid-percent-encoding-v1"),
        ("%FF", "url-decoded-non-utf8-v1"),
        (
            _percent_encode_all(
                "visible", rounds=MAX_URL_CANONICALIZATION_ROUNDS + 1
            ),
            "url-canonicalization-limit-v1",
        ),
    ],
)
def test_invalid_or_over_limit_canonicalization_fails_closed(
    encoded: str, expected_rule: str
) -> None:
    url = f"https://example.invalid/search?value={encoded}"
    registry = SecretRegistry(secrets.token_bytes(32))

    result, sanitized = _assert_url_rejected_and_redacted(
        url, registry, encoded
    )

    assert any(match.rule_id == expected_rule for match in result.matches)
    assert sanitized.endswith(f"?value={REDACTED}")


def test_over_limit_query_name_redacts_its_associated_value() -> None:
    encoded_key = _percent_encode_all(
        "token", rounds=MAX_URL_CANONICALIZATION_ROUNDS + 1
    )
    value = "unclassified-sensitive-material"
    url = f"https://example.invalid/search?{encoded_key}={value}"
    registry = SecretRegistry(secrets.token_bytes(32))

    result, sanitized = _assert_url_rejected_and_redacted(
        url, registry, encoded_key, value
    )

    assert any(
        match.rule_id == "url-canonicalization-limit-v1"
        for match in result.matches
    )
    assert sanitized.endswith(f"?redacted_query_0={REDACTED}")


def test_sanitized_logging_output_remains_free_of_encoded_url_secret() -> None:
    secret = _synthetic("url-log")
    encoded = _percent_encode_all(secret)
    url = f"https://example.invalid/callback?redirect={encoded}"
    registry = _registry(secret)
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    logger = logging.getLogger("bitcoin-village-url-" + secrets.token_hex(8))
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    install_sanitizing_logging(logger, registry)

    logger.info("redirect=%s", url)

    output = stream.getvalue()
    assert secret not in output
    assert encoded not in output
    assert REDACTED in output


def test_clean_ordinary_and_nested_urls_preserve_encoded_structure() -> None:
    inner = "https://docs.example.invalid/a%20path?view=compact"
    clean = (
        "https://example.invalid/a%20path/child?value=hello+world"
        f"&redirect={_percent_encode_all(inner)}&empty=&flag"
        "#section%20one"
    )
    registry = SecretRegistry(secrets.token_bytes(32))

    result = SecretScanner().scan(clean, registry)
    sanitized = Redactor().sanitize(clean, registry)

    assert result.clean is True
    assert sanitized == clean
