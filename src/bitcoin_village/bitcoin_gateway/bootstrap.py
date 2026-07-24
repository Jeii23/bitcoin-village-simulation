"""Administrative Phase 3 bootstrap state machine."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import time
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Iterable

from bitcoin_village.bitcoin_gateway.audit import create_audit_event
from bitcoin_village.bitcoin_gateway.auth import (
    BootstrapAuthority,
    require_authority,
)
from bitcoin_village.bitcoin_gateway.config import (
    bootstrap_config_sha256,
    bootstrap_id,
)
from bitcoin_village.bitcoin_gateway.core_rpc import (
    CoreRpcClient,
    btc_to_sats,
    wallet_endpoint,
)
from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.keys import (
    compressed_public_key,
    compressed_testnet_wif,
    derive_private_scalar,
    domain_roots,
    fingerprint_script,
    fingerprint_text,
    logical_actor_slots,
    permute_actor_slots,
    wallet_passphrase,
)
from bitcoin_village.bitcoin_gateway.manifest import (
    create_manifest_envelope,
    verify_manifest_envelope,
)
from bitcoin_village.bitcoin_gateway.schemas import (
    ActorDestinationRefV1,
    AddressRefV1,
    BlockRefV1,
    BootstrapConfigV1,
    BootstrapManifestContentV1,
    BootstrapManifestEnvelopeV1,
    BootstrapStateV1,
    BootstrapTransactionV1,
    CoreReadinessV1,
    PythonBaseIdentityV1,
    SourceIdentityV1,
    SupplyCheckpointV1,
    UtxoEvidenceV1,
    WalletRefV1,
)
from bitcoin_village.bitcoin_gateway.state import BootstrapStateStore, canonical_json


@dataclass(frozen=True, slots=True)
class RuntimeIdentityInputs:
    source_identity: SourceIdentityV1
    python_base: PythonBaseIdentityV1
    gateway_image_digest: str
    compose_sha256: str
    bitcoin_config_sha256: str
    phase2_evidence_sha256: str
    gateway_requirements_sha256: str

    def __post_init__(self) -> None:
        for value in (
            self.gateway_image_digest,
            self.compose_sha256,
            self.bitcoin_config_sha256,
            self.phase2_evidence_sha256,
            self.gateway_requirements_sha256,
        ):
            if (
                not isinstance(value, str)
                or len(value) != 71
                or not value.startswith("sha256:")
                or any(character not in "0123456789abcdef" for character in value[7:])
            ):
                raise GatewayError("core_protocol_invalid")


class _DerivedAdminKey:
    __slots__ = (
        "identity_id",
        "purpose",
        "public_descriptor",
        "private_descriptor",
        "address_ref",
    )

    def __init__(
        self,
        *,
        identity_id: str,
        purpose: str,
        public_descriptor: str,
        private_descriptor: str,
        address_ref: AddressRefV1,
    ) -> None:
        self.identity_id = identity_id
        self.purpose = purpose
        self.public_descriptor = public_descriptor
        self.private_descriptor = private_descriptor
        self.address_ref = address_ref

    def clear_private(self) -> None:
        self.private_descriptor = ""

    def __repr__(self) -> str:
        return (
            f"_DerivedAdminKey(identity_id={self.identity_id!r}, "
            f"purpose={self.purpose!r}, private_descriptor=<redacted>)"
        )


class _ProvisioningMaterial:
    __slots__ = (
        "technical_passphrase",
        "government_passphrase",
        "technical_mining",
        "technical_change",
        "government_receive",
        "actor_outputs",
        "destination_set_fingerprint",
    )

    def __init__(
        self,
        *,
        technical_passphrase: str,
        government_passphrase: str,
        technical_mining: _DerivedAdminKey,
        technical_change: _DerivedAdminKey,
        government_receive: _DerivedAdminKey,
        actor_outputs: tuple[ActorDestinationRefV1, ...],
        destination_set_fingerprint: str,
    ) -> None:
        self.technical_passphrase = technical_passphrase
        self.government_passphrase = government_passphrase
        self.technical_mining = technical_mining
        self.technical_change = technical_change
        self.government_receive = government_receive
        self.actor_outputs = actor_outputs
        self.destination_set_fingerprint = destination_set_fingerprint

    def clear(self) -> None:
        self.technical_passphrase = ""
        self.government_passphrase = ""
        self.technical_mining.clear_private()
        self.technical_change.clear_private()
        self.government_receive.clear_private()

    def __repr__(self) -> str:
        return "_ProvisioningMaterial(<redacted>)"


def _descriptor_material(
    client: CoreRpcClient,
    domain_root: bytes,
    *,
    identity_id: str,
    purpose: str,
    index: int,
) -> tuple[str, str, str, str, str]:
    scalar = bytearray(derive_private_scalar(domain_root, purpose, index))
    try:
        public_key = compressed_public_key(bytes(scalar))
        wif = compressed_testnet_wif(bytes(scalar))
        public_info = client.get_descriptor_info(f"wpkh({public_key})")
        private_info = client.get_descriptor_info(f"wpkh({wif})")
        public_descriptor = public_info.get("descriptor")
        private_checksum = private_info.get("checksum")
        if (
            not isinstance(public_descriptor, str)
            or not public_descriptor.startswith("wpkh(")
            or wif in public_descriptor
            or not isinstance(private_checksum, str)
            or len(private_checksum) != 8
        ):
            raise GatewayError("descriptor_rejected")
        private_descriptor = f"wpkh({wif})#{private_checksum}"
        addresses = client.derive_addresses(public_descriptor)
        if len(addresses) != 1:
            raise GatewayError("descriptor_rejected")
        address = addresses[0]
        validation = client.validate_address(address)
        script = validation.get("scriptPubKey")
        if (
            validation.get("isvalid") is not True
            or validation.get("iswitness") is not True
            or validation.get("witness_version") != 0
            or validation.get("address") != address
            or not isinstance(script, str)
            or len(script) != 44
            or not script.startswith("0014")
            or not address.startswith("bcrt1q")
        ):
            raise GatewayError("address_type_rejected")
        return (
            public_descriptor,
            private_descriptor,
            address,
            script,
            fingerprint_text(public_descriptor),
        )
    finally:
        for position in range(len(scalar)):
            scalar[position] = 0
        scalar.clear()


def _admin_key(
    client: CoreRpcClient,
    domain_root: bytes,
    *,
    identity_id: str,
    purpose: str,
) -> _DerivedAdminKey:
    public_descriptor, private_descriptor, address, script, descriptor_fingerprint = (
        _descriptor_material(
            client,
            domain_root,
            identity_id=identity_id,
            purpose=purpose,
            index=0,
        )
    )
    return _DerivedAdminKey(
        identity_id=identity_id,
        purpose=purpose,
        public_descriptor=public_descriptor,
        private_descriptor=private_descriptor,
        address_ref=AddressRefV1(
            identity_id=identity_id,
            purpose=purpose,
            index=0,
            address=address,
            script_pub_key=script,
            descriptor_fingerprint=descriptor_fingerprint,
            address_fingerprint=fingerprint_text(address),
            script_fingerprint=fingerprint_script(script),
        ),
    )


def derive_provisioning_material(
    client: CoreRpcClient,
    config: BootstrapConfigV1,
    provisioning_root: bytes,
) -> _ProvisioningMaterial:
    actors = tuple(actor.actor_identifier for actor in config.actors)
    technical_root, government_root, actor_roots, ordering_root = domain_roots(
        provisioning_root,
        config.scenario_id,
        actors,
    )
    technical_mining = _admin_key(
        client,
        technical_root,
        identity_id="technical_mining_v1",
        purpose="mining",
    )
    technical_change = _admin_key(
        client,
        technical_root,
        identity_id="technical_mining_v1",
        purpose="change",
    )
    government_receive = _admin_key(
        client,
        government_root,
        identity_id="government_treasury_v1",
        purpose="receive",
    )
    slots = logical_actor_slots(
        (actor.actor_identifier, actor.balance_sats) for actor in config.actors
    )
    physical = permute_actor_slots(ordering_root, config.scenario_id, slots)
    physical_vout = {
        slot.logical_slot_index: position
        for position, slot in enumerate(physical, start=1)
    }
    actor_outputs: list[ActorDestinationRefV1] = []
    for slot in slots:
        public_descriptor, _private_descriptor, address, script, descriptor_fingerprint = (
            _descriptor_material(
                client,
                actor_roots[slot.actor_identifier],
                identity_id=slot.actor_identifier,
                purpose=slot.split_label,
                index=0,
            )
        )
        actor_outputs.append(
            ActorDestinationRefV1(
                actor_identifier=slot.actor_identifier,
                logical_slot_index=slot.logical_slot_index,
                split_label=slot.split_label,
                public_descriptor_fingerprint=descriptor_fingerprint,
                address=address,
                script_pub_key=script,
                address_fingerprint=fingerprint_text(address),
                script_fingerprint=fingerprint_script(script),
                physical_vout=physical_vout[slot.logical_slot_index],
                value_sats=slot.value_sats,
            )
        )
        del public_descriptor, _private_descriptor
    addresses = {
        technical_mining.address_ref.address,
        technical_change.address_ref.address,
        government_receive.address_ref.address,
        *(output.address for output in actor_outputs),
    }
    if len(addresses) != 63:
        raise GatewayError("address_type_rejected")
    destination_set = [
        {
            "logical_slot_index": output.logical_slot_index,
            "public_descriptor_fingerprint": output.public_descriptor_fingerprint,
            "script_fingerprint": output.script_fingerprint,
            "value_sats": output.value_sats,
        }
        for output in actor_outputs
    ]
    aggregate = hashlib.sha256(canonical_json(destination_set)).hexdigest()
    return _ProvisioningMaterial(
        technical_passphrase=wallet_passphrase(
            technical_root, "technical_mining_v1"
        ),
        government_passphrase=wallet_passphrase(
            government_root, "government_treasury_v1"
        ),
        technical_mining=technical_mining,
        technical_change=technical_change,
        government_receive=government_receive,
        actor_outputs=tuple(actor_outputs),
        destination_set_fingerprint=aggregate,
    )


def read_core_readiness(client: CoreRpcClient) -> CoreReadinessV1:
    network = client.get_network_info()
    chain = client.get_blockchain_info()
    index = client.get_index_info()
    mempool = client.get_mempool_info()
    txindex = index.get("txindex")
    if (
        network.get("version") != 300300
        or network.get("subversion") != "/Satoshi:30.3.0/"
    ):
        raise GatewayError("core_version_mismatch")
    if chain.get("chain") != "regtest":
        raise GatewayError("wrong_chain")
    if (
        not isinstance(txindex, dict)
        or txindex.get("synced") is not True
        or txindex.get("best_block_height") != chain.get("blocks")
    ):
        raise GatewayError("txindex_not_ready")
    if (
        not isinstance(chain.get("blocks"), int)
        or not isinstance(chain.get("bestblockhash"), str)
        or not isinstance(mempool.get("size"), int)
    ):
        raise GatewayError("core_protocol_invalid")
    return CoreReadinessV1(
        version=300300,
        subversion="/Satoshi:30.3.0/",
        chain="regtest",
        height=chain["blocks"],
        best_block_hash=chain["bestblockhash"],
        txindex_synced=True,
        mempool_size=mempool["size"],
    )


def _wait_for_txindex(
    client: CoreRpcClient,
    *,
    expected_height: int,
    height_error: str,
    timeout_seconds: float = 30.0,
    poll_interval_seconds: float = 0.05,
) -> CoreReadinessV1:
    deadline = time.monotonic() + timeout_seconds
    while True:
        if client.get_block_count() != expected_height:
            raise GatewayError(height_error)
        try:
            readiness = read_core_readiness(client)
        except GatewayError as error:
            if error.code != "txindex_not_ready":
                raise
        else:
            if readiness.height != expected_height:
                raise GatewayError(height_error)
            return readiness
        if time.monotonic() >= deadline:
            raise GatewayError("txindex_not_ready")
        time.sleep(poll_interval_seconds)


def verify_phase2_baseline(
    client: CoreRpcClient,
    config: BootstrapConfigV1,
    *,
    allow_expected_wallets: bool,
) -> None:
    readiness = read_core_readiness(client)
    wallet_names = set(client.list_wallet_dir())
    expected_wallets = {
        wallet_endpoint(config.scenario_id, "technical_mining_v1").internal_name,
        wallet_endpoint(config.scenario_id, "government_treasury_v1").internal_name,
    }
    template = client.get_block_template()
    if (
        readiness.height != 0
        or readiness.best_block_hash != config.regtest_genesis_hash
        or readiness.mempool_size != 0
        or template.get("curtime") != config.initial_mock_time
        or (wallet_names if not allow_expected_wallets else wallet_names - expected_wallets)
    ):
        raise GatewayError("phase2_baseline_mismatch")


def _wallet_fingerprint(descriptors: Iterable[tuple[str, str]]) -> str:
    payload = [
        {"slot": slot, "public_descriptor": descriptor}
        for slot, descriptor in descriptors
    ]
    return hashlib.sha256(canonical_json(payload)).hexdigest()


def _ensure_wallet_descriptors(
    client: CoreRpcClient,
    *,
    endpoint: object,
    passphrase: str,
    descriptors: tuple[tuple[str, _DerivedAdminKey, bool, str | None], ...],
    allow_import: bool,
) -> str:
    existing_result = client.list_descriptors(endpoint)  # type: ignore[arg-type]
    existing_items = existing_result.get("descriptors")
    if not isinstance(existing_items, list):
        raise GatewayError("wallet_state_mismatch")
    existing = {
        item.get("desc")
        for item in existing_items
        if isinstance(item, dict) and isinstance(item.get("desc"), str)
    }
    expected = {key.public_descriptor for _slot, key, _internal, _label in descriptors}
    if existing - expected:
        raise GatewayError("wallet_state_mismatch")
    missing = [
        (slot, key, internal)
        for slot, key, internal, _label in descriptors
        if key.public_descriptor not in existing
    ]
    if missing:
        if not allow_import:
            raise GatewayError("wallet_state_mismatch")
        client.unlock_wallet(endpoint, passphrase)  # type: ignore[arg-type]
        try:
            requests: list[dict[str, object]] = []
            for _slot, key, internal in missing:
                request: dict[str, object] = {
                    "desc": key.private_descriptor,
                    "timestamp": "now",
                    "active": False,
                    "internal": internal,
                }
                requests.append(request)
            results = client.import_descriptors(endpoint, requests)  # type: ignore[arg-type]
            if len(results) != len(requests) or any(
                result.get("success") is not True for result in results
            ):
                raise GatewayError("descriptor_rejected")
        finally:
            try:
                client.lock_wallet(endpoint)  # type: ignore[arg-type]
            except GatewayError:
                raise GatewayError("wallet_locked") from None
    final = client.list_descriptors(endpoint)  # type: ignore[arg-type]
    final_items = final.get("descriptors")
    if not isinstance(final_items, list):
        raise GatewayError("wallet_state_mismatch")
    final_descriptors = {
        item.get("desc")
        for item in final_items
        if isinstance(item, dict) and isinstance(item.get("desc"), str)
    }
    if final_descriptors != expected:
        raise GatewayError("wallet_state_mismatch")
    info = client.get_wallet_info(endpoint)  # type: ignore[arg-type]
    if (
        info.get("private_keys_enabled") is not True
        or info.get("descriptors") is not True
        or info.get("unlocked_until", 0) != 0
    ):
        raise GatewayError("wallet_state_mismatch")
    return _wallet_fingerprint(
        (slot, key.public_descriptor) for slot, key, _internal, _label in descriptors
    )


def ensure_admin_wallets(
    client: CoreRpcClient,
    config: BootstrapConfigV1,
    material: _ProvisioningMaterial,
    *,
    allow_create: bool = True,
) -> tuple[WalletRefV1, WalletRefV1]:
    technical = wallet_endpoint(config.scenario_id, "technical_mining_v1")
    government = wallet_endpoint(config.scenario_id, "government_treasury_v1")
    expected = {technical.internal_name, government.internal_name}
    on_disk = set(client.list_wallet_dir())
    if on_disk - expected:
        raise GatewayError("wallet_state_mismatch")
    loaded = set(client.list_wallets())
    if loaded - expected:
        raise GatewayError("wallet_state_mismatch")
    for endpoint, passphrase in (
        (technical, material.technical_passphrase),
        (government, material.government_passphrase),
    ):
        if endpoint.internal_name in on_disk and endpoint.internal_name not in loaded:
            client.load_wallet(endpoint)
        elif endpoint.internal_name not in on_disk:
            if not allow_create:
                raise GatewayError("wallet_state_mismatch")
            client.create_wallet(endpoint, passphrase)
    if set(client.list_wallets()) != expected:
        raise GatewayError("wallet_state_mismatch")
    technical_fingerprint = _ensure_wallet_descriptors(
        client,
        endpoint=technical,
        passphrase=material.technical_passphrase,
        descriptors=(
            ("technical_mining_v1:mining:0", material.technical_mining, False, "technical-mining"),
            ("technical_mining_v1:change:0", material.technical_change, True, None),
        ),
        allow_import=allow_create,
    )
    government_fingerprint = _ensure_wallet_descriptors(
        client,
        endpoint=government,
        passphrase=material.government_passphrase,
        descriptors=(
            (
                "government_treasury_v1:receive:0",
                material.government_receive,
                False,
                "government-treasury",
            ),
        ),
        allow_import=allow_create,
    )
    return (
        WalletRefV1(
            identity_id="technical_mining_v1",
            public_fingerprint=technical_fingerprint,
        ),
        WalletRefV1(
            identity_id="government_treasury_v1",
            public_fingerprint=government_fingerprint,
        ),
    )


def _sync_audit(store: BootstrapStateStore, config: BootstrapConfigV1, bid: str) -> None:
    events: list[dict[str, object]] = []
    previous: str | None = None
    for entry in store.journal():
        event = create_audit_event(
            sequence=entry.sequence,
            operation_id=entry.operation_id,
            operation_name=entry.operation_name,
            authorization_scope="bootstrap_admin",
            prior_state=entry.prior_state,
            resulting_state=entry.current_state,
            scenario_id=config.scenario_id,
            bootstrap_id=bid,
            public_evidence=entry.public_evidence,
            result_code="success",
            retryable=False,
            previous_audit_hash=previous,
        )
        events.append(event.as_dict())
        previous = event.current_audit_hash
    store.write_audit(events)


def _transition(
    store: BootstrapStateStore,
    authority: BootstrapAuthority,
    config: BootstrapConfigV1,
    *,
    operation_name: str,
    expected: BootstrapStateV1,
    current: BootstrapStateV1,
    evidence: dict[str, str | int | bool],
) -> None:
    context = authority.context(operation_name, len(store.journal()), expected)
    store.append_transition(
        operation_id=context.operation_id,
        operation_name=operation_name,
        expected_prior_state=expected,
        current_state=current,
        public_evidence=evidence,
    )
    _sync_audit(store, config, authority.bootstrap_id)


def _block_ref(
    client: CoreRpcClient,
    config: BootstrapConfigV1,
    height: int,
    mining_address: str,
    expected_distribution_txid: str | None = None,
) -> BlockRefV1:
    block_hash = client.get_block_hash(height)
    block = client.get_block(block_hash, 2)
    transactions = block.get("tx")
    expected_count = 2 if height == 102 else 1
    expected_time = config.initial_mock_time + config.block_interval_seconds * height
    if (
        block.get("hash") != block_hash
        or block.get("height") != height
        or block.get("time") != expected_time
        or not isinstance(transactions, list)
        or len(transactions) != expected_count
        or not all(isinstance(transaction, dict) for transaction in transactions)
    ):
        raise GatewayError("maturity_sequence_mismatch")
    coinbase = transactions[0]
    assert isinstance(coinbase, dict)
    vin = coinbase.get("vin")
    vout = coinbase.get("vout")
    if (
        not isinstance(vin, list)
        or len(vin) != 1
        or not isinstance(vin[0], dict)
        or "coinbase" not in vin[0]
        or not isinstance(vout, list)
        or not vout
    ):
        raise GatewayError("maturity_sequence_mismatch")
    paid_to_mining = False
    for output in vout:
        script = output.get("scriptPubKey") if isinstance(output, dict) else None
        if isinstance(script, dict) and script.get("address") == mining_address:
            paid_to_mining = True
    if not paid_to_mining:
        raise GatewayError("maturity_sequence_mismatch")
    if height == 102:
        txids = [transaction.get("txid") for transaction in transactions]
        if expected_distribution_txid is None or txids != [
            coinbase.get("txid"),
            expected_distribution_txid,
        ]:
            raise GatewayError("confirmation_mismatch")
    previous_hash = block.get("previousblockhash")
    if not isinstance(previous_hash, str):
        raise GatewayError("maturity_sequence_mismatch")
    return BlockRefV1(
        height=height,
        block_hash=block_hash,
        previous_block_hash=previous_hash,
        block_time=expected_time,
        transaction_count=expected_count,
        coinbase_txid=str(coinbase.get("txid")),
    )


def mine_maturity_sequence(
    client: CoreRpcClient,
    store: BootstrapStateStore,
    authority: BootstrapAuthority,
    config: BootstrapConfigV1,
    mining_address: str,
) -> tuple[BlockRefV1, ...]:
    chain_height = client.get_block_count()
    if not 0 <= chain_height <= 102:
        raise GatewayError("maturity_sequence_mismatch")
    mempool = client.get_mempool_info()
    mempool_size = mempool.get("size")
    current_state = store.current_state()
    if (
        not isinstance(mempool_size, int)
        or (
            chain_height < 101
            and mempool_size != 0
        )
        or (
            chain_height == 101
            and current_state
            in {
                BootstrapStateV1.ACTOR_DESTINATIONS_READY,
                BootstrapStateV1.MATURITY_IN_PROGRESS,
            }
            and mempool_size != 0
        )
        or (
            chain_height == 101
            and current_state is BootstrapStateV1.MATURITY_COMPLETE
            and mempool_size not in {0, 1}
        )
    ):
        raise GatewayError("recovery_ambiguous")
    maturity_height = min(chain_height, 101)
    blocks: list[BlockRefV1] = [
        _block_ref(client, config, height, mining_address)
        for height in range(1, maturity_height + 1)
    ]
    recorded_entries = [
        entry
        for entry in store.journal()
        if entry.operation_name == "generate_bootstrap_block"
        and entry.current_state
        in {
            BootstrapStateV1.MATURITY_IN_PROGRESS,
            BootstrapStateV1.MATURITY_COMPLETE,
        }
    ]
    recorded_height = len(recorded_entries)
    if recorded_height > maturity_height:
        raise GatewayError("recovery_ambiguous")
    for height, entry in enumerate(recorded_entries, start=1):
        block = blocks[height - 1]
        if entry.public_evidence != {
            "block_height": height,
            "block_hash": block.block_hash,
            "block_time": block.block_time,
            "transaction_count": block.transaction_count,
        }:
            raise GatewayError("recovery_ambiguous")
    for height in range(recorded_height + 1, maturity_height + 1):
        state = store.current_state()
        if state not in {
            BootstrapStateV1.ACTOR_DESTINATIONS_READY,
            BootstrapStateV1.MATURITY_IN_PROGRESS,
        }:
            raise GatewayError("recovery_ambiguous")
        block = blocks[height - 1]
        _transition(
            store,
            authority,
            config,
            operation_name="generate_bootstrap_block",
            expected=state,
            current=(
                BootstrapStateV1.MATURITY_COMPLETE
                if height == 101
                else BootstrapStateV1.MATURITY_IN_PROGRESS
            ),
            evidence={
                "block_height": height,
                "block_hash": block.block_hash,
                "block_time": block.block_time,
                "transaction_count": block.transaction_count,
            },
        )
    for height in range(maturity_height + 1, 102):
        epoch = config.initial_mock_time + config.block_interval_seconds * height
        client.set_mock_time(epoch)
        template = client.get_block_template()
        if template.get("curtime") != epoch:
            raise GatewayError("maturity_sequence_mismatch")
        generated = client.generate_to_address(mining_address)
        block = _block_ref(client, config, height, mining_address)
        if generated != block.block_hash:
            raise GatewayError("maturity_sequence_mismatch")
        blocks.append(block)
        state = store.current_state()
        _transition(
            store,
            authority,
            config,
            operation_name="generate_bootstrap_block",
            expected=state,
            current=(
                BootstrapStateV1.MATURITY_COMPLETE
                if height == 101
                else BootstrapStateV1.MATURITY_IN_PROGRESS
            ),
            evidence={
                "block_height": height,
                "block_hash": block.block_hash,
                "block_time": block.block_time,
                "transaction_count": block.transaction_count,
            },
        )
    final_state = store.current_state()
    final_height = client.get_block_count()
    final_maturity_height = min(final_height, 101)
    valid_state = (
        final_state == BootstrapStateV1.MATURITY_COMPLETE
        if final_height == 101
        else final_state
        in {
            BootstrapStateV1.DISTRIBUTION_IN_MEMPOOL,
            BootstrapStateV1.CONFIRMED,
        }
    )
    if (
        final_maturity_height != 101
        or len(blocks) != 101
        or not valid_state
    ):
        raise GatewayError("maturity_sequence_mismatch")
    return tuple(blocks)


def restart_mock_time_target(
    store: BootstrapStateStore,
    config: BootstrapConfigV1,
) -> int:
    entries = store.journal()
    block_height = 0
    target = config.initial_mock_time
    for entry in entries:
        if entry.operation_name != "generate_bootstrap_block":
            continue
        block_height += 1
        expected_time = (
            config.initial_mock_time
            + config.block_interval_seconds * block_height
        )
        expected_count = 2 if block_height == 102 else 1
        evidence = entry.public_evidence
        if (
            block_height > 102
            or evidence.get("block_height") != block_height
            or evidence.get("block_time") != expected_time
            or evidence.get("transaction_count") != expected_count
            or (
                block_height < 101
                and entry.current_state
                is not BootstrapStateV1.MATURITY_IN_PROGRESS
            )
            or (
                block_height == 101
                and entry.current_state
                is not BootstrapStateV1.MATURITY_COMPLETE
            )
            or (
                block_height == 102
                and entry.current_state is not BootstrapStateV1.CONFIRMED
            )
        ):
            raise GatewayError("recovery_ambiguous")
        target = expected_time
    state = store.current_state()
    allowed_states = (
        {
            BootstrapStateV1.EMPTY,
            BootstrapStateV1.ROOT_READY,
            BootstrapStateV1.ADMIN_WALLETS_READY,
            BootstrapStateV1.ACTOR_DESTINATIONS_READY,
        }
        if block_height == 0
        else (
            {BootstrapStateV1.MATURITY_IN_PROGRESS}
            if block_height < 101
            else (
                {
                    BootstrapStateV1.MATURITY_COMPLETE,
                    BootstrapStateV1.DISTRIBUTION_IN_MEMPOOL,
                }
                if block_height == 101
                else {
                    BootstrapStateV1.CONFIRMED,
                    BootstrapStateV1.SEALED,
                }
            )
        )
    )
    if state not in allowed_states:
        raise GatewayError("recovery_ambiguous")
    return target


def _mature_coinbase(
    client: CoreRpcClient,
    block_one: BlockRefV1,
    mining_script: str,
    *,
    require_unspent: bool = True,
) -> tuple[str, int]:
    transaction = client.get_raw_transaction(
        block_one.coinbase_txid,
        True,
        block_one.block_hash,
    )
    outputs = transaction.get("vout")
    if not isinstance(outputs, list):
        raise GatewayError("bootstrap_input_mismatch")
    matches: list[tuple[int, int]] = []
    for output in outputs:
        if not isinstance(output, dict):
            continue
        script = output.get("scriptPubKey")
        if (
            isinstance(script, dict)
            and script.get("hex") == mining_script
            and isinstance(output.get("n"), int)
        ):
            matches.append((output["n"], btc_to_sats(output.get("value"))))
    if len(matches) != 1 or matches[0][1] != 5_000_000_000:
        raise GatewayError("bootstrap_input_mismatch")
    vout = matches[0][0]
    utxo = client.get_tx_out(block_one.coinbase_txid, vout)
    if require_unspent:
        if (
            utxo is None
            or utxo.get("confirmations") != 101
            or btc_to_sats(utxo.get("value")) != 5_000_000_000
        ):
            raise GatewayError("coinbase_not_mature")
    elif utxo is not None:
        raise GatewayError("bootstrap_input_mismatch")
    return block_one.coinbase_txid, vout


def _physical_actor_outputs(
    outputs: Iterable[ActorDestinationRefV1],
) -> tuple[ActorDestinationRefV1, ...]:
    ordered = tuple(sorted(outputs, key=lambda output: output.physical_vout))
    if tuple(output.physical_vout for output in ordered) != tuple(range(1, 61)):
        raise GatewayError("bootstrap_structure_mismatch")
    return ordered


def _verify_decoded_transaction(
    decoded: dict[str, object],
    *,
    input_txid: str,
    input_vout: int,
    ordered_outputs: list[tuple[str, int, str]],
) -> None:
    inputs = decoded.get("vin")
    outputs = decoded.get("vout")
    if (
        decoded.get("version") != 2
        or decoded.get("locktime") != 0
        or not isinstance(inputs, list)
        or len(inputs) != 1
        or not isinstance(inputs[0], dict)
        or inputs[0].get("txid") != input_txid
        or inputs[0].get("vout") != input_vout
        or inputs[0].get("sequence") != 4_294_967_295
        or not isinstance(outputs, list)
        or len(outputs) != 62
    ):
        raise GatewayError("bootstrap_structure_mismatch")
    for position, (address, value_sats, script_hex) in enumerate(ordered_outputs):
        output = outputs[position]
        script = output.get("scriptPubKey") if isinstance(output, dict) else None
        if (
            not isinstance(output, dict)
            or output.get("n") != position
            or btc_to_sats(output.get("value")) != value_sats
            or not isinstance(script, dict)
            or script.get("address") != address
            or script.get("hex") != script_hex
        ):
            raise GatewayError("bootstrap_structure_mismatch")


def _ordered_distribution_outputs(
    config: BootstrapConfigV1,
    material: _ProvisioningMaterial,
    fee_sats: int,
) -> list[tuple[str, int, str]]:
    if not isinstance(fee_sats, int) or not 0 < fee_sats <= 100_000:
        raise GatewayError("bootstrap_structure_mismatch")
    outputs: list[tuple[str, int, str]] = [
        (
            material.government_receive.address_ref.address,
            config.government_allocation_sats,
            material.government_receive.address_ref.script_pub_key,
        )
    ]
    outputs.extend(
        (output.address, output.value_sats, output.script_pub_key)
        for output in _physical_actor_outputs(material.actor_outputs)
    )
    technical_change = 5_000_000_000 - config.economic_supply_sats - fee_sats
    if technical_change <= 0:
        raise GatewayError("bootstrap_structure_mismatch")
    outputs.append(
        (
            material.technical_change.address_ref.address,
            technical_change,
            material.technical_change.address_ref.script_pub_key,
        )
    )
    return outputs


def construct_distribution_transaction(
    client: CoreRpcClient,
    config: BootstrapConfigV1,
    material: _ProvisioningMaterial,
    *,
    input_txid: str,
    input_vout: int,
) -> tuple[str, dict[str, object], int]:
    technical = wallet_endpoint(config.scenario_id, "technical_mining_v1")
    seen: set[tuple[int, int]] = set()
    candidate_fee = 2_000
    for _attempt in range(16):
        ordered = _ordered_distribution_outputs(config, material, candidate_fee)
        psbt = client.create_psbt(
            input_txid,
            input_vout,
            [(address, value) for address, value, _script in ordered],
        )
        client.unlock_wallet(technical, material.technical_passphrase)
        try:
            processed = client.wallet_process_psbt(technical, psbt)
        finally:
            try:
                client.lock_wallet(technical)
            except GatewayError:
                raise GatewayError("wallet_locked") from None
        processed_psbt = processed.get("psbt")
        if not isinstance(processed_psbt, str):
            raise GatewayError("bootstrap_structure_mismatch")
        finalized = client.finalize_psbt(processed_psbt)
        raw = finalized.get("hex")
        if finalized.get("complete") is not True or not isinstance(raw, str):
            raise GatewayError("bootstrap_structure_mismatch")
        decoded = client.decode_raw_transaction(raw)
        vsize = decoded.get("vsize")
        if not isinstance(vsize, int) or vsize <= 0:
            raise GatewayError("bootstrap_structure_mismatch")
        _verify_decoded_transaction(
            decoded,
            input_txid=input_txid,
            input_vout=input_vout,
            ordered_outputs=ordered,
        )
        pair = (candidate_fee, vsize)
        if pair in seen:
            raise GatewayError("bootstrap_fee_fixed_point_unavailable")
        seen.add(pair)
        if candidate_fee == vsize:
            return raw, decoded, candidate_fee
        candidate_fee = vsize
    raise GatewayError("bootstrap_fee_fixed_point_unavailable")


def _transaction_from_decoded(
    decoded: dict[str, object],
    *,
    input_txid: str,
    input_vout: int,
    fee_sats: int,
    confirmation_block_hash: str,
) -> BootstrapTransactionV1:
    txid = decoded.get("txid")
    wtxid = decoded.get("hash")
    vsize = decoded.get("vsize")
    if not isinstance(txid, str) or not isinstance(wtxid, str) or not isinstance(vsize, int):
        raise GatewayError("bootstrap_structure_mismatch")
    return BootstrapTransactionV1(
        txid=txid,
        wtxid=wtxid,
        input_txid=input_txid,
        input_vout=input_vout,
        input_value_sats=5_000_000_000,
        version=2,
        locktime=0,
        sequence=4_294_967_295,
        replaceable=False,
        output_count=62,
        vsize=vsize,
        fee_sats=fee_sats,
        confirmation_height=102,
        confirmation_block_hash=confirmation_block_hash,
        confirmations=1,
    )


def _broadcast_or_recover(
    client: CoreRpcClient,
    store: BootstrapStateStore,
    authority: BootstrapAuthority,
    config: BootstrapConfigV1,
    material: _ProvisioningMaterial,
    *,
    input_txid: str,
    input_vout: int,
) -> tuple[str, dict[str, object], int]:
    raw_path = store.root / store.RAW_TRANSACTION
    if os.path.lexists(raw_path):
        raw = store.read_raw_transaction()
        decoded = client.decode_raw_transaction(raw)
        fee_sats = 5_000_000_000 - sum(
            btc_to_sats(output.get("value"))
            for output in decoded.get("vout", [])
            if isinstance(output, dict)
        )
        vsize = decoded.get("vsize")
        if not isinstance(vsize, int) or fee_sats != vsize:
            raise GatewayError("bootstrap_structure_mismatch")
        _verify_decoded_transaction(
            decoded,
            input_txid=input_txid,
            input_vout=input_vout,
            ordered_outputs=_ordered_distribution_outputs(
                config,
                material,
                fee_sats,
            ),
        )
    else:
        raw, decoded, fee_sats = construct_distribution_transaction(
            client,
            config,
            material,
            input_txid=input_txid,
            input_vout=input_vout,
        )
        store.write_raw_transaction(raw)
    txid = decoded.get("txid")
    if not isinstance(txid, str):
        raise GatewayError("bootstrap_structure_mismatch")
    entry = client.get_mempool_entry(txid)
    in_mempool = entry is not None and isinstance(entry.get("vsize"), int)
    height = client.get_block_count()
    mempool = client.get_mempool_info()
    mempool_size = mempool.get("size")
    if (
        not isinstance(mempool_size, int)
        or (height == 101 and in_mempool and mempool_size != 1)
        or (height == 101 and not in_mempool and mempool_size != 0)
        or (height == 102 and mempool_size != 0)
    ):
        raise GatewayError("broadcast_conflict")
    if not in_mempool and height == 101:
        preflight = client.test_mempool_accept(raw)
        if preflight.get("allowed") is not True or preflight.get("txid") != txid:
            raise GatewayError("mempool_rejected")
        sent = client.send_raw_transaction(raw)
        if sent != txid:
            raise GatewayError("broadcast_conflict")
        in_mempool = True
    if height not in {101, 102} or (height == 101 and not in_mempool):
        raise GatewayError("broadcast_conflict")
    if store.current_state() == BootstrapStateV1.MATURITY_COMPLETE:
        _transition(
            store,
            authority,
            config,
            operation_name="broadcast_bootstrap_transaction",
            expected=BootstrapStateV1.MATURITY_COMPLETE,
            current=BootstrapStateV1.DISTRIBUTION_IN_MEMPOOL,
            evidence={
                "txid": txid,
                "input_count": 1,
                "output_count": 62,
                "economic_sats": config.economic_supply_sats,
                "fee_sats": fee_sats,
            },
        )
    return raw, decoded, fee_sats


def _confirm_distribution(
    client: CoreRpcClient,
    store: BootstrapStateStore,
    authority: BootstrapAuthority,
    config: BootstrapConfigV1,
    material: _ProvisioningMaterial,
    txid: str,
) -> BlockRefV1:
    height = client.get_block_count()
    if height == 101:
        epoch = config.initial_mock_time + config.block_interval_seconds * 102
        client.set_mock_time(epoch)
        if client.get_block_template().get("curtime") != epoch:
            raise GatewayError("confirmation_mismatch")
        generated = client.generate_to_address(material.technical_mining.address_ref.address)
        block = _block_ref(
            client,
            config,
            102,
            material.technical_mining.address_ref.address,
            txid,
        )
        if generated != block.block_hash:
            raise GatewayError("confirmation_mismatch")
    elif height == 102:
        block = _block_ref(
            client,
            config,
            102,
            material.technical_mining.address_ref.address,
            txid,
        )
    else:
        raise GatewayError("confirmation_mismatch")
    if store.current_state() == BootstrapStateV1.DISTRIBUTION_IN_MEMPOOL:
        _transition(
            store,
            authority,
            config,
            operation_name="generate_bootstrap_block",
            expected=BootstrapStateV1.DISTRIBUTION_IN_MEMPOOL,
            current=BootstrapStateV1.CONFIRMED,
            evidence={
                "block_height": 102,
                "block_hash": block.block_hash,
                "block_time": block.block_time,
                "transaction_count": 2,
                "confirmation_count": 1,
            },
        )
    return block


def _verify_expected_utxos(
    client: CoreRpcClient,
    config: BootstrapConfigV1,
    material: _ProvisioningMaterial,
    txid: str,
    fee_sats: int,
) -> tuple[UtxoEvidenceV1, ...]:
    expected: list[tuple[int, int, str, str]] = [
        (
            0,
            config.government_allocation_sats,
            material.government_receive.address_ref.script_pub_key,
            "government_economic_v1",
        )
    ]
    expected.extend(
        (
            output.physical_vout,
            output.value_sats,
            output.script_pub_key,
            "direct_actor_economic_v1",
        )
        for output in material.actor_outputs
    )
    expected.append(
        (
            61,
            5_000_000_000 - config.economic_supply_sats - fee_sats,
            material.technical_change.address_ref.script_pub_key,
            "excluded_technical_change_v1",
        )
    )
    evidence: list[UtxoEvidenceV1] = []
    for vout, value_sats, script_hex, classification in sorted(expected):
        utxo = client.get_tx_out(txid, vout)
        script = utxo.get("scriptPubKey") if isinstance(utxo, dict) else None
        if (
            utxo is None
            or utxo.get("confirmations") != 1
            or btc_to_sats(utxo.get("value")) != value_sats
            or not isinstance(script, dict)
            or script.get("hex") != script_hex
        ):
            raise GatewayError("utxo_mismatch")
        evidence.append(
            UtxoEvidenceV1(
                txid=txid,
                vout=vout,
                value_sats=value_sats,
                script_pub_key=script_hex,
                confirmations=1,
                classification=classification,
            )
        )
    return tuple(evidence)


def _sum_wallet_balance(value: dict[str, object]) -> int:
    mine = value.get("mine")
    if not isinstance(mine, dict):
        raise GatewayError("supply_mismatch")
    total = 0
    for field in ("trusted", "untrusted_pending", "immature"):
        amount = mine.get(field, Decimal(0))
        total += btc_to_sats(amount)
    return total


def verify_supply(
    client: CoreRpcClient,
    config: BootstrapConfigV1,
    fee_sats: int,
) -> SupplyCheckpointV1:
    technical = wallet_endpoint(config.scenario_id, "technical_mining_v1")
    government = wallet_endpoint(config.scenario_id, "government_treasury_v1")
    if set(client.list_wallets()) != {technical.internal_name, government.internal_name}:
        raise GatewayError("wallet_state_mismatch")
    technical_balance = client.get_balances(technical)
    government_balance = client.get_balances(government)
    technical_mine = technical_balance.get("mine")
    government_mine = government_balance.get("mine")
    if not isinstance(technical_mine, dict) or not isinstance(government_mine, dict):
        raise GatewayError("supply_mismatch")
    technical_sats = _sum_wallet_balance(technical_balance)
    government_sats = _sum_wallet_balance(government_balance)
    if (
        technical_sats != 509_850_000_000
        or government_sats != 14_000_000
        or btc_to_sats(technical_mine.get("trusted", Decimal(0)))
        != 9_850_000_000 - fee_sats
        or btc_to_sats(technical_mine.get("untrusted_pending", Decimal(0))) != 0
        or btc_to_sats(technical_mine.get("immature", Decimal(0)))
        != 500_000_000_000 + fee_sats
        or btc_to_sats(government_mine.get("trusted", Decimal(0))) != 14_000_000
        or btc_to_sats(government_mine.get("untrusted_pending", Decimal(0))) != 0
        or btc_to_sats(government_mine.get("immature", Decimal(0))) != 0
    ):
        raise GatewayError("supply_mismatch")
    return SupplyCheckpointV1(
        government_economic_sats=14_000_000,
        actor_economic_sats=136_000_000,
        temporary_test_economic_sats=0,
        administrative_reserve_sats=0,
        total_economic_supply_sats=150_000_000,
        excluded_technical_mature_sats=5_000_000_000,
        excluded_technical_immature_sats=500_000_000_000 + fee_sats,
        excluded_technical_change_sats=4_850_000_000 - fee_sats,
        bootstrap_fee_sats=fee_sats,
        excluded_technical_sats=509_850_000_000,
        total_subsidy_issued_sats=510_000_000_000,
    )


def verify_sealed_checkpoint(
    client: CoreRpcClient,
    store: BootstrapStateStore,
    envelope: BootstrapManifestEnvelopeV1,
) -> BootstrapManifestEnvelopeV1:
    verified = verify_manifest_envelope(envelope)
    journal = store.journal()
    readiness = read_core_readiness(client)
    if (
        store.current_state() != BootstrapStateV1.SEALED
        or not journal
        or journal[-1].current_hash != verified.manifest.journal_terminal_hash
        or readiness.height != 102
        or readiness.best_block_hash != verified.manifest.best_block_hash
        or readiness.mempool_size != 0
        or client.get_block_hash(102) != verified.manifest.best_block_hash
    ):
        raise GatewayError("manifest_chain_mismatch")
    for utxo in verified.manifest.utxos:
        current = client.get_tx_out(utxo.txid, utxo.vout)
        script = current.get("scriptPubKey") if isinstance(current, dict) else None
        if (
            current is None
            or current.get("confirmations") != 1
            or btc_to_sats(current.get("value")) != utxo.value_sats
            or not isinstance(script, dict)
            or script.get("hex") != utxo.script_pub_key
        ):
            raise GatewayError("manifest_chain_mismatch")
    return verified


def _create_checkpoint_envelope(
    *,
    config: BootstrapConfigV1,
    runtime: RuntimeIdentityInputs,
    technical_wallet: WalletRefV1,
    government_wallet: WalletRefV1,
    material: _ProvisioningMaterial,
    blocks: tuple[BlockRefV1, ...],
    decoded: dict[str, object],
    input_txid: str,
    input_vout: int,
    fee_sats: int,
    confirmation: BlockRefV1,
    utxos: tuple[UtxoEvidenceV1, ...],
    supply: SupplyCheckpointV1,
    journal_terminal_hash: str,
) -> BootstrapManifestEnvelopeV1:
    transaction = _transaction_from_decoded(
        decoded,
        input_txid=input_txid,
        input_vout=input_vout,
        fee_sats=fee_sats,
        confirmation_block_hash=confirmation.block_hash,
    )
    content = BootstrapManifestContentV1(
        schema_version="bootstrap-manifest-content-v1",
        scenario_id=config.scenario_id,
        bootstrap_id=bootstrap_id(config),
        bootstrap_policy_id=config.bootstrap_policy_id,
        geometry_id=config.geometry_id,
        actor_provisioning_policy_id=config.actor_provisioning_policy_id,
        provisioning_secret_boundary_policy_id=(
            config.provisioning_secret_boundary_policy_id
        ),
        actor_output_classification=config.actor_output_classification,
        economic_output_ordering_policy_id=(
            config.economic_output_ordering_policy_id
        ),
        fee_policy_id=config.fee_policy_id,
        key_derivation_policy_id="hmac_sha256_rejection_secp256k1_v1",
        wallet_name_policy_id="deterministic_wallet_name_v1",
        journal_policy_id="hash_chained_bootstrap_journal_v1",
        canonicalization_policy_id="canonical_json_ascii_sorted_v1",
        behavioral_measurement_start_height=103,
        behavioral_measurement_start_height_policy_id=(
            config.behavioral_measurement_start_height_policy_id
        ),
        bootstrap_history_visibility=config.bootstrap_history_visibility,
        bootstrap_transaction_classification=(
            config.bootstrap_transaction_classification
        ),
        bitcoin_core_release=config.bitcoin_core_release,
        bitcoin_core_version=config.bitcoin_core_version,
        bitcoin_core_subversion=config.bitcoin_core_subversion,
        bitcoin_core_image_digest=config.bitcoin_core_image_digest,
        bitcoin_core_archive_sha256=config.bitcoin_core_archive_sha256,
        bitcoin_core_base_digest=config.bitcoin_core_base_digest,
        gateway_python_version=config.gateway_python_version,
        python_base=runtime.python_base,
        gateway_image_digest=runtime.gateway_image_digest,
        source_identity=runtime.source_identity,
        chain="regtest",
        genesis_hash=config.regtest_genesis_hash,
        final_height=102,
        best_block_hash=confirmation.block_hash,
        final_mock_time=1767286800,
        blocks=blocks,
        technical_wallet_public_fingerprint=technical_wallet.public_fingerprint,
        government_wallet_public_fingerprint=government_wallet.public_fingerprint,
        technical_mining_destination=material.technical_mining.address_ref,
        technical_change_destination=material.technical_change.address_ref,
        government_destination=material.government_receive.address_ref,
        distribution=transaction,
        actor_outputs=material.actor_outputs,
        utxos=utxos,
        supply=supply,
        bootstrap_config_sha256=bootstrap_config_sha256(config),
        compose_sha256=runtime.compose_sha256,
        bitcoin_config_sha256=runtime.bitcoin_config_sha256,
        phase2_evidence_sha256=runtime.phase2_evidence_sha256,
        gateway_requirements_sha256=runtime.gateway_requirements_sha256,
        journal_terminal_hash=journal_terminal_hash,
    )
    return create_manifest_envelope(content)


def _verify_terminal_journal(
    *,
    store: BootstrapStateStore,
    authority: BootstrapAuthority,
    config: BootstrapConfigV1,
    material: _ProvisioningMaterial,
    blocks: tuple[BlockRefV1, ...],
    transaction: BootstrapTransactionV1,
) -> str:
    expected: list[
        tuple[
            str,
            BootstrapStateV1,
            BootstrapStateV1,
            dict[str, str | int | bool],
        ]
    ] = [
        (
            "accept_provisioning_root",
            BootstrapStateV1.EMPTY,
            BootstrapStateV1.ROOT_READY,
            {"root_boundary_verified": True, "root_length_bytes": 32},
        ),
        (
            "ensure_admin_wallets",
            BootstrapStateV1.ROOT_READY,
            BootstrapStateV1.ADMIN_WALLETS_READY,
            {
                "administrative_wallet_count": 2,
                "encrypted_wallet_count": 2,
                "imported_public_slot_count": 3,
            },
        ),
        (
            "derive_actor_destinations",
            BootstrapStateV1.ADMIN_WALLETS_READY,
            BootstrapStateV1.ACTOR_DESTINATIONS_READY,
            {
                "destination_count": 60,
                "destination_set_fingerprint": material.destination_set_fingerprint,
                "unique_destination_count": 60,
            },
        ),
    ]
    for block in blocks[:101]:
        prior = (
            BootstrapStateV1.ACTOR_DESTINATIONS_READY
            if block.height == 1
            else BootstrapStateV1.MATURITY_IN_PROGRESS
        )
        current = (
            BootstrapStateV1.MATURITY_COMPLETE
            if block.height == 101
            else BootstrapStateV1.MATURITY_IN_PROGRESS
        )
        expected.append(
            (
                "generate_bootstrap_block",
                prior,
                current,
                {
                    "block_height": block.height,
                    "block_hash": block.block_hash,
                    "block_time": block.block_time,
                    "transaction_count": block.transaction_count,
                },
            )
        )
    expected.extend(
        (
            (
                "broadcast_bootstrap_transaction",
                BootstrapStateV1.MATURITY_COMPLETE,
                BootstrapStateV1.DISTRIBUTION_IN_MEMPOOL,
                {
                    "txid": transaction.txid,
                    "input_count": 1,
                    "output_count": 62,
                    "economic_sats": config.economic_supply_sats,
                    "fee_sats": transaction.fee_sats,
                },
            ),
            (
                "generate_bootstrap_block",
                BootstrapStateV1.DISTRIBUTION_IN_MEMPOOL,
                BootstrapStateV1.CONFIRMED,
                {
                    "block_height": 102,
                    "block_hash": blocks[-1].block_hash,
                    "block_time": blocks[-1].block_time,
                    "transaction_count": 2,
                    "confirmation_count": 1,
                },
            ),
            (
                "seal_bootstrap_checkpoint",
                BootstrapStateV1.CONFIRMED,
                BootstrapStateV1.SEALED,
                {
                    "final_height": 102,
                    "measurement_start_height": 103,
                    "economic_supply_sats": 150_000_000,
                    "checkpoint_ready": True,
                },
            ),
        )
    )
    journal = store.journal()
    if len(journal) != len(expected):
        raise GatewayError("recovery_ambiguous")
    for sequence, (entry, contract) in enumerate(zip(journal, expected, strict=True)):
        operation_name, prior, current, evidence = contract
        operation_id = authority.context(operation_name, sequence, prior).operation_id
        if (
            entry.operation_id != operation_id
            or entry.operation_name != operation_name
            or entry.prior_state != prior
            or entry.current_state != current
            or entry.public_evidence != evidence
        ):
            raise GatewayError("recovery_ambiguous")
    return journal[-1].current_hash


def _reconstruct_sealed_checkpoint(
    *,
    client: CoreRpcClient,
    store: BootstrapStateStore,
    authority: BootstrapAuthority,
    config: BootstrapConfigV1,
    material: _ProvisioningMaterial,
    runtime: RuntimeIdentityInputs,
) -> BootstrapManifestEnvelopeV1:
    if store.current_state() != BootstrapStateV1.SEALED:
        raise GatewayError("recovery_ambiguous")
    readiness = read_core_readiness(client)
    if readiness.height != 102 or readiness.mempool_size != 0:
        raise GatewayError("manifest_chain_mismatch")
    technical_wallet, government_wallet = ensure_admin_wallets(
        client,
        config,
        material,
        allow_create=False,
    )
    maturity_blocks = tuple(
        _block_ref(
            client,
            config,
            height,
            material.technical_mining.address_ref.address,
        )
        for height in range(1, 102)
    )
    input_txid, input_vout = _mature_coinbase(
        client,
        maturity_blocks[0],
        material.technical_mining.address_ref.script_pub_key,
        require_unspent=False,
    )
    raw = store.read_raw_transaction()
    decoded = client.decode_raw_transaction(raw)
    outputs = decoded.get("vout")
    if not isinstance(outputs, list):
        raise GatewayError("bootstrap_structure_mismatch")
    fee_sats = 5_000_000_000 - sum(
        btc_to_sats(output.get("value"))
        for output in outputs
        if isinstance(output, dict)
    )
    vsize = decoded.get("vsize")
    if not isinstance(vsize, int) or fee_sats != vsize:
        raise GatewayError("bootstrap_structure_mismatch")
    _verify_decoded_transaction(
        decoded,
        input_txid=input_txid,
        input_vout=input_vout,
        ordered_outputs=_ordered_distribution_outputs(config, material, fee_sats),
    )
    transaction_id = decoded.get("txid")
    if not isinstance(transaction_id, str):
        raise GatewayError("bootstrap_structure_mismatch")
    confirmation = _block_ref(
        client,
        config,
        102,
        material.technical_mining.address_ref.address,
        transaction_id,
    )
    blocks = (*maturity_blocks, confirmation)
    utxos = _verify_expected_utxos(
        client,
        config,
        material,
        transaction_id,
        fee_sats,
    )
    supply = verify_supply(client, config, fee_sats)
    transaction = _transaction_from_decoded(
        decoded,
        input_txid=input_txid,
        input_vout=input_vout,
        fee_sats=fee_sats,
        confirmation_block_hash=confirmation.block_hash,
    )
    terminal = _verify_terminal_journal(
        store=store,
        authority=authority,
        config=config,
        material=material,
        blocks=blocks,
        transaction=transaction,
    )
    envelope = _create_checkpoint_envelope(
        config=config,
        runtime=runtime,
        technical_wallet=technical_wallet,
        government_wallet=government_wallet,
        material=material,
        blocks=blocks,
        decoded=decoded,
        input_txid=input_txid,
        input_vout=input_vout,
        fee_sats=fee_sats,
        confirmation=confirmation,
        utxos=utxos,
        supply=supply,
        journal_terminal_hash=terminal,
    )
    return verify_sealed_checkpoint(client, store, envelope)


def recover_bootstrap_manifest(
    *,
    client: CoreRpcClient,
    store: BootstrapStateStore,
    authority: BootstrapAuthority,
    config: BootstrapConfigV1,
    provisioning_root: bytes,
    runtime: RuntimeIdentityInputs,
) -> BootstrapManifestEnvelopeV1:
    bid = bootstrap_id(config)
    require_authority(authority, bid)
    if len(provisioning_root) != 32:
        raise GatewayError("provisioning_secret_invalid")
    if store.current_state() != BootstrapStateV1.SEALED:
        raise GatewayError("recovery_ambiguous")
    existing: BootstrapManifestEnvelopeV1 | None
    try:
        existing = store.read_manifest()
    except GatewayError as error:
        if error.code == "manifest_invalid":
            store.quarantine_invalid_manifest()
            raise
        if error.code != "manifest_missing":
            raise
        existing = None
    material = derive_provisioning_material(client, config, provisioning_root)
    try:
        reconstructed = _reconstruct_sealed_checkpoint(
            client=client,
            store=store,
            authority=authority,
            config=config,
            material=material,
            runtime=runtime,
        )
        if existing is not None:
            if existing != reconstructed:
                raise GatewayError("manifest_chain_mismatch")
            return reconstructed
        _sync_audit(store, config, bid)
        store.write_manifest(reconstructed)
        if store.read_manifest() != reconstructed:
            raise GatewayError("manifest_invalid")
        return reconstructed
    finally:
        material.clear()


def run_bootstrap(
    *,
    client: CoreRpcClient,
    store: BootstrapStateStore,
    authority: BootstrapAuthority,
    config: BootstrapConfigV1,
    provisioning_root: bytes,
    runtime: RuntimeIdentityInputs,
) -> BootstrapManifestEnvelopeV1:
    bid = bootstrap_id(config)
    require_authority(authority, bid)
    if len(provisioning_root) != 32:
        raise GatewayError("provisioning_secret_invalid")
    if store.current_state() == BootstrapStateV1.SEALED:
        envelope = verify_sealed_checkpoint(client, store, store.read_manifest())
        material = derive_provisioning_material(
            client,
            config,
            provisioning_root,
        )
        try:
            reconstructed = _reconstruct_sealed_checkpoint(
                client=client,
                store=store,
                authority=authority,
                config=config,
                material=material,
                runtime=runtime,
            )
            if envelope != reconstructed:
                raise GatewayError("provisioning_secret_invalid")
            return envelope
        finally:
            material.clear()
    if store.current_state() == BootstrapStateV1.FAILED_CLOSED:
        raise GatewayError("recovery_ambiguous")
    material: _ProvisioningMaterial | None = None
    try:
        if store.current_state() == BootstrapStateV1.EMPTY:
            expected_names = {
                wallet_endpoint(config.scenario_id, "technical_mining_v1").internal_name,
                wallet_endpoint(config.scenario_id, "government_treasury_v1").internal_name,
            }
            existing = set(client.list_wallet_dir())
            verify_phase2_baseline(
                client,
                config,
                allow_expected_wallets=bool(existing and existing <= expected_names),
            )
            _transition(
                store,
                authority,
                config,
                operation_name="accept_provisioning_root",
                expected=BootstrapStateV1.EMPTY,
                current=BootstrapStateV1.ROOT_READY,
                evidence={"root_boundary_verified": True, "root_length_bytes": 32},
            )
        material = derive_provisioning_material(client, config, provisioning_root)
        state = store.current_state()
        if state == BootstrapStateV1.ROOT_READY:
            technical_wallet, government_wallet = ensure_admin_wallets(
                client, config, material
            )
            _transition(
                store,
                authority,
                config,
                operation_name="ensure_admin_wallets",
                expected=BootstrapStateV1.ROOT_READY,
                current=BootstrapStateV1.ADMIN_WALLETS_READY,
                evidence={
                    "administrative_wallet_count": 2,
                    "encrypted_wallet_count": 2,
                    "imported_public_slot_count": 3,
                },
            )
        else:
            technical_wallet, government_wallet = ensure_admin_wallets(
                client, config, material
            )
        state = store.current_state()
        if state == BootstrapStateV1.ADMIN_WALLETS_READY:
            _transition(
                store,
                authority,
                config,
                operation_name="derive_actor_destinations",
                expected=BootstrapStateV1.ADMIN_WALLETS_READY,
                current=BootstrapStateV1.ACTOR_DESTINATIONS_READY,
                evidence={
                    "destination_count": 60,
                    "destination_set_fingerprint": material.destination_set_fingerprint,
                    "unique_destination_count": 60,
                },
            )
        journal_actor = [
            entry
            for entry in store.journal()
            if entry.operation_name == "derive_actor_destinations"
        ]
        if (
            len(journal_actor) != 1
            or journal_actor[0].public_evidence.get("destination_set_fingerprint")
            != material.destination_set_fingerprint
        ):
            raise GatewayError("provisioning_secret_invalid")
        maturity_blocks = mine_maturity_sequence(
            client,
            store,
            authority,
            config,
            material.technical_mining.address_ref.address,
        )
        post_maturity_height = client.get_block_count()
        if post_maturity_height not in {101, 102}:
            raise GatewayError("maturity_sequence_mismatch")
        readiness = _wait_for_txindex(
            client,
            expected_height=post_maturity_height,
            height_error="maturity_sequence_mismatch",
        )
        input_txid, input_vout = _mature_coinbase(
            client,
            maturity_blocks[0],
            material.technical_mining.address_ref.script_pub_key,
            require_unspent=(
                readiness.height == 101 and readiness.mempool_size == 0
            ),
        )
        _raw, decoded, fee_sats = _broadcast_or_recover(
            client,
            store,
            authority,
            config,
            material,
            input_txid=input_txid,
            input_vout=input_vout,
        )
        transaction_id = decoded.get("txid")
        if not isinstance(transaction_id, str):
            raise GatewayError("bootstrap_structure_mismatch")
        confirmation = _confirm_distribution(
            client,
            store,
            authority,
            config,
            material,
            transaction_id,
        )
        all_blocks = (
            *maturity_blocks,
            confirmation,
        )
        utxos = _verify_expected_utxos(
            client,
            config,
            material,
            transaction_id,
            fee_sats,
        )
        supply = verify_supply(client, config, fee_sats)
        readiness = _wait_for_txindex(
            client,
            expected_height=102,
            height_error="confirmation_mismatch",
        )
        if (
            readiness.mempool_size != 0
            or store.current_state() != BootstrapStateV1.CONFIRMED
        ):
            raise GatewayError("confirmation_mismatch")
        _transition(
            store,
            authority,
            config,
            operation_name="seal_bootstrap_checkpoint",
            expected=BootstrapStateV1.CONFIRMED,
            current=BootstrapStateV1.SEALED,
            evidence={
                "final_height": 102,
                "measurement_start_height": 103,
                "economic_supply_sats": 150_000_000,
                "checkpoint_ready": True,
            },
        )
        terminal = store.journal()[-1].current_hash
        envelope = _create_checkpoint_envelope(
            config=config,
            runtime=runtime,
            technical_wallet=technical_wallet,
            government_wallet=government_wallet,
            material=material,
            blocks=all_blocks,
            decoded=decoded,
            input_txid=input_txid,
            input_vout=input_vout,
            fee_sats=fee_sats,
            confirmation=confirmation,
            utxos=utxos,
            supply=supply,
            journal_terminal_hash=terminal,
        )
        _verify_terminal_journal(
            store=store,
            authority=authority,
            config=config,
            material=material,
            blocks=all_blocks,
            transaction=envelope.manifest.distribution,
        )
        store.write_manifest(envelope)
        return verify_sealed_checkpoint(client, store, envelope)
    except GatewayError:
        raise
    finally:
        if material is not None:
            material.clear()


def runtime_python_is_exact() -> bool:
    return platform.python_version() == "3.12.13"


def file_sha256(path: Path) -> str:
    try:
        raw = path.read_bytes()
    except OSError:
        raise GatewayError("core_protocol_invalid") from None
    return "sha256:" + hashlib.sha256(raw).hexdigest()


__all__ = [
    "RuntimeIdentityInputs",
    "construct_distribution_transaction",
    "derive_provisioning_material",
    "ensure_admin_wallets",
    "file_sha256",
    "mine_maturity_sequence",
    "read_core_readiness",
    "recover_bootstrap_manifest",
    "restart_mock_time_target",
    "run_bootstrap",
    "runtime_python_is_exact",
    "verify_phase2_baseline",
    "verify_sealed_checkpoint",
    "verify_supply",
]
