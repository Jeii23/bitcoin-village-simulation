from __future__ import annotations

from pathlib import Path

import pytest

from bitcoin_village.bitcoin_gateway.config import (
    BootstrapConfigError,
    bootstrap_config_sha256,
    bootstrap_id,
    load_bootstrap_config,
)

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = ROOT / "scenarios/bootstrap/closed_supply_150m_v1.yaml"


def test_canonical_bootstrap_configuration_has_exact_phase3_contract() -> None:
    config = load_bootstrap_config(CANONICAL)

    assert config.gateway_python_version == "3.12.13"
    assert config.gateway_python_image_locator == "python:3.12.13-slim-bookworm"
    assert config.actor_provisioning_policy_id == "deterministic_actor_roots_v1"
    assert config.geometry_id == "four_split_40_30_20_10_v1"
    assert config.economic_output_ordering_policy_id == "actor_hmac_slot_permutation_v1"
    assert config.actor_output_classification == "direct_actor_economic_v1"
    assert config.behavioral_measurement_start_height == 103
    assert config.maturity_block_count + config.confirmation_block_count == 102
    assert len(config.actors) == 15
    assert sum(actor.balance_sats for actor in config.actors) == 136_000_000
    assert config.government_allocation_sats == 14_000_000
    assert config.economic_supply_sats == 150_000_000
    assert bootstrap_config_sha256(config).startswith("sha256:")
    assert bootstrap_id(config).startswith("bvs-bootstrap-v1-")


@pytest.mark.parametrize(
    "mutation",
    [
        "behavioral_measurement_start_height: 103",
        "economic_supply_sats: 150000000",
        "actor_provisioning_policy_id: deterministic_actor_roots_v1",
    ],
)
def test_bootstrap_configuration_rejects_duplicate_keys(
    tmp_path: Path, mutation: str
) -> None:
    path = tmp_path / "duplicate.yaml"
    path.write_text(CANONICAL.read_text(encoding="utf-8") + mutation + "\n")
    with pytest.raises(BootstrapConfigError, match="duplicate_mapping_key"):
        load_bootstrap_config(path)


def test_bootstrap_configuration_rejects_aliases_unknown_fields_and_float_amounts(
    tmp_path: Path,
) -> None:
    original = CANONICAL.read_text(encoding="utf-8")
    cases = {
        "alias": original.replace(
            "scenario_id: closed_supply_150m_v1",
            "scenario_id: &scenario closed_supply_150m_v1",
        ).replace(
            "bootstrap_policy_id: closed_supply_bootstrap_v1",
            "bootstrap_policy_id: *scenario",
        ),
        "unknown": original + "allocation_reserve_sats: 136000000\n",
        "float": original.replace("balance_sats: 18000000", "balance_sats: 18000000.0"),
        "reordered": original.replace(
            "  - actor_identifier: ada\n    balance_sats: 18000000\n"
            "  - actor_identifier: biel\n    balance_sats: 4500000\n",
            "  - actor_identifier: biel\n    balance_sats: 4500000\n"
            "  - actor_identifier: ada\n    balance_sats: 18000000\n",
        ),
    }
    for name, payload in cases.items():
        path = tmp_path / f"{name}.yaml"
        path.write_text(payload, encoding="utf-8")
        with pytest.raises(BootstrapConfigError):
            load_bootstrap_config(path)


def test_bootstrap_configuration_contains_no_reserve_or_successor_checkpoint() -> None:
    text = CANONICAL.read_text(encoding="utf-8").casefold()
    assert "reserve" not in text
    assert "holding" not in text
    assert "successor" not in text
    assert "allocation_transaction" not in text
