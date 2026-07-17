"""Recursive redaction, safe exception traces, and opt-in log sanitization."""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, fields, is_dataclass
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from pydantic import BaseModel, SecretStr

from .secret_scan import (
    SecretRegistry,
    _PATTERN_RULES,
    _find_url_candidates,
    _inspect_url,
    _inspect_url_component,
    _raw_query_fields,
    is_sensitive_key,
    structural_text_is_safe,
)

REDACTED = "[REDACTED]"
UNSUPPORTED_REDACTED = "[UNSUPPORTED_REDACTED]"
REDACTION_FAILED = "[REDACTION_FAILED]"
CYCLIC_REDACTED = "[CYCLIC_REDACTED]"

_SAFE_MAPPING_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]{0,127}$")


def _replace_match_group(match: re.Match[str], group: int) -> str:
    start, end = match.span(group)
    whole = match.group(0)
    whole_start = match.start(0)
    return whole[: start - whole_start] + REDACTED + whole[end - whole_start :]


def _sanitize_url(text: str, registry: SecretRegistry) -> str:
    try:
        parsed = urlsplit(text)
    except ValueError:
        return text
    if not parsed.scheme or not parsed.netloc:
        return text

    authority = parsed.netloc.rsplit("@", 1)[-1]
    authority_inspection = _inspect_url_component(authority, registry)
    safe_authority = (
        authority if authority_inspection.clean else "redacted.invalid"
    )
    netloc = safe_authority
    if "@" in parsed.netloc:
        netloc = REDACTED + "@" + safe_authority

    path_segments: list[str] = []
    for segment in parsed.path.split("/"):
        if not segment:
            path_segments.append(segment)
            continue
        inspection = _inspect_url_component(segment, registry)
        path_segments.append(segment if inspection.clean else REDACTED)
    path = "/".join(path_segments)

    query_fields: list[str] = []
    for index, (key, value, has_equals) in enumerate(
        _raw_query_fields(parsed.query)
    ):
        key_inspection = _inspect_url_component(
            key, registry, plus_as_space=True
        )
        safe_key = (
            key
            if key_inspection.clean
            else f"redacted_query_{index}"
        )
        value_inspection = _inspect_url_component(
            value, registry, plus_as_space=True
        )
        sensitive_key = any(
            is_sensitive_key(variant) for variant in key_inspection.variants
        )
        safe_value = (
            value
            if (
                key_inspection.clean
                and value_inspection.clean
                and not sensitive_key
            )
            else REDACTED
        )
        query_fields.append(
            f"{safe_key}={safe_value}" if has_equals else safe_key
        )
    query = "&".join(query_fields)

    fragment_inspection = _inspect_url_component(parsed.fragment, registry)
    fragment = (
        parsed.fragment if fragment_inspection.clean else REDACTED
    )
    return urlunsplit((parsed.scheme, netloc, path, query, fragment))


def _sanitize_urls_in_text(text: str, registry: SecretRegistry) -> str:
    extraction = _find_url_candidates(text)
    if not extraction.candidates and extraction.overflow_start is None:
        return text

    parts: list[str] = []
    cursor = 0
    for candidate in extraction.candidates:
        parts.append(text[cursor : candidate.start])
        candidate_text = text[candidate.start : candidate.end]
        if candidate.failure_rule is not None:
            safe_candidate = REDACTED
        else:
            candidate_issues = _inspect_url(
                candidate_text, registry, nested_depth=0
            )
            safe_candidate = (
                _sanitize_url(candidate_text, registry)
                if candidate_issues
                else candidate_text
            )
            if _inspect_url(safe_candidate, registry, nested_depth=0):
                safe_candidate = REDACTED
        parts.append(safe_candidate)
        cursor = candidate.end

    if extraction.overflow_start is not None:
        parts.append(text[cursor : extraction.overflow_start])
        parts.append(REDACTED)
        return "".join(parts)
    parts.append(text[cursor:])
    return "".join(parts)


