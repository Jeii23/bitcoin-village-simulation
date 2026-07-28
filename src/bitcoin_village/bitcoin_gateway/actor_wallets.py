"""Neutral actor-wallet operations and stable Phase 4 wallet snapshots."""

from __future__ import annotations

import hashlib
import json
import re
import threading
from decimal import Decimal
from pathlib import Path
from typing import Mapping

from pydantic import ValidationError

from bitcoin_village.config import (
    ScenarioConfigError,
    _load_one_safe_yaml_document,
    _reject_credential_keys,
)
from bitcoin_village.bitcoin_gateway.actor_auth import (
    ActorAuthorizationContextV1,
    ActorAuthorizationScopeV1,
    ActorCapabilitySecretBuffer,
    require_actor_principal,
    require_owned_wallet,
    require_route_scope,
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
    actor_core_wallet_name,
    actor_wallet_handle,
    actor_wallet_passphrase,
    actor_wallet_root,
    compressed_public_key,
    compressed_testnet_wif,
    derive_phase04_private_scalar,
    phase04_canonical_json,
    phase04_descriptor_set_fingerprint,
    phase04_operation_identity,
    phase04_reservation_identity,
)
from bitcoin_village.bitcoin_gateway.wallet_repository import ActorWalletRepository
from bitcoin_village.bitcoin_gateway.wallet_schemas import (
    ActorAddressListViewV1,
    ActorAddressRecordV1,
    ActorAddressViewV1,
    ActorBalanceViewV1,
    ActorHistoryEntryV1,
    ActorHistoryViewV1,
    ActorUtxoListViewV1,
    ActorUtxoViewV1,
    ActorWalletConfigV1,
    ActorWalletListViewV1,
    ActorWalletRecordV1,
    ActorWalletUtxoRowV1,
    ActorWalletUtxoSnapshotV1,
    ActorWalletViewV1,
    CreateActorAddressRequestV1,
    CreateActorWalletRequestV1,
    CreateUtxoReservationRequestV1,
    OutpointRefV1,
    ReleaseUtxoReservationRequestV1,
    UtxoReservationListV1,
    UtxoReservationV1,
)


class ActorWalletConfigError(ValueError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(f"actor wallet configuration rejected ({code})")

    def __repr__(self) -> str:
        return f"ActorWalletConfigError(code={self.code!r})"


def load_actor_wallet_config(path: Path) -> ActorWalletConfigV1:
    try:
        raw = Path(path).read_bytes()
    except OSError:
        raise ActorWalletConfigError("actor_wallet_config_unavailable") from None
    try:
        document = _load_one_safe_yaml_document(raw)
        _reject_credential_keys(document)
        return ActorWalletConfigV1.model_validate(document)
    except ScenarioConfigError as error:
        raise ActorWalletConfigError(error.code) from None
    except (RecursionError, ValidationError, TypeError, ValueError):
        raise ActorWalletConfigError("actor_wallet_schema_invalid") from None


def actor_wallet_config_sha256(config: ActorWalletConfigV1) -> str:
    canonical = phase04_canonical_json(config.model_dump(mode="json"))
    return "sha256:" + hashlib.sha256(canonical).hexdigest()


def _operation_request_sha256(value: dict[str, object]) -> str:
    return "sha256:" + hashlib.sha256(phase04_canonical_json(value)).hexdigest()


def _descriptor_material(
    client: CoreRpcClient,
    wallet_root: bytes,
    branch: str,
    index: int,
) -> tuple[str, str, str, str]:
    scalar = bytearray(derive_phase04_private_scalar(wallet_root, branch, index))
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
            or len(script) != 44
            or not script.startswith("0014")
            or not address.startswith("bcrt1q")
        ):
            raise GatewayError("address_type_rejected")
        return public_descriptor, private_descriptor, address, script
    finally:
        for position in range(len(scalar)):
            scalar[position] = 0
        scalar.clear()
        wif = ""
        private_descriptor = ""


def _descriptor_records(
    addresses: tuple[tuple[ActorAddressRecordV1, str], ...],
) -> list[dict[str, object]]:
    return [
        {
            "kind": record.source,
            "branch": record.branch,
            "index": record.address_index,
            "public_descriptor": public_descriptor,
        }
        for record, public_descriptor in addresses
    ]


def _last_processed_block(value: Mapping[str, object]) -> tuple[int, str]:
    block = value.get("lastprocessedblock")
    if not isinstance(block, dict) or set(block) != {"hash", "height"}:
        raise GatewayError("core_protocol_invalid")
    height = block.get("height")
    block_hash = block.get("hash")
    mine = value.get("mine")
    if (
        not isinstance(height, int)
        or isinstance(height, bool)
        or height < 0
        or not isinstance(block_hash, str)
        or len(block_hash) != 64
        or any(character not in "0123456789abcdef" for character in block_hash)
        or not isinstance(mine, dict)
        or btc_to_sats(mine.get("immature", Decimal(0))) != 0
    ):
        raise GatewayError("wallet_state_mismatch")
    return height, block_hash


def _is_exact_owned_p2wpkh(
    value: Mapping[str, object],
    expected_script_pubkey: str,
) -> bool:
    witness_version = value.get("witness_version")
    witness_program = value.get("witness_program")
    return (
        isinstance(expected_script_pubkey, str)
        and re.fullmatch(r"0014[0-9a-f]{40}", expected_script_pubkey) is not None
        and value.get("ismine") is True
        and value.get("solvable") is True
        and value.get("iswatchonly") is False
        and value.get("scriptPubKey") == expected_script_pubkey
        and value.get("iswitness") is True
        and isinstance(witness_version, int)
        and not isinstance(witness_version, bool)
        and witness_version == 0
        and witness_program == expected_script_pubkey[4:]
    )


