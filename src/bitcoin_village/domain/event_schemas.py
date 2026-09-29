"""Closed, immutable Phase 5 models from the approved event-store plan."""

from __future__ import annotations

from typing import Annotated, Literal, TypeVar, get_args, get_origin

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from bitcoin_village.persistence.canonical import (
    Phase05Error, canonical_json, content_hash, content_identifier, nfc,
)

I64 = Annotated[int, Field(ge=-(1 << 63), le=(1 << 63)-1)]
U64 = Annotated[int, Field(ge=0, le=(1 << 63)-1)]
U32 = Annotated[int, Field(ge=0, le=(1 << 32)-1)]
U16 = Annotated[int, Field(ge=0, le=(1 << 16)-1)]
PositiveSequence = Annotated[int, Field(ge=1, le=(1 << 63)-1)]
Hex256 = Annotated[str, StringConstraints(min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$")]
Sha256 = Annotated[str, StringConstraints(pattern=r"^sha256:[0-9a-f]{64}$", max_length=71)]
RunId = Annotated[str, StringConstraints(pattern=r"^run_sha256:[0-9a-f]{64}$", max_length=75)]
PrincipalId = Annotated[str, StringConstraints(pattern=r"^principal_hmac256:[0-9a-f]{64}$", max_length=82)]
PrehistoryId = Annotated[str, StringConstraints(pattern=r"^prehistory_sha256:[0-9a-f]{64}$", max_length=82)]
MatchedScenarioId = Annotated[str, StringConstraints(pattern=r"^matched_scenario_sha256:[0-9a-f]{64}$", max_length=88)]
ExogenousContextId = Annotated[str, StringConstraints(pattern=r"^exogenous_context_sha256:[0-9a-f]{64}$", max_length=90)]
TreatmentId = Annotated[str, StringConstraints(pattern=r"^treatment_sha256:[0-9a-f]{64}$", max_length=82)]
TreatmentContextId = Annotated[str, StringConstraints(pattern=r"^treatment_context_sha256:[0-9a-f]{64}$", max_length=90)]
EventId = Annotated[str, StringConstraints(pattern=r"^event_sha256:[0-9a-f]{64}$", max_length=78)]
GrantId = Annotated[str, StringConstraints(pattern=r"^grant_sha256:[0-9a-f]{64}$", max_length=78)]
ObservationId = Annotated[str, StringConstraints(pattern=r"^observation_sha256:[0-9a-f]{64}$", max_length=84)]
EvidenceId = Annotated[str, StringConstraints(pattern=r"^evidence_sha256:[0-9a-f]{64}$", max_length=81)]
CausalLinkId = Annotated[str, StringConstraints(pattern=r"^causal_link_sha256:[0-9a-f]{64}$", max_length=85)]
CorrelationLinkId = Annotated[str, StringConstraints(pattern=r"^correlation_link_sha256:[0-9a-f]{64}$", max_length=90)]
ScheduleId = Annotated[str, StringConstraints(pattern=r"^schedule_sha256:[0-9a-f]{64}$", max_length=81)]
BatchId = Annotated[str, StringConstraints(pattern=r"^batch_sha256:[0-9a-f]{64}$", max_length=78)]
CommandId = Annotated[str, StringConstraints(pattern=r"^command_sha256:[0-9a-f]{64}$", max_length=80)]
RequestId = Annotated[str, StringConstraints(pattern=r"^commit_request_sha256:[0-9a-f]{64}$", max_length=87)]
ReceiptId = Annotated[str, StringConstraints(pattern=r"^commit_receipt_sha256:[0-9a-f]{64}$", max_length=87)]
OutboxId = Annotated[str, StringConstraints(pattern=r"^outbox_sha256:[0-9a-f]{64}$", max_length=79)]
GenerationId = Annotated[str, StringConstraints(pattern=r"^db_generation_sha256:[0-9a-f]{64}$", max_length=86)]
MigrationOperationId = Annotated[str, StringConstraints(pattern=r"^migration_operation_sha256:[0-9a-f]{64}$", max_length=92)]
SnapshotId = Annotated[str, StringConstraints(pattern=r"^snapshot_sha256:[0-9a-f]{64}$", max_length=81)]
ReplayId = Annotated[str, StringConstraints(pattern=r"^replay_sha256:[0-9a-f]{64}$", max_length=79)]
SourceId = Annotated[str, StringConstraints(pattern=r"^(?:event|observation|prehistory|evidence|causal_link|correlation_link|source)_sha256:[0-9a-f]{64}$", max_length=90)]
PrincipalKind = Literal["engine", "actor"]
SchemaRevision = Literal["p05_0001_event_store", "p05_0002_append_only_guards"]
InformationClass = Literal["public", "actor_private", "restricted_research", "evaluator_only", "administrator_only"]
ActorInformationClass = Literal["public", "actor_private"]
SemanticClass = Literal["objective_state_transition", "objective_occurrence", "claim_record", "engine_control", "recovery_record"]
EvidenceRole = Literal["context", "supporting", "contradicting", "outcome", "provenance"]
CausalType = Literal["causes", "enables", "responds_to", "recovers_from"]
CorrelationType = Literal["same_commit", "same_command", "same_simulation_step"]
EventType = Literal["phase05.run_initialized", "phase05.clock_advanced", "phase05.synthetic_occurrence_recorded", "phase05.synthetic_state_transitioned", "phase05.synthetic_claim_recorded", "phase05.visibility_granted", "phase05.recovery_verified"]
CommandSchemaId = Literal["phase05.initialize_run.command-v1", "phase05.advance_clock.command-v1", "phase05.record_occurrence_and_transition.command-v1", "phase05.record_claim.command-v1", "phase05.grant_visibility.command-v1", "phase05.record_recovery.command-v1"]
ProjectionSchemaId = Literal["phase05.run-initialized.actor-projection-v1", "phase05.clock-advanced.actor-projection-v1", "phase05.synthetic-occurrence.actor-projection-v1", "phase05.synthetic-state-transition.actor-projection-v1", "phase05.synthetic-claim.owner-projection-v1", "phase05.synthetic-claim.recipient-projection-v1", "phase05.visibility-granted.actor-projection-v1"]
VisibilityRuleId = Literal["phase05.visibility.public-all-at-source-v1", "phase05.visibility.subject-at-source-explicit-delay-v1", "phase05.visibility.actor-participants-at-source-v1", "phase05.visibility.named-source-explicit-delay-v1", "phase05.visibility.restricted-no-actor-v1"]
SourceType = Literal["event", "observation", "prehistory", "evidence_reference", "causal_link", "correlation_link"]
RecoveryKind = Literal["writer_restart_validation", "outbox_reconciliation", "migration_reopen_validation", "replay_resume_validation"]


class StrictV1(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", hide_input_in_errors=True, revalidate_instances="always")

    @model_validator(mode="before")
    @classmethod
    def strict_primitives(cls, data):
        if not isinstance(data, dict):
            return data
        result = dict(data)
        for name, value in data.items():
            if name not in cls.model_fields:
                continue
            annotation = cls.model_fields[name].annotation
            if get_origin(annotation) is Literal:
                choices = get_args(annotation)
                if not any(type(value) is type(choice) and value == choice for choice in choices):
                    raise ValueError("schema_value_invalid")
            if get_origin(annotation) is tuple:
                if type(value) not in (tuple, list) or len(value) > 65536:
                    raise ValueError("schema_collection_invalid")
                result[name] = tuple(value)
            if isinstance(value, str):
                nfc(value)
        return result

    @model_validator(mode="after")
    def canonical_primitives(self):
        canonical_json(self)
        validate_contract(self)
        return self


M = TypeVar("M", bound=StrictV1)


def make(model: type[M], **fields) -> M:
    """Internal constructor supplies only the model's required version literal."""
    if "schema_version" in model.model_fields:
        fields["schema_version"] = get_args(model.model_fields["schema_version"].annotation)[0]
    return model.model_validate(fields)


def project(model: type[M], record: StrictV1) -> M:
    """Copy the exact declared projection; never infer an exclusion list."""
    return model.model_validate({name: getattr(record, name) for name in model.model_fields})


class Phase05ExogenousScenarioV1(StrictV1):
    schema_version: Literal["phase05-exogenous-scenario-v1"]
    epoch_time_us: U64
    clock_policy_id: Literal["phase05-simulation-clock-v1"]
    phase_id: Literal["phase05_fixture"]
    phase_ordinal: Literal[5]
    actor_ordinals: tuple[U16, ...]

    @model_validator(mode="after")
    def fixed_population(self):
        if self.actor_ordinals != tuple(range(15)):
            raise ValueError("experimental_context_invalid")
        return self


class MatchedScenarioInputV1(StrictV1):
    schema_version: Literal["matched-scenario-input-v1"]
    scenario: Phase05ExogenousScenarioV1
    block_ordinal: U64


class ExogenousRandomnessContextV1(StrictV1):
    schema_version: Literal["exogenous-randomness-context-v1"]
    matched_scenario_id: MatchedScenarioId
    master_seed_commitment: Sha256
    randomness_policy_id: Literal["phase05-hmac-sha256-v2"]


class TreatmentIdentityInputV1(StrictV1):
    schema_version: Literal["treatment-identity-input-v1"]
    treatment_schema_id: Literal["phase05-synthetic-treatment-v1"]
    condition_ordinal: U16


class Phase05ConfigurationInputV1(StrictV1):
    schema_version: Literal["phase05-configuration-input-v1"]
    base_configuration_sha256: Sha256
    treatment: TreatmentIdentityInputV1


class TreatmentRandomnessContextV1(StrictV1):
    schema_version: Literal["treatment-randomness-context-v1"]
    exogenous_randomness_context_id: ExogenousContextId
    treatment_id: TreatmentId


class ExogenousRandomCoordinatesV1(StrictV1):
    schema_version: Literal["exogenous-random-coordinates-v1"]
    simulation_time_us: U64
    day: U32
    phase_ordinal: U16
    round: U32
    tick: U64
    schedule_slot: U32
    entity_kind: PrincipalKind
    entity_ordinal: U16
    draw_index: U32

    @model_validator(mode="after")
    def semantic_slot(self):
        if self.entity_ordinal >= (1 if self.entity_kind == "engine" else 15):
            raise ValueError("randomness_coordinate_invalid")
        return self


class TreatmentRandomCoordinatesV1(StrictV1):
    schema_version: Literal["treatment-random-coordinates-v1"]
    simulation_time_us: U64
    day: U32
    phase_ordinal: U16
    round: U32
    tick: U64
    entity_id: PrincipalId
    decision_id: CommandId
    draw_index: U32


class DeterministicRandomDrawV1(StrictV1):
    schema_version: Literal["deterministic-random-draw-v1"]
    randomness_class: Literal["exogenous", "treatment_specific"]
    randomness_context_id: ExogenousContextId | TreatmentContextId
    domain: Literal["phase05_principal_rank_v1", "phase05_synthetic_occurrence_v1"]
    coordinates: Annotated[ExogenousRandomCoordinatesV1 | TreatmentRandomCoordinatesV1, Field(discriminator="schema_version")]
    output_hex: Hex256

    @model_validator(mode="after")
    def process_class(self):
        exogenous = self.randomness_class == "exogenous"
        if (self.domain == "phase05_principal_rank_v1") != exogenous:
            raise ValueError("experimental_context_invalid")
        if isinstance(self.coordinates, ExogenousRandomCoordinatesV1) != exogenous:
            raise ValueError("randomness_coordinate_invalid")
        prefix = "exogenous_context_sha256:" if exogenous else "treatment_context_sha256:"
        if not self.randomness_context_id.startswith(prefix):
            raise ValueError("experimental_context_invalid")
        return self


class SimulationRunInputV1(StrictV1):
    schema_version: Literal["simulation-run-input-v1"]
    scenario_schema_id: Literal["phase05-deterministic-fixture-v1"]
    scenario_sha256: Sha256
    configuration_sha256: Sha256
    source_tree_sha256: Sha256
    dependency_lock_sha256: Sha256
    phase3_prehistory_source_id: PrehistoryId
    phase3_prehistory_source_sha256: Sha256
    phase4_prehistory_source_id: PrehistoryId
    phase4_prehistory_source_sha256: Sha256
    final_block_height: Literal[102]
    behavioral_measurement_start_height: Literal[103]
    epoch_time_us: U64
    clock_policy_id: Literal["phase05-simulation-clock-v1"]
    randomness_policy_id: Literal["phase05-hmac-sha256-v2"]
    matched_scenario_id: MatchedScenarioId
    exogenous_randomness_context_id: ExogenousContextId
    treatment_id: TreatmentId
    canonicalization_policy_id: Literal["canonical_json_nfc_ascii_sorted_v1"]
    event_registry_sha256: Sha256
    projection_registry_sha256: Sha256
    command_registry_sha256: Sha256
    run_creation_migration_manifest_sha256: Sha256
    run_creation_schema_revision: SchemaRevision
    master_seed_commitment: Sha256


class SimulationRunV1(StrictV1):
    schema_version: Literal["simulation-run-v1"]
    run_id: RunId
    run_input: SimulationRunInputV1
    run_input_sha256: Sha256
    matched_scenario: MatchedScenarioInputV1
    exogenous_context: ExogenousRandomnessContextV1
    treatment: TreatmentIdentityInputV1
    configuration: Phase05ConfigurationInputV1
    treatment_context: TreatmentRandomnessContextV1
    status: Literal["initialized"]


class PrincipalV1(StrictV1):
    schema_version: Literal["principal-v1"]
    run_id: RunId
    principal_id: PrincipalId
    principal_kind: PrincipalKind
    principal_ordinal: U16


class PrehistorySourceV1(StrictV1):
    schema_version: Literal["prehistory-source-v1"]
    source_id: PrehistoryId
    run_id: RunId
    source_kind: Literal["phase3_bootstrap_checkpoint", "phase4_actor_wallet_adoption"]
    source_sha256: Sha256
    final_block_height: Literal[102]
    behavioral_measurement_start_height: Literal[103]
    behavioral: Literal[False]


class SchemaMetaV1(StrictV1):
    schema_version: Literal["schema-meta-v1"]
    database_generation_id: GenerationId
    run_creation_schema_revision: SchemaRevision
    run_creation_migration_manifest_sha256: Sha256
    current_schema_revision: SchemaRevision
    current_schema_manifest_sha256: Sha256


class BatchCoordinatesV1(StrictV1):
    schema_version: Literal["batch-coordinates-v1"]
    simulation_time_us: U64
    day: U32
    phase_id: Literal["phase05_fixture"]
    phase_ordinal: Literal[5]
    round: U32
    tick: U64


class SimulationTimestampV1(StrictV1):
    schema_version: Literal["simulation-timestamp-v1"]
    simulation_time_us: U64
    day: U32
    phase_id: Literal["phase05_fixture"]
    phase_ordinal: Literal[5]
    round: U32
    tick: U64
    insertion_ordinal: U32


class EngineStateContentV1(StrictV1):
    schema_version: Literal["engine-state-v1"]
    run_id: RunId
    lifecycle_state: Literal["created", "active"]
    epoch_time_us: U64
    simulation_time_us: U64
    day: U32
    phase_id: Literal["phase05_fixture"]
    phase_ordinal: Literal[5]
    round: U32
    tick: U64
    fixture_counter: I64
    recovery_count: U64
    last_committed_sequence: U64


class EngineStateV1(EngineStateContentV1):
    state_sha256: Sha256


class SequenceHeadTransitionProjectionV1(StrictV1):
    schema_version: Literal["sequence-head-v1"]
    run_id: RunId
    next_sequence: PositiveSequence
    last_sequence: U64
    last_event_hash: Sha256
    last_export_hash: Sha256
    last_commit_receipt_id: ReceiptId | None
    terminal_transition_kind: Literal["initialization", "commit", "migration"]
    last_transition_ordinal: U64


class SequenceHeadV1(SequenceHeadTransitionProjectionV1):
    repository_terminal_sha256: Sha256


class OrderingScheduleIdentityInputV1(StrictV1):
    schema_version: Literal["ordering-schedule-identity-input-v1"]
    run_id: RunId
    coordinates: BatchCoordinatesV1
    schedule_slot: U32


class CommandScheduleSlotV1(StrictV1):
    schema_version: Literal["command-schedule-slot-v1"]
    producer_principal_id: PrincipalId
    command_schema_id: CommandSchemaId
    command_local_ordinal: U32


class SeededPrincipalRankV1(StrictV1):
    schema_version: Literal["seeded-principal-rank-v1"]
    run_id: RunId
    schedule_id: ScheduleId
    principal_id: PrincipalId
    draw: DeterministicRandomDrawV1
    rank_output_hex: Hex256


class OrderingScheduleV1(StrictV1):
    schema_version: Literal["ordering-schedule-v1"]
    schedule_id: ScheduleId
    run_id: RunId
    coordinates: BatchCoordinatesV1
    schedule_slot: U32
    command_slots: Annotated[tuple[CommandScheduleSlotV1, ...], Field(min_length=1, max_length=4096)]
    seeded_principal_ranks: Annotated[tuple[SeededPrincipalRankV1, ...], Field(min_length=1, max_length=16)]


class RunInitializedPayloadV1(StrictV1):
    schema_version: Literal["run-initialized-payload-v1"]
    run_input_sha256: Sha256
    epoch_time_us: U64
    final_block_height: Literal[102]
    behavioral_measurement_start_height: Literal[103]
    run_creation_schema_revision: SchemaRevision
    run_creation_migration_manifest_sha256: Sha256
    current_schema_revision: SchemaRevision
    current_schema_manifest_sha256: Sha256
    prehistory_source_ids: tuple[PrehistoryId, PrehistoryId]


class ClockAdvancedPayloadV1(StrictV1):
    schema_version: Literal["clock-advanced-payload-v1"]
    delta_us: U64
    from_simulation_time_us: U64
    to_simulation_time_us: U64
    from_day: U32
    to_day: U32
    from_round: U32
    to_round: U32
    from_tick: U64
    to_tick: U64


class SyntheticOccurrencePayloadV1(StrictV1):
    schema_version: Literal["synthetic-occurrence-payload-v1"]
    occurrence_code: Literal["fixture_signal_v1"]
    public_value: I64


class SyntheticStateTransitionPayloadV1(StrictV1):
    schema_version: Literal["synthetic-state-transition-payload-v1"]
    counter_id: Literal["fixture_counter"]
    previous_value: I64
    delta: I64
    new_value: I64


class SyntheticOccurrenceAndTransitionCommandPayloadV1(StrictV1):
    schema_version: Literal["synthetic-occurrence-and-transition-command-payload-v1"]
    occurrence: SyntheticOccurrencePayloadV1
    transition: SyntheticStateTransitionPayloadV1


class SyntheticClaimPayloadV1(StrictV1):
    schema_version: Literal["synthetic-claim-payload-v1"]
    claim_code: Literal["fixture_claim_v1"]
    claimed_value: I64
    about_observation_id: ObservationId


class VisibilityGrantedPayloadV1(StrictV1):
    schema_version: Literal["visibility-granted-payload-v1"]
    source_event_id: EventId
    grantee_principal_id: PrincipalId
    projection_schema_id: ProjectionSchemaId
    availability_mode: Literal["delayed_explicit_v1"]


class RecoveryVerifiedPayloadV1(StrictV1):
    schema_version: Literal["recovery-verified-payload-v1"]
    recovery_kind: RecoveryKind
    recovered_through_sequence: U64
    recovered_event_hash: Sha256
    repository_terminal_before: Sha256


CommandPayload = Annotated[RunInitializedPayloadV1 | ClockAdvancedPayloadV1 | SyntheticOccurrenceAndTransitionCommandPayloadV1 | SyntheticClaimPayloadV1 | VisibilityGrantedPayloadV1 | RecoveryVerifiedPayloadV1, Field(discriminator="schema_version")]
EventPayload = Annotated[RunInitializedPayloadV1 | ClockAdvancedPayloadV1 | SyntheticOccurrencePayloadV1 | SyntheticStateTransitionPayloadV1 | SyntheticClaimPayloadV1 | VisibilityGrantedPayloadV1 | RecoveryVerifiedPayloadV1, Field(discriminator="schema_version")]


class ExistingSourceLocatorV1(StrictV1):
    schema_version: Literal["source-locator-v1"]
    locator_kind: Literal["existing_source"]
    source_id: SourceId


class CommandEventLocatorV1(StrictV1):
    schema_version: Literal["source-locator-v1"]
    locator_kind: Literal["command_event"]
    command_id: CommandId
    event_ordinal_within_command: U32


class CommandObservationLocatorV1(StrictV1):
    schema_version: Literal["source-locator-v1"]
    locator_kind: Literal["command_observation"]
    command_id: CommandId
    event_ordinal_within_command: U32
    principal_id: PrincipalId


SourceLocatorV1 = Annotated[ExistingSourceLocatorV1 | CommandEventLocatorV1 | CommandObservationLocatorV1, Field(discriminator="locator_kind")]


class EvidenceSpecV1(StrictV1):
    schema_version: Literal["evidence-spec-v1"]
    principal_id: PrincipalId
    target_source: SourceLocatorV1
    evidence_source: SourceLocatorV1
    evidence_role: EvidenceRole


class CausalLinkSpecV1(StrictV1):
    schema_version: Literal["causal-link-spec-v1"]
    principal_id: PrincipalId
    source: SourceLocatorV1
    target: SourceLocatorV1
    link_type: CausalType


class CorrelationLinkSpecV1(StrictV1):
    schema_version: Literal["correlation-link-spec-v1"]
    principal_id: PrincipalId
    left_source: SourceLocatorV1
    right_source: SourceLocatorV1
    link_type: CorrelationType


class ExpectedCommandV1(StrictV1):
    schema_version: Literal["expected-command-v1"]
    producer_principal_id: PrincipalId
    command_schema_id: CommandSchemaId
    command_payload: CommandPayload
    command_payload_sha256: Sha256
    command_local_ordinal: U32


class CommitBatchIdentityInputV1(StrictV1):
    schema_version: Literal["commit-batch-v1"]
    run_id: RunId
    batch_kind: Literal["phase05_closed_batch_v1"]
    coordinates: BatchCoordinatesV1
    ordering_schedule: OrderingScheduleV1
    command_registry_sha256: Sha256
    expected_commands: Annotated[tuple[ExpectedCommandV1, ...], Field(min_length=1, max_length=4096)]
    expected_command_count: Annotated[int, Field(ge=1, le=4096)]
    expected_command_set_sha256: Sha256


class CommitBatchV1(CommitBatchIdentityInputV1):
    batch_id: BatchId


class RegisteredEventIntentV1(StrictV1):
    schema_version: Literal["registered-event-intent-v1"]
    event_type: EventType
    event_ordinal_within_command: U32
    subject_principal_ids: Annotated[tuple[PrincipalId, ...], Field(max_length=1)]
    payload: EventPayload
    payload_sha256: Sha256
    random_draws: Annotated[tuple[DeterministicRandomDrawV1, ...], Field(max_length=1)]
    visibility_rule_id: VisibilityRuleId
    evidence_specs: tuple[EvidenceSpecV1, ...]
    causal_link_specs: tuple[CausalLinkSpecV1, ...]
    correlation_link_specs: tuple[CorrelationLinkSpecV1, ...]


class CommitCommandIdentityInputV1(StrictV1):
    run_id: RunId
    batch_id: BatchId
    coordinates: BatchCoordinatesV1
    producer_principal_id: PrincipalId
    command_schema_id: CommandSchemaId
    command_payload_sha256: Sha256
    command_local_ordinal: U32


class CommitCommandV1(StrictV1):
    schema_version: Literal["commit-command-v1"]
    run_id: RunId
    batch_id: BatchId
    coordinates: BatchCoordinatesV1
    producer_principal_id: PrincipalId
    command_schema_id: CommandSchemaId
    command_payload_sha256: Sha256
    command_local_ordinal: U32
    command_id: CommandId
    command_payload: CommandPayload
    seeded_principal_rank_hex: Hex256
    event_intents: Annotated[tuple[RegisteredEventIntentV1, ...], Field(min_length=1, max_length=2)]


class CommitRequestContentV1(StrictV1):
    schema_version: Literal["commit-request-v1"]
    run_id: RunId
    batch: CommitBatchV1
    expected_command_set_sha256: Sha256
    ordered_commands: Annotated[tuple[CommitCommandV1, ...], Field(min_length=1, max_length=4096)]
    ordered_command_ids: tuple[CommandId, ...]
    expected_event_count: Annotated[int, Field(ge=1, le=8192)]


class CommitRequestV1(CommitRequestContentV1):
    commit_request_id: RequestId
    request_sha256: Sha256


class CommitReceiptIdentityInputV1(StrictV1):
    schema_version: Literal["commit-receipt-v1"]
    run_id: RunId
    commit_request_id: RequestId
    batch_id: BatchId
    request_sha256: Sha256
    expected_command_set_sha256: Sha256
    ordered_command_ids: tuple[CommandId, ...]
    first_sequence: PositiveSequence
    last_sequence: PositiveSequence
    event_ids: tuple[EventId, ...]
    event_hashes: tuple[Sha256, ...]
    outbox_ids: tuple[OutboxId, ...]
    engine_state_after_sha256: Sha256
    event_chain_terminal_after: Sha256
    export_chain_terminal_after: Sha256
    repository_terminal_before: Sha256
    repository_transition_ordinal: PositiveSequence
    database_generation_id: GenerationId
    current_schema_revision: SchemaRevision
    current_schema_manifest_sha256: Sha256


class CommitReceiptTerminalProjectionV1(CommitReceiptIdentityInputV1):
    receipt_id: ReceiptId


class CommitReceiptV1(CommitReceiptTerminalProjectionV1):
    repository_terminal_after: Sha256


class EventContentV1(StrictV1):
    schema_version: Literal["event-v1"]
    run_id: RunId
    sequence: PositiveSequence
    commit_request_id: RequestId
    timestamp: SimulationTimestampV1
    emitter_principal_id: PrincipalId
    subject_principal_ids: Annotated[tuple[PrincipalId, ...], Field(max_length=1)]
    event_type: EventType
    semantic_class: SemanticClass
    information_class: InformationClass
    origin: Literal["phase05_simulation"]
    payload: EventPayload
    payload_sha256: Sha256
    random_draws: Annotated[tuple[DeterministicRandomDrawV1, ...], Field(max_length=1)]
    state_before_sha256: Sha256
    state_after_sha256: Sha256


class EventChainInputV1(EventContentV1):
    event_id: EventId
    previous_event_hash: Sha256


class EventV1(EventChainInputV1):
    event_hash: Sha256


class VisibilityGrantIdentityInputV1(StrictV1):
    schema_version: Literal["visibility-grant-v1"]
    run_id: RunId
    source_event_id: EventId
    granted_by_event_id: EventId
    principal_id: PrincipalId
    grant_basis: Literal["event_subject", "event_participant", "public_projection", "explicit_engine_rule"]
    projection_schema_id: ProjectionSchemaId
    projection_sha256: Sha256
    information_class: ActorInformationClass
    available_from_sequence: PositiveSequence
    available_from_time_us: U64


class VisibilityGrantV1(VisibilityGrantIdentityInputV1):
    grant_id: GrantId


class RunInitializedActorProjectionV1(StrictV1):
    schema_version: Literal["phase05.run-initialized.actor-projection-v1"]
    record_kind: Literal["engine_control"]
    event_type: Literal["phase05.run_initialized"]
    run_id: RunId
    epoch_time_us: U64
    behavioral_measurement_start_height: Literal[103]


class ClockAdvancedActorProjectionV1(StrictV1):
    schema_version: Literal["phase05.clock-advanced.actor-projection-v1"]
    record_kind: Literal["engine_control"]
    event_type: Literal["phase05.clock_advanced"]
    from_simulation_time_us: U64
    to_simulation_time_us: U64
    from_day: U32
    to_day: U32
    to_round: U32
    to_tick: U64


class SyntheticOccurrenceActorProjectionV1(StrictV1):
    schema_version: Literal["phase05.synthetic-occurrence.actor-projection-v1"]
    record_kind: Literal["objective_occurrence"]
    event_type: Literal["phase05.synthetic_occurrence_recorded"]
    occurrence_code: Literal["fixture_signal_v1"]
    public_value: I64
    subject_principal_ids: tuple[PrincipalId]


class SyntheticStateTransitionActorProjectionV1(StrictV1):
    schema_version: Literal["phase05.synthetic-state-transition.actor-projection-v1"]
    record_kind: Literal["objective_state_transition"]
    event_type: Literal["phase05.synthetic_state_transitioned"]
    counter_id: Literal["fixture_counter"]
    previous_value: I64
    delta: I64
    new_value: I64


class SyntheticClaimOwnerProjectionV1(StrictV1):
    schema_version: Literal["phase05.synthetic-claim.owner-projection-v1"]
    record_kind: Literal["claim"]
    event_type: Literal["phase05.synthetic_claim_recorded"]
    claimant_principal_id: PrincipalId
    subject_principal_ids: tuple[PrincipalId]
    claim_code: Literal["fixture_claim_v1"]
    claimed_value: I64
    about_observation_id: ObservationId


class SyntheticClaimRecipientProjectionV1(StrictV1):
    schema_version: Literal["phase05.synthetic-claim.recipient-projection-v1"]
    record_kind: Literal["claim"]
    event_type: Literal["phase05.synthetic_claim_recorded"]
    claimant_principal_id: PrincipalId
    subject_principal_ids: tuple[PrincipalId]
    claim_code: Literal["fixture_claim_v1"]
    claimed_value: I64


class VisibilityGrantedActorProjectionV1(StrictV1):
    schema_version: Literal["phase05.visibility-granted.actor-projection-v1"]
    record_kind: Literal["engine_control"]
    event_type: Literal["phase05.visibility_granted"]
    source_event_id: EventId
    grantee_principal_id: PrincipalId
    projection_schema_id: ProjectionSchemaId
    availability_mode: Literal["delayed_explicit_v1"]


ActorProjection = Annotated[RunInitializedActorProjectionV1 | ClockAdvancedActorProjectionV1 | SyntheticOccurrenceActorProjectionV1 | SyntheticStateTransitionActorProjectionV1 | SyntheticClaimOwnerProjectionV1 | SyntheticClaimRecipientProjectionV1 | VisibilityGrantedActorProjectionV1, Field(discriminator="schema_version")]


class ActorObservationIdentityInputV1(StrictV1):
    schema_version: Literal["actor-observation-v1"]
    run_id: RunId
    principal_id: PrincipalId
    source_event_id: EventId
    created_by_event_id: EventId
    grant_id: GrantId
    observed_at_sequence: PositiveSequence
    observed_at_time_us: U64
    projection_schema_id: ProjectionSchemaId
    projection: ActorProjection
    projection_sha256: Sha256
    source_semantic_class: SemanticClass
    information_class: ActorInformationClass


class ActorObservationV1(ActorObservationIdentityInputV1):
    observation_id: ObservationId


class EvidenceReferenceIdentityInputV1(StrictV1):
    schema_version: Literal["evidence-reference-v1"]
    run_id: RunId
    principal_id: PrincipalId
    target_source_id: SourceId
    evidence_source_id: SourceId
    evidence_role: EvidenceRole
    created_by_event_id: EventId
    created_at_sequence: PositiveSequence
    created_at_time_us: U64


class EvidenceReferenceV1(EvidenceReferenceIdentityInputV1):
    evidence_reference_id: EvidenceId


class TypedCausalLinkIdentityInputV1(StrictV1):
    schema_version: Literal["typed-causal-link-v1"]
    run_id: RunId
    principal_id: PrincipalId
    source_id: SourceId
    target_id: SourceId
    link_type: CausalType
    created_by_event_id: EventId
    created_at_sequence: PositiveSequence
    created_at_time_us: U64


class TypedCausalLinkV1(TypedCausalLinkIdentityInputV1):
    causal_link_id: CausalLinkId


class TypedCorrelationLinkIdentityInputV1(StrictV1):
    schema_version: Literal["typed-correlation-link-v1"]
    run_id: RunId
    principal_id: PrincipalId
    left_source_id: SourceId
    right_source_id: SourceId
    link_type: CorrelationType
    created_by_event_id: EventId
    created_at_sequence: PositiveSequence
    created_at_time_us: U64


class TypedCorrelationLinkV1(TypedCorrelationLinkIdentityInputV1):
    correlation_link_id: CorrelationLinkId


class ImmutableSourceIdentityInputV1(StrictV1):
    schema_version: Literal["immutable-source-v1"]
    run_id: RunId
    source_type: SourceType
    created_at_sequence: U64
    created_at_time_us: U64
    owner_principal_id: PrincipalId | None
    information_class: InformationClass
    content_sha256: Sha256
    underlying_record_type: SourceType
    underlying_record_id: SourceId | None


class ImmutableSourceV1(ImmutableSourceIdentityInputV1):
    source_id: SourceId


class CommittedEventBundleChainInputV1(StrictV1):
    schema_version: Literal["committed-event-bundle-v1"]
    event: EventV1
    visibility_grants: tuple[VisibilityGrantV1, ...]
    actor_observations: tuple[ActorObservationV1, ...]
    evidence_references: tuple[EvidenceReferenceV1, ...]
    causal_links: tuple[TypedCausalLinkV1, ...]
    correlation_links: tuple[TypedCorrelationLinkV1, ...]
    previous_export_hash: Sha256


class CommittedEventBundleV1(CommittedEventBundleChainInputV1):
    export_hash: Sha256


class OutboxIdentityInputV1(StrictV1):
    run_id: RunId
    event_sequence: PositiveSequence
    event_id: EventId
    bundle_sha256: Sha256
    previous_export_hash: Sha256
    export_hash: Sha256
    line_sha256: Sha256


class ImmutableOutboxProjectionV1(StrictV1):
    schema_version: Literal["outbox-record-v1"]
    run_id: RunId
    event_sequence: PositiveSequence
    event_id: EventId
    bundle_sha256: Sha256
    previous_export_hash: Sha256
    export_hash: Sha256
    line_sha256: Sha256
    outbox_id: OutboxId
    bundle: CommittedEventBundleV1
    line_bytes_lowerhex: Annotated[str, StringConstraints(pattern=r"^(?:[0-9a-f]{2})+$", max_length=16*1024*1024)]


class OutboxRecordV1(ImmutableOutboxProjectionV1):
    delivery_state: Literal["pending", "delivered"]
    attempt_count: U32
    materialized_offset: U64 | None
    materialized_length: U64 | None


class DatabaseGenerationIdentityInputV1(StrictV1):
    run_id: RunId
    generation_ordinal: U64
    parent_generation_id: GenerationId | None
    current_schema_revision: SchemaRevision
    current_schema_manifest_sha256: Sha256


class MigrationOperationIdentityInputV1(StrictV1):
    run_id: RunId
    source_generation_id: GenerationId
    candidate_generation_id: GenerationId
    current_schema_revision_before: SchemaRevision
    current_schema_manifest_sha256_before: Sha256
    current_schema_revision_after: SchemaRevision
    current_schema_manifest_sha256_after: Sha256
    source_repository_terminal: Sha256


class MigrationRevisionV1(StrictV1):
    schema_version: Literal["migration-revision-v1"]
    revision: SchemaRevision
    down_revision: SchemaRevision | None
    script_sha256: Sha256
    upgrade_sql_sha256: Sha256
    downgrade_sql_sha256: Sha256


class DependencyArtifactV1(StrictV1):
    schema_version: Literal["dependency-artifact-v1"]
    name: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.-]+$", max_length=96)]
    version: Annotated[str, StringConstraints(pattern=r"^[0-9]+(?:[.][0-9]+)*$", max_length=32)]
    filename: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.-]+[.]whl$", max_length=256)]
    sha256: Sha256


class MigrationManifestV1(StrictV1):
    schema_version: Literal["migration-manifest-v1"]
    revisions: Annotated[tuple[MigrationRevisionV1, ...], Field(min_length=1, max_length=2)]
    python_version: Literal["3.12.13"]
    sqlite_version: Annotated[str, StringConstraints(pattern=r"^[0-9]+[.][0-9]+[.][0-9]+$", max_length=32)]
    sqlalchemy_version: Literal["2.0.51"]
    alembic_version: Literal["1.18.5"]
    dependencies: tuple[DependencyArtifactV1, ...]
    manifest_head: SchemaRevision


class CommandSchemaRowV1(StrictV1):
    schema_version: Literal["command-schema-row-v1"]
    command_schema_id: CommandSchemaId
    payload_schema_id: Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]+$", max_length=96)]
    producer_kind: PrincipalKind
    event_types: Annotated[tuple[EventType, ...], Field(min_length=1, max_length=2)]