def _redact_text(text: str, registry: SecretRegistry) -> str:
    sanitized = text
    for _label, plaintext in sorted(
        registry._registered_items(), key=lambda item: len(item[1]), reverse=True
    ):
        if plaintext:
            sanitized = sanitized.replace(plaintext, REDACTED)
    for rule in _PATTERN_RULES:
        sanitized = rule.regex.sub(
            lambda match, group=rule.secret_group: _replace_match_group(match, group),
            sanitized,
        )
    sanitized = _sanitize_urls_in_text(sanitized, registry)
    return sanitized


def _can_preserve_structural_key(
    key: object, registry: SecretRegistry
) -> bool:
    return bool(
        isinstance(key, str)
        and _SAFE_MAPPING_KEY_RE.fullmatch(key)
        and structural_text_is_safe(key, registry)
    )


def _safe_placeholder(
    prefix: str, index: int, reserved: set[str], used: set[str]
) -> str:
    candidate = f"{prefix}_{index}"
    while candidate in reserved or candidate in used:
        candidate += "_"
    return candidate


class Redactor:
    def sanitize(self, value: object, registry: SecretRegistry) -> object:
        try:
            return self._sanitize(value, registry, set())
        except BaseException:
            return REDACTION_FAILED

    def _sanitize(
        self, value: object, registry: SecretRegistry, seen: set[int]
    ) -> object:
        if value is None or isinstance(value, (bool, int, float)):
            return value
        if isinstance(value, SecretStr):
            return REDACTED
        if isinstance(value, str):
            return _redact_text(value, registry)
        if isinstance(value, (bytes, bytearray, memoryview)):
            raw = bytes(value)
            try:
                text = raw.decode("utf-8", errors="strict")
            except UnicodeDecodeError:
                return REDACTED.encode("ascii")
            return _redact_text(text, registry).encode("utf-8")

        identity = id(value)
        if identity in seen:
            return CYCLIC_REDACTED
        seen.add(identity)

        if isinstance(value, Mapping):
            sanitized_mapping: dict[str, object] = {}
            reserved = {
                key
                for key in value
                if isinstance(key, str)
                and _can_preserve_structural_key(key, registry)
            }
            for index, (key, child) in enumerate(value.items()):
                safe_key = (
                    key
                    if _can_preserve_structural_key(key, registry)
                    else _safe_placeholder(
                        "redacted_key",
                        index,
                        reserved,
                        set(sanitized_mapping),
                    )
                )
                if isinstance(key, str) and is_sensitive_key(key):
                    sanitized_mapping[safe_key] = REDACTED
                else:
                    sanitized_mapping[safe_key] = self._sanitize(child, registry, seen)
            return sanitized_mapping

        if isinstance(value, BaseModel):
            sanitized_model: dict[str, object] = {}
            field_names = tuple(type(value).model_fields)
            reserved = {
                field_name
                for field_name in field_names
                if _can_preserve_structural_key(field_name, registry)
            }
            for index, field_name in enumerate(field_names):
                child = getattr(value, field_name)
                safe_field_name = (
                    field_name
                    if _can_preserve_structural_key(field_name, registry)
                    else _safe_placeholder(
                        "redacted_field",
                        index,
                        reserved,
                        set(sanitized_model),
                    )
                )
                sanitized_model[safe_field_name] = (
                    REDACTED
                    if is_sensitive_key(field_name)
                    else self._sanitize(child, registry, seen)
                )
            return sanitized_model

        if is_dataclass(value) and not isinstance(value, type):
            sanitized_dataclass: dict[str, object] = {}
            dataclass_fields = fields(value)
            reserved = {
                field.name
                for field in dataclass_fields
                if _can_preserve_structural_key(field.name, registry)
            }
            for index, field in enumerate(dataclass_fields):
                child = getattr(value, field.name)
                safe_field_name = (
                    field.name
                    if _can_preserve_structural_key(field.name, registry)
                    else _safe_placeholder(
                        "redacted_field",
                        index,
                        reserved,
                        set(sanitized_dataclass),
                    )
                )
                sanitized_dataclass[safe_field_name] = (
                    REDACTED
                    if is_sensitive_key(field.name)
                    else self._sanitize(child, registry, seen)
                )
            return sanitized_dataclass

        if isinstance(value, BaseException):
            return sanitize_exception(value, registry)

        if isinstance(value, tuple):
            return tuple(self._sanitize(child, registry, seen) for child in value)
        if isinstance(value, list):
            return [self._sanitize(child, registry, seen) for child in value]
        if isinstance(value, Sequence) and not isinstance(
            value, (str, bytes, bytearray)
        ):
            return [self._sanitize(child, registry, seen) for child in value]
        if isinstance(value, (set, frozenset)):
            return tuple(self._sanitize(child, registry, seen) for child in value)
        return UNSUPPORTED_REDACTED


