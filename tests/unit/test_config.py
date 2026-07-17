from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from bitcoin_village.config import (
    OPENROUTER_PLAINTEXT_EXPOSURE_ACK_V1,
    ScenarioConfigError,
    ScenarioConfigV1,
    load_scenario_config,
    scenario_config_hash,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROFILE_DIRECTORY = PROJECT_ROOT / "scenarios" / "profiles"


def _scenario(
    profile: str = "public",
    modes: list[str] | None = None,
    *,
    declared: bool | None = None,
    provider: str | None = None,
    acknowledgement: str | None = None,
    retention: str = "none",
) -> dict[str, object]:
    canonical_modes = {
        "public": ["disabled"],
        "research": ["sealed_export"],
        "private": ["sealed_export", "inspect_plaintext"],
    }
    if modes is None:
        modes = canonical_modes.get(profile, ["disabled"])
    if declared is None:
        declared = profile == "private"
    if provider is None and declared:
        provider = "openrouter"
    if acknowledgement is None and declared:
        acknowledgement = OPENROUTER_PLAINTEXT_EXPOSURE_ACK_V1
    return {
        "schema_version": "scenario-config-v1",
        "scenario_id": f"{profile}_matrix",
        "security": {
            "data_profile": profile,
            "wallet_secret_access": {
                "modes": modes,
                "owner_only": True,
                "remote_exposure": {
                    "declared": declared,
                    "provider": provider,
                    "acknowledgement": acknowledgement,
                    "retention": retention,
                },
            },
        },
    }


@pytest.mark.parametrize(
    ("filename", "profile", "modes", "declared"),
    [
        ("public_v1.yaml", "public", {"disabled"}, False),
        ("research_v1.yaml", "research", {"sealed_export"}, False),
        (
            "private_v1.yaml",
            "private",
            {"sealed_export", "inspect_plaintext"},
            True,
        ),
    ],
)
def test_canonical_profiles_validate(
    filename: str, profile: str, modes: set[str], declared: bool
) -> None:
    config = load_scenario_config(PROFILE_DIRECTORY / filename)

    assert config.security.data_profile == profile
    assert config.security.wallet_secret_access.modes == modes
    assert config.security.wallet_secret_access.owner_only is True
    assert config.security.wallet_secret_access.remote_exposure.declared is declared


@pytest.mark.parametrize(
    "payload",
    [
        _scenario("public", ["sealed_export"]),
        _scenario("public", ["disabled", "sealed_export"]),
        _scenario("research", ["disabled"]),
        _scenario("research", ["inspect_plaintext"]),
        _scenario("private", ["sealed_export"]),
        _scenario("private", ["disabled", "inspect_plaintext"]),
        _scenario("private", declared=False, provider=None, acknowledgement=None),
        _scenario("public", declared=True),
        _scenario("research", declared=True),
        _scenario("public", declared=False, provider="openrouter"),
        _scenario(
            "public",
            declared=False,
            acknowledgement=OPENROUTER_PLAINTEXT_EXPOSURE_ACK_V1,
        ),
        _scenario("research", retention="encrypted_private_replay_only"),
        _scenario("private", acknowledgement="incorrect-acknowledgement"),
    ],
)
def test_invalid_profile_exposure_matrix_fails_closed(
    payload: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        ScenarioConfigV1.model_validate(payload)


def test_private_profile_reserves_encrypted_private_retention_value() -> None:
    config = ScenarioConfigV1.model_validate(
        _scenario("private", retention="encrypted_private_replay_only")
    )

    assert (
        config.security.wallet_secret_access.remote_exposure.retention
        == "encrypted_private_replay_only"
    )


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("schema_version",), "scenario-config-v2"),
        (("scenario_id",), "Uppercase"),
        (("scenario_id",), "-leading-dash"),
        (("scenario_id",), "x" * 65),
        (("security", "data_profile"), "secret"),
        (
            ("security", "wallet_secret_access", "modes"),
            ["unknown-mode"],
        ),
        (
            (
                "security",
                "wallet_secret_access",
                "remote_exposure",
                "retention",
            ),
            "plaintext",
        ),
        (
            (
                "security",
                "wallet_secret_access",
                "remote_exposure",
                "provider",
            ),
            "unknown-provider",
        ),
        (("security", "wallet_secret_access", "owner_only"), False),
    ],
)
def test_unknown_enums_versions_and_invalid_ids_are_rejected(
    path: tuple[str, ...], value: object
) -> None:
    payload = _scenario()
    target = payload
    for segment in path[:-1]:
        target = target[segment]  # type: ignore[index,assignment]
    target[path[-1]] = value  # type: ignore[index]

    with pytest.raises(ValidationError):
        ScenarioConfigV1.model_validate(payload)