class EventTypeRowV1(StrictV1):
    schema_version: Literal["event-type-row-v1"]
    event_type: EventType
    payload_schema_id: Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]+$", max_length=96)]
    semantic_class: SemanticClass
    information_class: InformationClass
    emitter_kind: PrincipalKind
    subject_count: Literal[0, 1]
    visibility_rule_id: VisibilityRuleId
    state_transition_id: Literal["activate", "advance_clock", "sequence_only", "fixture_counter", "recovery_count"]
    random_domains: tuple[Literal["phase05_synthetic_occurrence_v1"], ...]
    projection_schema_ids: tuple[ProjectionSchemaId, ...]
    evidence_roles: tuple[EvidenceRole, ...]
    causal_link_types: tuple[CausalType, ...]
    correlation_link_types: tuple[CorrelationType, ...]


class PayloadSchemaRowV1(StrictV1):
    schema_version: Literal["payload-schema-row-v1"]
    payload_schema_id: Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]+$", max_length=96)]
    field_names: tuple[Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$", max_length=96)], ...]
    json_schema_sha256: Sha256


class ProjectionSchemaRowV1(StrictV1):
    schema_version: Literal["projection-schema-row-v1"]
    projection_schema_id: ProjectionSchemaId
    event_type: EventType
    field_names: tuple[Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$", max_length=96)], ...]
    json_schema_sha256: Sha256


class VisibilityRuleRowV1(StrictV1):
    schema_version: Literal["visibility-rule-row-v1"]
    visibility_rule_id: VisibilityRuleId
    event_types: tuple[EventType, ...]


class EvidenceRoleRuleV1(StrictV1):
    schema_version: Literal["evidence-role-rule-v1"]
    event_type: EventType
    principal_kind: PrincipalKind
    evidence_role: EvidenceRole
    target_source_type: SourceType
    evidence_source_type: SourceType


class CausalLinkTypeRowV1(StrictV1):
    schema_version: Literal["causal-link-type-row-v1"]
    link_type: CausalType
    event_types: tuple[EventType, ...]


class CorrelationLinkTypeRowV1(StrictV1):
    schema_version: Literal["correlation-link-type-row-v1"]
    link_type: CorrelationType
    event_types: tuple[EventType, ...]


class ClosedRegistrySnapshotV1(StrictV1):
    schema_version: Literal["closed-registry-snapshot-v1"]
    command_schemas: tuple[CommandSchemaRowV1, ...]
    event_types: tuple[EventTypeRowV1, ...]
    payload_schemas: tuple[PayloadSchemaRowV1, ...]
    projection_schemas: tuple[ProjectionSchemaRowV1, ...]
    visibility_rules: tuple[VisibilityRuleRowV1, ...]
    evidence_role_rules: tuple[EvidenceRoleRuleV1, ...]
    causal_link_types: tuple[CausalLinkTypeRowV1, ...]
    correlation_link_types: tuple[CorrelationLinkTypeRowV1, ...]


class EventRegistryHashRowV1(StrictV1):
    event: EventTypeRowV1
    payload: PayloadSchemaRowV1
    visibility: VisibilityRuleRowV1
    evidence: tuple[EvidenceRoleRuleV1, ...]
    causal: tuple[CausalLinkTypeRowV1, ...]
    correlation: tuple[CorrelationLinkTypeRowV1, ...]


class RepositoryInitializationDeltaV1(StrictV1):
    schema_version: Literal["repository-initialization-delta-v1"]
    run: SimulationRunV1
    schema_meta: SchemaMetaV1
    generation: DatabaseGenerationIdentityInputV1
    migration_manifest: MigrationManifestV1
    registries: ClosedRegistrySnapshotV1
    principals: Annotated[tuple[PrincipalV1, ...], Field(min_length=16, max_length=16)]
    prehistory_sources: tuple[PrehistorySourceV1, PrehistorySourceV1]
    immutable_sources: tuple[ImmutableSourceV1, ImmutableSourceV1]
    engine_state: EngineStateV1
    sequence_head: SequenceHeadTransitionProjectionV1


class CommitDeltaV1(StrictV1):
    schema_version: Literal["commit-delta-v1"]
    schema_meta: SchemaMetaV1
    engine_state_before: EngineStateV1
    engine_state_after: EngineStateV1
    sequence_head_before: SequenceHeadTransitionProjectionV1
    sequence_head_after: SequenceHeadTransitionProjectionV1
    request: CommitRequestV1
    new_immutable_sources: tuple[ImmutableSourceV1, ...]
    outbox_entries: tuple[ImmutableOutboxProjectionV1, ...]
    receipt: CommitReceiptTerminalProjectionV1


class RepositoryMigrationDeltaV1(StrictV1):
    schema_version: Literal["repository-migration-delta-v1"]
    migration_operation_id: MigrationOperationId
    direction: Literal["upgrade", "downgrade"]
    source_generation: DatabaseGenerationIdentityInputV1
    candidate_generation: DatabaseGenerationIdentityInputV1
    schema_meta_before: SchemaMetaV1
    schema_meta_after: SchemaMetaV1
    migration_manifest_before: MigrationManifestV1
    migration_manifest_after: MigrationManifestV1
    engine_state_sha256: Sha256
    sequence_head_before: SequenceHeadTransitionProjectionV1
    sequence_head_after: SequenceHeadTransitionProjectionV1


RepositoryDelta = Annotated[RepositoryInitializationDeltaV1 | CommitDeltaV1 | RepositoryMigrationDeltaV1, Field(discriminator="schema_version")]


class RepositoryTransitionV1(StrictV1):
    schema_version: Literal["repository-transition-v1"]
    run_id: RunId
    transition_ordinal: U64
    transition_kind: Literal["initialization", "commit", "migration"]
    repository_terminal_before: Sha256
    delta: RepositoryDelta


class RepositoryTransitionRecordV1(StrictV1):
    schema_version: Literal["repository-transition-record-v1"]
    transition: RepositoryTransitionV1
    transition_sha256: Sha256
    repository_terminal_after: Sha256


class LogicalRepositorySnapshotV1(StrictV1):
    schema_version: Literal["logical-repository-snapshot-v1"]
    migration_manifest: MigrationManifestV1
    schema_meta: SchemaMetaV1
    registries: ClosedRegistrySnapshotV1
    run: SimulationRunV1
    principals: tuple[PrincipalV1, ...]
    prehistory_sources: tuple[PrehistorySourceV1, ...]
    engine_state: EngineStateV1
    sequence_head: SequenceHeadV1
    ordering_schedules: tuple[OrderingScheduleV1, ...]
    commit_batches: tuple[CommitBatchV1, ...]
    commit_commands: tuple[CommitCommandV1, ...]
    commit_requests: tuple[CommitRequestV1, ...]
    immutable_sources: tuple[ImmutableSourceV1, ...]
    events: tuple[EventV1, ...]
    visibility_grants: tuple[VisibilityGrantV1, ...]
    actor_observations: tuple[ActorObservationV1, ...]
    evidence_references: tuple[EvidenceReferenceV1, ...]
    causal_links: tuple[TypedCausalLinkV1, ...]
    correlation_links: tuple[TypedCorrelationLinkV1, ...]
    commit_receipts: tuple[CommitReceiptV1, ...]
    outbox_entries: tuple[ImmutableOutboxProjectionV1, ...]
    repository_transitions: tuple[RepositoryTransitionRecordV1, ...]


class SnapshotManifestIdentityInputV1(StrictV1):
    schema_version: Literal["snapshot-manifest-v1"]
    run_id: RunId
    run_input_sha256: Sha256
    snapshot_policy_id: Literal["phase05-logical-snapshot-v1"]
    run_creation_schema_revision: SchemaRevision
    run_creation_migration_manifest_sha256: Sha256
    database_generation_id: GenerationId
    current_schema_revision: SchemaRevision
    current_schema_manifest_sha256: Sha256
    source_tree_sha256: Sha256
    dependency_lock_sha256: Sha256
    prehistory_source_ids: tuple[PrehistoryId, PrehistoryId]
    target_transition_ordinal: U64
    target_event_sequence: U64
    event_terminal: Sha256
    export_terminal: Sha256
    export_count: U64
    export_size: U64
    engine_state_sha256: Sha256
    repository_terminal: Sha256
    logical_state_sha256: Sha256
    replay_policy_id: Literal["phase05-recorded-transition-replay-v1"]


class SnapshotManifestV1(SnapshotManifestIdentityInputV1):
    snapshot_id: SnapshotId


class SnapshotArtifactV1(StrictV1):
    schema_version: Literal["snapshot-artifact-v1"]
    name: Literal["event-engine-v1.sqlite3", "events-v1.jsonl", "logical-state-v1.json", "snapshot-manifest-v1.json"]
    size_bytes: U64
    sha256: Sha256


class SnapshotArtifactInventoryV1(StrictV1):
    schema_version: Literal["snapshot-artifact-inventory-v1"]
    snapshot_id: SnapshotId
    artifacts: tuple[SnapshotArtifactV1, ...]


class ReplayCheckpointIdentityInputV1(StrictV1):
    schema_version: Literal["replay-checkpoint-v1"]
    run_id: RunId
    replay_policy_id: Literal["phase05-recorded-transition-replay-v1"]
    target_transition_ordinal: U64
    target_repository_terminal: Sha256
    target_event_sequence: U64
    target_event_hash: Sha256
    applied_transition_ordinal: U64
    applied_repository_terminal: Sha256
    applied_event_sequence: U64
    applied_event_hash: Sha256
    state_sha256: Sha256
    database_generation_id: GenerationId
    run_creation_schema_revision: SchemaRevision
    run_creation_migration_manifest_sha256: Sha256
    current_schema_revision: SchemaRevision
    current_schema_manifest_sha256: Sha256


class ReplayCheckpointV1(ReplayCheckpointIdentityInputV1):
    replay_checkpoint_id: ReplayId


class ReplayManifestV1(StrictV1):
    schema_version: Literal["replay-manifest-v1"]
    source_run_id: RunId
    target_transition_ordinal: U64
    target_repository_terminal: Sha256
    target_event_sequence: U64
    target_event_hash: Sha256
    replay_policy_id: Literal["phase05-recorded-transition-replay-v1"]
    run_creation_schema_revision: SchemaRevision
    run_creation_migration_manifest_sha256: Sha256
    source_generation_id: GenerationId
    candidate_generation_id: GenerationId
    source_current_schema_revision: SchemaRevision
    source_current_schema_manifest_sha256: Sha256
    candidate_current_schema_revision: SchemaRevision
    candidate_current_schema_manifest_sha256: Sha256
    candidate_repository_terminal: Sha256
    candidate_logical_state_sha256: Sha256
    candidate_jsonl_terminal: Sha256
    candidate_jsonl_size: U64
    equality_status: Literal["verified"]
    publication_status: Literal["ready", "published"]


class MigrationJournalV1(StrictV1):
    schema_version: Literal["migration-journal-v1"]
    migration_operation_id: MigrationOperationId
    state: Literal["prepared", "source_checkpointed", "candidate_validated", "candidate_checkpointed", "publication_ready", "published_validated", "wal_reenabled", "complete"]
    source_generation_id: GenerationId
    candidate_generation_id: GenerationId
    run_creation_schema_revision: SchemaRevision
    run_creation_migration_manifest_sha256: Sha256
    current_schema_revision_before: SchemaRevision
    current_schema_manifest_sha256_before: Sha256
    current_schema_revision_after: SchemaRevision
    current_schema_manifest_sha256_after: Sha256
    transition_ordinal: U64
    transition_sha256: Sha256 | None
    source_repository_terminal: Sha256
    candidate_repository_terminal: Sha256 | None
    candidate_main_sha256: Sha256 | None
    backup_main_sha256: Sha256 | None
    required_candidate_sidecars: Annotated[tuple[Literal["forbidden"], ...], Field(max_length=0)]
    publication_state: Literal["unpublished", "published"]


class MigrationActiveIdentityV1(StrictV1):
    migration_operation_id: MigrationOperationId


class MigrationActiveOperationV1(MigrationActiveIdentityV1):
    operation_sha256: Sha256


class ReplayAttemptV1(StrictV1):
    schema_version: Literal["replay-attempt-v1"]
    target_repository_terminal: Sha256
    attempt_ordinal: U32


class SourceArtifactV1(StrictV1):
    relative_path: Annotated[str, Field(min_length=1, max_length=512)]
    size_bytes: U64
    sha256: Sha256


class ImplementationSourceTreeV1(StrictV1):
    schema_version: Literal["phase05-implementation-source-tree-v1"]
    artifacts: tuple[SourceArtifactV1, ...]


class Phase05PrehistoryFixtureV1(StrictV1):
    schema_version: Literal["phase05-prehistory-fixture-v1"]
    phase3_source_sha256: Sha256
    phase4_source_sha256: Sha256
    verification_artifact_sha256: Sha256


class Phase05DeterministicFixtureV1(StrictV1):
    schema_version: Literal["phase05-deterministic-fixture-v1"]
    matched_scenario: MatchedScenarioInputV1
    treatment: TreatmentIdentityInputV1
    prehistory: Phase05PrehistoryFixtureV1
    occurrence_public_value: I64
    counter_delta: I64
    claim_value: I64
    clock_delta_us: U64


class AuthoritativeEventProjectionV1(StrictV1):
    schema_version: Literal["authoritative-event-projection-v1"]
    events: tuple[EventV1, ...]


class PrincipalObservationProjectionV1(StrictV1):
    schema_version: Literal["principal-observation-projection-v1"]
    principal_id: PrincipalId
    visibility_grants: tuple[VisibilityGrantV1, ...]
    actor_observations: tuple[ActorObservationV1, ...]


class EvidenceGraphProjectionV1(StrictV1):
    schema_version: Literal["evidence-graph-projection-v1"]
    immutable_sources: tuple[ImmutableSourceV1, ...]
    evidence_references: tuple[EvidenceReferenceV1, ...]
    causal_links: tuple[TypedCausalLinkV1, ...]
    correlation_links: tuple[TypedCorrelationLinkV1, ...]


class RepositoryManifestProjectionV1(StrictV1):
    schema_version: Literal["repository-manifest-projection-v1"]
    run: SimulationRunV1
    schema_meta: SchemaMetaV1
    sequence_head: SequenceHeadV1


class PrehistoryProjectionV1(StrictV1):
    schema_version: Literal["prehistory-projection-v1"]
    prehistory_sources: tuple[PrehistorySourceV1, PrehistorySourceV1]


# Exact closed content-ID contracts. These are encoding helpers, not extensible registries.
IDENTIFIER_CONTRACTS = (
    (VisibilityGrantV1, "grant_id", "grant_sha256:", "bvs-phase05-visibility-grant-id-v1", VisibilityGrantIdentityInputV1),
    (ActorObservationV1, "observation_id", "observation_sha256:", "bvs-phase05-actor-observation-id-v1", ActorObservationIdentityInputV1),
    (EvidenceReferenceV1, "evidence_reference_id", "evidence_sha256:", "bvs-phase05-evidence-reference-id-v1", EvidenceReferenceIdentityInputV1),
    (TypedCausalLinkV1, "causal_link_id", "causal_link_sha256:", "bvs-phase05-causal-link-id-v1", TypedCausalLinkIdentityInputV1),
    (TypedCorrelationLinkV1, "correlation_link_id", "correlation_link_sha256:", "bvs-phase05-correlation-link-id-v1", TypedCorrelationLinkIdentityInputV1),
    (OrderingScheduleV1, "schedule_id", "schedule_sha256:", "bvs-phase05-ordering-schedule-id-v1", OrderingScheduleIdentityInputV1),
    (CommitBatchV1, "batch_id", "batch_sha256:", "bvs-phase05-commit-batch-id-v1", CommitBatchIdentityInputV1),
    (CommitCommandV1, "command_id", "command_sha256:", "bvs-phase05-command-id-v1", CommitCommandIdentityInputV1),
    (CommitRequestV1, "commit_request_id", "commit_request_sha256:", "bvs-phase05-commit-request-id-v1", CommitRequestContentV1),
    (CommitReceiptV1, "receipt_id", "commit_receipt_sha256:", "bvs-phase05-commit-receipt-id-v1", CommitReceiptIdentityInputV1),
    (CommitReceiptTerminalProjectionV1, "receipt_id", "commit_receipt_sha256:", "bvs-phase05-commit-receipt-id-v1", CommitReceiptIdentityInputV1),
    (SnapshotManifestV1, "snapshot_id", "snapshot_sha256:", "bvs-phase05-snapshot-id-v1", SnapshotManifestIdentityInputV1),
    (ReplayCheckpointV1, "replay_checkpoint_id", "replay_sha256:", "bvs-phase05-replay-checkpoint-v1", ReplayCheckpointIdentityInputV1),
)


def identified(record_type, identity):
    for cls, field, prefix, domain, projection_type in IDENTIFIER_CONTRACTS:
        if record_type is cls and type(identity) is projection_type:
            values = {name: getattr(identity, name) for name in projection_type.model_fields}
            values[field] = content_identifier(prefix, domain, identity)
            return cls.model_validate(values)
    raise Phase05Error("identifier_collision")


def _require(condition: bool, code: str) -> None:
    if not condition:
        raise Phase05Error(code)


def _ordered_unique(values, key, code="identifier_collision") -> None:
    keys = tuple(key(value) for value in values)
    _require(keys == tuple(sorted(keys)) and len(keys) == len(set(keys)), code)


def validate_contract(record: StrictV1) -> None:
    """Record-local relationships; repository validation additionally binds context/time/ownership."""
    from bitcoin_village.persistence.canonical import domain_bytes, raw_digest, sha256
    cls = type(record)
    for model, field, prefix, domain, projection_type in IDENTIFIER_CONTRACTS:
        if cls is model:
            # Schedule has its own explicit identity schema version.
            identity = make(projection_type, **{name: getattr(record, name) for name in projection_type.model_fields if name != "schema_version"}) if cls is OrderingScheduleV1 else project(projection_type, record)
            _require(getattr(record, field) == content_identifier(prefix, domain, identity), "identifier_collision")
    if cls is PrincipalV1:
        _require(record.principal_ordinal < (1 if record.principal_kind == "engine" else 15), "experimental_context_invalid")
    if cls is EngineStateV1:
        _require(record.simulation_time_us >= record.epoch_time_us and record.day == (record.simulation_time_us-record.epoch_time_us)//86_400_000_000, "clock_regression")
        _require(record.state_sha256 == content_hash(project(EngineStateContentV1, record)), "repository_invalid")
    if cls in (SequenceHeadV1, SequenceHeadTransitionProjectionV1):
        _require(record.next_sequence == record.last_sequence + 1, "sequence_conflict")
    if cls is SimulationRunV1:
        inp = record.run_input
        _require(record.run_input_sha256 == content_hash(inp), "experimental_context_invalid")
        expected_run = "run_sha256:" + sha256(domain_bytes("bvs-phase05-run-id-v1") + raw_digest(record.run_input_sha256, "sha256:"))[7:]
        matched = content_identifier("matched_scenario_sha256:", "bvs-phase05-matched-scenario-id-v1", record.matched_scenario)
        exogenous = content_identifier("exogenous_context_sha256:", "bvs-phase05-exogenous-context-id-v1", record.exogenous_context)
        treatment = content_identifier("treatment_sha256:", "bvs-phase05-treatment-id-v1", record.treatment)
        _require(record.run_id == expected_run and inp.matched_scenario_id == matched and inp.exogenous_randomness_context_id == exogenous and inp.treatment_id == treatment, "experimental_context_invalid")
        _require(record.exogenous_context.matched_scenario_id == matched and record.exogenous_context.master_seed_commitment == inp.master_seed_commitment and record.exogenous_context.randomness_policy_id == inp.randomness_policy_id, "experimental_context_invalid")
        _require(record.treatment_context.exogenous_randomness_context_id == exogenous and record.treatment_context.treatment_id == treatment and record.configuration.treatment == record.treatment and content_hash(record.configuration) == inp.configuration_sha256, "experimental_context_invalid")
        _require(record.matched_scenario.scenario.epoch_time_us == inp.epoch_time_us and record.matched_scenario.scenario.clock_policy_id == inp.clock_policy_id, "experimental_context_invalid")
    if cls is SeededPrincipalRankV1:
        _require(record.draw.randomness_class == "exogenous" and record.rank_output_hex == record.draw.output_hex and record.draw.coordinates.draw_index == 0, "randomness_coordinate_invalid")
    if cls is OrderingScheduleV1:
        _ordered_unique(record.command_slots, lambda s: (raw_digest(s.producer_principal_id, "principal_hmac256:"), s.command_local_ordinal), "commit_order_invalid")
        _ordered_unique(record.seeded_principal_ranks, lambda r: raw_digest(r.principal_id, "principal_hmac256:"), "commit_order_invalid")
        principals = {slot.producer_principal_id for slot in record.command_slots}
        _require(principals == {r.principal_id for r in record.seeded_principal_ranks}, "commit_batch_incomplete")
        for principal in principals:
            ordinals = tuple(s.command_local_ordinal for s in record.command_slots if s.producer_principal_id == principal)
            _require(ordinals == tuple(range(len(ordinals))), "commit_order_invalid")
        for rank in record.seeded_principal_ranks:
            _require(rank.run_id == record.run_id and rank.schedule_id == record.schedule_id, "experimental_context_invalid")
            c = rank.draw.coordinates
            _require(all(getattr(c, field) == getattr(record.coordinates, field) for field in ("simulation_time_us", "day", "phase_ordinal", "round", "tick")) and c.schedule_slot == record.schedule_slot, "randomness_coordinate_invalid")
    if cls in (ExpectedCommandV1, CommitCommandV1):
        payload_version = record.command_payload.schema_version
        expected = {
            "phase05.initialize_run.command-v1": "run-initialized-payload-v1",
            "phase05.advance_clock.command-v1": "clock-advanced-payload-v1",
            "phase05.record_occurrence_and_transition.command-v1": "synthetic-occurrence-and-transition-command-payload-v1",
            "phase05.record_claim.command-v1": "synthetic-claim-payload-v1",
            "phase05.grant_visibility.command-v1": "visibility-granted-payload-v1",
            "phase05.record_recovery.command-v1": "recovery-verified-payload-v1",
        }[record.command_schema_id]
        _require(payload_version == expected and record.command_payload_sha256 == content_hash(record.command_payload), "command_schema_invalid")
    if cls is CommitBatchV1:
        _require(record.run_id == record.ordering_schedule.run_id and record.coordinates == record.ordering_schedule.coordinates, "commit_order_invalid")
        _require(record.expected_command_count == len(record.expected_commands), "commit_batch_incomplete")
        slots = tuple(make(CommandScheduleSlotV1, producer_principal_id=c.producer_principal_id, command_schema_id=c.command_schema_id, command_local_ordinal=c.command_local_ordinal) for c in record.expected_commands)
        _require(slots == record.ordering_schedule.command_slots, "commit_batch_incomplete")
        expected_hash = sha256(domain_bytes("bvs-phase05-expected-command-set-v1") + canonical_json([c.model_dump(mode="json") for c in record.expected_commands]))
        _require(expected_hash == record.expected_command_set_sha256, "commit_batch_conflicting")
    if cls is CommitCommandV1:
        _require(tuple(i.event_ordinal_within_command for i in record.event_intents) == tuple(range(len(record.event_intents))), "event_ordinal_invalid")
    if cls is CommitRequestV1:
        _require(record.request_sha256 == content_hash(project(CommitRequestContentV1, record)), "idempotency_conflict")
        _require(record.ordered_command_ids == tuple(c.command_id for c in record.ordered_commands) and len(set(record.ordered_command_ids)) == len(record.ordered_command_ids), "commit_order_invalid")
        _require(record.expected_event_count == sum(len(c.event_intents) for c in record.ordered_commands), "event_ordinal_invalid")
        _require(record.run_id == record.batch.run_id and record.expected_command_set_sha256 == record.batch.expected_command_set_sha256, "commit_batch_conflicting")
    if cls in (RegisteredEventIntentV1, EventV1):
        _require(record.payload_sha256 == content_hash(record.payload), "identifier_collision")
        _ordered_unique(record.random_draws, lambda d: (d.randomness_class, d.domain, canonical_json(d.coordinates)), "randomness_draw_conflict")
    if cls in (RegisteredEventIntentV1, EventContentV1, EventChainInputV1, EventV1):
        from bitcoin_village.persistence.models import EVENT_RULES, EVENT_PAYLOAD_TYPES
        rule=EVENT_RULES[record.event_type]
        _require(type(record.payload) is EVENT_PAYLOAD_TYPES[record.event_type], 'command_schema_invalid')
        _require(len(record.subject_principal_ids)==rule.subject_count, 'source_owner_mismatch')
        _require(tuple(d.domain for d in record.random_draws)==rule.random_domains, 'randomness_coordinate_invalid')
        if cls is RegisteredEventIntentV1:
            _require(record.visibility_rule_id==rule.visibility_rule_id, 'visibility_projection_invalid')
            ordinal=1 if record.event_type=='phase05.synthetic_state_transitioned' else 0
            _require(record.event_ordinal_within_command==ordinal, 'event_ordinal_invalid')
        else:
            _require(record.semantic_class==rule.semantic_class and record.information_class==rule.information_class,
                'claim_truth_boundary_invalid')
    if cls is EventV1:
        from bitcoin_village.persistence.canonical import u64
        content=project(EventContentV1,record)
        expected='event_sha256:'+sha256(domain_bytes('bvs-phase05-event-id-v1')+
            raw_digest(record.run_id,'run_sha256:')+u64(record.sequence)+raw_digest(content_hash(content),'sha256:'))[7:]
        _require(record.event_id==expected,'identifier_collision')
        chain=project(EventChainInputV1,record)
        _require(record.event_hash==sha256(domain_bytes('bvs-phase05-event-chain-v1')+
            raw_digest(record.previous_event_hash,'sha256:')+canonical_json(chain)),'repository_invalid')
    if cls is SyntheticStateTransitionPayloadV1:
        _require(record.previous_value + record.delta == record.new_value, "repository_invalid")
    if cls is ClockAdvancedPayloadV1:
        _require(record.to_simulation_time_us == record.from_simulation_time_us + record.delta_us, "clock_regression")
        _require((record.to_simulation_time_us, record.to_day, record.to_round, record.to_tick) >= (record.from_simulation_time_us, record.from_day, record.from_round, record.from_tick), "clock_regression")
    if cls is ActorObservationV1:
        _require(record.projection_schema_id == record.projection.schema_version and record.projection_sha256 == content_hash(record.projection), "visibility_projection_invalid")
        _require((record.source_semantic_class == "claim_record") == (record.projection.record_kind == "claim"), "claim_truth_boundary_invalid")
    if cls is TypedCorrelationLinkV1:
        _require(record.left_source_id.split(":")[1] < record.right_source_id.split(":")[1], "link_type_invalid")
    if cls is ImmutableSourceV1:
        _require(record.source_type==record.underlying_record_type,'source_type_invalid')
        if record.underlying_record_id is not None:
            _require(record.source_id == record.underlying_record_id, "source_type_invalid")
        else:
            _require(record.source_id==content_identifier('source_sha256:','bvs-phase05-immutable-source-id-v1',
                project(ImmutableSourceIdentityInputV1,record)),'identifier_collision')
    if cls is RepositoryTransitionV1:
        expected = {"initialization": RepositoryInitializationDeltaV1, "commit": CommitDeltaV1, "migration": RepositoryMigrationDeltaV1}[record.transition_kind]
        _require(type(record.delta) is expected and (record.transition_ordinal == 0) == (record.transition_kind == "initialization"), "repository_invalid")
    if cls is RepositoryTransitionRecordV1:
        expected_hash = sha256(domain_bytes("bvs-phase05-repository-transition-v1") + canonical_json(record.transition))
        expected_terminal = sha256(domain_bytes("bvs-phase05-repository-transition-chain-v1") + raw_digest(record.transition.repository_terminal_before, "sha256:") + raw_digest(expected_hash, "sha256:"))
        _require(record.transition_sha256 == expected_hash and record.repository_terminal_after == expected_terminal, "repository_invalid")
