"""Reviewed Phase 5 canonical encodings and full-length content identifiers."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import sys
import unicodedata
from contextvars import ContextVar
from dataclasses import dataclass, field
from functools import wraps

from pydantic import BaseModel

POLICY = "canonical_json_nfc_ascii_sorted_v1"
MAX_INTEGER = (1 << 63) - 1
_FIELD = re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*\Z", re.ASCII)
_HEX = re.compile(r"[0-9a-f]{64}\Z", re.ASCII)


class Phase05Error(RuntimeError):
    """Public failures carry a fixed code, never underlying exception text."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def safe_boundary(code="repository_invalid"):
    """Sanitize external failures at public infrastructure boundaries."""
    def decorate(function):
        @wraps(function)
        def call(*args, **kwargs):
            try:
                return function(*args, **kwargs)
            except Phase05Error:
                raise
            except Exception:
                raise Phase05Error(code) from None
        return call
    return decorate


def failure_point(hook, point: str, code="repository_invalid") -> None:
    """Internal deterministic fault injection; never part of scientific state."""
    if callable(hook):
        hook(point)
    elif hook == point:
        raise Phase05Error(code)


_HASH_WORK = ContextVar("phase05_hash_work", default=None)


@dataclass
class HashWork:
    """Scoped actual SHA work accounting; audit caches never survive the audit."""
    cache_enabled: bool = False
    calls: int = 0
    bytes_hashed: int = 0
    cache_hits: int = 0
    logical_hashes: int = 0
    cache: dict = field(default_factory=dict, repr=False)
    historical_identities: set = field(default_factory=set, repr=False)
    historical_serializations: int = 0

    def __enter__(self):
        self._token = _HASH_WORK.set(self)
        return self

    def __exit__(self, *_):
        _HASH_WORK.reset(self._token)
        self.cache.clear()


def require_runtime() -> None:
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 13):
        raise Phase05Error("repository_invalid")


def uint(value: int, width: int) -> bytes:
    if width not in (2, 4, 8) or type(value) is not int or not 0 <= value < 1 << (width * 8):
        raise Phase05Error("canonicalization_invalid")
    return value.to_bytes(width, "big")


def u16(value: int) -> bytes:
    return uint(value, 2)


def u32(value: int) -> bytes:
    return uint(value, 4)


def u64(value: int) -> bytes:
    return uint(value, 8)


def lp(value: bytes) -> bytes:
    if type(value) is not bytes:
        raise Phase05Error("canonicalization_invalid")
    return u32(len(value)) + value


def nfc(value: str) -> str:
    if type(value) is not str or unicodedata.normalize("NFC", value) != value:
        raise Phase05Error("canonicalization_invalid")
    if any(0xD800 <= ord(c) <= 0xDFFF for c in value):
        raise Phase05Error("canonicalization_invalid")
    return value


def _validate(value: object, active: set[int], depth: int = 0) -> None:
    if depth > 64:
        raise Phase05Error("canonicalization_invalid")
    if value is None or type(value) is bool:
        return
    if type(value) is int:
        if not -(1 << 63) <= value <= MAX_INTEGER:
            raise Phase05Error("canonicalization_invalid")
        return
    if type(value) is str:
        nfc(value)
        return
    if type(value) not in (list, dict) or id(value) in active:
        raise Phase05Error("canonicalization_invalid")
    active.add(id(value))
    try:
        if type(value) is dict:
            if any(type(key) is not str or not _FIELD.fullmatch(key) for key in value):
                raise Phase05Error("canonicalization_invalid")
            items = value.values()
        else:
            items = value
        for item in items:
            _validate(item, active, depth + 1)
    finally:
        active.remove(id(value))


def canonical_json(value: object) -> bytes:
    require_runtime()
    if isinstance(value, BaseModel):
        work = _HASH_WORK.get()
        if work is not None:
            for name in ('event_id','observation_id','grant_id','source_id','evidence_reference_id',
                         'causal_link_id','correlation_link_id','receipt_id','outbox_id','command_id',
                         'batch_id','commit_request_id','schedule_id'):
                identity=getattr(value,name,None)
                if identity is not None and (type(value).__name__,name,identity) in work.historical_identities:
                    work.historical_serializations+=1
                    break
        value = value.model_dump(mode="json")
    _validate(value, set())
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("ascii")


def parse_json(raw: bytes, *, maximum: int = 16 * 1024 * 1024) -> object:
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise Phase05Error("canonicalization_invalid")
            result[key] = value
        return result

    if type(raw) is not bytes or len(raw) > maximum:
        raise Phase05Error("canonicalization_invalid")
    try:
        result = json.loads(raw.decode("ascii"), object_pairs_hook=unique_pairs)
        if canonical_json(result) != raw:
            raise Phase05Error("canonicalization_invalid")
        return result
    except (ValueError, UnicodeError, RecursionError):
        raise Phase05Error("canonicalization_invalid") from None


def standalone_json(value: object) -> bytes:
    """Materialized framing only; identity/content hashes use canonical_json."""
    return canonical_json(value) + b'\n'


def parse_standalone_json(raw: bytes, *, maximum: int = 16 * 1024 * 1024) -> object:
    """Require exactly one canonical JSON value followed by exactly one LF."""
    if type(raw) is not bytes or len(raw) > maximum or not raw.endswith(b'\n'):
        raise Phase05Error('canonicalization_invalid')
    return parse_json(raw[:-1], maximum=maximum - 1)


def raw_digest(value: str, prefix: str) -> bytes:
    if type(value) is not str or not value.startswith(prefix) or not _HEX.fullmatch(value[len(prefix):]):
        raise Phase05Error("identifier_collision")
    return bytes.fromhex(value[len(prefix):])


def sha256(raw: bytes) -> str:
    work = _HASH_WORK.get()
    if work is not None:
        if work.cache_enabled and raw in work.cache:
            work.cache_hits += 1
            return work.cache[raw]
        work.calls += 1
        work.bytes_hashed += len(raw)
        if raw.startswith(b"bvs-phase05-logical-state-v1\0"):
            work.logical_hashes += 1
    result = "sha256:" + hashlib.sha256(raw).hexdigest()
    if work is not None and work.cache_enabled:
        work.cache[raw] = result
    return result


def content_hash(value: object) -> str:
    return sha256(canonical_json(value))


def domain_bytes(domain: str) -> bytes:
    if type(domain) is not str or not domain.isascii() or not domain or "\0" in domain:
        raise Phase05Error("canonicalization_invalid")
    return domain.encode("ascii") + b"\0"


def content_identifier(prefix: str, domain: str, model: BaseModel) -> str:
    if not isinstance(model, BaseModel):
        raise Phase05Error("canonicalization_invalid")
    return prefix + sha256(domain_bytes(domain) + canonical_json(model))[7:]


def hmac256(key: bytearray, message: bytes) -> bytearray:
    if type(key) is not bytearray or len(key) != 32:
        raise Phase05Error("experimental_context_invalid")
    return bytearray(hmac.digest(key, message, "sha256"))


def clear(buffer: bytearray) -> None:
    buffer[:] = b"\0" * len(buffer)