def sanitize_headers(
    headers: Mapping[object, object], registry: SecretRegistry
) -> dict[str, object]:
    redactor = Redactor()
    sanitized: dict[str, object] = {}
    try:
        reserved = {
            key
            for key in headers
            if isinstance(key, str)
            and _can_preserve_structural_key(key, registry)
        }
        for index, (key, value) in enumerate(headers.items()):
            safe_key = (
                key
                if _can_preserve_structural_key(key, registry)
                else _safe_placeholder(
                    "redacted_header", index, reserved, set(sanitized)
                )
            )
            sanitized[safe_key] = (
                REDACTED
                if not isinstance(key, str) or is_sensitive_key(key)
                else redactor.sanitize(value, registry)
            )
    except BaseException:
        return {"headers": REDACTION_FAILED}
    return sanitized


@dataclass(frozen=True, slots=True)
class SanitizedException:
    exception_type: str
    message: str


def _safe_render(value: object) -> str:
    if isinstance(value, str):
        return value
    if value is None or isinstance(value, (bool, int, float)):
        return str(value)
    if isinstance(value, bytes):
        try:
            return value.decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            return REDACTED
    if isinstance(value, SanitizedException):
        return f"{value.exception_type}: {value.message}"
    if isinstance(value, (dict, list, tuple)):
        try:
            return json.dumps(value, ensure_ascii=True, sort_keys=True)
        except (TypeError, ValueError):
            return REDACTION_FAILED
    return UNSUPPORTED_REDACTED


def sanitize_exception(
    exc: BaseException, registry: SecretRegistry
) -> SanitizedException:
    exception_type = type(exc).__name__
    if not re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]{0,127}", exception_type
    ) or not structural_text_is_safe(exception_type, registry):
        exception_type = "Exception"
    try:
        arguments = object.__getattribute__(exc, "args")
        sanitized = Redactor().sanitize(arguments, registry)
        if isinstance(sanitized, tuple):
            message = "; ".join(_safe_render(argument) for argument in sanitized)
        else:
            message = _safe_render(sanitized)
    except BaseException:
        message = REDACTION_FAILED
    return SanitizedException(exception_type=exception_type, message=message)


def format_sanitized_trace(exc: BaseException, registry: SecretRegistry) -> str:
    """Format traceback metadata without source text or frame locals."""

    safe_exception = sanitize_exception(exc, registry)
    lines = ["Sanitized traceback (frame locals omitted):"]
    try:
        traceback_object = object.__getattribute__(exc, "__traceback__")
        while traceback_object is not None:
            frame = traceback_object.tb_frame
            filename = Redactor().sanitize(frame.f_code.co_filename, registry)
            function = Redactor().sanitize(frame.f_code.co_name, registry)
            lines.append(
                f'  File "{_safe_render(filename)}", line {traceback_object.tb_lineno}, '
                f"in {_safe_render(function)}"
            )
            traceback_object = traceback_object.tb_next
    except BaseException:
        lines.append(f"  {REDACTION_FAILED}")
    lines.append(f"{safe_exception.exception_type}: {safe_exception.message}")
    return "\n".join(lines)


