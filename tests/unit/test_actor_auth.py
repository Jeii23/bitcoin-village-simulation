from __future__ import annotations

import dataclasses
import json
import pickle
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest
from pydantic import BaseModel

from bitcoin_village.bitcoin_gateway.actor_auth import (
    ActorAuthorizationContextV1,
    ActorAuthorizationScopeV1,
    ActorCapabilitySecretBuffer,
    authenticate_actor_bearer,
    require_actor_principal,
    require_owned_wallet,
    require_route_scope,
)
from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.keys import (
    actor_capability_fingerprint,
    actor_capability_secret,
    actor_capability_token,
    actor_core_wallet_name,
    actor_wallet_handle,
    phase04_descriptor_set_fingerprint,
)
from bitcoin_village.bitcoin_gateway.wallet_repository import ActorWalletRepository
from bitcoin_village.bitcoin_gateway.wallet_schemas import (
    ActorAddressRecordV1,
    ActorCapabilityRecordV1,
    ActorWalletAdoptionStateV1,
    ActorWalletRecordV1,
)


def _metadata() -> dict[str, object]:
    return {
        "scenario_id": "closed_supply_150m_v1",
        "phase3_manifest_hash": "sha256:" + "1" * 64,
        "approved_plan_sha256": "sha256:" + "2" * 64,
        "implementation_base_commit": "3" * 40,
        "source_tree_oid": "4" * 40,
        "source_inventory_sha256": "sha256:" + "5" * 64,
        "config_sha256": "sha256:" + "6" * 64,
        "gateway_image_digest": "sha256:" + "7" * 64,
        "python_version": "3.12.13",
        "core_version": "30.3",
        "actor_wallet_policy_id": "actor_wallet_isolation_v1",
        "capability_policy_id": "deterministic_actor_bearer_v1",
        "wallet_domain_policy_id": "capability_derived_actor_wallets_v1",
        "address_policy_id": "deterministic_single_key_p2wpkh_v1",
        "identifier_policy_id": "frozen_phase04_identifiers_v1",
        "private_path_policy_id": "fixed_phase04_private_paths_v1",
        "reservation_policy_id": "explicit_persistent_core_lock_v1",
        "wallet_snapshot_policy_id": "unlocked_locked_union_v1",
        "balance_policy_id": "integer_utxo_partition_v1",
        "utxo_ordering_policy_id": "txid_vout_lexicographic_v1",
        "history_ordering_policy_id": "chain_position_txid_vout_v1",
    }


def _seed_repository(tmp_path: Path) -> tuple[ActorWalletRepository, bytes, str]:
    """Seed through direct repository calls with four unique bootstrap rows."""

    root = tmp_path / "phase-04"
    root.mkdir(mode=0o700)
    repository = ActorWalletRepository(root / "actor-wallets-v1.sqlite3")
    repository.initialize(_metadata())
    repository.set_adoption_state(
        ActorWalletAdoptionStateV1.NOT_ADOPTED,
        ActorWalletAdoptionStateV1.ADOPTING,
    )
    capability = actor_capability_secret(bytes(range(32)), "closed_supply_150m_v1")
    wallet = ActorWalletRecordV1(
        actor_ordinal=0,
        actor_identifier="ada",
        wallet_ordinal=0,
        wallet_handle=actor_wallet_handle(capability, 0),
        core_wallet_name=actor_core_wallet_name(capability, 0),
        status="ACTIVE",
        descriptor_set_fingerprint=phase04_descriptor_set_fingerprint([]),
    )
    pairs = []
    outpoints = []
    for index in range(4):
        address = ActorAddressRecordV1(
            actor_ordinal=0,
            wallet_ordinal=0,
            source="bootstrap",
            branch="bootstrap",
            address_index=index,
            address_handle="aa_" + f"{index + 1:024x}",
            address="bcrt1q" + chr(ord("q") + index) * 38,
            script_pubkey_hex="0014" + f"{index + 1:040x}",
            receive_count=1,
            spend_count=0,
            first_block_height=102,
            last_block_height=102,
            creation_operation_id=None,
        )
        pairs.append(
            (address, f"wpkh(02{index + 1:064x})#deadbee{index}")
        )
        outpoints.append(
            {
                "address_handle": address.address_handle,
                "txid": f"{index + 1:064x}",
                "vout": index + 1,
                "value_sats": index + 1,
                "script_pubkey_hex": address.script_pubkey_hex,
                "logical_slot": index,
            }
        )
    repository.adopt_actor(
        ActorCapabilityRecordV1(
            actor_ordinal=0,
            actor_identifier="ada",
            capability_fingerprint=actor_capability_fingerprint(capability),
            adoption_status="ADOPTED",
        ),
        wallet,
        tuple(pairs),
        tuple(outpoints),
    )
    repository.set_adoption_state(
        ActorWalletAdoptionStateV1.ADOPTING,
        ActorWalletAdoptionStateV1.ADOPTED,
    )
    return repository, capability, wallet.wallet_handle


