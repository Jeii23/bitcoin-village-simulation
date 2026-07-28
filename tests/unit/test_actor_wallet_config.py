from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from bitcoin_village.bitcoin_gateway.actor_wallets import (
    ActorWalletConfigError,
    actor_wallet_config_sha256,
    load_actor_wallet_config,
)
from bitcoin_village.bitcoin_gateway.keys import (
    actor_address_handle,
    actor_capability_fingerprint,
    actor_capability_secret,
    actor_capability_token,
    actor_core_wallet_name,
    actor_wallet_handle,
    actor_wallet_passphrase,
    actor_wallet_root,
    derive_phase04_private_scalar,
    phase04_audit_identity,
    phase04_canonical_json,
    phase04_descriptor_set_fingerprint,
    phase04_operation_identity,
    phase04_repository_terminal_fingerprint,
    phase04_reservation_identity,
)

ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / "scenarios" / "wallets" / "actor_wallet_isolation_v1.yaml"


def test_canonical_actor_wallet_policy_is_exact_and_hash_stable() -> None:
    config = load_actor_wallet_config(POLICY)
    assert config.schema_version == "actor-wallet-config-v1"
    assert config.scenario_id == "closed_supply_150m_v1"
    assert config.maximum_wallets_per_actor == 4
    assert config.bootstrap_rescan_start_height == 0
    assert config.bootstrap_rescan_stop_height == 102
    assert config.include_unconfirmed_utxos is True
    assert config.include_unsafe_unconfirmed_utxos is True
    assert config.wallet_snapshot_max_attempts == 3
    assert config.reservation_auto_expiry is False
    assert actor_wallet_config_sha256(config).startswith("sha256:")
    assert len(actor_wallet_config_sha256(config)) == 71


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("maximum_wallets_per_actor", 5),
        ("bootstrap_rescan_stop_height", 103),
        ("include_unconfirmed_utxos", False),
        ("include_unsafe_unconfirmed_utxos", False),
        ("wallet_snapshot_max_attempts", 2),
        ("reservation_auto_expiry", True),
        ("script_type", "p2tr"),
        ("network", "mainnet"),
    ),
)
def test_actor_wallet_policy_rejects_semantic_drift(
    tmp_path: Path,
    field: str,
    value: object,
) -> None:
    document = yaml.safe_load(POLICY.read_text(encoding="utf-8"))
    document[field] = value
    candidate = tmp_path / "candidate.yaml"
    candidate.write_text(yaml.safe_dump(document), encoding="utf-8")
    with pytest.raises(ActorWalletConfigError):
        load_actor_wallet_config(candidate)


def test_actor_wallet_policy_rejects_unknown_duplicate_alias_and_credential(
    tmp_path: Path,
) -> None:
    base = POLICY.read_text(encoding="utf-8")
    candidates = (
        base + "unknown_field: value\n",
        base + "network: regtest\n",
        base + "rpc_password: synthetic-placeholder\n",
        base.replace(
            "schema_version: actor-wallet-config-v1",
            "schema_version: &version actor-wallet-config-v1",
        )
        + "unknown_alias: *version\n",
    )
    for index, raw in enumerate(candidates):
        path = tmp_path / f"candidate-{index}.yaml"
        path.write_text(raw, encoding="utf-8")
        with pytest.raises(ActorWalletConfigError):
            load_actor_wallet_config(path)


