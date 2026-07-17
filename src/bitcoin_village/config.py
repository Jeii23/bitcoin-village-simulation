"""Strict, non-secret scenario configuration for the village simulator."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Annotated, Any, Literal, TypeAlias

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)
from yaml.events import AliasEvent, NodeEvent
from yaml.nodes import MappingNode

OPENROUTER_PLAINTEXT_EXPOSURE_ACK_V1 = (
    "I_ACKNOWLEDGE_OPENROUTER_PLAINTEXT_EXPOSURE_OF_FICTITIOUS_REGTEST_"
    "WALLET_SECRETS"
)

DataProfile: TypeAlias = Literal["public", "research", "private"]
WalletSecretAccessMode: TypeAlias = Literal[
    "disabled", "sealed_export", "inspect_plaintext"
]
RemoteRetention: TypeAlias = Literal["none", "encrypted_private_replay_only"]
ScenarioIdentifier: TypeAlias = Annotated[
    str,
    StringConstraints(
        min_length=1,
        max_length=64,
        pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$",
    ),
]

_STRICT_MODEL_CONFIG = ConfigDict(
    strict=True,
    frozen=True,
    extra="forbid",
    hide_input_in_errors=True,
)
_MAX_SCENARIO_BYTES = 256 * 1024
_MAX_YAML_NODES = 4096

_CREDENTIAL_KEY_NAMES = frozenset(
    {
        "access_token",
        "api_key",
        "apikey",
        "authorization",
        "authorization_token",
        "backup_encryption_key",
        "bearer_token",
        "client_secret",
        "cookie",
        "credential",
        "credentials",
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
        "wallet_backup_material",
        "wallet_passphrase",
    }
)
_POLICY_KEYS_WITH_SECRET_WORDS = frozenset({"wallet_secret_access"})


class ScenarioConfigError(ValueError):
    """A sanitized scenario-loading failure."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(f"scenario configuration rejected ({code})")

    def __repr__(self) -> str:
        return f"ScenarioConfigError(code={self.code!r})"


class _UnambiguousSafeLoader(yaml.SafeLoader):
    """SafeLoader variant that refuses every duplicate mapping key."""

    def construct_mapping(
        self, node: MappingNode, deep: bool = False
    ) -> dict[object, object]:
        if not isinstance(node, MappingNode):
            raise ScenarioConfigError("invalid_yaml_mapping")
        self.flatten_mapping(node)
        seen: set[object] = set()
        for key_node, _value_node in node.value:
            try:
                key = self.construct_object(key_node, deep=deep)
                if key in seen:
                    raise ScenarioConfigError("duplicate_mapping_key")
                seen.add(key)
            except ScenarioConfigError:
                raise
            except RecursionError:
                raise ScenarioConfigError("recursive_yaml_forbidden") from None
            except (TypeError, ValueError, yaml.YAMLError):
                raise ScenarioConfigError("invalid_yaml_mapping_key") from None
        return super().construct_mapping(node, deep=deep)


class RemoteSecretExposureV1(BaseModel):
    model_config = _STRICT_MODEL_CONFIG

    declared: bool
    provider: Literal["openrouter"] | None
    acknowledgement: Literal[
        "I_ACKNOWLEDGE_OPENROUTER_PLAINTEXT_EXPOSURE_OF_FICTITIOUS_REGTEST_WALLET_SECRETS"
    ] | None
    retention: RemoteRetention


class WalletSecretAccessPolicyV1(BaseModel):
    model_config = _STRICT_MODEL_CONFIG

    modes: frozenset[WalletSecretAccessMode]
    owner_only: Literal[True]
    remote_exposure: RemoteSecretExposureV1

    @field_validator("modes", mode="before")
    @classmethod
    def _freeze_explicit_mode_list(cls, value: object) -> object:
        if isinstance(value, list):
            return frozenset(value)
        if isinstance(value, frozenset):
            return value
        raise ValueError("modes must be an explicit YAML list")