def test_successful_authentication_builds_token_free_nonserializable_context(
    tmp_path: Path,
) -> None:
    repository, capability, wallet_handle = _seed_repository(tmp_path)
    context, buffer = authenticate_actor_bearer(
        "Bearer " + actor_capability_token(capability),
        repository,
        ActorAuthorizationScopeV1.WALLET_READ,
    )
    assert isinstance(context, ActorAuthorizationContextV1)
    assert not dataclasses.is_dataclass(context)
    assert not isinstance(context, (BaseModel, Mapping, Sequence))
    assert repr(context) == "ActorAuthorizationContextV1(<internal-redacted>)"
    assert actor_capability_token(capability) not in repr(context)
    assert not hasattr(context, "model_dump")
    assert not hasattr(context, "__iter__")
    with pytest.raises(TypeError):
        pickle.dumps(context)
    with pytest.raises(TypeError):
        json.dumps(context)
    assert require_actor_principal(context).actor_identifier == "ada"
    assert require_owned_wallet(context, wallet_handle).wallet_ordinal == 0
    require_route_scope(context, ActorAuthorizationScopeV1.WALLET_READ)
    assert buffer.copy_for_derivation() == capability
    buffer.clear()
    assert buffer.cleared is True
    with pytest.raises(GatewayError):
        buffer.copy_for_derivation()


@pytest.mark.parametrize(
    "header",
    (
        "",
        "Bearer",
        "Basic synthetic",
        "Bearer bvs4_short",
        "Bearer bvs4_" + "!" * 43,
        "Bearer bvs4_" + "A" * 43,
        "Bearer bvs4_" + "A" * 43 + " duplicate",
    ),
)
def test_malformed_and_unknown_capabilities_share_one_failure(
    tmp_path: Path,
    header: str,
) -> None:
    repository, _capability, _wallet_handle = _seed_repository(tmp_path)
    with pytest.raises(GatewayError) as captured:
        authenticate_actor_bearer(
            header,
            repository,
            ActorAuthorizationScopeV1.WALLET_READ,
        )
    assert captured.value.code == "authorization_denied"


def test_disabled_capability_shares_the_closed_authentication_failure(
    tmp_path: Path,
) -> None:
    repository, capability, _wallet_handle = _seed_repository(tmp_path)
    with repository._connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            """
            UPDATE actor_principals SET adoption_status='DISABLED'
            WHERE actor_ordinal=0
            """
        )
        repository._update_terminal(connection)
        connection.commit()
    with pytest.raises(GatewayError) as captured:
        authenticate_actor_bearer(
            "Bearer " + actor_capability_token(capability),
            repository,
            ActorAuthorizationScopeV1.WALLET_READ,
        )
    assert captured.value.code == "authorization_denied"


def test_principal_and_owned_wallet_scopes_are_separate(tmp_path: Path) -> None:
    repository, capability, wallet_handle = _seed_repository(tmp_path)
    create_context, create_buffer = authenticate_actor_bearer(
        "Bearer " + actor_capability_token(capability),
        repository,
        ActorAuthorizationScopeV1.WALLET_CREATE,
    )
    assert require_actor_principal(create_context).actor_identifier == "ada"
    with pytest.raises(GatewayError):
        require_owned_wallet(create_context, wallet_handle)
    with pytest.raises(GatewayError):
        require_route_scope(create_context, ActorAuthorizationScopeV1.WALLET_READ)
    create_buffer.clear()


def test_context_constructor_and_cross_actor_handle_fail_closed(
    tmp_path: Path,
) -> None:
    repository, capability, _wallet_handle = _seed_repository(tmp_path)
    with pytest.raises(GatewayError):
        ActorAuthorizationContextV1(
            object(),
            repository.principal_by_fingerprint(
                actor_capability_fingerprint(capability)
            ),
            repository,
            ActorAuthorizationScopeV1.WALLET_READ,
        )
    context, buffer = authenticate_actor_bearer(
        "Bearer " + actor_capability_token(capability),
        repository,
        ActorAuthorizationScopeV1.WALLET_READ,
    )
    with pytest.raises(GatewayError) as captured:
        require_owned_wallet(context, "aw_" + "f" * 24)
    assert captured.value.code == "authorization_denied"
    buffer.clear()


def test_secret_buffer_is_opaque_and_nonserializable() -> None:
    buffer = ActorCapabilitySecretBuffer(bytes(range(32)))
    assert repr(buffer) == "ActorCapabilitySecretBuffer(<redacted>)"
    assert bytes(range(32)).hex() not in repr(buffer)
    with pytest.raises(TypeError):
        pickle.dumps(buffer)
    buffer.clear()