def test_all_frozen_phase04_identifier_vectors() -> None:
    actor_root = bytes(range(32))
    capability = actor_capability_secret(actor_root, "closed_supply_150m_v1")
    assert capability.hex() == (
        "841e1a75fffe8c3d72f53e9f22cffbc8064447b59a97d0de0ca84b0e1397f792"
    )
    assert actor_capability_token(capability) == (
        "bvs4_hB4adf_-jD1y9T6fIs_7yAZER7Wal9DeDKhLDhOX95I"
    )
    assert actor_capability_fingerprint(capability) == (
        "cf_sha256:868a1b6354e141c1032384b7e2630117"
        "b3fcab57df3bff530565ad7bd04bea2e"
    )
    wallet_root = actor_wallet_root(capability, 0)
    assert wallet_root.hex() == (
        "80e3484ec324609d8ab33cf8979afc6317a42f6c8ec7041561d0b0c42c716133"
    )
    assert actor_wallet_passphrase(wallet_root) == (
        "QkqNIjoSwzmJD4sl1Sor2TC0CzQiUNWF4REjKAw482Q"
    )
    assert actor_core_wallet_name(capability, 0) == (
        "p4w_277c25bacadc650ac82bf7220193ed01"
    )
    assert actor_wallet_handle(capability, 0) == "aw_b40d2a153a216ff1300e9883"
    assert actor_address_handle(wallet_root, "bootstrap", 0) == (
        "aa_3bbe41b14bbd91f5327eac6e"
    )
    assert derive_phase04_private_scalar(wallet_root, "receive", 0).hex() == (
        "ef39ab1f223a22a26743a481aaeead81f7a6200e54f2ad9393de39f68bfeaf6f"
    )

    operation_input = {
        "idempotency_key": "create-wallet-0001",
        "target_wallet_ordinal": 1,
    }
    operation_id, operation_digest, request_hash = phase04_operation_identity(
        capability,
        "create_wallet",
        1,
        "create-wallet-0001",
        operation_input,
    )
    assert operation_id == (
        "ao_0109cf124d072ae5cb81da68e726758f"
        "5e1f563a38c358a3588eb72fa1a16253"
    )
    assert request_hash == (
        "sha256:bc21b3f6fecf46da573948d1eb7ffd5e"
        "8adaee25656c29969577be560fcb9762"
    )
    assert phase04_reservation_identity(
        wallet_root,
        operation_digest,
        (("11" * 32, 7), ("22" * 32, 1)),
    ) == (
        "ar_c331a5f4a7fc32cb9c72ef50df2b3bfb",
        "sha256:7cd6a492553e6a2eb6437771963a24db"
        "43e811a94e3c7d312bdc08985d4fe7cb",
    )

    records = [
        {
            "kind": "bootstrap",
            "branch": "bootstrap",
            "index": 0,
            "public_descriptor": "wpkh(02" + "11" * 32 + ")#deadbeef",
        }
    ]
    assert phase04_descriptor_set_fingerprint(records) == (
        "ds_sha256:4822de83769f7c9f8d669879ef8a9f0f"
        "e84e7d3b16121e61a6a4d649d3412355"
    )

    snapshot = {
        "actor_wallet_meta": {"schema_version": "actor-wallet-repository-v1"},
        "actor_principals": [],
        "actor_wallets": [],
        "actor_addresses": [],
        "actor_bootstrap_outpoints": [],
        "utxo_reservations": [],
        "reserved_outpoints": [],
        "actor_wallet_operations": [],
        "actor_wallet_audit": [],
    }
    assert phase04_repository_terminal_fingerprint(snapshot) == (
        "rt_sha256:a18aaae4929b9b672de6f71d4c789f7f"
        "ebb92f9c1b69cc635d854bec53a1b726"
    )
    payload = {
        "actor_capability_fingerprint": actor_capability_fingerprint(capability),
        "event_kind": "create_wallet",
        "operation_id": operation_id,
        "request_sha256": request_hash,
        "result_code": "wallet_created",
        "result_sha256": "sha256:" + "33" * 32,
        "wallet_handle": actor_wallet_handle(capability, 1),
    }
    assert phase04_audit_identity(1, bytes(32), payload) == (
        "ae_c687398b55145131ee30de8b78f67aba"
        "c5d3938030d21f1fb8f29f780b9a51b8",
        "sha256:c687398b55145131ee30de8b78f67aba"
        "c5d3938030d21f1fb8f29f780b9a51b8",
    )


def test_same_root_reproduces_and_different_root_separates() -> None:
    first = actor_capability_secret(bytes(32), "closed_supply_150m_v1")
    repeated = actor_capability_secret(bytes(32), "closed_supply_150m_v1")
    different = actor_capability_secret(
        bytes([1]) * 32,
        "closed_supply_150m_v1",
    )
    assert first == repeated
    assert first != different
    assert actor_wallet_handle(first, 0) == actor_wallet_handle(repeated, 0)
    assert actor_wallet_handle(first, 0) != actor_wallet_handle(different, 0)
    assert actor_wallet_root(first, 0) != actor_wallet_root(first, 1)


def test_canonical_json_rejects_non_ascii_float_bytes_and_sets() -> None:
    assert phase04_canonical_json({"b": 2, "a": [True, None]}) == (
        b'{"a":[true,null],"b":2}'
    )
    for value in (
        {"value": 1.0},
        {"value": b"bytes"},
        {"value": {"unordered"}},
        {"n\u00faria": 1},
    ):
        with pytest.raises(ValueError):
            phase04_canonical_json(value)
