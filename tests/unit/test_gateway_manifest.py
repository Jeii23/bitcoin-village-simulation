from __future__ import annotations

import json

from bitcoin_village.bitcoin_gateway.keys import logical_actor_slots
from bitcoin_village.bitcoin_gateway.manifest import (
    checkpoint_view,
    create_manifest_envelope,
    verify_manifest_envelope,
)
from bitcoin_village.bitcoin_gateway.schemas import (
    ActorDestinationRefV1,
    AddressRefV1,
    BlockRefV1,
    BootstrapManifestContentV1,
    BootstrapTransactionV1,
    CANONICAL_ACTORS,
    PythonBaseIdentityV1,
    PythonPlatformIdentityV1,
    SourceIdentityV1,
    SupplyCheckpointV1,
    UtxoEvidenceV1,
)
from bitcoin_village.bitcoin_gateway.state import canonical_json

BECH32 = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def _hex(value: int) -> str:
    return f"{value:064x}"


def _address(value: int) -> str:
    return "bcrt1q" + BECH32[(value // 32) % 32] + BECH32[value % 32] + "q" * 36


def _script(value: int) -> str:
    return "0014" + f"{value:040x}"[-40:]


def manifest_content() -> BootstrapManifestContentV1:
    slots = logical_actor_slots(CANONICAL_ACTORS)
    actor_outputs = tuple(
        ActorDestinationRefV1(
            actor_identifier=slot.actor_identifier,
            logical_slot_index=slot.logical_slot_index,
            split_label=slot.split_label,
            public_descriptor_fingerprint=_hex(1000 + slot.logical_slot_index),
            address=_address(3 + slot.logical_slot_index),
            script_pub_key=_script(3 + slot.logical_slot_index),
            address_fingerprint=_hex(1500 + slot.logical_slot_index),
            script_fingerprint=_hex(2000 + slot.logical_slot_index),
            physical_vout=60 - slot.logical_slot_index,
            value_sats=slot.value_sats,
        )
        for slot in slots
    )
    transaction_id = _hex(7000)
    utxos = [
        UtxoEvidenceV1(
            txid=transaction_id,
            vout=0,
            value_sats=14_000_000,
            script_pub_key=_script(2),
            confirmations=1,
            classification="government_economic_v1",
        )
    ]
    utxos.extend(
        UtxoEvidenceV1(
            txid=transaction_id,
            vout=output.physical_vout,
            value_sats=output.value_sats,
            script_pub_key=output.script_pub_key,
            confirmations=1,
            classification="direct_actor_economic_v1",
        )
        for output in actor_outputs
    )
    utxos.append(
        UtxoEvidenceV1(
            txid=transaction_id,
            vout=61,
            value_sats=4_849_997_999,
            script_pub_key=_script(1),
            confirmations=1,
            classification="excluded_technical_change_v1",
        )
    )
    blocks = tuple(
        BlockRefV1(
            height=height,
            block_hash=_hex(10_000 + height),
            previous_block_hash=(
                _hex(9_999 + height)
                if height > 1
                else "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206"
            ),
            block_time=1_767_225_600 + 600 * height,
            transaction_count=2 if height == 102 else 1,
            coinbase_txid=_hex(20_000 + height),
        )
        for height in range(1, 103)
    )
    technical_mining = AddressRefV1(
        identity_id="technical_mining_v1",
        purpose="mining",
        index=0,
        address=_address(0),
        script_pub_key=_script(0),
        descriptor_fingerprint=_hex(100),
        address_fingerprint=_hex(99),
        script_fingerprint=_hex(101),
    )
    technical_change = AddressRefV1(
        identity_id="technical_mining_v1",
        purpose="change",
        index=0,
        address=_address(1),
        script_pub_key=_script(1),
        descriptor_fingerprint=_hex(102),
        address_fingerprint=_hex(98),
        script_fingerprint=_hex(103),
    )
    government = AddressRefV1(
        identity_id="government_treasury_v1",
        purpose="receive",
        index=0,
        address=_address(2),
        script_pub_key=_script(2),
        descriptor_fingerprint=_hex(104),
        address_fingerprint=_hex(97),
        script_fingerprint=_hex(105),
    )
    return BootstrapManifestContentV1(
        schema_version="bootstrap-manifest-content-v1",
        scenario_id="closed_supply_150m_v1",
        bootstrap_id="bvs-bootstrap-v1-0123456789abcdef01234567",
        bootstrap_policy_id="closed_supply_bootstrap_v1",
        geometry_id="four_split_40_30_20_10_v1",
        actor_provisioning_policy_id="deterministic_actor_roots_v1",
        provisioning_secret_boundary_policy_id="gpg_symmetric_aes256_s2k_v1",
        actor_output_classification="direct_actor_economic_v1",
        economic_output_ordering_policy_id="actor_hmac_slot_permutation_v1",
        fee_policy_id="bootstrap_actual_vsize_1satvb_v1",
        key_derivation_policy_id="hmac_sha256_rejection_secp256k1_v1",
        wallet_name_policy_id="deterministic_wallet_name_v1",
        journal_policy_id="hash_chained_bootstrap_journal_v1",
        canonicalization_policy_id="canonical_json_ascii_sorted_v1",
        behavioral_measurement_start_height=103,
        behavioral_measurement_start_height_policy_id="after_last_bootstrap_confirmation_v1",
        bootstrap_history_visibility="government_full_chain_no_private_mapping_v1",
        bootstrap_transaction_classification="exclude_bootstrap_from_behavioral_metrics_v1",
        bitcoin_core_release="30.3",
        bitcoin_core_version=300300,
        bitcoin_core_subversion="/Satoshi:30.3.0/",
        bitcoin_core_image_digest="sha256:" + "1" * 64,
        bitcoin_core_archive_sha256="2" * 64,
        bitcoin_core_base_digest="sha256:" + "3" * 64,
        gateway_python_version="3.12.13",
        python_base=PythonBaseIdentityV1(
            locator="python:3.12.13-slim-bookworm",
            index_digest="sha256:" + "4" * 64,
            platforms=(
                PythonPlatformIdentityV1(
                    platform="linux/amd64",
                    manifest_digest="sha256:" + "5" * 64,
                    config_digest="sha256:" + "6" * 64,
                    layer_digests=("sha256:" + "7" * 64,),
                ),
                PythonPlatformIdentityV1(
                    platform="linux/arm64/v8",
                    manifest_digest="sha256:" + "8" * 64,
                    config_digest="sha256:" + "9" * 64,
                    layer_digests=("sha256:" + "a" * 64,),
                ),
            ),
        ),
        gateway_image_digest="sha256:" + "b" * 64,
        source_identity=SourceIdentityV1(
            implementation_base_commit="c" * 40,
            source_tree_oid="d" * 40,
            source_inventory_sha256="sha256:" + "e" * 64,
        ),
        chain="regtest",
        genesis_hash="0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206",
        final_height=102,
        best_block_hash=blocks[-1].block_hash,
        final_mock_time=1767286800,
        blocks=blocks,
        technical_wallet_public_fingerprint=_hex(300),
        government_wallet_public_fingerprint=_hex(301),
        technical_mining_destination=technical_mining,
        technical_change_destination=technical_change,
        government_destination=government,
        distribution=BootstrapTransactionV1(
            txid=transaction_id,
            wtxid=_hex(7001),
            input_txid=_hex(7002),
            input_vout=0,
            input_value_sats=5_000_000_000,
            version=2,
            locktime=0,
            sequence=4_294_967_295,
            replaceable=False,
            output_count=62,
            vsize=2001,
            fee_sats=2001,
            confirmation_height=102,
            confirmation_block_hash=blocks[-1].block_hash,
            confirmations=1,
        ),
        actor_outputs=actor_outputs,
        utxos=tuple(utxos),
        supply=SupplyCheckpointV1(
            government_economic_sats=14_000_000,
            actor_economic_sats=136_000_000,
            temporary_test_economic_sats=0,
            administrative_reserve_sats=0,
            total_economic_supply_sats=150_000_000,
            excluded_technical_mature_sats=5_000_000_000,
            excluded_technical_immature_sats=500_000_002_001,
            excluded_technical_change_sats=4_849_997_999,
            bootstrap_fee_sats=2_001,
            excluded_technical_sats=509_850_000_000,
            total_subsidy_issued_sats=510_000_000_000,
        ),
        bootstrap_config_sha256="sha256:" + "f" * 64,
        compose_sha256="sha256:" + "1" * 64,
        bitcoin_config_sha256="sha256:" + "2" * 64,
        phase2_evidence_sha256="sha256:" + "6" * 64,
        gateway_requirements_sha256="sha256:" + "3" * 64,
        journal_terminal_hash="sha256:" + "4" * 64,
    )


def test_private_manifest_hashing_is_canonical_and_not_self_referential() -> None:
    content = manifest_content()
    first = create_manifest_envelope(content)
    second = create_manifest_envelope(content)
    assert first == second
    assert first.manifest_hash.startswith("sha256:")
    assert b"manifest_hash" not in canonical_json(content.model_dump(mode="json"))
    assert verify_manifest_envelope(first) == first


def test_checkpoint_projection_is_exact_aggregate_only_allowlist() -> None:
    envelope = create_manifest_envelope(manifest_content())
    view = checkpoint_view(envelope)
    value = view.model_dump(mode="json")
    assert set(value) == {
        "schema_version",
        "checkpoint_state",
        "scenario_id",
        "bootstrap_policy_id",
        "geometry_id",
        "actor_provisioning_policy_id",
        "actor_output_classification",
        "economic_output_ordering_policy_id",
        "behavioral_measurement_start_height",
        "behavioral_measurement_start_height_policy_id",
        "bootstrap_history_visibility",
        "bootstrap_transaction_classification",
        "final_height",
        "best_block_hash",
        "manifest_hash",
        "total_economic_supply_sats",
        "government_economic_sats",
        "actor_economic_sats",
        "validity_status",
    }
    serialized = json.dumps(value, sort_keys=True)
    private = envelope.manifest
    for forbidden in (
        private.actor_outputs[0].actor_identifier,
        private.actor_outputs[0].address,
        private.actor_outputs[0].script_pub_key,
        private.actor_outputs[0].public_descriptor_fingerprint,
        private.technical_wallet_public_fingerprint,
        private.source_identity.source_tree_oid,
    ):
        assert forbidden not in serialized
    assert view.final_height == 102
    assert view.behavioral_measurement_start_height == 103
