"""Strict Phase 3 gateway, bootstrap, journal, and manifest schemas."""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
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
Hex64 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
GitObjectId = Annotated[str, StringConstraints(pattern=r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")]
Sha256Identity = Annotated[str, StringConstraints(pattern=r"^sha256:[0-9a-f]{64}$")]
SafeIdentifier = Annotated[
    str,
    StringConstraints(min_length=1, max_length=96, pattern=r"^[a-z0-9][a-z0-9_-]*$"),
]
Txid = Hex64

CANONICAL_ACTORS: tuple[tuple[str, int], ...] = (
    ("ada", 18_000_000),
    ("biel", 4_500_000),
    ("carla", 4_000_000),
    ("didac", 14_000_000),
    ("elena", 10_000_000),
    ("ferran", 20_000_000),
    ("gina", 8_000_000),
    ("hugo", 9_000_000),
    ("iris", 12_000_000),
    ("jordi", 11_000_000),
    ("laia", 10_000_000),
    ("marc", 5_500_000),
    ("nuria", 7_000_000),
    ("oriol", 2_000_000),
    ("paula", 1_000_000),
)
SPLIT_LABELS: tuple[str, ...] = ("split_40", "split_30", "split_20", "split_10")


class BootstrapStateV1(StrEnum):
    EMPTY = "EMPTY"
    ROOT_READY = "ROOT_READY"
    ADMIN_WALLETS_READY = "ADMIN_WALLETS_READY"
    ACTOR_DESTINATIONS_READY = "ACTOR_DESTINATIONS_READY"
    MATURITY_IN_PROGRESS = "MATURITY_IN_PROGRESS"
    MATURITY_COMPLETE = "MATURITY_COMPLETE"
    DISTRIBUTION_IN_MEMPOOL = "DISTRIBUTION_IN_MEMPOOL"
    CONFIRMED = "CONFIRMED"
    SEALED = "SEALED"
    FAILED_CLOSED = "FAILED_CLOSED"


class ActorAllocationV1(BaseModel):
    model_config = STRICT_MODEL

    actor_identifier: SafeIdentifier
    balance_sats: Annotated[int, Field(gt=0, le=21_000_000_000_000_00)]


class BootstrapConfigV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["bootstrap-config-v1"]
    scenario_id: Literal["closed_supply_150m_v1"]
    bootstrap_policy_id: Literal["closed_supply_bootstrap_v1"]
    geometry_id: Literal["four_split_40_30_20_10_v1"]
    actor_provisioning_policy_id: Literal["deterministic_actor_roots_v1"]
    provisioning_secret_boundary_policy_id: Literal["gpg_symmetric_aes256_s2k_v1"]
    actor_output_classification: Literal["direct_actor_economic_v1"]
    economic_output_ordering_policy_id: Literal["actor_hmac_slot_permutation_v1"]
    fee_policy_id: Literal["bootstrap_actual_vsize_1satvb_v1"]
    gateway_python_version: Literal["3.12.13"]
    gateway_python_image_locator: Literal["python:3.12.13-slim-bookworm"]
    initial_mock_time: Literal[1767225600]
    block_interval_seconds: Literal[600]
    maturity_block_count: Literal[101]
    confirmation_block_count: Literal[1]
    behavioral_measurement_start_height: Literal[103]
    behavioral_measurement_start_height_policy_id: Literal[
        "after_last_bootstrap_confirmation_v1"
    ]
    bootstrap_history_visibility: Literal[
        "government_full_chain_no_private_mapping_v1"
    ]
    bootstrap_transaction_classification: Literal[
        "exclude_bootstrap_from_behavioral_metrics_v1"
    ]
    government_allocation_sats: Literal[14000000]
    actors: tuple[ActorAllocationV1, ...]
    economic_supply_sats: Literal[150000000]
    bitcoin_core_release: Literal["30.3"]
    bitcoin_core_version: Literal[300300]
    bitcoin_core_subversion: Literal["/Satoshi:30.3.0/"]
    bitcoin_core_image_digest: Literal[
        "sha256:ececbf98a5c6a47c0fcfc41703f6913d204b799e6fb1c31f8b84d8a658d59635"
    ]
    bitcoin_core_archive_sha256: Literal[
        "4753cd70416c629a2090503e8545a3c05e94a0f5037f8fb97b4c35c6e1afee0e"
    ]
    bitcoin_core_base_digest: Literal[
        "sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818"
    ]
    regtest_genesis_hash: Literal[
        "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206"
    ]

    @field_validator("actors", mode="before")
    @classmethod
    def _freeze_actor_list(cls, value: object) -> object:
        if isinstance(value, list):
            return tuple(value)
        return value

    @model_validator(mode="after")
    def _canonical_equations(self) -> "BootstrapConfigV1":
        observed = tuple(
            (actor.actor_identifier, actor.balance_sats) for actor in self.actors
        )
        if observed != CANONICAL_ACTORS:
            raise ValueError("canonical actor order or allocation mismatch")
        if sum(value for _identifier, value in observed) != 136_000_000:
            raise ValueError("actor allocation mismatch")
        if (
            self.government_allocation_sats
            + sum(value for _identifier, value in observed)
            != self.economic_supply_sats
        ):
            raise ValueError("economic supply mismatch")
        if (
            self.maturity_block_count
            + self.confirmation_block_count
            + 1
            != self.behavioral_measurement_start_height
        ):
            raise ValueError("measurement start mismatch")
        return self


class SourceIdentityV1(BaseModel):
    model_config = STRICT_MODEL

    implementation_base_commit: GitObjectId
    source_tree_oid: GitObjectId
    source_inventory_sha256: Sha256Identity


class PythonPlatformIdentityV1(BaseModel):
    model_config = STRICT_MODEL

    platform: Literal["linux/amd64", "linux/arm64/v8"]
    manifest_digest: Sha256Identity
    config_digest: Sha256Identity
    layer_digests: tuple[Sha256Identity, ...]


class PythonBaseIdentityV1(BaseModel):
    model_config = STRICT_MODEL

    locator: Literal["python:3.12.13-slim-bookworm"]
    index_digest: Sha256Identity
    platforms: tuple[PythonPlatformIdentityV1, ...]


class CoreReadinessV1(BaseModel):
    model_config = STRICT_MODEL

    version: Literal[300300]
    subversion: Literal["/Satoshi:30.3.0/"]
    chain: Literal["regtest"]
    height: Annotated[int, Field(ge=0, le=1_000_000)]
    best_block_hash: Hex64
    txindex_synced: bool
    mempool_size: Annotated[int, Field(ge=0)]


class Phase2BaselineV1(BaseModel):
    model_config = STRICT_MODEL

    height: Literal[0]
    best_block_hash: Literal[
        "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206"
    ]
    wallet_count: Literal[0]
    mempool_size: Literal[0]
    mock_time: Literal[1767225600]


class WalletRefV1(BaseModel):
    model_config = STRICT_MODEL

    identity_id: Literal["technical_mining_v1", "government_treasury_v1"]
    public_fingerprint: Hex64


class AddressRefV1(BaseModel):
    model_config = STRICT_MODEL

    identity_id: Literal["technical_mining_v1", "government_treasury_v1"]
    purpose: Literal["mining", "change", "receive"]
    index: Literal[0]
    address: Annotated[str, StringConstraints(pattern=r"^bcrt1q[ac-hj-np-z02-9]{38}$")]
    script_pub_key: Annotated[str, StringConstraints(pattern=r"^0014[0-9a-f]{40}$")]
    descriptor_fingerprint: Hex64
    address_fingerprint: Hex64
    script_fingerprint: Hex64


class ActorDestinationRefV1(BaseModel):
    model_config = STRICT_MODEL

    actor_identifier: SafeIdentifier
    logical_slot_index: Annotated[int, Field(ge=0, le=59)]
    split_label: Literal["split_40", "split_30", "split_20", "split_10"]
    public_descriptor_fingerprint: Hex64
    address: Annotated[str, StringConstraints(pattern=r"^bcrt1q[ac-hj-np-z02-9]{38}$")]
    script_pub_key: Annotated[str, StringConstraints(pattern=r"^0014[0-9a-f]{40}$")]
    address_fingerprint: Hex64
    script_fingerprint: Hex64
    physical_vout: Annotated[int, Field(ge=1, le=60)]
    value_sats: Annotated[int, Field(gt=0)]


class BlockRefV1(BaseModel):
    model_config = STRICT_MODEL

    height: Annotated[int, Field(ge=1, le=102)]
    block_hash: Hex64
    previous_block_hash: Hex64
    block_time: Annotated[int, Field(ge=1767226200, le=1767286800)]
    transaction_count: Literal[1, 2]
    coinbase_txid: Hex64


class BootstrapTransactionV1(BaseModel):
    model_config = STRICT_MODEL

    txid: Txid
    wtxid: Txid
    input_txid: Txid
    input_vout: Annotated[int, Field(ge=0)]
    input_value_sats: Literal[5000000000]
    version: Literal[2]
    locktime: Literal[0]
    sequence: Literal[4294967295]
    replaceable: Literal[False]
    output_count: Literal[62]
    vsize: Annotated[int, Field(gt=0, le=100_000)]
    fee_sats: Annotated[int, Field(gt=0, le=100_000)]
    confirmation_height: Literal[102]
    confirmation_block_hash: Hex64
    confirmations: Literal[1]

    @model_validator(mode="after")
    def _one_sat_vbyte(self) -> "BootstrapTransactionV1":
        if self.fee_sats != self.vsize:
            raise ValueError("fee is not one sat per vbyte")
        return self


class UtxoEvidenceV1(BaseModel):
    model_config = STRICT_MODEL

    txid: Txid
    vout: Annotated[int, Field(ge=0, le=61)]
    value_sats: Annotated[int, Field(gt=0)]
    script_pub_key: Annotated[str, StringConstraints(pattern=r"^0014[0-9a-f]{40}$")]
    confirmations: Literal[1]
    classification: Literal[
        "government_economic_v1",
        "direct_actor_economic_v1",
        "excluded_technical_change_v1",
    ]


class SupplyCheckpointV1(BaseModel):
    model_config = STRICT_MODEL

    government_economic_sats: Literal[14000000]
    actor_economic_sats: Literal[136000000]
    temporary_test_economic_sats: Literal[0]
    administrative_reserve_sats: Literal[0]
    total_economic_supply_sats: Literal[150000000]
    excluded_technical_mature_sats: Literal[5000000000]
    excluded_technical_immature_sats: Annotated[int, Field(gt=500000000000)]
    excluded_technical_change_sats: Annotated[int, Field(gt=0)]
    bootstrap_fee_sats: Annotated[int, Field(gt=0, le=100000)]
    excluded_technical_sats: Literal[509850000000]
    total_subsidy_issued_sats: Literal[510000000000]

    @model_validator(mode="after")
    def _technical_classification_equation(self) -> "SupplyCheckpointV1":
        if (
            self.excluded_technical_immature_sats
            != 500_000_000_000 + self.bootstrap_fee_sats
            or self.excluded_technical_change_sats
            != 4_850_000_000 - self.bootstrap_fee_sats
            or (
                self.excluded_technical_mature_sats
                + self.excluded_technical_immature_sats
                + self.excluded_technical_change_sats
            )
            != self.excluded_technical_sats
        ):
            raise ValueError("excluded technical classification mismatch")
        return self


class BootstrapJournalEntryV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["bootstrap-journal-entry-v1"]
    sequence: Annotated[int, Field(ge=0)]
    prior_state: BootstrapStateV1
    current_state: BootstrapStateV1
    operation_id: SafeIdentifier
    operation_name: SafeIdentifier
    public_evidence: dict[str, str | int | bool]
    previous_hash: Sha256Identity | None
    current_hash: Sha256Identity

    @field_validator("public_evidence")
    @classmethod
    def _safe_evidence(cls, value: dict[str, str | int | bool]) -> dict[str, str | int | bool]:
        forbidden = re.compile(
            r"(actor|address|descriptor|wallet_name|wif|passphrase|private|provisioning|mapping)",
            re.IGNORECASE,
        )
        if any(forbidden.search(key) for key in value):
            raise ValueError("private journal field")
        return value


class BootstrapManifestContentV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["bootstrap-manifest-content-v1"]
    scenario_id: Literal["closed_supply_150m_v1"]
    bootstrap_id: SafeIdentifier
    bootstrap_policy_id: Literal["closed_supply_bootstrap_v1"]
    geometry_id: Literal["four_split_40_30_20_10_v1"]
    actor_provisioning_policy_id: Literal["deterministic_actor_roots_v1"]
    provisioning_secret_boundary_policy_id: Literal["gpg_symmetric_aes256_s2k_v1"]
    actor_output_classification: Literal["direct_actor_economic_v1"]
    economic_output_ordering_policy_id: Literal["actor_hmac_slot_permutation_v1"]
    fee_policy_id: Literal["bootstrap_actual_vsize_1satvb_v1"]
    key_derivation_policy_id: Literal["hmac_sha256_rejection_secp256k1_v1"]
    wallet_name_policy_id: Literal["deterministic_wallet_name_v1"]
    journal_policy_id: Literal["hash_chained_bootstrap_journal_v1"]
    canonicalization_policy_id: Literal["canonical_json_ascii_sorted_v1"]
    behavioral_measurement_start_height: Literal[103]
    behavioral_measurement_start_height_policy_id: Literal[
        "after_last_bootstrap_confirmation_v1"
    ]
    bootstrap_history_visibility: Literal[
        "government_full_chain_no_private_mapping_v1"
    ]
    bootstrap_transaction_classification: Literal[
        "exclude_bootstrap_from_behavioral_metrics_v1"
    ]
    bitcoin_core_release: Literal["30.3"]
    bitcoin_core_version: Literal[300300]
    bitcoin_core_subversion: Literal["/Satoshi:30.3.0/"]
    bitcoin_core_image_digest: Sha256Identity
    bitcoin_core_archive_sha256: Hex64
    bitcoin_core_base_digest: Sha256Identity
    gateway_python_version: Literal["3.12.13"]
    python_base: PythonBaseIdentityV1
    gateway_image_digest: Sha256Identity
    source_identity: SourceIdentityV1
    chain: Literal["regtest"]
    genesis_hash: Hex64
    final_height: Literal[102]
    best_block_hash: Hex64
    final_mock_time: Literal[1767286800]
    blocks: tuple[BlockRefV1, ...]
    technical_wallet_public_fingerprint: Hex64
    government_wallet_public_fingerprint: Hex64
    technical_mining_destination: AddressRefV1
    technical_change_destination: AddressRefV1
    government_destination: AddressRefV1
    distribution: BootstrapTransactionV1
    actor_outputs: tuple[ActorDestinationRefV1, ...]
    utxos: tuple[UtxoEvidenceV1, ...]
    supply: SupplyCheckpointV1
    bootstrap_config_sha256: Sha256Identity
    compose_sha256: Sha256Identity
    bitcoin_config_sha256: Sha256Identity
    phase2_evidence_sha256: Sha256Identity
    gateway_requirements_sha256: Sha256Identity
    journal_terminal_hash: Sha256Identity

    @model_validator(mode="after")
    def _complete_checkpoint(self) -> "BootstrapManifestContentV1":
        if len(self.blocks) != 102 or tuple(block.height for block in self.blocks) != tuple(
            range(1, 103)
        ):
            raise ValueError("block sequence mismatch")
        if len(self.actor_outputs) != 60:
            raise ValueError("actor output count mismatch")
        if {output.logical_slot_index for output in self.actor_outputs} != set(range(60)):
            raise ValueError("actor logical slot mismatch")
        if {output.physical_vout for output in self.actor_outputs} != set(range(1, 61)):
            raise ValueError("actor physical slot mismatch")
        if sum(output.value_sats for output in self.actor_outputs) != 136_000_000:
            raise ValueError("actor supply mismatch")
        if len(self.utxos) != 62:
            raise ValueError("utxo count mismatch")
        return self


class BootstrapManifestEnvelopeV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["bootstrap-manifest-envelope-v1"]
    manifest: BootstrapManifestContentV1
    manifest_hash: Sha256Identity


class BootstrapCheckpointViewV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["bootstrap-checkpoint-view-v1"]
    checkpoint_state: Literal["SEALED"]
    scenario_id: Literal["closed_supply_150m_v1"]
    bootstrap_policy_id: Literal["closed_supply_bootstrap_v1"]
    geometry_id: Literal["four_split_40_30_20_10_v1"]
    actor_provisioning_policy_id: Literal["deterministic_actor_roots_v1"]
    actor_output_classification: Literal["direct_actor_economic_v1"]
    economic_output_ordering_policy_id: Literal["actor_hmac_slot_permutation_v1"]
    behavioral_measurement_start_height: Literal[103]
    behavioral_measurement_start_height_policy_id: Literal[
        "after_last_bootstrap_confirmation_v1"
    ]
    bootstrap_history_visibility: Literal[
        "government_full_chain_no_private_mapping_v1"
    ]
    bootstrap_transaction_classification: Literal[
        "exclude_bootstrap_from_behavioral_metrics_v1"
    ]
    final_height: Literal[102]
    best_block_hash: Hex64
    manifest_hash: Sha256Identity
    total_economic_supply_sats: Literal[150000000]
    government_economic_sats: Literal[14000000]
    actor_economic_sats: Literal[136000000]
    validity_status: Literal["verified"]


class GatewayLivenessV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["gateway-liveness-v1"] = "gateway-liveness-v1"
    status: Literal["live"] = "live"


class GatewayReadinessV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["gateway-readiness-v1"] = "gateway-readiness-v1"
    status: Literal["ready"] = "ready"
    chain: Literal["regtest"] = "regtest"
    core_version: Literal[300300] = 300300


class GatewayResponseV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["gateway-response-v1"] = "gateway-response-v1"
    ok: Literal[True] = True
    code: Literal["live", "ready", "checkpoint_verified"]
    data: GatewayLivenessV1 | GatewayReadinessV1 | BootstrapCheckpointViewV1


class GatewayErrorV1(BaseModel):
    model_config = STRICT_MODEL

    schema_version: Literal["gateway-error-v1"] = "gateway-error-v1"
    ok: Literal[False] = False
    code: SafeIdentifier
    message: Annotated[str, StringConstraints(min_length=1, max_length=160)]
    retryable: bool
    operation_id: SafeIdentifier | None
    state: BootstrapStateV1 | None
    details: dict[str, str | int | bool]


__all__ = [
    "ActorAllocationV1",
    "ActorDestinationRefV1",
    "AddressRefV1",
    "BlockRefV1",
    "BootstrapCheckpointViewV1",
    "BootstrapConfigV1",
    "BootstrapJournalEntryV1",
    "BootstrapManifestContentV1",
    "BootstrapManifestEnvelopeV1",
    "BootstrapStateV1",
    "BootstrapTransactionV1",
    "CANONICAL_ACTORS",
    "CoreReadinessV1",
    "GatewayErrorV1",
    "GatewayLivenessV1",
    "GatewayReadinessV1",
    "GatewayResponseV1",
    "Phase2BaselineV1",
    "PythonBaseIdentityV1",
    "PythonPlatformIdentityV1",
    "SPLIT_LABELS",
    "SourceIdentityV1",
    "SupplyCheckpointV1",
    "UtxoEvidenceV1",
    "WalletRefV1",
]
