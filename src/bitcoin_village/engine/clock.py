"""Engine-owned time and bounded synthetic Phase 5 state transitions."""

from bitcoin_village.domain import event_schemas as s
from bitcoin_village.persistence.canonical import Phase05Error, content_hash

DAY_US = 86_400_000_000
PHASE3_EPOCH_US = 1_767_286_800_000_000


def state_from(content: s.EngineStateContentV1) -> s.EngineStateV1:
    return s.EngineStateV1.model_validate({**content.model_dump(), "state_sha256": content_hash(content)})


def initial_state(run: s.SimulationRunV1) -> s.EngineStateV1:
    if run.run_input.epoch_time_us != PHASE3_EPOCH_US:
        raise Phase05Error("prehistory_boundary_invalid")
    return state_from(s.make(s.EngineStateContentV1, run_id=run.run_id, lifecycle_state="created", epoch_time_us=PHASE3_EPOCH_US, simulation_time_us=PHASE3_EPOCH_US, day=0, phase_id="phase05_fixture", phase_ordinal=5, round=0, tick=0, fixture_counter=0, recovery_count=0, last_committed_sequence=0))


def coordinates(state: s.EngineStateV1) -> s.BatchCoordinatesV1:
    return s.make(s.BatchCoordinatesV1, **{name: getattr(state, name) for name in s.BatchCoordinatesV1.model_fields if name != "schema_version"})


def clock_payload(state: s.EngineStateV1, *, delta_us: int, to_round: int, to_tick: int) -> s.ClockAdvancedPayloadV1:
    if type(delta_us) is not int or delta_us < 0:
        raise Phase05Error("clock_regression")
    target = state.simulation_time_us + delta_us
    return s.make(s.ClockAdvancedPayloadV1, delta_us=delta_us, from_simulation_time_us=state.simulation_time_us, to_simulation_time_us=target, from_day=state.day, to_day=(target-state.epoch_time_us)//DAY_US, from_round=state.round, to_round=to_round, from_tick=state.tick, to_tick=to_tick)


def apply_event(state: s.EngineStateV1, event_type: str, payload: s.EventPayload, sequence: int) -> s.EngineStateV1:
    from bitcoin_village.persistence.models import EVENT_PAYLOAD_TYPES
    if event_type not in EVENT_PAYLOAD_TYPES:
        raise Phase05Error("registry_closed")
    if type(payload) is not EVENT_PAYLOAD_TYPES[event_type]:
        raise Phase05Error("command_schema_invalid")
    if sequence != state.last_committed_sequence + 1:
        raise Phase05Error("sequence_conflict")
    values = s.project(s.EngineStateContentV1, state).model_dump()
    values["last_committed_sequence"] = sequence
    if event_type == "phase05.run_initialized":
        if sequence != 1 or state.lifecycle_state != "created" or type(payload) is not s.RunInitializedPayloadV1:
            raise Phase05Error("repository_invalid")
        values["lifecycle_state"] = "active"
    else:
        if state.lifecycle_state != "active":
            raise Phase05Error("repository_invalid")
        if event_type == "phase05.clock_advanced":
            if type(payload) is not s.ClockAdvancedPayloadV1 or (payload.from_simulation_time_us, payload.from_day, payload.from_round, payload.from_tick) != (state.simulation_time_us, state.day, state.round, state.tick):
                raise Phase05Error("clock_regression")
            if payload.to_tick < state.tick or (payload.delta_us == 0 and payload.to_round < state.round):
                raise Phase05Error("clock_regression")
            values.update(simulation_time_us=payload.to_simulation_time_us, day=payload.to_day, round=payload.to_round, tick=payload.to_tick)
        elif event_type == "phase05.synthetic_state_transitioned":
            if type(payload) is not s.SyntheticStateTransitionPayloadV1 or payload.previous_value != state.fixture_counter:
                raise Phase05Error("repository_invalid")
            values["fixture_counter"] = payload.new_value
        elif event_type == "phase05.recovery_verified":
            if type(payload) is not s.RecoveryVerifiedPayloadV1 or payload.recovered_through_sequence != state.last_committed_sequence:
                raise Phase05Error("repository_invalid")
            values["recovery_count"] += 1
        elif event_type not in ("phase05.synthetic_occurrence_recorded", "phase05.synthetic_claim_recorded", "phase05.visibility_granted"):
            raise Phase05Error("registry_closed")
    return state_from(s.EngineStateContentV1.model_validate(values))
