"""Chain-neutral Phase 4 actor-wallet adoption and private artifact publication."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import stat
from pathlib import Path
from typing import Mapping

from pydantic import ValidationError

from bitcoin_village.bitcoin_gateway.bootstrap import (
    RuntimeIdentityInputs,
    read_core_readiness,
    verify_sealed_checkpoint,
)
from bitcoin_village.bitcoin_gateway.core_rpc import (
    CoreRpcClient,
    _actor_wallet_endpoint_from_record,
    btc_to_sats,
    wallet_endpoint,
)
from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.keys import (
    actor_address_handle,
    actor_capability_fingerprint,
    actor_capability_secret,
    actor_capability_token,
    actor_core_wallet_name,
    actor_wallet_handle,
    actor_wallet_passphrase,
    actor_wallet_root,
    compressed_public_key,
    compressed_testnet_wif,
    derive_private_scalar,
    domain_roots,
    fingerprint_text,
    phase04_canonical_json,
    phase04_descriptor_set_fingerprint,
)
from bitcoin_village.bitcoin_gateway.schemas import (
    BootstrapManifestEnvelopeV1,
    CANONICAL_ACTORS,
    SPLIT_LABELS,
)
from bitcoin_village.bitcoin_gateway.state import BootstrapStateStore
from bitcoin_village.bitcoin_gateway.wallet_repository import (
    ActorWalletRepository,
    PHASE04_ADOPTION_MANIFEST,
    PHASE04_ADOPTION_MANIFEST_TEMPORARY,
    PHASE04_CAPABILITY_BUNDLE,
    PHASE04_CAPABILITY_BUNDLE_TEMPORARY,
)
from bitcoin_village.bitcoin_gateway.wallet_schemas import (
    ActorAddressRecordV1,
    ActorCapabilityBundleEntryV1,
    ActorCapabilityBundleV1,
    ActorCapabilityRecordV1,
    ActorWalletAdoptionManifestEnvelopeV1,
    ActorWalletAdoptionManifestV1,
    ActorWalletAdoptionStateV1,
    ActorWalletConfigV1,
    ActorWalletRecordV1,
)
from bitcoin_village.bitcoin_gateway.actor_wallets import (
    ActorWalletService,
    actor_wallet_config_sha256,
)


def _private_file_bytes(path: Path, maximum: int) -> bytes:
    try:
        metadata = os.lstat(path)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or metadata.st_uid != os.geteuid()
            or stat.S_IMODE(metadata.st_mode) != 0o600
            or metadata.st_nlink != 1
            or not 0 < metadata.st_size <= maximum
        ):
            raise GatewayError("actor_adoption_invalid")
        return path.read_bytes()
    except FileNotFoundError:
        raise
    except GatewayError:
        raise
    except OSError:
        raise GatewayError("actor_adoption_invalid") from None


def _require_private_parent(path: Path) -> None:
    try:
        metadata = os.lstat(path.parent)
    except OSError:
        raise GatewayError("actor_adoption_invalid") from None
    if (
        not stat.S_ISDIR(metadata.st_mode)
        or stat.S_ISLNK(metadata.st_mode)
        or metadata.st_uid != os.geteuid()
        or stat.S_IMODE(metadata.st_mode) != 0o700
    ):
        raise GatewayError("actor_adoption_invalid")


def _atomic_private_publish(
    final: Path,
    temporary: Path,
    payload: bytes,
) -> None:
    if temporary.parent != final.parent:
        raise GatewayError("actor_adoption_invalid")
    _require_private_parent(final)
    if os.path.lexists(temporary):
        raise GatewayError("actor_adoption_invalid")
    if os.path.lexists(final):
        existing = _private_file_bytes(final, max(len(payload), 1))
        if not hmac.compare_digest(existing, payload):
            raise GatewayError("actor_adoption_invalid")
        return
    try:
        descriptor = os.open(
            temporary,
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | getattr(os, "O_CLOEXEC", 0),
            0o600,
        )
        try:
            with os.fdopen(descriptor, "wb", closefd=False) as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(descriptor)
        metadata = os.lstat(temporary)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or metadata.st_uid != os.geteuid()
            or stat.S_IMODE(metadata.st_mode) != 0o600
            or metadata.st_nlink != 1
        ):
            raise GatewayError("actor_adoption_invalid")
        os.replace(temporary, final)
        directory = os.open(final.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except GatewayError:
        raise
    except OSError:
        raise GatewayError("actor_adoption_invalid") from None


def _bootstrap_descriptor(
    client: CoreRpcClient,
    actor_root: bytes,
    split_label: str,
) -> tuple[str, str, str, str]:
    scalar = bytearray(derive_private_scalar(actor_root, split_label, 0))
    wif = ""
    private_descriptor = ""
    try:
        public_key = compressed_public_key(bytes(scalar))
        wif = compressed_testnet_wif(bytes(scalar))
        public_info = client.get_descriptor_info(f"wpkh({public_key})")
        private_info = client.get_descriptor_info(f"wpkh({wif})")
        public_descriptor = public_info.get("descriptor")
        checksum = private_info.get("checksum")
        if (
            not isinstance(public_descriptor, str)
            or not public_descriptor.startswith("wpkh(")
            or wif in public_descriptor
            or not isinstance(checksum, str)
            or len(checksum) != 8
        ):
            raise GatewayError("descriptor_rejected")
        private_descriptor = f"wpkh({wif})#{checksum}"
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
            or not script.startswith("0014")
            or len(script) != 44
        ):
            raise GatewayError("address_type_rejected")
        return public_descriptor, private_descriptor, address, script
    finally:
        for position in range(len(scalar)):
            scalar[position] = 0
        scalar.clear()
        wif = ""
        private_descriptor = ""


def _wallet_is_exact(
    client: CoreRpcClient,
    wallet: ActorWalletRecordV1,
) -> bool:
    endpoint = _actor_wallet_endpoint_from_record(wallet)
    info = client.get_wallet_info(endpoint)
    return (
        info.get("private_keys_enabled") is True
        and info.get("descriptors") is True
        and info.get("unlocked_until", 0) == 0
        and info.get("walletname") == wallet.core_wallet_name
    )


def _capability_bundle_bytes(bundle: ActorCapabilityBundleV1) -> bytes:
    value = {
        "schema_version": bundle.schema_version,
        "scenario_id": bundle.scenario_id,
        "capability_policy_id": bundle.capability_policy_id,
        "actors": [
            {
                "actor_identifier": entry.actor_identifier,
                "capability_token": entry.capability_token.get_secret_value(),
            }
            for entry in bundle.actors
        ],
    }
    return phase04_canonical_json(value) + b"\n"


def _runtime_metadata(
    *,
    phase3_manifest_hash: str,
    approved_plan_sha256: str,
    config: ActorWalletConfigV1,
    runtime: RuntimeIdentityInputs,
) -> dict[str, object]:
    return {
        "scenario_id": config.scenario_id,
        "phase3_manifest_hash": phase3_manifest_hash,
        "approved_plan_sha256": approved_plan_sha256,
        "implementation_base_commit": runtime.source_identity.implementation_base_commit,
        "source_tree_oid": runtime.source_identity.source_tree_oid,
        "source_inventory_sha256": (
            runtime.source_identity.source_inventory_sha256
        ),
        "config_sha256": actor_wallet_config_sha256(config),
        "gateway_image_digest": runtime.gateway_image_digest,
        "python_version": "3.12.13",
        "core_version": "30.3",
        "actor_wallet_policy_id": config.actor_wallet_policy_id,
        "capability_policy_id": config.capability_policy_id,
        "wallet_domain_policy_id": config.wallet_domain_policy_id,
        "address_policy_id": config.address_policy_id,
        "identifier_policy_id": config.identifier_policy_id,
        "private_path_policy_id": config.private_path_policy_id,
        "reservation_policy_id": config.reservation_policy_id,
        "wallet_snapshot_policy_id": config.wallet_snapshot_policy_id,
        "balance_policy_id": config.balance_policy_id,
        "utxo_ordering_policy_id": config.utxo_ordering_policy_id,
        "history_ordering_policy_id": config.history_ordering_policy_id,
    }


def _verify_phase3_preconditions(
    client: CoreRpcClient,
    store: BootstrapStateStore,
) -> tuple[BootstrapManifestEnvelopeV1, bytes, dict[str, object]]:
    envelope = verify_sealed_checkpoint(client, store, store.read_manifest())
    manifest_path = store.root / store.MANIFEST
    before_bytes = _private_file_bytes(manifest_path, 16 * 1024 * 1024)
    readiness = read_core_readiness(client)
    administrative_names = {
        wallet_endpoint(
            envelope.manifest.scenario_id,
            "technical_mining_v1",
        ).internal_name,
        wallet_endpoint(
            envelope.manifest.scenario_id,
            "government_treasury_v1",
        ).internal_name,
    }
    loaded_wallets = set(client.list_wallets())
    directory_wallets = set(client.list_wallet_dir())
    possible_prefix = loaded_wallets - administrative_names
    if (
        readiness.height != 102
        or readiness.mempool_size != 0
        or client.get_block_hash(102) != envelope.manifest.best_block_hash
        or not administrative_names <= loaded_wallets
        or loaded_wallets != directory_wallets
        or len(possible_prefix) > 60
        or any(
            re.fullmatch(r"p4w_[0-9a-f]{32}", name) is None
            for name in possible_prefix
        )
    ):
        raise GatewayError("actor_adoption_invalid")
    return (
        envelope,
        before_bytes,
        {
            "height": readiness.height,
            "best_block_hash": readiness.best_block_hash,
            "mempool_size": readiness.mempool_size,
            "distribution_txid": envelope.manifest.distribution.txid,
            "distribution_fee_sats": envelope.manifest.distribution.fee_sats,
            "actor_sats": envelope.manifest.supply.actor_economic_sats,
        },
    )


def _verify_existing_actor_wallets(
    *,
    client: CoreRpcClient,
    repository: ActorWalletRepository,
    manifest: BootstrapManifestEnvelopeV1,
    state: ActorWalletAdoptionStateV1,
    expected_default_names: tuple[str, ...],
) -> None:
    administrative_names = {
        wallet_endpoint(
            manifest.manifest.scenario_id,
            "technical_mining_v1",
        ).internal_name,
        wallet_endpoint(
            manifest.manifest.scenario_id,
            "government_treasury_v1",
        ).internal_name,
    }
    loaded_values = client.list_wallets()
    directory_values = client.list_wallet_dir()
    loaded = set(loaded_values)
    directory = set(directory_values)
    actor_names = loaded - administrative_names
    registered = repository.all_wallets()
    registered_names = {wallet.core_wallet_name for wallet in registered}
    if (
        len(loaded_values) != len(loaded)
        or len(directory_values) != len(directory)
        or loaded != directory
        or not administrative_names <= loaded
    ):
        raise GatewayError("actor_adoption_invalid")
    if state is ActorWalletAdoptionStateV1.ADOPTED:
        if actor_names != registered_names:
            raise GatewayError("actor_adoption_invalid")
        return
    if state is ActorWalletAdoptionStateV1.NOT_ADOPTED and (
        registered or actor_names
    ):
        raise GatewayError("actor_adoption_invalid")
    if any(wallet.wallet_ordinal != 0 for wallet in registered):
        raise GatewayError("actor_adoption_invalid")
    registered_count = len(registered)
    if (
        registered_count > 15
        or tuple(wallet.actor_ordinal for wallet in registered)
        != tuple(range(registered_count))
        or registered_names
        != set(expected_default_names[:registered_count])
        or actor_names
        not in (
            set(expected_default_names[:registered_count]),
            set(expected_default_names[: registered_count + 1]),
        )
    ):
        raise GatewayError("actor_adoption_invalid")


def _adopt_one_actor(
    *,
    client: CoreRpcClient,
    repository: ActorWalletRepository,
    manifest: BootstrapManifestEnvelopeV1,
    actor_ordinal: int,
    actor_identifier: str,
    actor_root: bytes,
    capability_secret: bytes,
) -> None:
    root = bytearray(actor_wallet_root(capability_secret, 0))
    passphrase = actor_wallet_passphrase(bytes(root))
    private_descriptors: list[str] = []
    try:
        actor_outputs = tuple(
            sorted(
                (
                    output
                    for output in manifest.manifest.actor_outputs
                    if output.actor_identifier == actor_identifier
                ),
                key=lambda output: output.logical_slot_index,
            )
        )
        if (
            len(actor_outputs) != 4
            or tuple(output.split_label for output in actor_outputs) != SPLIT_LABELS
        ):
            raise GatewayError("actor_adoption_invalid")
        address_pairs: list[tuple[ActorAddressRecordV1, str]] = []
        outpoints: list[dict[str, object]] = []
        descriptor_records: list[dict[str, object]] = []
        for split_index, (split_label, output) in enumerate(
            zip(SPLIT_LABELS, actor_outputs, strict=True)
        ):
            (
                public_descriptor,
                private_descriptor,
                address,
                script,
            ) = _bootstrap_descriptor(client, actor_root, split_label)
            private_descriptors.append(private_descriptor)
            if (
                fingerprint_text(public_descriptor)
                != output.public_descriptor_fingerprint
                or address != output.address
                or script != output.script_pub_key
            ):
                raise GatewayError("actor_adoption_invalid")
            address_handle = actor_address_handle(
                bytes(root),
                "bootstrap",
                split_index,
            )
            address_pairs.append(
                (
                    ActorAddressRecordV1(
                        actor_ordinal=actor_ordinal,
                        wallet_ordinal=0,
                        source="bootstrap",
                        branch="bootstrap",
                        address_index=split_index,
                        address_handle=address_handle,
                        address=address,
                        script_pubkey_hex=script,
                        receive_count=1,
                        spend_count=0,
                        first_block_height=102,
                        last_block_height=102,
                        creation_operation_id=None,
                    ),
                    public_descriptor,
                )
            )
            descriptor_records.append(
                {
                    "kind": "bootstrap",
                    "branch": "bootstrap",
                    "index": split_index,
                    "public_descriptor": public_descriptor,
                }
            )
            outpoints.append(
                {
                    "address_handle": address_handle,
                    "txid": manifest.manifest.distribution.txid,
                    "vout": output.physical_vout,
                    "value_sats": output.value_sats,
                    "script_pubkey_hex": script,
                    "logical_slot": output.logical_slot_index,
                }
            )
        wallet = ActorWalletRecordV1(
            actor_ordinal=actor_ordinal,
            actor_identifier=actor_identifier,
            wallet_ordinal=0,
            wallet_handle=actor_wallet_handle(capability_secret, 0),
            core_wallet_name=actor_core_wallet_name(capability_secret, 0),
            status="ACTIVE",
            descriptor_set_fingerprint=phase04_descriptor_set_fingerprint(
                descriptor_records
            ),
        )
        endpoint = _actor_wallet_endpoint_from_record(wallet)
        loaded = set(client.list_wallets())
        directory = set(client.list_wallet_dir())
        if wallet.core_wallet_name not in directory:
            result = client.create_wallet(endpoint, passphrase)
            if result.get("name") != wallet.core_wallet_name:
                raise GatewayError("wallet_state_mismatch")
        elif wallet.core_wallet_name not in loaded:
            result = client.load_wallet(endpoint)
            if result.get("name") != wallet.core_wallet_name:
                raise GatewayError("wallet_state_mismatch")
        if not _wallet_is_exact(client, wallet):
            raise GatewayError("wallet_state_mismatch")
        listed = client.list_descriptors(endpoint)
        existing = listed.get("descriptors")
        if not isinstance(existing, list):
            raise GatewayError("core_protocol_invalid")
        existing_public = {
            item.get("desc")
            for item in existing
            if isinstance(item, dict) and isinstance(item.get("desc"), str)
        }
        expected_public = {item[1] for item in address_pairs}
        if (
            len(existing_public) != len(existing)
            or not existing_public <= expected_public
        ):
            raise GatewayError("wallet_state_mismatch")
        missing_private = [
            private_descriptor
            for (_record, public_descriptor), private_descriptor in zip(
                address_pairs, private_descriptors, strict=True
            )
            if public_descriptor not in existing_public
        ]
        if missing_private:
            client.unlock_wallet(endpoint, passphrase, 5)
            try:
                imported = client.import_descriptors(
                    endpoint,
                    [
                        {
                            "desc": descriptor,
                            "timestamp": 0,
                            "active": False,
                            "internal": False,
                        }
                        for descriptor in missing_private
                    ],
                )
                if len(imported) != len(missing_private) or any(
                    item.get("success") is not True for item in imported
                ):
                    raise GatewayError("descriptor_rejected")
            finally:
                client.lock_wallet(endpoint)
        listed_after = client.list_descriptors(endpoint).get("descriptors")
        if (
            not isinstance(listed_after, list)
            or {
                item.get("desc")
                for item in listed_after
                if isinstance(item, dict)
                and isinstance(item.get("desc"), str)
            }
            != expected_public
            or len(listed_after) != 4
        ):
            raise GatewayError("wallet_state_mismatch")
        # Core 30.3 requires an encrypted wallet to be unlocked while rescanning,
        # even when only fixed public descriptor data is needed. Keep this second
        # unlock bounded independently from descriptor import and always relock.
        client.unlock_wallet(endpoint, passphrase, 5)
        try:
            # Repeating the bounded rescan is chain-neutral and closes the recovery
            # ambiguity where descriptor import completed but the first rescan did not.
            rescan = client.rescan_blockchain(endpoint)
        finally:
            client.lock_wallet(endpoint)
        if rescan.get("start_height") != 0 or rescan.get("stop_height") != 102:
            raise GatewayError("wallet_state_mismatch")
        if not _wallet_is_exact(client, wallet):
            raise GatewayError("wallet_state_mismatch")
        observed = {
            (str(item.get("txid")), int(item.get("vout")), btc_to_sats(item.get("amount")))
            for item in client.list_unspent(
                endpoint,
                minimum_confirmations=0,
                addresses=[],
                include_unsafe=True,
            )
        }
        expected = {
            (
                str(item["txid"]),
                int(item["vout"]),
                int(item["value_sats"]),
            )
            for item in outpoints
        }
        if observed != expected or len(observed) != 4:
            raise GatewayError("utxo_mismatch")
        repository.adopt_actor(
            ActorCapabilityRecordV1(
                actor_ordinal=actor_ordinal,
                actor_identifier=actor_identifier,
                capability_fingerprint=actor_capability_fingerprint(
                    capability_secret
                ),
                adoption_status="ADOPTED",
            ),
            wallet,
            tuple(address_pairs),
            tuple(outpoints),
        )
    finally:
        for index in range(len(root)):
            root[index] = 0
        root.clear()
        for index in range(len(private_descriptors)):
            private_descriptors[index] = ""
        private_descriptors.clear()
        passphrase = ""


def _verify_private_ownership(
    client: CoreRpcClient,
    repository: ActorWalletRepository,
    manifest: BootstrapManifestEnvelopeV1,
) -> None:
    wallets = repository.all_wallets()
    default_wallets = tuple(
        wallet for wallet in wallets if wallet.wallet_ordinal == 0
    )
    if (
        not 15 <= len(wallets) <= 60
        or len(default_wallets) != 15
        or tuple(wallet.actor_ordinal for wallet in default_wallets)
        != tuple(range(15))
    ):
        raise GatewayError("actor_adoption_invalid")
    administrative_names = {
        wallet_endpoint(
            manifest.manifest.scenario_id, "technical_mining_v1"
        ).internal_name,
        wallet_endpoint(
            manifest.manifest.scenario_id, "government_treasury_v1"
        ).internal_name,
    }
    expected_names = administrative_names | {
        wallet.core_wallet_name for wallet in wallets
    }
    if (
        set(client.list_wallets()) != expected_names
        or set(client.list_wallet_dir()) != expected_names
    ):
        raise GatewayError("actor_adoption_invalid")
    endpoints = tuple(
        (
            wallet.actor_ordinal,
            wallet.wallet_ordinal,
            _actor_wallet_endpoint_from_record(wallet),
        )
        for wallet in wallets
    )
    administrative = (
        wallet_endpoint(manifest.manifest.scenario_id, "technical_mining_v1"),
        wallet_endpoint(manifest.manifest.scenario_id, "government_treasury_v1"),
    )
    for output in manifest.manifest.actor_outputs:
        owner = next(
            ordinal
            for ordinal, (identifier, _amount) in enumerate(CANONICAL_ACTORS)
            if identifier == output.actor_identifier
        )
        for actor_ordinal, wallet_ordinal, endpoint in endpoints:
            info = client.get_address_info(endpoint, output.address)
            if (info.get("ismine") is True) != (
                actor_ordinal == owner and wallet_ordinal == 0
            ):
                raise GatewayError("actor_adoption_invalid")
        for endpoint in administrative:
            if client.get_address_info(endpoint, output.address).get("ismine") is True:
                raise GatewayError("actor_adoption_invalid")


def create_actor_adoption_manifest(
    *,
    repository: ActorWalletRepository,
    config: ActorWalletConfigV1,
    runtime: RuntimeIdentityInputs,
    phase3_manifest_hash: str,
    approved_plan_sha256: str,
    best_block_hash: str,
) -> ActorWalletAdoptionManifestEnvelopeV1:
    counts = repository.aggregate_counts()
    manifest = ActorWalletAdoptionManifestV1(
        schema_version="actor-wallet-adoption-manifest-v1",
        **_runtime_metadata(
            phase3_manifest_hash=phase3_manifest_hash,
            approved_plan_sha256=approved_plan_sha256,
            config=config,
            runtime=runtime,
        ),
        repository_terminal_fingerprint=(
            repository.repository_terminal_fingerprint()
        ),
        actor_count=counts["actor_count"],
        wallet_count=counts["wallet_count"],
        bootstrap_outpoint_count=counts["bootstrap_outpoint_count"],
        actor_sats=counts["actor_sats"],
        final_height=102,
        best_block_hash=best_block_hash,
        mempool_size=0,
        chain_unchanged=True,
    )
    digest = "sha256:" + hashlib.sha256(
        phase04_canonical_json(manifest.model_dump(mode="json"))
    ).hexdigest()
    return ActorWalletAdoptionManifestEnvelopeV1(
        schema_version="actor-wallet-adoption-manifest-envelope-v1",
        manifest=manifest,
        manifest_hash=digest,
    )


def verify_actor_adoption_manifest(
    envelope: ActorWalletAdoptionManifestEnvelopeV1,
) -> ActorWalletAdoptionManifestEnvelopeV1:
    expected = "sha256:" + hashlib.sha256(
        phase04_canonical_json(envelope.manifest.model_dump(mode="json"))
    ).hexdigest()
    if not hmac.compare_digest(expected, envelope.manifest_hash):
        raise GatewayError("actor_adoption_invalid")
    return envelope


def read_actor_adoption_manifest(
    path: Path = PHASE04_ADOPTION_MANIFEST,
) -> ActorWalletAdoptionManifestEnvelopeV1:
    try:
        raw = _private_file_bytes(path, 1024 * 1024)
        return verify_actor_adoption_manifest(
            ActorWalletAdoptionManifestEnvelopeV1.model_validate_json(raw)
        )
    except FileNotFoundError:
        raise GatewayError("actor_adoption_required") from None
    except GatewayError:
        raise
    except (ValueError, ValidationError):
        raise GatewayError("actor_adoption_invalid") from None


def run_actor_adoption(
    *,
    client: CoreRpcClient,
    bootstrap_store: BootstrapStateStore,
    repository: ActorWalletRepository,
    config: ActorWalletConfigV1,
    provisioning_root: bytes,
    runtime: RuntimeIdentityInputs,
    approved_plan_sha256: str,
    capability_bundle_path: Path = PHASE04_CAPABILITY_BUNDLE,
    adoption_manifest_path: Path = PHASE04_ADOPTION_MANIFEST,
) -> dict[str, object]:
    if not isinstance(provisioning_root, bytes) or len(provisioning_root) != 32:
        raise GatewayError("provisioning_secret_invalid")
    if (
        len(approved_plan_sha256) != 71
        or not approved_plan_sha256.startswith("sha256:")
    ):
        raise GatewayError("actor_adoption_invalid")
    manifest, phase3_before, chain_before = _verify_phase3_preconditions(
        client, bootstrap_store
    )
    repository.initialize(
        _runtime_metadata(
            phase3_manifest_hash=manifest.manifest_hash,
            approved_plan_sha256=approved_plan_sha256,
            config=config,
            runtime=runtime,
        )
    )
    state = repository.adoption_state()
    if state not in {
        ActorWalletAdoptionStateV1.NOT_ADOPTED,
        ActorWalletAdoptionStateV1.ADOPTING,
        ActorWalletAdoptionStateV1.ADOPTED,
    }:
        raise GatewayError("adoption_state_conflict")
    actors = tuple(identifier for identifier, _amount in CANONICAL_ACTORS)
    _technical, _government, actor_roots, _ordering = domain_roots(
        provisioning_root,
        config.scenario_id,
        actors,
    )
    capability_entries: list[ActorCapabilityBundleEntryV1] = []
    capability_buffers: list[bytearray] = []
    try:
        for actor_ordinal, actor_identifier in enumerate(actors):
            capability = bytearray(
                actor_capability_secret(
                    actor_roots[actor_identifier],
                    config.scenario_id,
                )
            )
            capability_buffers.append(capability)
            capability_entries.append(
                ActorCapabilityBundleEntryV1(
                    actor_identifier=actor_identifier,
                    capability_token=actor_capability_token(bytes(capability)),
                )
            )
        expected_default_names = tuple(
            actor_core_wallet_name(bytes(capability), 0)
            for capability in capability_buffers
        )
        _verify_existing_actor_wallets(
            client=client,
            repository=repository,
            manifest=manifest,
            state=state,
            expected_default_names=expected_default_names,
        )
        if state is ActorWalletAdoptionStateV1.NOT_ADOPTED:
            repository.set_adoption_state(
                ActorWalletAdoptionStateV1.NOT_ADOPTED,
                ActorWalletAdoptionStateV1.ADOPTING,
            )
            state = ActorWalletAdoptionStateV1.ADOPTING
        if state is not ActorWalletAdoptionStateV1.ADOPTED:
            for actor_ordinal, actor_identifier in enumerate(actors):
                _adopt_one_actor(
                    client=client,
                    repository=repository,
                    manifest=manifest,
                    actor_ordinal=actor_ordinal,
                    actor_identifier=actor_identifier,
                    actor_root=actor_roots[actor_identifier],
                    capability_secret=bytes(
                        capability_buffers[actor_ordinal]
                    ),
                )
        fingerprints = tuple(
            actor_capability_fingerprint(bytes(value))
            for value in capability_buffers
        )
        if (
            len(fingerprints) != 15
            or len(set(fingerprints)) != 15
            or fingerprints != repository.list_capability_fingerprints()
        ):
            raise GatewayError("actor_adoption_invalid")
        if state is ActorWalletAdoptionStateV1.ADOPTED:
            ActorWalletService(client, repository, config).reconcile_runtime()
            repository.ensure_no_transitional_state()
        _verify_private_ownership(client, repository, manifest)
        counts = repository.aggregate_counts()
        if (
            counts["actor_count"] != 15
            or not 15 <= counts["wallet_count"] <= 60
            or counts["bootstrap_outpoint_count"] != 60
            or counts["actor_sats"] != 136_000_000
            or (
                state is not ActorWalletAdoptionStateV1.ADOPTED
                and counts["wallet_count"] != 15
            )
        ):
            raise GatewayError("actor_adoption_invalid")
        if state is not ActorWalletAdoptionStateV1.ADOPTED:
            repository.set_adoption_state(
                ActorWalletAdoptionStateV1.ADOPTING,
                ActorWalletAdoptionStateV1.ADOPTED,
            )
        bundle = ActorCapabilityBundleV1(
            schema_version="actor-capability-bundle-v1",
            scenario_id=config.scenario_id,
            capability_policy_id=config.capability_policy_id,
            actors=tuple(capability_entries),
        )
        bundle_temporary = capability_bundle_path.with_name(
            ".actor-capability-bundle-v1.json.phase04-new"
        )
        _atomic_private_publish(
            capability_bundle_path,
            bundle_temporary,
            _capability_bundle_bytes(bundle),
        )
        readiness_after = read_core_readiness(client)
        phase3_after = _private_file_bytes(
            bootstrap_store.root / bootstrap_store.MANIFEST,
            16 * 1024 * 1024,
        )
        verify_sealed_checkpoint(client, bootstrap_store, manifest)
        if (
            readiness_after.height != chain_before["height"]
            or readiness_after.best_block_hash != chain_before["best_block_hash"]
            or readiness_after.mempool_size != chain_before["mempool_size"]
            or phase3_after != phase3_before
            or manifest.manifest.distribution.txid
            != chain_before["distribution_txid"]
            or manifest.manifest.distribution.fee_sats
            != chain_before["distribution_fee_sats"]
            or manifest.manifest.supply.actor_economic_sats
            != chain_before["actor_sats"]
        ):
            raise GatewayError("manifest_chain_mismatch")
        if state is ActorWalletAdoptionStateV1.ADOPTED:
            try:
                adoption = read_actor_adoption_manifest(adoption_manifest_path)
            except GatewayError as error:
                if (
                    error.code != "actor_adoption_required"
                    or counts["wallet_count"] != 15
                    or repository.operation_count() != 0
                ):
                    raise
                adoption = create_actor_adoption_manifest(
                    repository=repository,
                    config=config,
                    runtime=runtime,
                    phase3_manifest_hash=manifest.manifest_hash,
                    approved_plan_sha256=approved_plan_sha256,
                    best_block_hash=readiness_after.best_block_hash,
                )
            expected_metadata = _runtime_metadata(
                phase3_manifest_hash=manifest.manifest_hash,
                approved_plan_sha256=approved_plan_sha256,
                config=config,
                runtime=runtime,
            )
            if (
                any(
                    getattr(adoption.manifest, name) != value
                    for name, value in expected_metadata.items()
                )
                or adoption.manifest.best_block_hash
                != readiness_after.best_block_hash
                or adoption.manifest.actor_count != 15
                or adoption.manifest.wallet_count != 15
                or adoption.manifest.bootstrap_outpoint_count != 60
                or adoption.manifest.actor_sats != 136_000_000
                or adoption.manifest.final_height != 102
                or adoption.manifest.mempool_size != 0
                or adoption.manifest.chain_unchanged is not True
            ):
                raise GatewayError("actor_adoption_invalid")
        else:
            adoption = create_actor_adoption_manifest(
                repository=repository,
                config=config,
                runtime=runtime,
                phase3_manifest_hash=manifest.manifest_hash,
                approved_plan_sha256=approved_plan_sha256,
                best_block_hash=readiness_after.best_block_hash,
            )
        manifest_temporary = adoption_manifest_path.with_name(
            ".actor-wallet-adoption-manifest-v1.json.phase04-new"
        )
        _atomic_private_publish(
            adoption_manifest_path,
            manifest_temporary,
            phase04_canonical_json(adoption.model_dump(mode="json")) + b"\n",
        )
        return {
            "schema_version": "phase04-actor-adoption-result-v1",
            "status": "adopted",
            "actor_wallet_policy_id": config.actor_wallet_policy_id,
            "capability_policy_id": config.capability_policy_id,
            "phase3_manifest_hash": manifest.manifest_hash,
            "actor_count": 15,
            "wallet_count": counts["wallet_count"],
            "bootstrap_outpoint_count": 60,
            "actor_sats": 136_000_000,
            "final_height": 102,
            "chain_unchanged": True,
        }
    finally:
        for value in capability_buffers:
            for index in range(len(value)):
                value[index] = 0
            value.clear()
        capability_buffers.clear()
        capability_entries.clear()


__all__ = [
    "create_actor_adoption_manifest",
    "read_actor_adoption_manifest",
    "run_actor_adoption",
    "verify_actor_adoption_manifest",
]
