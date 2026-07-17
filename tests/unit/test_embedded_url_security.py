from __future__ import annotations

import io
import logging
import secrets

import pytest
from pydantic import SecretStr

from bitcoin_village.security.redaction import (
    REDACTED,
    Redactor,
    SanitizedException,
    install_sanitizing_logging,
)
from bitcoin_village.security.secret_scan import (
    SecretLeakError,
    SecretRegistry,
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


def _assert_absent(output: object, *forbidden: str) -> None:
    rendered = output if isinstance(output, str) else repr(output)
    for material in forbidden:
        if material in rendered:
            pytest.fail("sanitized output retained forbidden URL material")


def _assert_rejected_and_sanitized(
    value: object,
    registry: SecretRegistry,
    *forbidden: str,
) -> object:
    scanner = SecretScanner()
    result = scanner.scan(value, registry)
    assert result.clean is False
    assert result.matches
    for match in result.matches:
        _assert_absent(match.location, *forbidden)

    with pytest.raises(SecretLeakError) as caught:
        scanner.require_clean(value, registry)
    _assert_absent(caught.value, *forbidden)

    sanitized = Redactor().sanitize(value, registry)
    _assert_absent(sanitized, *forbidden)
    return sanitized


def test_encoded_secret_url_preceded_by_ordinary_text() -> None:
    secret = _synthetic("preceded")
    encoded = _percent_encode_all(secret)
    url = f"https://example.invalid/fetch?value={encoded}"
    message = f"failed to fetch {url}"

    sanitized = _assert_rejected_and_sanitized(
        message, _registry(secret), secret, encoded, url
    )

    assert sanitized == (
        f"failed to fetch https://example.invalid/fetch?value={REDACTED}"
    )


def test_encoded_secret_url_followed_by_ordinary_text() -> None:
    secret = _synthetic("followed")
    encoded = _percent_encode_all(secret)
    url = f"http://example.invalid/fetch?value={encoded}"
    message = f"{url} after three retries"

    sanitized = _assert_rejected_and_sanitized(
        message, _registry(secret), secret, encoded, url
    )

    assert sanitized == (
        f"http://example.invalid/fetch?value={REDACTED} after three retries"
    )


def test_encoded_secret_url_inside_json_like_text() -> None:
    secret = _synthetic("json")
    encoded = _percent_encode_all(secret)
    url = f"https://example.invalid/callback?redirect={encoded}"
    message = f'{{"event":"fetch_failed","url":"{url}","retry":false}}'

    sanitized = _assert_rejected_and_sanitized(
        message, _registry(secret), secret, encoded, url
    )

    assert sanitized == (
        '{"event":"fetch_failed","url":'
        f'"https://example.invalid/callback?redirect={REDACTED}",'
        '"retry":false}'
    )


def test_encoded_secret_url_inside_exception_message() -> None:
    secret = _synthetic("exception")
    encoded = _percent_encode_all(secret)
    url = f"https://example.invalid/fetch?value={encoded}"
    exception = RuntimeError(f"failed to fetch {url}.")

    sanitized = _assert_rejected_and_sanitized(
        exception, _registry(secret), secret, encoded, url
    )

    assert isinstance(sanitized, SanitizedException)
    assert sanitized.exception_type == "RuntimeError"
    assert sanitized.message == (
        f"failed to fetch https://example.invalid/fetch?value={REDACTED}."
    )


def test_encoded_secret_url_inside_f_string_log_message() -> None:
    secret = _synthetic("f-string-log")
    encoded = _percent_encode_all(secret)
    url = f"https://example.invalid/fetch?value={encoded}"
    message = f"failed to fetch {url}"
    registry = _registry(secret)
    _assert_rejected_and_sanitized(message, registry, secret, encoded, url)

    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    logger = logging.getLogger(
        "bitcoin-village-embedded-url-" + secrets.token_hex(8)
    )
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    install_sanitizing_logging(logger, registry)

    logger.error(message)

    output = stream.getvalue()
    _assert_absent(output, secret, encoded, url)
    assert output == (
        f"ERROR failed to fetch https://example.invalid/fetch?value={REDACTED}\n"
    )


def test_multiple_embedded_urls_redact_only_secret_bearing_candidate() -> None:
    secret = _synthetic("multiple")
    encoded = _percent_encode_all(secret)
    clean_url = "http://status.example.invalid/health?check=ok"
    unsafe_url = f"https://api.example.invalid/fetch?value={encoded}"
    message = f"first {clean_url}; second {unsafe_url}, done"

    sanitized = _assert_rejected_and_sanitized(
        message, _registry(secret), secret, encoded, unsafe_url
    )

    assert sanitized == (
        f"first {clean_url}; second "
        f"https://api.example.invalid/fetch?value={REDACTED}, done"
    )


@pytest.mark.parametrize(
    ("prefix", "punctuation"),
    [
        ("see ", "."),
        ("see ", ","),
        ("see (", ")"),
        ("see [", "]"),
        ('see "', '"'),
    ],
)
def test_secret_url_trailing_punctuation_is_preserved(
    prefix: str, punctuation: str
) -> None:
    secret = _synthetic("punctuation")
    encoded = _percent_encode_all(secret)
    url = f"https://example.invalid/fetch?value={encoded}"
    message = f"{prefix}{url}{punctuation} next"

    sanitized = _assert_rejected_and_sanitized(
        message, _registry(secret), secret, encoded, url
    )

    assert sanitized == (
        f"{prefix}https://example.invalid/fetch?value={REDACTED}"
        f"{punctuation} next"
    )


def test_clean_embedded_urls_remain_readable_and_unchanged() -> None:
    message = (
        "docs https://docs.example.invalid/a%20path?view=compact, "
        "mirror (http://mirror.example.invalid/status)."
    )
    registry = SecretRegistry(secrets.token_bytes(32))

    result = SecretScanner().scan(message, registry)
    sanitized = Redactor().sanitize(message, registry)

    assert result.clean is True
    assert sanitized == message


def test_encoded_recognizable_key_inside_embedded_url_is_rejected() -> None:
    recognizable = "sk-" + "or-v1-" + secrets.token_urlsafe(24)
    encoded = _percent_encode_all(recognizable)
    url = f"https://router.example.invalid/error?value={encoded}"
    message = f"provider_url={url} status=failed"
    registry = SecretRegistry(secrets.token_bytes(32))

    sanitized = _assert_rejected_and_sanitized(
        message, registry, recognizable, encoded, url
    )

    assert sanitized == (
        f"provider_url=https://router.example.invalid/error?value={REDACTED} "
        "status=failed"
    )


def test_repeatedly_encoded_secret_inside_key_value_url_is_rejected() -> None:
    secret = _synthetic("repeated")
    encoded = _percent_encode_all(secret, rounds=3)
    url = f"https://example.invalid/fetch?redirect={encoded}"
    message = f"request_url={url} status=failed"

    sanitized = _assert_rejected_and_sanitized(
        message, _registry(secret), secret, encoded, url
    )

    assert sanitized == (
        f"request_url=https://example.invalid/fetch?redirect={REDACTED} "
        "status=failed"
    )


def test_ambiguous_embedded_url_boundary_fails_closed() -> None:
    message = 'invalid candidate "https://" retained text'
    registry = SecretRegistry(secrets.token_bytes(32))

    sanitized = _assert_rejected_and_sanitized(
        message, registry, "https://"
    )

    assert sanitized == f'invalid candidate "{REDACTED}" retained text'


def test_oversized_embedded_url_candidate_fails_closed() -> None:
    secret = _synthetic("oversized")
    encoded = _percent_encode_all(secret)
    url = (
        "https://example.invalid/"
        + ("a" * (65 * 1024))
        + f"?value={encoded}"
    )
    message = f"failed {url} retained suffix"

    sanitized = _assert_rejected_and_sanitized(
        message, _registry(secret), secret, encoded
    )

    assert sanitized == f"failed {REDACTED} retained suffix"


def test_embedded_url_candidate_count_overflow_fails_closed() -> None:
    secret = _synthetic("candidate-overflow")
    encoded = _percent_encode_all(secret)
    clean_urls = [
        f"https://clean-{index}.example.invalid/status"
        for index in range(64)
    ]
    unsafe_url = f"https://unsafe.example.invalid/?value={encoded}"
    message = " ".join([*clean_urls, unsafe_url, "retained tail"])

    sanitized = _assert_rejected_and_sanitized(
        message, _registry(secret), secret, encoded, unsafe_url
    )

    assert isinstance(sanitized, str)
    assert sanitized.startswith(clean_urls[0])
    assert sanitized.endswith(REDACTED)