@pytest.mark.parametrize(
    "path",
    [
        (),
        ("security",),
        ("security", "wallet_secret_access"),
        ("security", "wallet_secret_access", "remote_exposure"),
    ],
)
def test_unknown_keys_are_rejected_at_every_model_level(
    path: tuple[str, ...]
) -> None:
    payload = _scenario()
    target = payload
    for segment in path:
        target = target[segment]  # type: ignore[index,assignment]
    target["unexpected"] = "value"  # type: ignore[index]

    with pytest.raises(ValidationError):
        ScenarioConfigV1.model_validate(payload)


@pytest.mark.parametrize(
    "credential_key",
    [
        "api_key",
        "authorizationToken",
        "rpc-password",
        "wallet_passphrase",
        "private_key",
        "seed",
        "mnemonic",
        "cookie",
        "wallet_backup_material",
    ],
)
def test_recursive_credential_key_guard_rejects_nested_keys(
    tmp_path: Path, credential_key: str
) -> None:
    path = tmp_path / "scenario.yaml"
    path.write_text(
        "schema_version: scenario-config-v1\n"
        "scenario_id: guarded\n"
        "security:\n"
        "  data_profile: public\n"
        "  wallet_secret_access:\n"
        "    modes: [disabled]\n"
        "    owner_only: true\n"
        "    remote_exposure:\n"
        "      declared: false\n"
        "      provider: null\n"
        "      acknowledgement: null\n"
        "      retention: none\n"
        "  nested:\n"
        f"    - {credential_key}: generated-at-runtime\n",
        encoding="utf-8",
    )

    with pytest.raises(ScenarioConfigError) as caught:
        load_scenario_config(path)

    assert caught.value.code == "credential_key_forbidden"
    assert "generated-at-runtime" not in str(caught.value)


def test_wallet_secret_access_policy_key_is_not_misclassified() -> None:
    config = ScenarioConfigV1.model_validate(_scenario("private"))

    assert "inspect_plaintext" in config.security.wallet_secret_access.modes


@pytest.mark.parametrize(
    ("content", "code"),
    [
        ("- not-a-mapping\n", "yaml_root_must_be_mapping"),
        ("---\n{}\n---\n{}\n", "exactly_one_yaml_document_required"),
        ("value: !unsafe object\n", "invalid_yaml"),
        ("\xff\xfe", "invalid_utf8"),
    ],
)
def test_unsafe_yaml_shapes_are_rejected(
    tmp_path: Path, content: str, code: str
) -> None:
    path = tmp_path / "unsafe.yaml"
    if code == "invalid_utf8":
        path.write_bytes(content.encode("latin-1"))
    else:
        path.write_text(content, encoding="utf-8")

    with pytest.raises(ScenarioConfigError) as caught:
        load_scenario_config(path)

    assert caught.value.code == code


def test_yaml_alias_limit_fails_before_schema_validation(tmp_path: Path) -> None:
    path = tmp_path / "aliases.yaml"
    aliases = "\n".join(f"  - *safe" for _ in range(33))
    path.write_text(f"anchor: &safe clean\naliases:\n{aliases}\n", encoding="utf-8")

    with pytest.raises(ScenarioConfigError) as caught:
        load_scenario_config(path)

    assert caught.value.code == "yaml_alias_limit"


def test_configuration_is_frozen() -> None:
    config = ScenarioConfigV1.model_validate(_scenario())

    with pytest.raises(ValidationError):
        config.scenario_id = "changed"  # type: ignore[misc]


def test_json_schema_is_closed_and_exposes_exact_enums() -> None:
    schema = ScenarioConfigV1.model_json_schema()
    encoded = json.dumps(schema, sort_keys=True)

    assert schema["additionalProperties"] is False
    for definition in schema["$defs"].values():
        assert definition.get("additionalProperties") is False
    for value in (
        "public",
        "research",
        "private",
        "disabled",
        "sealed_export",
        "inspect_plaintext",
        "none",
        "encrypted_private_replay_only",
    ):
        assert f'"{value}"' in encoded


def test_configuration_hash_is_deterministic_and_profile_specific() -> None:
    first = ScenarioConfigV1.model_validate(_scenario("private"))
    second_payload = copy.deepcopy(_scenario("private"))
    second_payload["security"]["wallet_secret_access"]["modes"].reverse()  # type: ignore[index,union-attr]
    second = ScenarioConfigV1.model_validate(second_payload)
    public = ScenarioConfigV1.model_validate(_scenario("public"))

    assert scenario_config_hash(first) == scenario_config_hash(second)
    assert scenario_config_hash(first) != scenario_config_hash(public)


def test_loader_does_not_consult_process_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "synthetic-process-value")

    config = load_scenario_config(PROFILE_DIRECTORY / "public_v1.yaml")

    assert "OPENROUTER" not in config.model_dump_json()