class ScenarioSecurityV1(BaseModel):
    model_config = _STRICT_MODEL_CONFIG

    data_profile: DataProfile
    wallet_secret_access: WalletSecretAccessPolicyV1

    @model_validator(mode="after")
    def _enforce_profile_boundary(self) -> "ScenarioSecurityV1":
        expected_modes: dict[str, frozenset[str]] = {
            "public": frozenset({"disabled"}),
            "research": frozenset({"sealed_export"}),
            "private": frozenset({"sealed_export", "inspect_plaintext"}),
        }
        access = self.wallet_secret_access
        exposure = access.remote_exposure

        if access.modes != expected_modes[self.data_profile]:
            raise ValueError("wallet-secret modes do not match the data profile")

        if "disabled" in access.modes and len(access.modes) != 1:
            raise ValueError("disabled cannot be combined with another mode")

        inspect_available = "inspect_plaintext" in access.modes
        if inspect_available and self.data_profile != "private":
            raise ValueError("plaintext inspection is private-profile only")

        if exposure.declared:
            if not inspect_available or self.data_profile != "private":
                raise ValueError("remote exposure requires the private profile")
            if exposure.provider != "openrouter":
                raise ValueError("declared remote exposure requires OpenRouter")
            if exposure.acknowledgement != OPENROUTER_PLAINTEXT_EXPOSURE_ACK_V1:
                raise ValueError("declared remote exposure requires acknowledgement")
        else:
            if exposure.provider is not None or exposure.acknowledgement is not None:
                raise ValueError("undeclared exposure cannot name a provider or acknowledgement")
            if exposure.retention != "none":
                raise ValueError("undeclared exposure cannot retain remote material")

        if inspect_available and not exposure.declared:
            raise ValueError("plaintext inspection requires declared remote exposure")
        if self.data_profile in {"public", "research"} and exposure.declared:
            raise ValueError("public and research profiles forbid remote exposure")

        return self


class ScenarioConfigV1(BaseModel):
    model_config = _STRICT_MODEL_CONFIG

    schema_version: Literal["scenario-config-v1"]
    scenario_id: ScenarioIdentifier
    security: ScenarioSecurityV1


def _normalized_key(value: str) -> str:
    separated = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", value)
    normalized = re.sub(r"[^a-z0-9]+", "_", separated.casefold()).strip("_")
    return normalized


def _is_credential_key(value: str) -> bool:
    normalized = _normalized_key(value)
    if normalized in _POLICY_KEYS_WITH_SECRET_WORDS:
        return False
    if normalized in _CREDENTIAL_KEY_NAMES:
        return True
    return normalized.endswith(("_api_key", "_password", "_passphrase", "_private_key"))


def _reject_credential_keys(value: object) -> None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            if not isinstance(key, str):
                raise ScenarioConfigError("non_string_mapping_key")
            if _is_credential_key(key):
                raise ScenarioConfigError("credential_key_forbidden")
            _reject_credential_keys(child)
        return
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        for child in value:
            _reject_credential_keys(child)


def _load_one_safe_yaml_document(raw: bytes) -> object:
    if len(raw) > _MAX_SCENARIO_BYTES:
        raise ScenarioConfigError("scenario_too_large")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise ScenarioConfigError("invalid_utf8") from None

    nodes = 0
    try:
        for event in yaml.parse(text, Loader=yaml.SafeLoader):
            if isinstance(event, AliasEvent):
                raise ScenarioConfigError("yaml_alias_forbidden")
            if isinstance(event, NodeEvent):
                nodes += 1
                if nodes > _MAX_YAML_NODES:
                    raise ScenarioConfigError("yaml_node_limit")
        documents = list(yaml.load_all(text, Loader=_UnambiguousSafeLoader))
    except ScenarioConfigError:
        raise
    except RecursionError:
        raise ScenarioConfigError("recursive_yaml_forbidden") from None
    except (TypeError, ValueError, yaml.YAMLError):
        raise ScenarioConfigError("invalid_yaml") from None

    if len(documents) != 1:
        raise ScenarioConfigError("exactly_one_yaml_document_required")
    document = documents[0]
    if not isinstance(document, Mapping):
        raise ScenarioConfigError("yaml_root_must_be_mapping")
    return document


def load_scenario_config(path: Path) -> ScenarioConfigV1:
    """Load exactly one explicit, non-secret YAML scenario file."""

    try:
        raw = Path(path).read_bytes()
    except OSError:
        raise ScenarioConfigError("scenario_file_unavailable") from None

    try:
        document = _load_one_safe_yaml_document(raw)
        _reject_credential_keys(document)
        return ScenarioConfigV1.model_validate(document)
    except ScenarioConfigError:
        raise
    except RecursionError:
        raise ScenarioConfigError("recursive_yaml_forbidden") from None
    except ValidationError:
        raise ScenarioConfigError("schema_validation_failed") from None


def scenario_config_hash(config: ScenarioConfigV1) -> str:
    """Return a deterministic hash of a validated, non-secret scenario."""

    payload: dict[str, Any] = config.model_dump(mode="json")
    payload["security"]["wallet_secret_access"]["modes"] = sorted(
        config.security.wallet_secret_access.modes
    )
    canonical = json.dumps(
        payload,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


__all__ = [
    "DataProfile",
    "OPENROUTER_PLAINTEXT_EXPOSURE_ACK_V1",
    "RemoteRetention",
    "RemoteSecretExposureV1",
    "ScenarioConfigError",
    "ScenarioConfigV1",
    "ScenarioSecurityV1",
    "WalletSecretAccessMode",
    "WalletSecretAccessPolicyV1",
    "load_scenario_config",
    "scenario_config_hash",
]
