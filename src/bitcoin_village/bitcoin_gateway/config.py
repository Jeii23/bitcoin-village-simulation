"""Strict loading and hashing for the canonical Phase 3 bootstrap scenario."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pydantic import ValidationError

from bitcoin_village.config import (
    ScenarioConfigError,
    _load_one_safe_yaml_document,
    _reject_credential_keys,
)
from bitcoin_village.bitcoin_gateway.schemas import BootstrapConfigV1


class BootstrapConfigError(ValueError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(f"bootstrap configuration rejected ({code})")

    def __repr__(self) -> str:
        return f"BootstrapConfigError(code={self.code!r})"


def load_bootstrap_config(path: Path) -> BootstrapConfigV1:
    try:
        raw = Path(path).read_bytes()
    except OSError:
        raise BootstrapConfigError("bootstrap_config_unavailable") from None
    try:
        document = _load_one_safe_yaml_document(raw)
        _reject_credential_keys(document)
        return BootstrapConfigV1.model_validate(document)
    except ScenarioConfigError as exc:
        raise BootstrapConfigError(exc.code) from None
    except (RecursionError, ValidationError, TypeError, ValueError):
        raise BootstrapConfigError("bootstrap_schema_invalid") from None


def canonical_config_bytes(config: BootstrapConfigV1) -> bytes:
    return json.dumps(
        config.model_dump(mode="json"),
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")


def bootstrap_config_sha256(config: BootstrapConfigV1) -> str:
    return f"sha256:{hashlib.sha256(canonical_config_bytes(config)).hexdigest()}"


def bootstrap_id(config: BootstrapConfigV1) -> str:
    digest = hashlib.sha256(canonical_config_bytes(config)).hexdigest()
    return f"bvs-bootstrap-v1-{digest[:24]}"


__all__ = [
    "BootstrapConfigError",
    "bootstrap_config_sha256",
    "bootstrap_id",
    "canonical_config_bytes",
    "load_bootstrap_config",
]
