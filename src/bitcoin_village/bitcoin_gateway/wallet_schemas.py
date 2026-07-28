"""Strict public and private schemas for Phase 4 actor-wallet isolation."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    StringConstraints,
    field_validator,
    model_validator,
)

STRICT_MODEL = ConfigDict(
    strict=True,
    frozen=True,
    extra="forbid",
    hide_input_in_errors=True,
)

AsciiIdempotencyKey = Annotated[
    str,
    StringConstraints(
        min_length=16,
        max_length=64,
        pattern=r"^[a-z0-9][a-z0-9_-]*$",
    ),
]
Txid = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
BlockHash = Txid
Address = Annotated[
    str,
    StringConstraints(pattern=r"^bcrt1q[ac-hj-np-z02-9]{38}$"),
]
ScriptPubKey = Annotated[str, StringConstraints(pattern=r"^0014[0-9a-f]{40}$")]
WalletHandle = Annotated[str, StringConstraints(pattern=r"^aw_[0-9a-f]{24}$")]
AddressHandle = Annotated[str, StringConstraints(pattern=r"^aa_[0-9a-f]{24}$")]
ReservationHandle = Annotated[str, StringConstraints(pattern=r"^ar_[0-9a-f]{32}$")]
OperationId = Annotated[str, StringConstraints(pattern=r"^ao_[0-9a-f]{64}$")]
AuditEventId = Annotated[str, StringConstraints(pattern=r"^ae_[0-9a-f]{64}$")]
CapabilityFingerprint = Annotated[
    str,
    StringConstraints(pattern=r"^cf_sha256:[0-9a-f]{64}$"),
]
DescriptorSetFingerprint = Annotated[
    str,
    StringConstraints(pattern=r"^ds_sha256:[0-9a-f]{64}$"),
]
RepositoryTerminalFingerprint = Annotated[
    str,
    StringConstraints(pattern=r"^rt_sha256:[0-9a-f]{64}$"),
]
Sha256Identity = Annotated[
    str,
    StringConstraints(pattern=r"^sha256:[0-9a-f]{64}$"),
]
GitObjectId = Annotated[
    str,
    StringConstraints(pattern=r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$"),
]
SafeIdentifier = Annotated[
    str,
    StringConstraints(min_length=1, max_length=96, pattern=r"^[a-z0-9][a-z0-9_-]*$"),
]


class ActorWalletConfigV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["actor-wallet-config-v1"]
    scenario_id: Literal["closed_supply_150m_v1"]
    actor_wallet_policy_id: Literal["actor_wallet_isolation_v1"]
    capability_policy_id: Literal["deterministic_actor_bearer_v1"]
    wallet_domain_policy_id: Literal["capability_derived_actor_wallets_v1"]
    address_policy_id: Literal["deterministic_single_key_p2wpkh_v1"]
    identifier_policy_id: Literal["frozen_phase04_identifiers_v1"]
    private_path_policy_id: Literal["fixed_phase04_private_paths_v1"]
    reservation_policy_id: Literal["explicit_persistent_core_lock_v1"]
    wallet_snapshot_policy_id: Literal["unlocked_locked_union_v1"]
    balance_policy_id: Literal["integer_utxo_partition_v1"]
    utxo_ordering_policy_id: Literal["txid_vout_lexicographic_v1"]
    history_ordering_policy_id: Literal["chain_position_txid_vout_v1"]
    initial_wallets_per_actor: Literal[1]
    maximum_wallets_per_actor: Literal[4]
    bootstrap_wallet_ordinal: Literal[0]
    bootstrap_rescan_start_height: Literal[0]
    bootstrap_rescan_stop_height: Literal[102]
    maximum_history_entries: Literal[1024]
    maximum_outpoints_per_reservation: Literal[64]
    reservation_auto_expiry: Literal[False]
    include_unconfirmed_utxos: Literal[True]
    include_unsafe_unconfirmed_utxos: Literal[True]
    wallet_snapshot_max_attempts: Literal[3]
    script_type: Literal["p2wpkh"]
    network: Literal["regtest"]


class OutpointRefV1(BaseModel):
    model_config = STRICT_MODEL

    txid: Txid
    vout: Annotated[int, Field(ge=0, le=0xFFFFFFFF)]


class CreateActorWalletRequestV1(BaseModel):
    model_config = STRICT_MODEL

    idempotency_key: AsciiIdempotencyKey


class CreateActorAddressRequestV1(BaseModel):
    model_config = STRICT_MODEL

    idempotency_key: AsciiIdempotencyKey
    branch: Literal["receive", "change"]


class CreateUtxoReservationRequestV1(BaseModel):
    model_config = STRICT_MODEL

    idempotency_key: AsciiIdempotencyKey
    outpoints: tuple[OutpointRefV1, ...]

    @field_validator("outpoints", mode="before")
    @classmethod
    def _freeze_outpoints(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @model_validator(mode="after")
    def _bounded_unique_vector(self) -> "CreateUtxoReservationRequestV1":
        if not 1 <= len(self.outpoints) <= 64:
            raise ValueError("outpoint count invalid")
        coordinates = tuple((item.txid, item.vout) for item in self.outpoints)
        if len(coordinates) != len(set(coordinates)):
            raise ValueError("duplicate outpoint")
        return self


class ReleaseUtxoReservationRequestV1(BaseModel):
    model_config = STRICT_MODEL

    idempotency_key: AsciiIdempotencyKey


class ActorWalletViewV1(BaseModel):
    model_config = STRICT_MODEL

    wallet_handle: WalletHandle
    ordinal: Annotated[int, Field(ge=0, le=3)]
    default_wallet: bool
    address_count: Annotated[int, Field(ge=0)]
    active_reservation_count: Annotated[int, Field(ge=0)]
    validity_status: Literal["verified"]


class ActorWalletListViewV1(BaseModel):
    model_config = STRICT_MODEL

    wallets: tuple[ActorWalletViewV1, ...]
    maximum_wallet_count: Literal[4]
    remaining_wallet_count: Annotated[int, Field(ge=0, le=3)]

    @field_validator("wallets", mode="before")
    @classmethod
    def _freeze_wallets(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @model_validator(mode="after")
    def _ordered(self) -> "ActorWalletListViewV1":
        ordinals = tuple(item.ordinal for item in self.wallets)
        if (
            not 1 <= len(ordinals) <= 4
            or ordinals != tuple(sorted(ordinals))
            or len(ordinals) != len(set(ordinals))
        ):
            raise ValueError("wallet order invalid")
        if self.remaining_wallet_count != 4 - len(self.wallets):
            raise ValueError("wallet count invalid")
        return self


class ActorAddressViewV1(BaseModel):
    model_config = STRICT_MODEL

    address_handle: AddressHandle
    wallet_handle: WalletHandle
    address: Address
    branch: Literal["receive", "change"] | None
    index: Annotated[int, Field(ge=0, le=0xFFFFFFFF)]
    creation_operation_id: OperationId | None
    receive_count: Annotated[int, Field(ge=0)]
    spend_count: Annotated[int, Field(ge=0)]
    first_block_height: Annotated[int, Field(ge=0)] | None
    last_block_height: Annotated[int, Field(ge=0)] | None

    @model_validator(mode="after")
    def _creation_and_height_pairs(self) -> "ActorAddressViewV1":
        if (self.branch is None) != (self.creation_operation_id is None):
            raise ValueError("address creation fields invalid")
        if (self.first_block_height is None) != (
            self.last_block_height is None
        ):
            raise ValueError("address height fields invalid")
        if (
            self.first_block_height is not None
            and self.last_block_height is not None
            and self.first_block_height > self.last_block_height
        ):
            raise ValueError("address height order invalid")
        return self


class ActorAddressListViewV1(BaseModel):
    model_config = STRICT_MODEL

    wallet_handle: WalletHandle
    addresses: tuple[ActorAddressViewV1, ...]

    @field_validator("addresses", mode="before")
    @classmethod
    def _freeze_addresses(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @model_validator(mode="after")
    def _ordered_unique(self) -> "ActorAddressListViewV1":
        coordinates = tuple(
            (
                {None: 0, "receive": 1, "change": 2}[item.branch],
                item.index,
            )
            for item in self.addresses
        )
        handles = tuple(item.address_handle for item in self.addresses)
        addresses = tuple(item.address for item in self.addresses)
        if (
            coordinates != tuple(sorted(coordinates))
            or len(handles) != len(set(handles))
            or len(addresses) != len(set(addresses))
            or any(item.wallet_handle != self.wallet_handle for item in self.addresses)
        ):
            raise ValueError("address order invalid")
        return self


class ActorBalanceViewV1(BaseModel):
    model_config = STRICT_MODEL

    wallet_handle: WalletHandle
    confirmed_sats: Annotated[int, Field(ge=0)]
    unconfirmed_sats: Annotated[int, Field(ge=0)]
    reserved_sats: Annotated[int, Field(ge=0)]
    available_sats: Annotated[int, Field(ge=0)]
    total_sats: Annotated[int, Field(ge=0)]
    immature_sats: Literal[0]
    last_processed_block_height: Annotated[int, Field(ge=0)]
    last_processed_block_hash: BlockHash
    validity_status: Literal["verified"]

    @model_validator(mode="after")
    def _partition(self) -> "ActorBalanceViewV1":
        if (
            self.total_sats != self.confirmed_sats + self.unconfirmed_sats
            or self.total_sats != self.reserved_sats + self.available_sats
        ):
            raise ValueError("balance partition invalid")
        return self


class ActorUtxoViewV1(BaseModel):
    model_config = STRICT_MODEL

    wallet_handle: WalletHandle
    txid: Txid
    vout: Annotated[int, Field(ge=0, le=0xFFFFFFFF)]
    value_sats: Annotated[int, Field(gt=0)]
    confirmations: Annotated[int, Field(ge=0)]
    address: Address
    script_type: Literal["p2wpkh"]
    safe: bool
    solvable: bool
    reservation_state: Literal["active"] | None
    reservation_handle: ReservationHandle | None
    address_receive_count: Annotated[int, Field(ge=0)]
    address_spend_count: Annotated[int, Field(ge=0)]
    block_height: Annotated[int, Field(ge=0)] | None
    block_hash: BlockHash | None

    @model_validator(mode="after")
    def _reservation_pair(self) -> "ActorUtxoViewV1":
        if (self.reservation_state is None) != (self.reservation_handle is None):
            raise ValueError("reservation fields invalid")
        if self.confirmations == 0 and (
            self.block_height is not None or self.block_hash is not None
        ):
            raise ValueError("unconfirmed block fields invalid")
        return self


class ActorUtxoListViewV1(BaseModel):
    model_config = STRICT_MODEL

    wallet_handle: WalletHandle
    utxos: tuple[ActorUtxoViewV1, ...]

    @field_validator("utxos", mode="before")
    @classmethod
    def _freeze_utxos(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @model_validator(mode="after")
    def _ordered_unique(self) -> "ActorUtxoListViewV1":
        coordinates = tuple((item.txid, item.vout) for item in self.utxos)
        if coordinates != tuple(sorted(coordinates)) or len(coordinates) != len(
            set(coordinates)
        ):
            raise ValueError("utxo order invalid")
        return self


class ActorHistoryEntryV1(BaseModel):
    model_config = STRICT_MODEL

    block_height: Annotated[int, Field(ge=0)] | None
    block_hash: BlockHash | None
    block_index: Annotated[int, Field(ge=0)] | None
    txid: Txid
    vout: Annotated[int, Field(ge=0, le=0xFFFFFFFF)]
    direction: Literal["receive", "send"]
    value_sats: Annotated[int, Field(gt=0)]
    confirmations: Annotated[int, Field(ge=0)]
    address: Address

    @model_validator(mode="after")
    def _block_fields(self) -> "ActorHistoryEntryV1":
        fields = (self.block_height, self.block_hash, self.block_index)
        if self.confirmations == 0 and any(value is not None for value in fields):
            raise ValueError("unconfirmed history block fields invalid")
        if self.confirmations > 0 and any(value is None for value in fields):
            raise ValueError("confirmed history block fields invalid")
        return self


class ActorHistoryViewV1(BaseModel):
    model_config = STRICT_MODEL

    wallet_handle: WalletHandle
    entries: tuple[ActorHistoryEntryV1, ...]

    @field_validator("entries", mode="before")
    @classmethod
    def _freeze_entries(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @model_validator(mode="after")
    def _ordered_unique(self) -> "ActorHistoryViewV1":
        keys = tuple(
            (
                0 if item.confirmations > 0 else 1,
                item.block_height
                if item.block_height is not None
                else 0x7FFFFFFF,
                item.block_index
                if item.block_index is not None
                else 0x7FFFFFFF,
                item.txid,
                item.vout,
                item.direction,
            )
            for item in self.entries
        )
        if keys != tuple(sorted(keys)) or len(keys) != len(set(keys)):
            raise ValueError("history order invalid")
        return self


class UtxoReservationStateV1(StrEnum):
    PREPARING = "PREPARING"
    ACTIVE = "ACTIVE"
    RELEASING = "RELEASING"
    RELEASED = "RELEASED"


class UtxoReservationV1(BaseModel):
    model_config = STRICT_MODEL

    reservation_handle: ReservationHandle
    wallet_handle: WalletHandle
    state: Literal["active", "released"]
    repository_sequence: Annotated[int, Field(ge=1, le=0xFFFFFFFFFFFFFFFF)]
    outpoints: tuple[OutpointRefV1, ...]

    @field_validator("outpoints", mode="before")
    @classmethod
    def _freeze_outpoints(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value


class UtxoReservationListV1(BaseModel):
    model_config = STRICT_MODEL

    wallet_handle: WalletHandle
    reservations: tuple[UtxoReservationV1, ...]

    @field_validator("reservations", mode="before")
    @classmethod
    def _freeze_reservations(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @model_validator(mode="after")
    def _ordered_unique(self) -> "UtxoReservationListV1":
        keys = tuple(
            (item.repository_sequence, item.reservation_handle)
            for item in self.reservations
        )
        if (
            keys != tuple(sorted(keys))
            or len(keys) != len(set(keys))
            or any(
                item.wallet_handle != self.wallet_handle
                for item in self.reservations
            )
        ):
            raise ValueError("reservation order invalid")
        return self


class ActorCapabilityRecordV1(BaseModel):
    model_config = STRICT_MODEL

    actor_ordinal: Annotated[int, Field(ge=0, le=14)]
    actor_identifier: SafeIdentifier
    capability_fingerprint: CapabilityFingerprint
    adoption_status: Literal["ADOPTED", "DISABLED"]


class ActorWalletRecordV1(BaseModel):
    model_config = STRICT_MODEL

    actor_ordinal: Annotated[int, Field(ge=0, le=14)]
    actor_identifier: SafeIdentifier
    wallet_ordinal: Annotated[int, Field(ge=0, le=3)]
    wallet_handle: WalletHandle
    core_wallet_name: Annotated[
        str, StringConstraints(pattern=r"^p4w_[0-9a-f]{32}$")
    ]
    status: Literal["ACTIVE"]
    descriptor_set_fingerprint: DescriptorSetFingerprint


class ActorAddressRecordV1(BaseModel):
    model_config = STRICT_MODEL

    actor_ordinal: Annotated[int, Field(ge=0, le=14)]
    wallet_ordinal: Annotated[int, Field(ge=0, le=3)]
    source: Literal["bootstrap", "generated"]
    branch: Literal["bootstrap", "receive", "change"]
    address_index: Annotated[int, Field(ge=0, le=0xFFFFFFFF)]
    address_handle: AddressHandle
    address: Address
    script_pubkey_hex: ScriptPubKey
    receive_count: Annotated[int, Field(ge=0)]
    spend_count: Annotated[int, Field(ge=0)]
    first_block_height: Annotated[int, Field(ge=0)] | None
    last_block_height: Annotated[int, Field(ge=0)] | None
    creation_operation_id: OperationId | None


class ActorWalletUtxoRowV1(BaseModel):
    model_config = STRICT_MODEL

    txid: Txid
    vout: Annotated[int, Field(ge=0, le=0xFFFFFFFF)]
    value_sats: Annotated[int, Field(gt=0)]
    confirmations: Annotated[int, Field(ge=0)]
    address: Address
    script_pubkey_hex: ScriptPubKey
    safe: bool
    solvable: bool
    reservation_handle: ReservationHandle | None
    address_receive_count: Annotated[int, Field(ge=0)]
    address_spend_count: Annotated[int, Field(ge=0)]
    block_height: Annotated[int, Field(ge=0)] | None
    block_hash: BlockHash | None


class ActorWalletUtxoSnapshotV1(BaseModel):
    model_config = STRICT_MODEL

    wallet_handle: WalletHandle
    repository_terminal_fingerprint: RepositoryTerminalFingerprint
    mempool_sequence: Annotated[int, Field(ge=0, le=0xFFFFFFFFFFFFFFFF)]
    last_processed_block_height: Annotated[int, Field(ge=0)]
    last_processed_block_hash: BlockHash
    utxos: tuple[ActorWalletUtxoRowV1, ...]

    @field_validator("utxos", mode="before")
    @classmethod
    def _freeze_utxos(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @model_validator(mode="after")
    def _ordered_unique(self) -> "ActorWalletUtxoSnapshotV1":
        coordinates = tuple((item.txid, item.vout) for item in self.utxos)
        if coordinates != tuple(sorted(coordinates)) or len(coordinates) != len(
            set(coordinates)
        ):
            raise ValueError("snapshot order invalid")
        return self


class ActorWalletOperationV1(BaseModel):
    model_config = STRICT_MODEL

    operation_id: OperationId
    actor_ordinal: Annotated[int, Field(ge=0, le=14)]
    wallet_ordinal: Annotated[int, Field(ge=0, le=3)]
    operation_kind: Literal[
        "create_wallet",
        "create_address",
        "create_reservation",
        "release_reservation",
    ]
    idempotency_key: AsciiIdempotencyKey
    request_sha256: Sha256Identity
    result_sha256: Sha256Identity
    state: Literal["COMMITTED"]
    repository_sequence: Annotated[int, Field(ge=1, le=0xFFFFFFFFFFFFFFFF)]


class ActorWalletAuditEventV1(BaseModel):
    model_config = STRICT_MODEL

    audit_sequence: Annotated[int, Field(ge=1, le=0xFFFFFFFFFFFFFFFF)]
    audit_event_id: AuditEventId
    previous_audit_digest: Sha256Identity | None
    safe_audit_payload: dict[str, str | None]


class ActorWalletAdoptionStateV1(StrEnum):
    NOT_ADOPTED = "NOT_ADOPTED"
    ADOPTING = "ADOPTING"
    ADOPTED = "ADOPTED"
    FAILED_CLOSED = "FAILED_CLOSED"


class ActorCapabilityBundleEntryV1(BaseModel):
    model_config = STRICT_MODEL

    actor_identifier: SafeIdentifier
    capability_token: SecretStr = Field(repr=False)


class ActorCapabilityBundleV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["actor-capability-bundle-v1"]
    scenario_id: Literal["closed_supply_150m_v1"]
    capability_policy_id: Literal["deterministic_actor_bearer_v1"]
    actors: tuple[ActorCapabilityBundleEntryV1, ...]

    @field_validator("actors", mode="before")
    @classmethod
    def _freeze_actors(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    def __repr__(self) -> str:
        return "ActorCapabilityBundleV1(<redacted>)"

    __str__ = __repr__


class ActorWalletAdoptionManifestV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["actor-wallet-adoption-manifest-v1"]
    scenario_id: Literal["closed_supply_150m_v1"]
    phase3_manifest_hash: Sha256Identity
    approved_plan_sha256: Sha256Identity
    implementation_base_commit: GitObjectId
    source_tree_oid: GitObjectId
    source_inventory_sha256: Sha256Identity
    config_sha256: Sha256Identity
    gateway_image_digest: Sha256Identity
    python_version: Literal["3.12.13"]
    core_version: Literal["30.3"]
    actor_wallet_policy_id: Literal["actor_wallet_isolation_v1"]
    capability_policy_id: Literal["deterministic_actor_bearer_v1"]
    wallet_domain_policy_id: Literal["capability_derived_actor_wallets_v1"]
    address_policy_id: Literal["deterministic_single_key_p2wpkh_v1"]
    identifier_policy_id: Literal["frozen_phase04_identifiers_v1"]
    private_path_policy_id: Literal["fixed_phase04_private_paths_v1"]
    reservation_policy_id: Literal["explicit_persistent_core_lock_v1"]
    wallet_snapshot_policy_id: Literal["unlocked_locked_union_v1"]
    balance_policy_id: Literal["integer_utxo_partition_v1"]
    utxo_ordering_policy_id: Literal["txid_vout_lexicographic_v1"]
    history_ordering_policy_id: Literal["chain_position_txid_vout_v1"]
    repository_terminal_fingerprint: RepositoryTerminalFingerprint
    actor_count: Literal[15]
    wallet_count: Literal[15]
    bootstrap_outpoint_count: Literal[60]
    actor_sats: Literal[136000000]
    final_height: Literal[102]
    best_block_hash: BlockHash
    mempool_size: Literal[0]
    chain_unchanged: Literal[True]


class ActorWalletAdoptionManifestEnvelopeV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["actor-wallet-adoption-manifest-envelope-v1"]
    manifest: ActorWalletAdoptionManifestV1
    manifest_hash: Sha256Identity


__all__ = [
    "ActorAddressListViewV1",
    "ActorAddressRecordV1",
    "ActorAddressViewV1",
    "ActorBalanceViewV1",
    "ActorCapabilityBundleEntryV1",
    "ActorCapabilityBundleV1",
    "ActorCapabilityRecordV1",
    "ActorHistoryEntryV1",
    "ActorHistoryViewV1",
    "ActorUtxoListViewV1",
    "ActorUtxoViewV1",
    "ActorWalletAdoptionManifestEnvelopeV1",
    "ActorWalletAdoptionManifestV1",
    "ActorWalletAdoptionStateV1",
    "ActorWalletAuditEventV1",
    "ActorWalletConfigV1",
    "ActorWalletListViewV1",
    "ActorWalletOperationV1",
    "ActorWalletRecordV1",
    "ActorWalletUtxoRowV1",
    "ActorWalletUtxoSnapshotV1",
    "ActorWalletViewV1",
    "CreateActorAddressRequestV1",
    "CreateActorWalletRequestV1",
    "CreateUtxoReservationRequestV1",
    "OutpointRefV1",
    "ReleaseUtxoReservationRequestV1",
    "UtxoReservationListV1",
    "UtxoReservationStateV1",
    "UtxoReservationV1",
]