class SanitizingLogFilter(logging.Filter):
    def __init__(self, registry: SecretRegistry) -> None:
        super().__init__()
        self._registry = registry
        self._redactor = Redactor()

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            if record.exc_info is not None:
                exception = record.exc_info[1]
                record._sanitized_trace = (
                    format_sanitized_trace(exception, self._registry)
                    if isinstance(exception, BaseException)
                    else REDACTION_FAILED
                )
            record.exc_info = None
            record.exc_text = None
            record.msg = self._redactor.sanitize(record.msg, self._registry)
            record.args = self._redactor.sanitize(record.args, self._registry)
            if record.args == REDACTION_FAILED or record.args == UNSUPPORTED_REDACTED:
                record.args = ()
            for key in tuple(record.__dict__):
                if key in {"msg", "args", "exc_info", "exc_text"} or key.startswith(
                    "_sanitized"
                ):
                    continue
                record.__dict__[key] = self._redactor.sanitize(
                    record.__dict__[key], self._registry
                )
        except BaseException:
            record.msg = REDACTION_FAILED
            record.args = ()
            record.exc_info = None
            record.exc_text = None
            record.stack_info = None
            record._sanitized_trace = REDACTION_FAILED
        return True


class SanitizingFormatter(logging.Formatter):
    def __init__(
        self,
        registry: SecretRegistry,
        fmt: str | None = None,
        datefmt: str | None = None,
        style: str = "%",
        validate: bool = True,
        *,
        defaults: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(
            fmt=fmt,
            datefmt=datefmt,
            style=style,
            validate=validate,
            defaults=defaults,
        )
        self._registry = registry

    def format(self, record: logging.LogRecord) -> str:
        try:
            rendered = super().format(record)
            safe_trace = getattr(record, "_sanitized_trace", None)
            if isinstance(safe_trace, str) and safe_trace:
                rendered = f"{rendered}\n{safe_trace}"
            return _redact_text(rendered, self._registry)
        except BaseException:
            return REDACTION_FAILED


def _logging_style(formatter: logging.Formatter | None) -> str:
    if formatter is None:
        return "%"
    style = getattr(formatter, "_style", None)
    if isinstance(style, logging.StrFormatStyle):
        return "{"
    if isinstance(style, logging.StringTemplateStyle):
        return "$"
    return "%"


def install_sanitizing_logging(
    logger: logging.Logger, registry: SecretRegistry
) -> None:
    """Install sanitization explicitly; importing this module has no side effects."""

    if getattr(logger, "_bitcoin_village_sanitizer_installed", False):
        return
    sanitizer = SanitizingLogFilter(registry)
    logger.addFilter(sanitizer)
    for handler in logger.handlers:
        handler.addFilter(sanitizer)
        current = handler.formatter
        fmt = current._fmt if current is not None else None
        datefmt = current.datefmt if current is not None else None
        defaults = (
            getattr(getattr(current, "_style", None), "_defaults", None)
            if current is not None
            else None
        )
        handler.setFormatter(
            SanitizingFormatter(
                registry,
                fmt=fmt,
                datefmt=datefmt,
                style=_logging_style(current),
                defaults=defaults,
            )
        )
    logger._bitcoin_village_sanitizer_installed = True


__all__ = [
    "CYCLIC_REDACTED",
    "REDACTED",
    "REDACTION_FAILED",
    "Redactor",
    "SanitizedException",
    "SanitizingFormatter",
    "SanitizingLogFilter",
    "UNSUPPORTED_REDACTED",
    "format_sanitized_trace",
    "install_sanitizing_logging",
    "sanitize_exception",
    "sanitize_headers",
]
