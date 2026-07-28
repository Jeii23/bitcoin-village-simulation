from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from bitcoin_village.bitcoin_gateway.wallet_schemas import (
    ActorBalanceViewV1,
    ActorCapabilityBundleEntryV1,
    ActorCapabilityBundleV1,
    ActorUtxoListViewV1,
    ActorUtxoViewV1,
    CreateActorAddressRequestV1,
    CreateActorWalletRequestV1,
    CreateUtxoReservationRequestV1,
)


def test_mutation_requests_accept_only_the_closed_fields() -> None:
    CreateActorWalletRequestV1(idempotency_key="create-wallet-0001")
    CreateActorAddressRequestV1(
        idempotency_key="create-address-0001",
        branch="receive",
    )
    CreateUtxoReservationRequestV1(
        idempotency_key="reserve-inputs-0001",
        outpoints=({"txid": "1" * 64, "vout": 7},),
    )
    forbidden = (
        "actor_identifier",
        "actor_ordinal",
        "wallet_ordinal",
        "wallet_handle",
        "core_wallet_name",
        "passphrase",
        "wallet_root",
        "descriptor",
        "scope",
        "rpc_method",
    )
    for field in forbidden:
        with pytest.raises(ValidationError):
            CreateActorWalletRequestV1.model_validate(
                {
                    "idempotency_key": "create-wallet-0001",
                    field: "caller-controlled",
                }
            )


def test_reservation_schema_preserves_order_and_rejects_duplicates() -> None:
    request = CreateUtxoReservationRequestV1(
        idempotency_key="reserve-inputs-0001",
        outpoints=(
            {"txid": "2" * 64, "vout": 3},
            {"txid": "1" * 64, "vout": 9},
        ),
    )
    assert tuple((item.txid, item.vout) for item in request.outpoints) == (
        ("2" * 64, 3),
        ("1" * 64, 9),
    )
    with pytest.raises(ValidationError):
        CreateUtxoReservationRequestV1(
            idempotency_key="reserve-inputs-0001",
            outpoints=(
                {"txid": "2" * 64, "vout": 3},
                {"txid": "2" * 64, "vout": 3},
            ),
        )


def test_balance_equations_are_both_enforced_without_floats() -> None:
    balance = ActorBalanceViewV1(
        wallet_handle="aw_" + "1" * 24,
        confirmed_sats=40,
        unconfirmed_sats=10,
        reserved_sats=20,
        available_sats=30,
        total_sats=50,
        immature_sats=0,
        last_processed_block_height=102,
        last_processed_block_hash="2" * 64,
        validity_status="verified",
    )
    assert balance.total_sats == 50
    for updates in (
        {"total_sats": 49},
        {"reserved_sats": 19},
        {"confirmed_sats": 40.0},
    ):
        with pytest.raises(ValidationError):
            ActorBalanceViewV1.model_validate(
                {**balance.model_dump(mode="python"), **updates}
            )


def test_utxo_schema_orders_only_by_txid_and_vout() -> None:
    first = ActorUtxoViewV1(
        wallet_handle="aw_" + "1" * 24,
        txid="1" * 64,
        vout=8,
        value_sats=1,
        confirmations=0,
        address="bcrt1q" + "q" * 38,
        script_type="p2wpkh",
        safe=False,
        solvable=True,
        reservation_state=None,
        reservation_handle=None,
        address_receive_count=1,
        address_spend_count=0,
        block_height=None,
        block_hash=None,
    )
    second = first.model_copy(update={"txid": "2" * 64, "vout": 0})
    assert ActorUtxoListViewV1(
        wallet_handle=first.wallet_handle,
        utxos=(first, second),
    ).utxos == (first, second)
    with pytest.raises(ValidationError):
        ActorUtxoListViewV1(
            wallet_handle=first.wallet_handle,
            utxos=(second, first),
        )


def test_capability_bundle_repr_and_json_are_redacted() -> None:
    bundle = ActorCapabilityBundleV1(
        schema_version="actor-capability-bundle-v1",
        scenario_id="closed_supply_150m_v1",
        capability_policy_id="deterministic_actor_bearer_v1",
        actors=(
            ActorCapabilityBundleEntryV1(
                actor_identifier="ada",
                capability_token="bvs4_" + "A" * 43,
            ),
        ),
    )
    assert repr(bundle) == "ActorCapabilityBundleV1(<redacted>)"
    assert "bvs4_" not in bundle.model_dump_json()
    assert "bvs4_" not in json.dumps(bundle.model_dump(mode="json"), default=str)