class ActorWalletService:
    """One-process serializers and neutral operations over owned Core wallets."""

    __slots__ = (
        "_client",
        "_config",
        "_repository",
        "_actor_locks",
        "_wallet_locks",
        "_lock_index_guard",
    )

    def __init__(
        self,
        client: CoreRpcClient,
        repository: ActorWalletRepository,
        config: ActorWalletConfigV1,
    ) -> None:
        self._client = client
        self._repository = repository
        self._config = config
        self._actor_locks: dict[int, threading.RLock] = {}
        self._wallet_locks: dict[tuple[int, int], threading.RLock] = {}
        self._lock_index_guard = threading.Lock()

    def _actor_lock(self, actor_ordinal: int) -> threading.RLock:
        with self._lock_index_guard:
            return self._actor_locks.setdefault(actor_ordinal, threading.RLock())

    def _wallet_lock(
        self, actor_ordinal: int, wallet_ordinal: int
    ) -> threading.RLock:
        with self._lock_index_guard:
            return self._wallet_locks.setdefault(
                (actor_ordinal, wallet_ordinal),
                threading.RLock(),
            )

    def _preparing_for_wallet(
        self,
        actor_ordinal: int,
        wallet_ordinal: int,
    ) -> tuple[dict[str, object], ...]:
        return tuple(
            operation
            for operation in self._repository.preparing_operations()
            if operation["actor_ordinal"] == actor_ordinal
            and operation["wallet_ordinal"] == wallet_ordinal
        )

    @staticmethod
    def _require_only_recovery_operation(
        operations: tuple[dict[str, object], ...],
        existing: Mapping[str, object] | None,
    ) -> None:
        expected = (
            None if existing is None else str(existing.get("operation_id"))
        )
        if (
            len(operations) > (0 if expected is None else 1)
            or any(str(item["operation_id"]) != expected for item in operations)
        ):
            raise GatewayError("operation_reconciliation_required")

    def _require_stable_wallet_operations(
        self,
        actor_ordinal: int,
        wallet_ordinal: int,
    ) -> None:
        if self._preparing_for_wallet(actor_ordinal, wallet_ordinal):
            raise GatewayError("operation_reconciliation_required")

    @staticmethod
    def _replay_result(
        operation: Mapping[str, object] | None,
        request_sha256: str | None = None,
    ) -> dict[str, object] | None:
        if operation is None:
            return None
        if request_sha256 is not None and operation.get("request_sha256") != request_sha256:
            raise GatewayError("idempotency_conflict")
        if operation.get("state") != "COMMITTED":
            raise GatewayError("operation_reconciliation_required")
        raw = operation.get("result_json")
        try:
            value = json.loads(str(raw))
        except (TypeError, json.JSONDecodeError):
            raise GatewayError("wallet_repository_invalid") from None
        if not isinstance(value, dict):
            raise GatewayError("wallet_repository_invalid")
        return value

    def list_wallets(
        self, context: ActorAuthorizationContextV1
    ) -> ActorWalletListViewV1:
        require_route_scope(context, ActorAuthorizationScopeV1.WALLET_READ)
        principal = require_actor_principal(context)
        wallets = self._repository.wallets_for_actor(principal.actor_ordinal)
        details = {
            item["wallet_ordinal"]: item
            for item in self._repository.count_wallet_details(principal.actor_ordinal)
        }
        views = tuple(
            ActorWalletViewV1(
                wallet_handle=wallet.wallet_handle,
                ordinal=wallet.wallet_ordinal,
                default_wallet=wallet.wallet_ordinal == 0,
                address_count=details[wallet.wallet_ordinal]["address_count"],
                active_reservation_count=details[wallet.wallet_ordinal][
                    "active_reservation_count"
                ],
                validity_status="verified",
            )
            for wallet in wallets
        )
        return ActorWalletListViewV1(
            wallets=views,
            maximum_wallet_count=4,
            remaining_wallet_count=4 - len(views),
        )

    def create_wallet(
        self,
        context: ActorAuthorizationContextV1,
        secret_buffer: ActorCapabilitySecretBuffer,
        request: CreateActorWalletRequestV1,
    ) -> ActorWalletViewV1:
        require_route_scope(context, ActorAuthorizationScopeV1.WALLET_CREATE)
        principal = require_actor_principal(context)
        with self._actor_lock(principal.actor_ordinal):
            existing = self._repository.find_operation(
                principal.actor_ordinal,
                "create_wallet",
                request.idempotency_key,
            )
            if existing is not None and existing.get("state") == "COMMITTED":
                replay = self._replay_result(existing)
                if replay is None:
                    raise GatewayError("wallet_repository_invalid")
                return ActorWalletViewV1.model_validate(replay)
            if existing is not None and existing.get("state") != "PREPARING":
                raise GatewayError("wallet_repository_invalid")
            pending_wallet_creates = tuple(
                operation
                for operation in self._repository.preparing_operations(
                    "create_wallet"
                )
                if operation["actor_ordinal"] == principal.actor_ordinal
            )
            self._require_only_recovery_operation(
                pending_wallet_creates,
                existing,
            )
            committed = self._repository.wallets_for_actor(principal.actor_ordinal)
            ordinal = (
                len(committed)
                if existing is None
                else int(existing.get("wallet_ordinal", -1))
            )
            if ordinal >= self._config.maximum_wallets_per_actor:
                raise GatewayError("wallet_limit_reached")
            if (
                ordinal != len(committed)
                or tuple(item.wallet_ordinal for item in committed)
                != tuple(range(ordinal))
            ):
                raise GatewayError("wallet_repository_invalid")
            secret = bytearray(secret_buffer.copy_for_derivation())
            root = bytearray()
            passphrase = ""
            try:
                operation_input = {
                    "idempotency_key": request.idempotency_key,
                    "target_wallet_ordinal": ordinal,
                }
                operation_id, _operation_digest, request_sha256 = (
                    phase04_operation_identity(
                        bytes(secret),
                        "create_wallet",
                        ordinal,
                        request.idempotency_key,
                        operation_input,
                    )
                )
                root.extend(actor_wallet_root(bytes(secret), ordinal))
                passphrase = actor_wallet_passphrase(bytes(root))
                wallet = ActorWalletRecordV1(
                    actor_ordinal=principal.actor_ordinal,
                    actor_identifier=principal.actor_identifier,
                    wallet_ordinal=ordinal,
                    wallet_handle=actor_wallet_handle(bytes(secret), ordinal),
                    core_wallet_name=actor_core_wallet_name(bytes(secret), ordinal),
                    status="ACTIVE",
                    descriptor_set_fingerprint=phase04_descriptor_set_fingerprint([]),
                )
                self._repository.begin_operation(
                    operation_id=operation_id,
                    actor_ordinal=principal.actor_ordinal,
                    wallet_ordinal=ordinal,
                    operation_kind="create_wallet",
                    idempotency_key=request.idempotency_key,
                    request_sha256=request_sha256,
                )
                endpoint = _actor_wallet_endpoint_from_record(wallet)
                loaded = set(self._client.list_wallets())
                directory = set(self._client.list_wallet_dir())
                if wallet.core_wallet_name in loaded - directory:
                    raise GatewayError("wallet_state_mismatch")
                if wallet.core_wallet_name not in directory:
                    result = self._client.create_wallet(endpoint, passphrase)
                    if result.get("name") != wallet.core_wallet_name:
                        raise GatewayError("wallet_state_mismatch")
                elif wallet.core_wallet_name not in loaded:
                    result = self._client.load_wallet(endpoint)
                    if result.get("name") != wallet.core_wallet_name:
                        raise GatewayError("wallet_state_mismatch")
                info = self._client.get_wallet_info(endpoint)
                if (
                    info.get("private_keys_enabled") is not True
                    or info.get("descriptors") is not True
                    or info.get("unlocked_until", 0) != 0
                    or info.get("walletname") != wallet.core_wallet_name
                ):
                    raise GatewayError("wallet_state_mismatch")
                view = ActorWalletViewV1(
                    wallet_handle=wallet.wallet_handle,
                    ordinal=ordinal,
                    default_wallet=False,
                    address_count=0,
                    active_reservation_count=0,
                    validity_status="verified",
                )
                self._repository.commit_new_wallet(
                    operation_id=operation_id,
                    capability_fingerprint=principal.capability_fingerprint,
                    wallet=wallet,
                    result_value=view.model_dump(mode="json"),
                )
                return view
            finally:
                for position in range(len(root)):
                    root[position] = 0
                root.clear()
                for position in range(len(secret)):
                    secret[position] = 0
                secret.clear()
                passphrase = ""

    def list_addresses(
        self,
        context: ActorAuthorizationContextV1,
        wallet_handle: str,
    ) -> ActorAddressListViewV1:
        require_route_scope(context, ActorAuthorizationScopeV1.ADDRESS_READ)
        wallet = require_owned_wallet(context, wallet_handle)
        self._require_stable_wallet_operations(
            wallet.actor_ordinal,
            wallet.wallet_ordinal,
        )
        records = self._repository.addresses_for_wallet(
            wallet.actor_ordinal, wallet.wallet_ordinal
        )
        return ActorAddressListViewV1(
            wallet_handle=wallet.wallet_handle,
            addresses=tuple(
                ActorAddressViewV1(
                    address_handle=record.address_handle,
                    wallet_handle=wallet.wallet_handle,
                    address=record.address,
                    branch=None if record.source == "bootstrap" else record.branch,
                    index=record.address_index,
                    creation_operation_id=record.creation_operation_id,
                    receive_count=record.receive_count,
                    spend_count=record.spend_count,
                    first_block_height=record.first_block_height,
                    last_block_height=record.last_block_height,
                )
                for record, _descriptor in records
            ),
        )

    def create_address(
        self,
        context: ActorAuthorizationContextV1,
        secret_buffer: ActorCapabilitySecretBuffer,
        wallet_handle: str,
        request: CreateActorAddressRequestV1,
    ) -> ActorAddressViewV1:
        require_route_scope(context, ActorAuthorizationScopeV1.ADDRESS_CREATE)
        wallet = require_owned_wallet(context, wallet_handle)
        principal = require_actor_principal(context)
        with self._wallet_lock(wallet.actor_ordinal, wallet.wallet_ordinal):
            operation_input = {
                "branch": request.branch,
                "idempotency_key": request.idempotency_key,
            }
            expected_request_sha256 = _operation_request_sha256(operation_input)
            existing = self._repository.find_operation(
                principal.actor_ordinal,
                "create_address",
                request.idempotency_key,
            )
            if existing is not None:
                if existing.get("request_sha256") != expected_request_sha256:
                    raise GatewayError("idempotency_conflict")
                if existing.get("state") == "COMMITTED":
                    replay = self._replay_result(
                        existing, expected_request_sha256
                    )
                    if replay is None:
                        raise GatewayError("wallet_repository_invalid")
                    return ActorAddressViewV1.model_validate(replay)
                if existing.get("state") != "PREPARING":
                    raise GatewayError("wallet_repository_invalid")
            self._require_only_recovery_operation(
                self._preparing_for_wallet(
                    wallet.actor_ordinal,
                    wallet.wallet_ordinal,
                ),
                existing,
            )
            index = self._repository.next_address_index(
                wallet.actor_ordinal,
                wallet.wallet_ordinal,
                request.branch,
            )
            secret = bytearray(secret_buffer.copy_for_derivation())
            root = bytearray(actor_wallet_root(bytes(secret), wallet.wallet_ordinal))
            passphrase = ""
            private_descriptor = ""
            try:
                operation_id, _operation_digest, request_sha256 = (
                    phase04_operation_identity(
                        bytes(secret),
                        "create_address",
                        wallet.wallet_ordinal,
                        request.idempotency_key,
                        operation_input,
                    )
                )
                if request_sha256 != expected_request_sha256:
                    raise GatewayError("wallet_repository_invalid")
                public_descriptor, private_descriptor, address, script = (
                    _descriptor_material(
                        self._client,
                        bytes(root),
                        request.branch,
                        index,
                    )
                )
                record = ActorAddressRecordV1(
                    actor_ordinal=wallet.actor_ordinal,
                    wallet_ordinal=wallet.wallet_ordinal,
                    source="generated",
                    branch=request.branch,
                    address_index=index,
                    address_handle=actor_address_handle(
                        bytes(root), request.branch, index
                    ),
                    address=address,
                    script_pubkey_hex=script,
                    receive_count=0,
                    spend_count=0,
                    first_block_height=None,
                    last_block_height=None,
                    creation_operation_id=operation_id,
                )
                self._repository.begin_operation(
                    operation_id=operation_id,
                    actor_ordinal=wallet.actor_ordinal,
                    wallet_ordinal=wallet.wallet_ordinal,
                    operation_kind="create_address",
                    idempotency_key=request.idempotency_key,
                    request_sha256=request_sha256,
                )
                endpoint = _actor_wallet_endpoint_from_record(wallet)
                listed = self._client.list_descriptors(endpoint).get("descriptors")
                if not isinstance(listed, list) or any(
                    not isinstance(item, dict)
                    or not isinstance(item.get("desc"), str)
                    for item in listed
                ):
                    raise GatewayError("core_protocol_invalid")
                existing_public = {str(item["desc"]) for item in listed}
                if len(existing_public) != len(listed):
                    raise GatewayError("wallet_state_mismatch")
                known_public = {
                    descriptor
                    for _record, descriptor in self._repository.addresses_for_wallet(
                        wallet.actor_ordinal, wallet.wallet_ordinal
                    )
                }
                if existing_public not in (
                    known_public,
                    known_public | {public_descriptor},
                ):
                    raise GatewayError("wallet_state_mismatch")
                if public_descriptor not in existing_public:
                    passphrase = actor_wallet_passphrase(bytes(root))
                    self._client.unlock_wallet(endpoint, passphrase, 5)
                    try:
                        imported = self._client.import_descriptors(
                            endpoint,
                            [
                                {
                                    "desc": private_descriptor,
                                    "timestamp": "now",
                                    "active": False,
                                    "internal": request.branch == "change",
                                }
                            ],
                        )
                        if (
                            len(imported) != 1
                            or imported[0].get("success") is not True
                        ):
                            raise GatewayError("descriptor_rejected")
                    finally:
                        self._client.lock_wallet(endpoint)
                address_info = self._client.get_address_info(endpoint, address)
                if not _is_exact_owned_p2wpkh(address_info, script):
                    raise GatewayError("wallet_state_mismatch")
                descriptors = self._repository.addresses_for_wallet(
                    wallet.actor_ordinal, wallet.wallet_ordinal
                ) + ((record, public_descriptor),)
                fingerprint = phase04_descriptor_set_fingerprint(
                    _descriptor_records(descriptors)
                )
                view = ActorAddressViewV1(
                    address_handle=record.address_handle,
                    wallet_handle=wallet.wallet_handle,
                    address=record.address,
                    branch=request.branch,
                    index=index,
                    creation_operation_id=operation_id,
                    receive_count=0,
                    spend_count=0,
                    first_block_height=None,
                    last_block_height=None,
                )
                self._repository.commit_new_address(
                    operation_id=operation_id,
                    capability_fingerprint=principal.capability_fingerprint,
                    record=record,
                    public_descriptor=public_descriptor,
                    descriptor_set_fingerprint=fingerprint,
                    wallet_handle=wallet.wallet_handle,
                    result_value=view.model_dump(mode="json"),
                )
                return view
            finally:
                for position in range(len(root)):
                    root[position] = 0
                root.clear()
                for position in range(len(secret)):
                    secret[position] = 0
                secret.clear()
                private_descriptor = ""
                passphrase = ""

    def _transaction_facts(
        self,
        endpoint: object,
        txid: str,
    ) -> tuple[int, bool, int | None, str | None]:
        transaction = self._client.get_actor_transaction(endpoint, txid)
        confirmations = transaction.get("confirmations")
        trusted = transaction.get("trusted")
        if (
            not isinstance(confirmations, int)
            or isinstance(confirmations, bool)
            or confirmations < 0
        ):
            raise GatewayError("core_protocol_invalid")
        if confirmations == 0:
            if not isinstance(trusted, bool):
                raise GatewayError("core_protocol_invalid")
            return confirmations, trusted, None, None
        block_hash = transaction.get("blockhash")
        if (
            not isinstance(block_hash, str)
            or len(block_hash) != 64
            or any(character not in "0123456789abcdef" for character in block_hash)
        ):
            raise GatewayError("core_protocol_invalid")
        header = self._client.get_block_header(block_hash)
        height = header.get("height")
        if not isinstance(height, int) or isinstance(height, bool) or height < 0:
            raise GatewayError("core_protocol_invalid")
        return confirmations, True, height, block_hash

    def wallet_snapshot(
        self,
        context: ActorAuthorizationContextV1,
        wallet_handle: str,
    ) -> ActorWalletUtxoSnapshotV1:
        require_route_scope(context, ActorAuthorizationScopeV1.WALLET_READ)
        wallet = require_owned_wallet(context, wallet_handle)
        self._require_stable_wallet_operations(
            wallet.actor_ordinal,
            wallet.wallet_ordinal,
        )
        return self._wallet_snapshot_owned(wallet)

    def _wallet_snapshot_owned(
        self,
        wallet: ActorWalletRecordV1,
    ) -> ActorWalletUtxoSnapshotV1:
        endpoint = _actor_wallet_endpoint_from_record(wallet)
        with self._wallet_lock(wallet.actor_ordinal, wallet.wallet_ordinal):
            for _attempt in range(self._config.wallet_snapshot_max_attempts):
                active = self._repository.stable_active_reservations(
                    wallet.actor_ordinal, wallet.wallet_ordinal
                )
                sequence_before = self._client.get_mempool_sequence()
                self._client.sync_with_validation_interface_queue()
                sequence_after_sync = self._client.get_mempool_sequence()
                if sequence_before != sequence_after_sync:
                    continue
                repository_before = (
                    self._repository.repository_terminal_fingerprint()
                )
                first_block = _last_processed_block(
                    self._client.get_balances(endpoint)
                )
                rows: dict[tuple[str, int], ActorWalletUtxoRowV1] = {}
                known_addresses = {
                    record.address: record
                    for record, _descriptor in self._repository.addresses_for_wallet(
                        wallet.actor_ordinal, wallet.wallet_ordinal
                    )
                }
                unlocked = self._client.list_unspent(
                    endpoint,
                    minimum_confirmations=0,
                    addresses=[],
                    include_unsafe=True,
                )
                for item in unlocked:
                    txid = item.get("txid")
                    vout = item.get("vout")
                    address = item.get("address")
                    script = item.get("scriptPubKey")
                    safe = item.get("safe")
                    solvable = item.get("solvable")
                    if (
                        not isinstance(txid, str)
                        or len(txid) != 64
                        or not isinstance(vout, int)
                        or isinstance(vout, bool)
                        or not 0 <= vout <= 0xFFFFFFFF
                        or not isinstance(address, str)
                        or address not in known_addresses
                        or not isinstance(script, str)
                        or script != known_addresses[address].script_pubkey_hex
                        or not isinstance(safe, bool)
                        or not isinstance(solvable, bool)
                    ):
                        raise GatewayError("wallet_state_mismatch")
                    confirmations, trusted, block_height, block_hash = (
                        self._transaction_facts(endpoint, txid)
                    )
                    if safe != (True if confirmations >= 1 else trusted):
                        raise GatewayError("wallet_state_mismatch")
                    coordinate = (txid, vout)
                    if coordinate in rows:
                        raise GatewayError("wallet_state_mismatch")
                    address_record = known_addresses[address]
                    rows[coordinate] = ActorWalletUtxoRowV1(
                        txid=txid,
                        vout=vout,
                        value_sats=btc_to_sats(item.get("amount")),
                        confirmations=confirmations,
                        address=address,
                        script_pubkey_hex=script,
                        safe=safe,
                        solvable=solvable,
                        reservation_handle=None,
                        address_receive_count=address_record.receive_count,
                        address_spend_count=address_record.spend_count,
                        block_height=block_height,
                        block_hash=block_hash,
                    )
                locked = self._client.list_lock_unspent(endpoint)
                locked_coordinates = {
                    (str(item["txid"]), int(item["vout"])) for item in locked
                }
                active_coordinates = {
                    (str(outpoint["txid"]), int(outpoint["vout"]))
                    for reservation in active
                    for outpoint in reservation["outpoints"]
                }
                if locked_coordinates != active_coordinates:
                    raise GatewayError("reservation_reconciliation_required")
                for reservation in active:
                    reservation_handle = str(reservation["reservation_handle"])
                    for item in reservation["outpoints"]:
                        txid = str(item["txid"])
                        vout = int(item["vout"])
                        coordinate = (txid, vout)
                        if coordinate in rows:
                            raise GatewayError("wallet_state_mismatch")
                        current = self._client.get_tx_out(txid, vout)
                        if current is None:
                            raise GatewayError("utxo_mismatch")
                        script_value = current.get("scriptPubKey")
                        if not isinstance(script_value, dict):
                            raise GatewayError("core_protocol_invalid")
                        address = str(item["address"])
                        address_record = known_addresses.get(address)
                        address_info = self._client.get_address_info(endpoint, address)
                        confirmations, trusted, block_height, block_hash = (
                            self._transaction_facts(endpoint, txid)
                        )
                        safe = True if confirmations >= 1 else trusted
                        if (
                            address_record is None
                            or btc_to_sats(current.get("value"))
                            != int(item["value_sats"])
                            or script_value.get("hex") != item["script_pubkey_hex"]
                            or not _is_exact_owned_p2wpkh(
                                address_info,
                                str(item["script_pubkey_hex"]),
                            )
                            or not isinstance(item["safe"], bool)
                            or bool(item["solvable"]) is not True
                        ):
                            raise GatewayError("wallet_state_mismatch")
                        rows[coordinate] = ActorWalletUtxoRowV1(
                            txid=txid,
                            vout=vout,
                            value_sats=int(item["value_sats"]),
                            confirmations=confirmations,
                            address=address,
                            script_pubkey_hex=str(item["script_pubkey_hex"]),
                            safe=safe,
                            solvable=True,
                            reservation_handle=reservation_handle,
                            address_receive_count=address_record.receive_count,
                            address_spend_count=address_record.spend_count,
                            block_height=block_height,
                            block_hash=block_hash,
                        )
                repository_after = (
                    self._repository.repository_terminal_fingerprint()
                )
                second_block = _last_processed_block(
                    self._client.get_balances(endpoint)
                )
                sequence_after = self._client.get_mempool_sequence()
                if (
                    repository_before == repository_after
                    and first_block == second_block
                    and sequence_before == sequence_after_sync == sequence_after
                ):
                    return ActorWalletUtxoSnapshotV1(
                        wallet_handle=wallet.wallet_handle,
                        repository_terminal_fingerprint=repository_after,
                        mempool_sequence=sequence_after,
                        last_processed_block_height=second_block[0],
                        last_processed_block_hash=second_block[1],
                        utxos=tuple(rows[key] for key in sorted(rows)),
                    )
            raise GatewayError("wallet_snapshot_unstable")

    def balance(
        self,
        context: ActorAuthorizationContextV1,
        wallet_handle: str,
    ) -> ActorBalanceViewV1:
        snapshot = self.wallet_snapshot(context, wallet_handle)
        confirmed = sum(
            item.value_sats for item in snapshot.utxos if item.confirmations >= 1
        )
        unconfirmed = sum(
            item.value_sats for item in snapshot.utxos if item.confirmations == 0
        )
        reserved = sum(
            item.value_sats
            for item in snapshot.utxos
            if item.reservation_handle is not None
        )
        available = sum(
            item.value_sats
            for item in snapshot.utxos
            if item.reservation_handle is None
        )
        return ActorBalanceViewV1(
            wallet_handle=snapshot.wallet_handle,
            confirmed_sats=confirmed,
            unconfirmed_sats=unconfirmed,
            reserved_sats=reserved,
            available_sats=available,
            total_sats=confirmed + unconfirmed,
            immature_sats=0,
            last_processed_block_height=snapshot.last_processed_block_height,
            last_processed_block_hash=snapshot.last_processed_block_hash,
            validity_status="verified",
        )

    def utxos(
        self,
        context: ActorAuthorizationContextV1,
        wallet_handle: str,
    ) -> ActorUtxoListViewV1:
        snapshot = self.wallet_snapshot(context, wallet_handle)
        return ActorUtxoListViewV1(
            wallet_handle=snapshot.wallet_handle,
            utxos=tuple(
                ActorUtxoViewV1(
                    wallet_handle=snapshot.wallet_handle,
                    txid=item.txid,
                    vout=item.vout,
                    value_sats=item.value_sats,
                    confirmations=item.confirmations,
                    address=item.address,
                    script_type="p2wpkh",
                    safe=item.safe,
                    solvable=item.solvable,
                    reservation_state=(
                        None if item.reservation_handle is None else "active"
                    ),
                    reservation_handle=item.reservation_handle,
                    address_receive_count=item.address_receive_count,
                    address_spend_count=item.address_spend_count,
                    block_height=item.block_height,
                    block_hash=item.block_hash,
                )
                for item in snapshot.utxos
            ),
        )

    def history(
        self,
        context: ActorAuthorizationContextV1,
        wallet_handle: str,
    ) -> ActorHistoryViewV1:
        require_route_scope(context, ActorAuthorizationScopeV1.WALLET_READ)
        wallet = require_owned_wallet(context, wallet_handle)
        self._require_stable_wallet_operations(
            wallet.actor_ordinal,
            wallet.wallet_ordinal,
        )
        endpoint = _actor_wallet_endpoint_from_record(wallet)
        with self._wallet_lock(wallet.actor_ordinal, wallet.wallet_ordinal):
            raw = self._client.list_transactions(endpoint)
            if len(raw) >= self._config.maximum_history_entries:
                raise GatewayError("history_limit_exceeded")
            known_addresses = {
                record.address
                for record, _descriptor in self._repository.addresses_for_wallet(
                    wallet.actor_ordinal, wallet.wallet_ordinal
                )
            }
            entries: list[ActorHistoryEntryV1] = []
            for item in raw:
                category = item.get("category")
                if category not in {"receive", "send"}:
                    continue
                txid = item.get("txid")
                vout = item.get("vout")
                confirmations = item.get("confirmations")
                address = item.get("address")
                if (
                    not isinstance(txid, str)
                    or len(txid) != 64
                    or not isinstance(vout, int)
                    or isinstance(vout, bool)
                    or not isinstance(confirmations, int)
                    or isinstance(confirmations, bool)
                    or confirmations < 0
                    or not isinstance(address, str)
                    or address not in known_addresses
                ):
                    raise GatewayError("wallet_state_mismatch")
                block_hash: str | None = None
                block_height: int | None = None
                block_index: int | None = None
                if confirmations > 0:
                    block_hash = item.get("blockhash")
                    block_index = item.get("blockindex")
                    if (
                        not isinstance(block_hash, str)
                        or len(block_hash) != 64
                        or not isinstance(block_index, int)
                        or isinstance(block_index, bool)
                        or block_index < 0
                    ):
                        raise GatewayError("core_protocol_invalid")
                    header = self._client.get_block_header(block_hash)
                    block_height = header.get("height")
                    if (
                        not isinstance(block_height, int)
                        or isinstance(block_height, bool)
                        or block_height < 0
                    ):
                        raise GatewayError("core_protocol_invalid")
                amount = btc_to_sats(abs(Decimal(str(item.get("amount")))))
                if amount <= 0:
                    raise GatewayError("core_protocol_invalid")
                entries.append(
                    ActorHistoryEntryV1(
                        block_height=block_height,
                        block_hash=block_hash,
                        block_index=block_index,
                        txid=txid,
                        vout=vout,
                        direction=category,
                        value_sats=amount,
                        confirmations=confirmations,
                        address=address,
                    )
                )
            entries.sort(
                key=lambda item: (
                    0 if item.confirmations > 0 else 1,
                    item.block_height if item.block_height is not None else 0x7FFFFFFF,
                    item.block_index if item.block_index is not None else 0x7FFFFFFF,
                    item.txid,
                    item.vout,
                    item.direction,
                )
            )
            return ActorHistoryViewV1(
                wallet_handle=wallet.wallet_handle,
                entries=tuple(entries),
            )

    def list_reservations(
        self,
        context: ActorAuthorizationContextV1,
        wallet_handle: str,
    ) -> UtxoReservationListV1:
        require_route_scope(context, ActorAuthorizationScopeV1.RESERVATION_READ)
        wallet = require_owned_wallet(context, wallet_handle)
        self._require_stable_wallet_operations(
            wallet.actor_ordinal,
            wallet.wallet_ordinal,
        )
        records = self._repository.reservations_for_wallet(
            wallet.actor_ordinal, wallet.wallet_ordinal
        )
        views: list[UtxoReservationV1] = []
        for item in records:
            if item["state"] not in {"ACTIVE", "RELEASED"}:
                raise GatewayError("reservation_reconciliation_required")
            outpoints = tuple(
                OutpointRefV1(txid=row["txid"], vout=row["vout"])
                for row in item["outpoints"]
            )
            if not outpoints and item["state"] == "RELEASED":
                operation = self._repository.find_operation(
                    wallet.actor_ordinal,
                    "create_reservation",
                    str(item["idempotency_key"]),
                )
                replay = self._replay_result(operation)
                if replay is None:
                    raise GatewayError("wallet_repository_invalid")
                outpoints = tuple(
                    OutpointRefV1.model_validate(value)
                    for value in replay.get("outpoints", [])
                )
            views.append(
                UtxoReservationV1(
                    reservation_handle=item["reservation_handle"],
                    wallet_handle=wallet.wallet_handle,
                    state="active" if item["state"] == "ACTIVE" else "released",
                    repository_sequence=item["repository_sequence"],
                    outpoints=outpoints,
                )
            )
        return UtxoReservationListV1(
            wallet_handle=wallet.wallet_handle,
            reservations=tuple(views),
        )

    def create_reservation(
        self,
        context: ActorAuthorizationContextV1,
        secret_buffer: ActorCapabilitySecretBuffer,
        wallet_handle: str,
        request: CreateUtxoReservationRequestV1,
    ) -> UtxoReservationV1:
        require_route_scope(context, ActorAuthorizationScopeV1.RESERVATION_CREATE)
        wallet = require_owned_wallet(context, wallet_handle)
        principal = require_actor_principal(context)
        with self._wallet_lock(wallet.actor_ordinal, wallet.wallet_ordinal):
            coordinates = tuple((item.txid, item.vout) for item in request.outpoints)
            operation_input = {
                "idempotency_key": request.idempotency_key,
                "outpoints": [
                    {"txid": item.txid, "vout": item.vout}
                    for item in request.outpoints
                ],
            }
            expected_request_sha256 = _operation_request_sha256(operation_input)
            existing = self._repository.find_operation(
                principal.actor_ordinal,
                "create_reservation",
                request.idempotency_key,
            )
            if existing is not None:
                if existing.get("request_sha256") != expected_request_sha256:
                    raise GatewayError("idempotency_conflict")
                if existing.get("state") == "COMMITTED":
                    replay = self._replay_result(
                        existing, expected_request_sha256
                    )
                    if replay is None:
                        raise GatewayError("wallet_repository_invalid")
                    return UtxoReservationV1.model_validate(replay)
                if existing.get("state") != "PREPARING":
                    raise GatewayError("wallet_repository_invalid")
            self._require_only_recovery_operation(
                self._preparing_for_wallet(
                    wallet.actor_ordinal,
                    wallet.wallet_ordinal,
                ),
                existing,
            )
            active_coordinates = {
                (str(item["txid"]), int(item["vout"]))
                for reservation in self._repository.stable_active_reservations(
                    wallet.actor_ordinal,
                    wallet.wallet_ordinal,
                )
                for item in reservation["outpoints"]
            }
            if any(
                coordinate in active_coordinates for coordinate in coordinates
            ):
                raise GatewayError("input_reserved")
            secret = bytearray(secret_buffer.copy_for_derivation())
            root = bytearray(actor_wallet_root(bytes(secret), wallet.wallet_ordinal))
            try:
                operation_id, operation_digest, request_sha256 = (
                    phase04_operation_identity(
                        bytes(secret),
                        "create_reservation",
                        wallet.wallet_ordinal,
                        request.idempotency_key,
                        operation_input,
                    )
                )
                if request_sha256 != expected_request_sha256:
                    raise GatewayError("wallet_repository_invalid")
                reservation_handle, input_sha256 = phase04_reservation_identity(
                    bytes(root), operation_digest, coordinates
                )
                if existing is not None and existing.get("operation_id") != operation_id:
                    raise GatewayError("idempotency_conflict")
                if existing is None:
                    # This private snapshot helper runs only after the route already
                    # proved ownership under the reservation-create scope.
                    snapshot = self._wallet_snapshot_owned(wallet)
                    available = {
                        (item.txid, item.vout): item
                        for item in snapshot.utxos
                        if item.reservation_handle is None
                    }
                    if any(
                        coordinate not in available for coordinate in coordinates
                    ):
                        raise GatewayError("input_unavailable")
                    self._repository.begin_operation(
                        operation_id=operation_id,
                        actor_ordinal=wallet.actor_ordinal,
                        wallet_ordinal=wallet.wallet_ordinal,
                        operation_kind="create_reservation",
                        idempotency_key=request.idempotency_key,
                        request_sha256=request_sha256,
                    )
                    self._repository.begin_reservation(
                        operation_id=operation_id,
                        reservation_handle=reservation_handle,
                        actor_ordinal=wallet.actor_ordinal,
                        wallet_ordinal=wallet.wallet_ordinal,
                        idempotency_key=request.idempotency_key,
                        input_sha256=input_sha256,
                        outpoint_rows=[
                            {
                                "txid": available[coordinate].txid,
                                "vout": available[coordinate].vout,
                                "value_sats": available[coordinate].value_sats,
                                "address": available[coordinate].address,
                                "script_pubkey_hex": available[
                                    coordinate
                                ].script_pubkey_hex,
                                "safe": available[coordinate].safe,
                                "solvable": available[coordinate].solvable,
                            }
                            for coordinate in coordinates
                        ],
                    )
                else:
                    prior_reservations = (
                        self._repository.reservations_for_wallet(
                            wallet.actor_ordinal,
                            wallet.wallet_ordinal,
                            include_released=False,
                        )
                    )
                    if not any(
                        item["operation_id"] == operation_id
                        for item in prior_reservations
                    ):
                        snapshot = self._wallet_snapshot_owned(wallet)
                        available = {
                            (item.txid, item.vout): item
                            for item in snapshot.utxos
                            if item.reservation_handle is None
                        }
                        if any(
                            coordinate not in available
                            for coordinate in coordinates
                        ):
                            raise GatewayError("input_unavailable")
                        self._repository.begin_reservation(
                            operation_id=operation_id,
                            reservation_handle=reservation_handle,
                            actor_ordinal=wallet.actor_ordinal,
                            wallet_ordinal=wallet.wallet_ordinal,
                            idempotency_key=request.idempotency_key,
                            input_sha256=input_sha256,
                            outpoint_rows=[
                                {
                                    "txid": available[coordinate].txid,
                                    "vout": available[coordinate].vout,
                                    "value_sats": available[
                                        coordinate
                                    ].value_sats,
                                    "address": available[coordinate].address,
                                    "script_pubkey_hex": available[
                                        coordinate
                                    ].script_pubkey_hex,
                                    "safe": available[coordinate].safe,
                                    "solvable": available[coordinate].solvable,
                                }
                                for coordinate in coordinates
                            ],
                        )
                endpoint = _actor_wallet_endpoint_from_record(wallet)
                core_outpoints = [
                    {"txid": txid, "vout": vout} for txid, vout in coordinates
                ]
                reservations = self._repository.reservations_for_wallet(
                    wallet.actor_ordinal,
                    wallet.wallet_ordinal,
                    include_released=False,
                )
                target = next(
                    (
                        item
                        for item in reservations
                        if item["operation_id"] == operation_id
                    ),
                    None,
                )
                if (
                    target is None
                    or target["state"] != "PREPARING"
                    or target["reservation_handle"] != reservation_handle
                    or target["input_sha256"] != input_sha256
                    or tuple(
                        (str(item["txid"]), int(item["vout"]))
                        for item in target["outpoints"]
                    )
                    != coordinates
                    or any(
                        item is not target and item["state"] != "ACTIVE"
                        for item in reservations
                    )
                ):
                    raise GatewayError("reservation_reconciliation_required")
                active_locks = {
                    (str(item["txid"]), int(item["vout"]))
                    for reservation in reservations
                    if reservation["state"] == "ACTIVE"
                    for item in reservation["outpoints"]
                }
                observed_before = {
                    (str(item["txid"]), int(item["vout"]))
                    for item in self._client.list_lock_unspent(endpoint)
                }
                target_locks = set(coordinates)
                if observed_before == active_locks:
                    self._client.lock_unspent(
                        endpoint,
                        unlock=False,
                        outpoints=core_outpoints,
                    )
                elif observed_before != active_locks | target_locks:
                    raise GatewayError("reservation_reconciliation_required")
                expected_locks = {
                    (str(item["txid"]), int(item["vout"]))
                    for reservation in reservations
                    for item in reservation["outpoints"]
                }
                observed_locks = {
                    (str(item["txid"]), int(item["vout"]))
                    for item in self._client.list_lock_unspent(endpoint)
                }
                if observed_locks != expected_locks:
                    raise GatewayError("reservation_reconciliation_required")
                provisional = UtxoReservationV1(
                    reservation_handle=reservation_handle,
                    wallet_handle=wallet.wallet_handle,
                    state="active",
                    repository_sequence=1,
                    outpoints=request.outpoints,
                )
                sequence = self._repository.activate_reservation(
                    operation_id=operation_id,
                    reservation_handle=reservation_handle,
                    capability_fingerprint=principal.capability_fingerprint,
                    wallet_handle=wallet.wallet_handle,
                    result_value=provisional.model_dump(mode="json"),
                )
                view = provisional.model_copy(update={"repository_sequence": sequence})
                return view
            finally:
                for position in range(len(root)):
                    root[position] = 0
                root.clear()
                for position in range(len(secret)):
                    secret[position] = 0
                secret.clear()

    def release_reservation(
        self,
        context: ActorAuthorizationContextV1,
        secret_buffer: ActorCapabilitySecretBuffer,
        wallet_handle: str,
        reservation_handle: str,
        request: ReleaseUtxoReservationRequestV1,
    ) -> UtxoReservationV1:
        require_route_scope(context, ActorAuthorizationScopeV1.RESERVATION_RELEASE)
        wallet = require_owned_wallet(context, wallet_handle)
        principal = require_actor_principal(context)
        with self._wallet_lock(wallet.actor_ordinal, wallet.wallet_ordinal):
            operation_input = {
                "idempotency_key": request.idempotency_key,
                "reservation_handle": reservation_handle,
            }
            expected_request_sha256 = _operation_request_sha256(operation_input)
            existing = self._repository.find_operation(
                principal.actor_ordinal,
                "release_reservation",
                request.idempotency_key,
            )
            if existing is not None:
                if existing.get("request_sha256") != expected_request_sha256:
                    raise GatewayError("idempotency_conflict")
                if existing.get("state") == "COMMITTED":
                    replay = self._replay_result(
                        existing, expected_request_sha256
                    )
                    if replay is None:
                        raise GatewayError("wallet_repository_invalid")
                    return UtxoReservationV1.model_validate(replay)
                if existing.get("state") != "PREPARING":
                    raise GatewayError("wallet_repository_invalid")
            self._require_only_recovery_operation(
                self._preparing_for_wallet(
                    wallet.actor_ordinal,
                    wallet.wallet_ordinal,
                ),
                existing,
            )
            records = {
                str(item["reservation_handle"]): item
                for item in self._repository.reservations_for_wallet(
                    wallet.actor_ordinal,
                    wallet.wallet_ordinal,
                )
            }
            record = records.get(reservation_handle)
            if record is None:
                raise GatewayError("authorization_denied")
            if record["state"] not in {"ACTIVE", "RELEASING"}:
                raise GatewayError("reservation_state_conflict")
            if record["state"] == "RELEASING" and existing is None:
                raise GatewayError("reservation_reconciliation_required")
            outpoints = tuple(
                OutpointRefV1(txid=item["txid"], vout=item["vout"])
                for item in record["outpoints"]
            )
            if not outpoints:
                raise GatewayError("wallet_repository_invalid")
            secret = bytearray(secret_buffer.copy_for_derivation())
            try:
                operation_id, _digest, request_sha256 = phase04_operation_identity(
                    bytes(secret),
                    "release_reservation",
                    wallet.wallet_ordinal,
                    request.idempotency_key,
                    operation_input,
                )
                if request_sha256 != expected_request_sha256:
                    raise GatewayError("wallet_repository_invalid")
                if existing is not None and existing.get("operation_id") != operation_id:
                    raise GatewayError("idempotency_conflict")
                self._repository.begin_operation(
                    operation_id=operation_id,
                    actor_ordinal=wallet.actor_ordinal,
                    wallet_ordinal=wallet.wallet_ordinal,
                    operation_kind="release_reservation",
                    idempotency_key=request.idempotency_key,
                    request_sha256=request_sha256,
                )
                if record["state"] == "ACTIVE":
                    releasing = self._repository.begin_release(
                        reservation_handle,
                        wallet.actor_ordinal,
                        wallet.wallet_ordinal,
                    )
                    if releasing != outpoints:
                        raise GatewayError("wallet_repository_invalid")
                endpoint = _actor_wallet_endpoint_from_record(wallet)
                remaining = {
                    (str(item["txid"]), int(item["vout"]))
                    for reservation in self._repository.reservations_for_wallet(
                        wallet.actor_ordinal, wallet.wallet_ordinal
                    )
                    if reservation["state"] == "ACTIVE"
                    for item in reservation["outpoints"]
                }
                observed_before = {
                    (str(item["txid"]), int(item["vout"]))
                    for item in self._client.list_lock_unspent(endpoint)
                }
                target = {(item.txid, item.vout) for item in outpoints}
                if observed_before == remaining | target:
                    self._client.lock_unspent(
                        endpoint,
                        unlock=True,
                        outpoints=[
                            {"txid": item.txid, "vout": item.vout}
                            for item in outpoints
                        ],
                    )
                elif observed_before != remaining:
                    raise GatewayError("reservation_reconciliation_required")
                observed = {
                    (str(item["txid"]), int(item["vout"]))
                    for item in self._client.list_lock_unspent(endpoint)
                }
                if remaining != observed:
                    raise GatewayError("reservation_reconciliation_required")
                provisional = UtxoReservationV1(
                    reservation_handle=reservation_handle,
                    wallet_handle=wallet.wallet_handle,
                    state="released",
                    repository_sequence=1,
                    outpoints=outpoints,
                )
                sequence = self._repository.finish_release(
                    operation_id=operation_id,
                    reservation_handle=reservation_handle,
                    capability_fingerprint=principal.capability_fingerprint,
                    wallet_handle=wallet.wallet_handle,
                    result_value=provisional.model_dump(mode="json"),
                )
                return provisional.model_copy(
                    update={"repository_sequence": sequence}
                )
            finally:
                for position in range(len(secret)):
                    secret[position] = 0
                secret.clear()

    def _reconcile_wallet_reservations(
        self,
        wallet: ActorWalletRecordV1,
        operation: Mapping[str, object] | None,
    ) -> None:
        endpoint = _actor_wallet_endpoint_from_record(wallet)
        records = self._repository.reservations_for_wallet(
            wallet.actor_ordinal,
            wallet.wallet_ordinal,
            include_released=False,
        )
        kind = None if operation is None else str(operation["operation_kind"])
        if kind not in {
            None,
            "create_address",
            "create_reservation",
            "release_reservation",
        }:
            raise GatewayError("operation_reconciliation_required")

        release_target: Mapping[str, object] | None = None
        if kind == "release_reservation":
            matches = tuple(
                record
                for record in records
                if record["state"] in {"ACTIVE", "RELEASING"}
                and _operation_request_sha256(
                    {
                        "idempotency_key": str(operation["idempotency_key"]),
                        "reservation_handle": str(
                            record["reservation_handle"]
                        ),
                    }
                )
                == operation["request_sha256"]
            )
            if len(matches) != 1:
                raise GatewayError("reservation_reconciliation_required")
            release_target = matches[0]
            if release_target["state"] == "ACTIVE":
                self._repository.begin_release(
                    str(release_target["reservation_handle"]),
                    wallet.actor_ordinal,
                    wallet.wallet_ordinal,
                )
                records = self._repository.reservations_for_wallet(
                    wallet.actor_ordinal,
                    wallet.wallet_ordinal,
                    include_released=False,
                )
                release_target = next(
                    record
                    for record in records
                    if record["reservation_handle"]
                    == release_target["reservation_handle"]
                )

        transitional = tuple(
            record
            for record in records
            if record["state"] in {"PREPARING", "RELEASING"}
        )
        if len(transitional) > 1:
            raise GatewayError("reservation_reconciliation_required")
        active_coordinates = {
            (str(item["txid"]), int(item["vout"]))
            for record in records
            if record["state"] == "ACTIVE"
            for item in record["outpoints"]
        }
        observed = {
            (str(item["txid"]), int(item["vout"]))
            for item in self._client.list_lock_unspent(endpoint)
        }
        principal = self._repository.principal_for_actor(wallet.actor_ordinal)
        if principal is None or principal.adoption_status != "ADOPTED":
            raise GatewayError("authorization_denied")

        if transitional and transitional[0]["state"] == "PREPARING":
            record = transitional[0]
            if (
                kind != "create_reservation"
                or operation is None
                or record["operation_id"] != operation["operation_id"]
            ):
                raise GatewayError("reservation_reconciliation_required")
            outpoints = tuple(
                OutpointRefV1(txid=item["txid"], vout=item["vout"])
                for item in record["outpoints"]
            )
            target = {(item.txid, item.vout) for item in outpoints}
            if not outpoints or target & active_coordinates:
                raise GatewayError("reservation_reconciliation_required")
            if observed == active_coordinates:
                self._client.lock_unspent(
                    endpoint,
                    unlock=False,
                    outpoints=[
                        {"txid": item.txid, "vout": item.vout}
                        for item in outpoints
                    ],
                )
            elif observed != active_coordinates | target:
                raise GatewayError("reservation_reconciliation_required")
            expected = active_coordinates | target
            if {
                (str(item["txid"]), int(item["vout"]))
                for item in self._client.list_lock_unspent(endpoint)
            } != expected:
                raise GatewayError("reservation_reconciliation_required")
            provisional = UtxoReservationV1(
                reservation_handle=str(record["reservation_handle"]),
                wallet_handle=wallet.wallet_handle,
                state="active",
                repository_sequence=1,
                outpoints=outpoints,
            )
            self._repository.activate_reservation(
                operation_id=str(operation["operation_id"]),
                reservation_handle=str(record["reservation_handle"]),
                capability_fingerprint=principal.capability_fingerprint,
                wallet_handle=wallet.wallet_handle,
                result_value=provisional.model_dump(mode="json"),
            )
        elif transitional and transitional[0]["state"] == "RELEASING":
            record = transitional[0]
            if (
                kind != "release_reservation"
                or operation is None
                or release_target is None
                or record["reservation_handle"]
                != release_target["reservation_handle"]
            ):
                raise GatewayError("reservation_reconciliation_required")
            outpoints = tuple(
                OutpointRefV1(txid=item["txid"], vout=item["vout"])
                for item in record["outpoints"]
            )
            target = {(item.txid, item.vout) for item in outpoints}
            if not outpoints:
                raise GatewayError("reservation_reconciliation_required")
            if observed == active_coordinates | target:
                self._client.lock_unspent(
                    endpoint,
                    unlock=True,
                    outpoints=[
                        {"txid": item.txid, "vout": item.vout}
                        for item in outpoints
                    ],
                )
            elif observed != active_coordinates:
                raise GatewayError("reservation_reconciliation_required")
            if {
                (str(item["txid"]), int(item["vout"]))
                for item in self._client.list_lock_unspent(endpoint)
            } != active_coordinates:
                raise GatewayError("reservation_reconciliation_required")
            provisional = UtxoReservationV1(
                reservation_handle=str(record["reservation_handle"]),
                wallet_handle=wallet.wallet_handle,
                state="released",
                repository_sequence=1,
                outpoints=outpoints,
            )
            self._repository.finish_release(
                operation_id=str(operation["operation_id"]),
                reservation_handle=str(record["reservation_handle"]),
                capability_fingerprint=principal.capability_fingerprint,
                wallet_handle=wallet.wallet_handle,
                result_value=provisional.model_dump(mode="json"),
            )

        stable = self._repository.reservations_for_wallet(
            wallet.actor_ordinal,
            wallet.wallet_ordinal,
            include_released=False,
        )
        if any(
            record["state"] != "ACTIVE"
            for record in stable
        ):
            raise GatewayError("reservation_reconciliation_required")
        expected = {
            (str(item["txid"]), int(item["vout"]))
            for record in stable
            for item in record["outpoints"]
        }
        if {
            (str(item["txid"]), int(item["vout"]))
            for item in self._client.list_lock_unspent(endpoint)
        } != expected:
            raise GatewayError("reservation_reconciliation_required")

    def reconcile_runtime(self) -> None:
        if self._repository.adoption_state().value != "ADOPTED":
            raise GatewayError("actor_adoption_required")
        wallets = self._repository.all_wallets()
        wallet_by_coordinate = {
            (wallet.actor_ordinal, wallet.wallet_ordinal): wallet
            for wallet in wallets
        }
        preparing = self._repository.preparing_operations()
        pending_wallet_creates: dict[int, dict[str, object]] = {}
        pending_by_wallet: dict[tuple[int, int], dict[str, object]] = {}
        for operation in preparing:
            coordinate = (
                int(operation["actor_ordinal"]),
                int(operation["wallet_ordinal"]),
            )
            if operation["operation_kind"] == "create_wallet":
                actor_ordinal = coordinate[0]
                committed = self._repository.wallets_for_actor(actor_ordinal)
                if (
                    actor_ordinal in pending_wallet_creates
                    or coordinate in wallet_by_coordinate
                    or coordinate[1] != len(committed)
                    or coordinate[1]
                    >= self._config.maximum_wallets_per_actor
                ):
                    raise GatewayError("operation_reconciliation_required")
                pending_wallet_creates[actor_ordinal] = operation
            else:
                if (
                    coordinate not in wallet_by_coordinate
                    or coordinate in pending_by_wallet
                ):
                    raise GatewayError("operation_reconciliation_required")
                pending_by_wallet[coordinate] = operation

        expected_names = {wallet.core_wallet_name for wallet in wallets}
        administrative = {
            wallet_endpoint(
                self._config.scenario_id,
                "technical_mining_v1",
            ).internal_name,
            wallet_endpoint(
                self._config.scenario_id,
                "government_treasury_v1",
            ).internal_name,
        }
        loaded_values = self._client.list_wallets()
        directory_values = self._client.list_wallet_dir()
        loaded_names = set(loaded_values)
        directory_names = set(directory_values)
        extras = loaded_names - expected_names - administrative
        if (
            len(loaded_values) != len(loaded_names)
            or len(directory_values) != len(directory_names)
            or directory_names != loaded_names
            or not (expected_names | administrative) <= loaded_names
            or len(extras) > len(pending_wallet_creates)
            or any(
                re.fullmatch(r"p4w_[0-9a-f]{32}", name) is None
                for name in extras
            )
        ):
            raise GatewayError("wallet_state_mismatch")

        for wallet in wallets:
            coordinate = (wallet.actor_ordinal, wallet.wallet_ordinal)
            with self._wallet_lock(*coordinate):
                self._reconcile_wallet_reservations(
                    wallet,
                    pending_by_wallet.get(coordinate),
                )

        remaining = self._repository.preparing_operations()
        remaining_by_wallet: dict[tuple[int, int], dict[str, object]] = {}
        for operation in remaining:
            if operation["operation_kind"] == "release_reservation":
                raise GatewayError("reservation_reconciliation_required")
            if operation["operation_kind"] == "create_wallet":
                continue
            coordinate = (
                int(operation["actor_ordinal"]),
                int(operation["wallet_ordinal"]),
            )
            if coordinate in remaining_by_wallet:
                raise GatewayError("operation_reconciliation_required")
            remaining_by_wallet[coordinate] = operation

        for wallet in wallets:
            endpoint = _actor_wallet_endpoint_from_record(wallet)
            info = self._client.get_wallet_info(endpoint)
            if (
                info.get("walletname") != wallet.core_wallet_name
                or info.get("private_keys_enabled") is not True
                or info.get("descriptors") is not True
                or info.get("unlocked_until", 0) != 0
            ):
                raise GatewayError("wallet_state_mismatch")
            addresses = self._repository.addresses_for_wallet(
                wallet.actor_ordinal, wallet.wallet_ordinal
            )
            expected_fingerprint = phase04_descriptor_set_fingerprint(
                _descriptor_records(addresses)
            )
            if expected_fingerprint != wallet.descriptor_set_fingerprint:
                raise GatewayError("wallet_state_mismatch")
            listed = self._client.list_descriptors(endpoint).get("descriptors")
            if not isinstance(listed, list) or any(
                not isinstance(item, dict)
                or not isinstance(item.get("desc"), str)
                for item in listed
            ):
                raise GatewayError("core_protocol_invalid")
            observed_descriptors = {str(item["desc"]) for item in listed}
            expected_descriptors = {
                descriptor for _record, descriptor in addresses
            }
            pending = remaining_by_wallet.get(
                (wallet.actor_ordinal, wallet.wallet_ordinal)
            )
            allowed_extra = (
                1
                if pending is not None
                and pending["operation_kind"] == "create_address"
                else 0
            )
            if (
                len(observed_descriptors) != len(listed)
                or not expected_descriptors <= observed_descriptors
                or len(observed_descriptors - expected_descriptors)
                > allowed_extra
            ):
                raise GatewayError("wallet_state_mismatch")
            for record, _descriptor in addresses:
                address_info = self._client.get_address_info(endpoint, record.address)
                if not _is_exact_owned_p2wpkh(
                    address_info, record.script_pubkey_hex
                ):
                    raise GatewayError("wallet_state_mismatch")


__all__ = [
    "ActorWalletConfigError",
    "ActorWalletService",
    "actor_wallet_config_sha256",
    "load_actor_wallet_config",
]
