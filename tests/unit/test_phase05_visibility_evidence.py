"""Closed visibility, claims, evidence permissions, and structural source traces."""

from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'integration'))
from test_phase05_atomic_writer import collect_all_principals, raw_inventory
from test_phase05_repository import test_run, execution_inputs, isolated_root, initialize_event

from bitcoin_village.domain import event_schemas as s
from bitcoin_village.engine.clock import clock_payload, DAY_US
from bitcoin_village.engine.writer import EngineWriter, actor_projection, _grant
from bitcoin_village.persistence.canonical import Phase05Error, canonical_json
from bitcoin_village.persistence.models import closed_registries, EVENT_RULES
from bitcoin_village.persistence.repository import SourceView, ResearchProjections, audit_repository


@pytest.fixture(scope='module')
def domain_case(tmp_path_factory):
    """One real closed run, then immutable records for domain fault injection."""
    from types import SimpleNamespace
    from bitcoin_village.persistence import database
    from bitcoin_village.persistence.models import TABLES
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(database, 'PROJECT_ROOT', tmp_path_factory.mktemp('domain-b'))
        run, live = test_run()
        with EngineWriter(run, live, **execution_inputs(run), create=True) as writer:
            closed_fixture(writer)
            rows = {name: writer.store.all(name) for name in TABLES}
            return SimpleNamespace(run=run, principals=writer.principals, rows=rows,
                state=writer.checkpoint.state, path=writer.paths.database)


def memory_view(case, replacements=()):
    records = {row.source_id: row for row in case.rows['immutable_sources']}
    records.update((row.source_id, row) for row in replacements)
    return SourceView(case.run, case.principals, records=records)


def event_of(case, event_type):
    return next(row for row in case.rows['events'] if row.event_type == 'phase05.' + event_type)


def reidentify(model, identity_model, record, **changes):
    return s.identified(model, s.make(identity_model,
        **{**s.project(identity_model, record).model_dump(), **changes}))


def test_state_lifecycle_claims_and_prehistory(domain_case):
    from bitcoin_village.engine.clock import initial_state, apply_event
    from bitcoin_village.persistence.canonical import content_hash
    case = domain_case
    state = initial_state(case.run)
    assert state.last_committed_sequence == 0 and state.lifecycle_state == 'created'
    prehistory = case.rows['prehistory_sources']
    assert len(prehistory) == 2 and all(row.behavioral is False for row in prehistory)
    for source in case.rows['immutable_sources']:
        if source.source_type == 'prehistory':
            assert source.created_at_sequence == 0
            assert source.created_at_time_us == state.epoch_time_us
    events = sorted(case.rows['events'], key=lambda row: row.sequence)
    assert [row.sequence for row in events] == list(range(1, len(events) + 1))
    assert events[0].event_type == 'phase05.run_initialized'
    for event in events:
        assert event.state_before_sha256 == state.state_sha256
        after = apply_event(state, event.event_type, event.payload, event.sequence)
        assert after.state_sha256 == event.state_after_sha256
        before_values = s.project(s.EngineStateContentV1, state).model_dump()
        after_values = s.project(s.EngineStateContentV1, after).model_dump()
        changed = {key for key in before_values if before_values[key] != after_values[key]}
        allowed = {
            'phase05.run_initialized': {'lifecycle_state'},
            'phase05.clock_advanced': {'simulation_time_us', 'day', 'round', 'tick'},
            'phase05.synthetic_state_transitioned': {'fixture_counter'},
            'phase05.recovery_verified': {'recovery_count'},
        }.get(event.event_type, set())
        assert changed == allowed | {'last_committed_sequence'}
        assert after.state_sha256 == content_hash(s.project(s.EngineStateContentV1, after))
        state = after
    assert state == case.state
    assert state.fixture_counter == 1  # Fifteen claimed values of 17 never become truth.
    for source in case.rows['immutable_sources']:
        with pytest.raises(Exception):
            source.created_at_sequence = 999


@pytest.mark.parametrize('event_type', tuple(EVENT_RULES))
def test_kernel_rejects_wrong_payload_for_every_event(domain_case, event_type):
    from bitcoin_village.engine.clock import initial_state, apply_event
    state = initial_state(domain_case.run)
    if event_type != 'phase05.run_initialized':
        init = event_of(domain_case, 'run_initialized')
        state = apply_event(state, init.event_type, init.payload, 1)
    for other in domain_case.rows['events']:
        if other.event_type != event_type:
            with pytest.raises(Phase05Error, match='command_schema_invalid'):
                apply_event(state, event_type, other.payload, state.last_committed_sequence + 1)


@pytest.mark.parametrize('fault,code', [
    ('run', 'source_owner_mismatch'), ('type', 'source_type_invalid'),
    ('owner', 'source_owner_mismatch'), ('restricted_research', 'source_invisible'),
    ('evaluator_only', 'source_invisible'), ('administrator_only', 'source_invisible'),
    ('future_time', 'source_future'), ('future_sequence', 'source_future'),
])
def test_source_reference_rejections(domain_case, fault, code):
    case = domain_case
    observation = case.rows['actor_observations'][0]
    source = memory_view(case).get(observation.observation_id)
    changes = {
        'run': {'run_id': 'run_sha256:' + '00' * 32},
        'type': {'source_type': 'event', 'underlying_record_type': 'event'},
        'owner': {'owner_principal_id': next(p.principal_id for p in case.principals if p.principal_id != observation.principal_id)},
        'future_time': {'created_at_time_us': case.state.simulation_time_us + 1},
        'future_sequence': {'created_at_time_us': case.state.simulation_time_us, 'created_at_sequence': case.state.last_committed_sequence + 1},
    }.get(fault, {'information_class': fault})
    bad = s.ImmutableSourceV1.model_validate({**source.model_dump(), **changes})
    view = memory_view(case, (bad,))
    with pytest.raises(Phase05Error, match=code):
        view.visible(source.source_id, observation.principal_id,
            sequence=case.state.last_committed_sequence, time_us=case.state.simulation_time_us)


def test_source_registration_type_run_collision_and_same_time(domain_case):
    case = domain_case
    source = next(row for row in case.rows['immutable_sources'] if row.source_type == 'event')
    engine = next(p for p in case.principals if p.principal_kind == 'engine')
    for changes, code in [
        ({'run_id': 'run_sha256:' + '00' * 32}, 'source_owner_mismatch'),
        ({'source_type': 'observation', 'underlying_record_type': 'observation'}, 'source_type_invalid'),
    ]:
        bad = s.ImmutableSourceV1.model_validate({**source.model_dump(), **changes})
        view = SourceView(case.run, case.principals)
        with pytest.raises(Phase05Error, match=code):
            view.add(bad)
    view = SourceView(case.run, case.principals)
    view.add(source)
    with pytest.raises(Phase05Error, match='identifier_collision'):
        view.add(source)
    assert view.visible(source.source_id, engine.principal_id,
        sequence=source.created_at_sequence, time_us=source.created_at_time_us) == source
    with pytest.raises(Phase05Error, match='source_future'):
        view.visible(source.source_id, engine.principal_id,
            sequence=source.created_at_sequence - 1, time_us=source.created_at_time_us)
    with pytest.raises(Phase05Error, match='source_not_found'):
        view.get('event_sha256:' + '00' * 32)


@pytest.mark.parametrize('fault,code', [
    ('run', 'source_owner_mismatch'), ('future_time', 'source_future'),
    ('future_sequence', 'source_future'), ('grantee', 'visibility_projection_invalid'),
    ('basis', 'visibility_projection_invalid'), ('projection', 'visibility_projection_invalid'),
    ('restricted_research', 'visibility_projection_invalid'),
    ('evaluator_only', 'visibility_projection_invalid'),
    ('administrator_only', 'visibility_projection_invalid'),
])
def test_grant_authority_rejections(domain_case, fault, code):
    source = event_of(domain_case, 'synthetic_occurrence_recorded')
    created = event_of(domain_case, 'visibility_granted')
    principal = created.payload.grantee_principal_id
    schema = created.payload.projection_schema_id
    basis = 'explicit_engine_rule'
    # model_copy deliberately injects malformed trusted records into the domain boundary.
    if fault == 'run': source = source.model_copy(update={'run_id': 'run_sha256:' + '00' * 32})
    elif fault == 'future_time': source = source.model_copy(update={'timestamp': source.timestamp.model_copy(update={'simulation_time_us': created.timestamp.simulation_time_us + 1})})
    elif fault == 'future_sequence': source = source.model_copy(update={'sequence': created.sequence})
    elif fault == 'grantee': principal = source.subject_principal_ids[0]
    elif fault == 'basis': basis = 'public_projection'
    elif fault == 'projection': schema = 'phase05.synthetic-claim.owner-projection-v1'
    else: source = source.model_copy(update={'information_class': fault})
    with pytest.raises(Phase05Error, match=code):
        _grant(source, created, principal, schema, basis)


def test_grants_observations_exact_agreement_and_no_recovery_projection(domain_case):
    case = domain_case
    grants = {row.grant_id: row for row in case.rows['visibility_grants']}
    events = {row.event_id: row for row in case.rows['events']}
    for observation in case.rows['actor_observations']:
        grant = grants[observation.grant_id]
        assert (grant, observation) == _grant(events[grant.source_event_id],
            events[grant.granted_by_event_id], grant.principal_id, grant.projection_schema_id, grant.grant_basis)
        assert (grant.available_from_sequence, grant.available_from_time_us) == (observation.observed_at_sequence, observation.observed_at_time_us)
        assert not {'seen', 'prompt', 'context_received', 'delivered_to_llm'} & type(observation).model_fields.keys()
    recovery = event_of(case, 'recovery_verified')
    assert not any(row.source_event_id == recovery.event_id for row in grants.values())
    for schema in {row.projection_schema_id for row in grants.values()}:
        with pytest.raises(Phase05Error, match='visibility_projection_invalid'):
            actor_projection(recovery, schema)


# Independent allowlists: the trap fails on any access to a forbidden field,
# including full model/dict serialization, before an actor projection can exist.
PROJECTION_ACCESS = {
    'phase05.run-initialized.actor-projection-v1': ({'event_type', 'run_id'}, {'epoch_time_us', 'behavioral_measurement_start_height'}),
    'phase05.clock-advanced.actor-projection-v1': ({'event_type'}, {'from_simulation_time_us', 'to_simulation_time_us', 'from_day', 'to_day', 'to_round', 'to_tick'}),
    'phase05.synthetic-occurrence.actor-projection-v1': ({'event_type', 'subject_principal_ids'}, {'occurrence_code', 'public_value'}),
    'phase05.synthetic-state-transition.actor-projection-v1': ({'event_type'}, {'counter_id', 'previous_value', 'delta', 'new_value'}),
    'phase05.synthetic-claim.owner-projection-v1': ({'event_type', 'emitter_principal_id', 'subject_principal_ids'}, {'claim_code', 'claimed_value', 'about_observation_id'}),
    'phase05.synthetic-claim.recipient-projection-v1': ({'event_type', 'emitter_principal_id', 'subject_principal_ids'}, {'claim_code', 'claimed_value'}),
    'phase05.visibility-granted.actor-projection-v1': ({'event_type'}, {'source_event_id', 'grantee_principal_id', 'projection_schema_id', 'availability_mode'}),
}


@pytest.mark.parametrize('schema', tuple(PROJECTION_ACCESS))
def test_projection_prohibited_fields_never_materialize(domain_case, monkeypatch, schema):
    observation = next(row for row in domain_case.rows['actor_observations'] if row.projection_schema_id == schema)
    original = next(row for row in domain_case.rows['events'] if row.event_id == observation.source_event_id)
    payload = original.payload.model_copy()
    source = original.model_copy(update={'payload': payload})
    top_fields, payload_fields = PROJECTION_ACCESS[schema]
    accessed = set()
    def guard(target, allowed):
        original_get = type(target).__getattribute__
        def checked(instance, name):
            if instance is target:
                assert name in allowed, 'Prohibited source access: ' + name
                accessed.add(name)
            return original_get(instance, name)
        return checked
    monkeypatch.setattr(type(source), '__getattribute__', guard(source, top_fields | {'payload'}))
    monkeypatch.setattr(type(payload), '__getattribute__', guard(payload, payload_fields))
    projected = actor_projection(source, schema)
    assert projected == observation.projection
    assert accessed == top_fields | payload_fields | {'payload'}


@pytest.mark.parametrize('fault', ['role', 'run', 'creator', 'sequence', 'time', 'self', 'missing', 'raw_actor_event', 'other_actor_observation'])
def test_evidence_rejection_matrix(domain_case, fault):
    case = domain_case
    event = event_of(case, 'synthetic_claim_recorded')
    evidence = next(row for row in case.rows['evidence_references'] if row.created_by_event_id == event.event_id)
    changes = {
        'role': {'evidence_role': 'outcome'},
        'run': {'run_id': 'run_sha256:' + '00' * 32},
        'creator': {'created_by_event_id': event_of(case, 'run_initialized').event_id},
        'sequence': {'created_at_sequence': event.sequence + 1},
        'time': {'created_at_time_us': event.timestamp.simulation_time_us + 1},
        'self': {'evidence_source_id': evidence.target_source_id},
        'missing': {'evidence_source_id': 'observation_sha256:' + '00' * 32},
        'raw_actor_event': {'evidence_source_id': event_of(case, 'run_initialized').event_id},
        'other_actor_observation': {'evidence_source_id': next(row.observation_id for row in case.rows['actor_observations'] if row.principal_id != event.emitter_principal_id)},
    }[fault]
    invalid = reidentify(s.EvidenceReferenceV1, s.EvidenceReferenceIdentityInputV1, evidence, **changes)
    with pytest.raises(Phase05Error):
        memory_view(case).validate_evidence(invalid, event)


def test_evidence_cycle_and_allowed_edge_roles_in_memory(domain_case):
    case = domain_case
    event = event_of(case, 'synthetic_occurrence_recorded')
    first = event_of(case, 'run_initialized')
    base = next(row for row in case.rows['evidence_references'] if row.created_by_event_id == event.event_id)
    view = memory_view(case)
    edge = reidentify(s.EvidenceReferenceV1, s.EvidenceReferenceIdentityInputV1, base,
        target_source_id=event.event_id, evidence_source_id=first.event_id)
    view.validate_evidence(edge, event)
    reverse = reidentify(s.EvidenceReferenceV1, s.EvidenceReferenceIdentityInputV1, edge,
        target_source_id=first.event_id, evidence_source_id=event.event_id)
    with pytest.raises(Phase05Error, match='evidence_cycle'):
        view.validate_evidence(reverse, event)
    assert view.evidence_edges == [(edge.target_source_id, edge.evidence_source_id)]
    # Every actual permission is accepted independently of a database.
    events = {row.event_id: row for row in case.rows['events']}
    for record in case.rows['evidence_references']:
        memory_view(case).validate_evidence(record, events[record.created_by_event_id])


@pytest.mark.parametrize('graph,code', [('evidence_references', 'evidence_cycle'), ('typed_causal_links', 'causal_cycle')])
def test_cycles_are_checked_independently_of_temporal_order(domain_case, graph, code):
    view = memory_view(domain_case)
    pending = []
    for left, right in [('a', 'b'), ('b', 'c')]:
        view._cycle(graph, 'source_id', 'target_id', pending, left, right, code)
    with pytest.raises(Phase05Error, match=code):
        view._cycle(graph, 'source_id', 'target_id', pending, 'c', 'a', code)
    assert pending == [('a', 'b'), ('b', 'c')]


def test_committed_and_pending_graph_cycles_use_recursive_cte(domain_case):
    from bitcoin_village.persistence.database import database_engine
    from bitcoin_village.persistence.repository import RowStore
    engine = database_engine(domain_case.path, readonly=True)
    try:
        with engine.connect() as connection:
            store = RowStore(connection, domain_case.run.run_id)
            for table, left_column, right_column, code in (
                ('evidence_references', 'target_source_id', 'evidence_source_id', 'evidence_cycle'),
                ('typed_causal_links', 'source_id', 'target_id', 'causal_cycle'),
            ):
                record = domain_case.rows[table][0]
                view = SourceView(domain_case.run, domain_case.principals, store)
                with pytest.raises(Phase05Error, match=code):
                    view._cycle(table, left_column, right_column, [],
                        getattr(record, right_column), getattr(record, left_column), code)
                with pytest.raises(Phase05Error, match=code):
                    view._cycle(table, left_column, right_column, [('a', 'b'), ('b', 'c')], 'c', 'a', code)
    finally:
        engine.dispose()


def test_causal_direction_same_time_and_committing_event_boundary(domain_case):
    case = domain_case
    event = event_of(case, 'synthetic_occurrence_recorded')
    first = event_of(case, 'run_initialized')
    assert first.timestamp.simulation_time_us == event.timestamp.simulation_time_us
    base = next(row for row in case.rows['typed_causal_links'] if row.created_by_event_id == event.event_id)
    edge = reidentify(s.TypedCausalLinkV1, s.TypedCausalLinkIdentityInputV1, base,
        source_id=first.event_id, target_id=event.event_id)
    memory_view(case).validate_causal(edge, event)
    for source, target in [(event.event_id, first.event_id), (first.event_id, first.event_id)]:
        reverse = reidentify(s.TypedCausalLinkV1, s.TypedCausalLinkIdentityInputV1, edge,
            source_id=source, target_id=target)
        with pytest.raises(Phase05Error, match='causal_order_invalid'):
            memory_view(case).validate_causal(reverse, event)
    future = reidentify(s.TypedCausalLinkV1, s.TypedCausalLinkIdentityInputV1, edge,
        target_id=event_of(case, 'recovery_verified').event_id)
    with pytest.raises(Phase05Error, match='source_future'):
        memory_view(case).validate_causal(future, event)
    for table, method in [('typed_causal_links', 'validate_causal'), ('typed_correlation_links', 'validate_correlation')]:
        events = {row.event_id: row for row in case.rows['events']}
        for record in case.rows[table]:
            getattr(memory_view(case), method)(record, events[record.created_by_event_id])


@pytest.mark.parametrize('fault', ['type', 'owner', 'run', 'creator', 'sequence', 'time', 'missing'])
@pytest.mark.parametrize('kind', ['causal', 'correlation'])
def test_link_rejection_matrix(domain_case, fault, kind):
    case = domain_case
    event = event_of(case, 'synthetic_claim_recorded')
    table = 'typed_' + kind + '_links'
    record = next(row for row in case.rows[table] if row.created_by_event_id == event.event_id)
    model, identity = (s.TypedCausalLinkV1, s.TypedCausalLinkIdentityInputV1) if kind == 'causal' else (s.TypedCorrelationLinkV1, s.TypedCorrelationLinkIdentityInputV1)
    changes = {
        'type': {'link_type': 'causes' if kind == 'causal' else 'same_command'},
        'owner': {'principal_id': next(p.principal_id for p in case.principals if p.principal_kind == 'engine')},
        'run': {'run_id': 'run_sha256:' + '00' * 32},
        'creator': {'created_by_event_id': event_of(case, 'run_initialized').event_id},
        'sequence': {'created_at_sequence': event.sequence + 1},
        'time': {'created_at_time_us': event.timestamp.simulation_time_us + 1},
        'missing': {('source_id' if kind == 'causal' else 'left_source_id'): 'observation_sha256:' + '00' * 32},
    }[fault]
    invalid = reidentify(model, identity, record, **changes)
    with pytest.raises(Phase05Error):
        getattr(memory_view(case), 'validate_' + kind)(invalid, event)


def test_correlation_unordered_pair_uniqueness_and_permitted_cycles(domain_case):
    case = domain_case
    event = event_of(case, 'synthetic_occurrence_recorded')
    base = next(row for row in case.rows['typed_correlation_links'] if row.created_by_event_id == event.event_id)
    ids = [row.source_id for row in case.rows['prehistory_sources']] + [event.event_id]
    view = memory_view(case)
    for a, b in [(0, 1), (1, 2), (2, 0)]:
        left, right = sorted((ids[a], ids[b]), key=lambda value: value.split(':')[1])
        edge = reidentify(s.TypedCorrelationLinkV1, s.TypedCorrelationLinkIdentityInputV1, base,
            left_source_id=left, right_source_id=right)
        view.validate_correlation(edge, event)  # A correlation triangle is allowed.
        with pytest.raises(Phase05Error, match='link_type_invalid'):
            view.validate_correlation(edge, event)
        for bad_left, bad_right in [(right, left), (left, left)]:
            with pytest.raises(Phase05Error, match='link_type_invalid'):
                reidentify(s.TypedCorrelationLinkV1, s.TypedCorrelationLinkIdentityInputV1, base,
                    left_source_id=bad_left, right_source_id=bad_right)


@pytest.mark.parametrize('event_type', tuple(EVENT_RULES))
def test_every_event_closed_schema_subject_class_draw_and_permission_contract(domain_case, event_type):
    from typing import get_args
    from pydantic import ValidationError
    case = domain_case
    event = next(row for row in case.rows['events'] if row.event_type == event_type)
    intent = next(intent for command in case.rows['commit_commands'] for intent in command.event_intents if intent.event_type == event_type)
    rule = EVENT_RULES[event_type]
    values = s.project(s.EventContentV1, event).model_dump()
    wrong_payload = next(row.payload for row in case.rows['events'] if row.event_type != event_type)
    draw = next(row for row in case.rows['events'] if row.random_draws).random_draws
    for changes in (
        {'payload': wrong_payload},
        {'subject_principal_ids': () if event.subject_principal_ids else (event.emitter_principal_id,)},
        {'semantic_class': 'claim_record' if event.semantic_class != 'claim_record' else 'objective_occurrence'},
        {'information_class': 'public' if event.information_class != 'public' else 'restricted_research'},
        {'random_draws': () if event.random_draws else draw},
        {'event_type': 'phase05.unregistered'},
    ):
        with pytest.raises((Phase05Error, ValidationError)):
            s.EventContentV1.model_validate({**values, **changes})
    for changes in (
        {'visibility_rule_id': next(row.visibility_rule_id for row in EVENT_RULES.values() if row.visibility_rule_id != rule.visibility_rule_id)},
        {'event_ordinal_within_command': intent.event_ordinal_within_command + 1},
    ):
        with pytest.raises(Phase05Error):
            s.RegisteredEventIntentV1.model_validate({**intent.model_dump(), **changes})
    view = memory_view(case)
    for kind, permissions, types, model, identity in (
        ('causal', rule.causal_link_types, get_args(s.CausalType), s.TypedCausalLinkV1, s.TypedCausalLinkIdentityInputV1),
        ('correlation', rule.correlation_link_types, get_args(s.CorrelationType), s.TypedCorrelationLinkV1, s.TypedCorrelationLinkIdentityInputV1),
    ):
        base = case.rows['typed_' + kind + '_links'][0]
        for link_type in types:
            row = reidentify(model, identity, base, run_id=event.run_id, principal_id=event.emitter_principal_id,
                created_by_event_id=event.event_id, created_at_sequence=event.sequence,
                created_at_time_us=event.timestamp.simulation_time_us, link_type=link_type)
            if link_type in permissions:
                view._link_common(row, event, permissions)
            else:
                with pytest.raises(Phase05Error, match='link_type_invalid'):
                    view._link_common(row, event, permissions)
    for role in set(get_args(s.EvidenceRole)) - set(rule.evidence_roles):
        base = case.rows['evidence_references'][0]
        if rule.emitter_kind == 'actor':
            base = next(row for row in case.rows['evidence_references'] if row.created_by_event_id == event.event_id)
            target, cited = base.target_source_id, base.evidence_source_id
        else:
            target, cited = event.event_id, case.rows['prehistory_sources'][0].source_id
        row = reidentify(s.EvidenceReferenceV1, s.EvidenceReferenceIdentityInputV1, base,
            principal_id=event.emitter_principal_id, target_source_id=target, evidence_source_id=cited,
            created_by_event_id=event.event_id, created_at_sequence=event.sequence,
            created_at_time_us=event.timestamp.simulation_time_us, evidence_role=role)
        with pytest.raises(Phase05Error, match='source_type_invalid'):
            memory_view(case).validate_evidence(row, event)
    with pytest.raises(Phase05Error, match='visibility_projection_invalid'):
        actor_projection(event, 'phase05.unregistered-projection-v1')


def test_closed_registries_reject_runtime_extension():
    from bitcoin_village.persistence.models import COMMAND_PAYLOAD_TYPES, EVENT_PAYLOAD_TYPES
    for registry in (COMMAND_PAYLOAD_TYPES, EVENT_PAYLOAD_TYPES, EVENT_RULES):
        with pytest.raises(TypeError):
            registry['phase05.unregistered'] = object()


def test_causal_reversed_time_and_foreign_principal_are_rejected(domain_case):
    case = domain_case
    created = event_of(case, 'recovery_verified')
    base = next(row for row in case.rows['typed_causal_links'] if row.created_by_event_id == created.event_id)
    earlier = event_of(case, 'run_initialized')
    later = event_of(case, 'visibility_granted')
    assert earlier.timestamp.simulation_time_us < later.timestamp.simulation_time_us
    row = reidentify(s.TypedCausalLinkV1, s.TypedCausalLinkIdentityInputV1, base,
        source_id=later.event_id, target_id=earlier.event_id)
    with pytest.raises(Phase05Error, match='causal_order_invalid'):
        memory_view(case).validate_causal(row, created)
    principal = next(p for p in case.principals if p.principal_kind == 'engine')
    foreign = principal.model_copy(update={'run_id': 'run_sha256:' + '00' * 32})
    view = SourceView(case.run, (foreign,), records=memory_view(case).records)
    with pytest.raises(Phase05Error, match='source_owner_mismatch'):
        view.visible(earlier.event_id, foreign.principal_id, sequence=created.sequence,
            time_us=created.timestamp.simulation_time_us)


def closed_fixture(writer):
    first,_=initialize_event(writer)
    batch,_,_=collect_all_principals(writer)
    writer.commit(batch)
    engine=next(p for p in writer.principals if p.principal_kind=='engine')
    actors={p.principal_ordinal:p for p in writer.principals if p.principal_kind=='actor'}
    clock=writer.freeze([(engine,'phase05.advance_clock.command-v1')])
    clock.invocations[0].submit(clock_payload(writer.checkpoint.state,delta_us=DAY_US,to_round=1,to_tick=1))
    writer.commit(clock)
    event=next(e for e in writer._verified_events.values() if e.event_type=='phase05.synthetic_occurrence_recorded')
    grant=writer.freeze([(engine,'phase05.grant_visibility.command-v1')])
    grant.invocations[0].submit(s.make(s.VisibilityGrantedPayloadV1,source_event_id=event.event_id,
        grantee_principal_id=actors[1].principal_id,projection_schema_id='phase05.synthetic-occurrence.actor-projection-v1',availability_mode='delayed_explicit_v1'))
    writer.commit(grant)
    recovery=writer.freeze([(engine,'phase05.record_recovery.command-v1')])
    head=writer.checkpoint.head
    recovery.invocations[0].submit(s.make(s.RecoveryVerifiedPayloadV1,recovery_kind='writer_restart_validation',
        recovered_through_sequence=head.last_sequence,recovered_event_hash=head.last_event_hash,
        repository_terminal_before=head.repository_terminal_sha256))
    writer.commit(recovery)
    writer.materialize()
    return first


def test_fixture_exercises_complete_closed_registry(isolated_root):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        closed_fixture(writer)
        audited=audit_repository(writer.store,run=run,live=live)
        rows=audited.inventory
        registry=closed_registries()
        events={e.event_id:e for e in rows['events']}
        principals={p.principal_id:p for p in writer.principals}
        sources={r.source_id:r for r in rows['immutable_sources']}
        assert {c.command_schema_id for c in rows['commit_commands']}=={r.command_schema_id for r in registry.command_schemas}
        assert {e.event_type for e in events.values()}=={r.event_type for r in registry.event_types}
        payloads={e.payload.schema_version for e in events.values()}|{c.command_payload.schema_version for c in rows['commit_commands']}
        assert payloads=={r.payload_schema_id for r in registry.payload_schemas}
        assert {o.projection_schema_id for o in rows['actor_observations']}=={r.projection_schema_id for r in registry.projection_schemas}
        assert {i.visibility_rule_id for c in rows['commit_commands'] for i in c.event_intents}=={r.visibility_rule_id for r in registry.visibility_rules}
        seen={(events[e.created_by_event_id].event_type,principals[e.principal_id].principal_kind,e.evidence_role,
               sources[e.target_source_id].source_type,sources[e.evidence_source_id].source_type) for e in rows['evidence_references']}
        expected={(e.event_type,e.principal_kind,e.evidence_role,e.target_source_type,e.evidence_source_type) for e in registry.evidence_role_rules}
        assert seen==expected
        assert {(events[l.created_by_event_id].event_type,l.link_type) for l in rows['typed_causal_links']}=={
            (event,row.link_type) for row in registry.causal_link_types for event in row.event_types}
        assert {(events[l.created_by_event_id].event_type,l.link_type) for l in rows['typed_correlation_links']}=={
            (event,row.link_type) for row in registry.correlation_link_types for event in row.event_types}
        assert writer.checkpoint.state.fixture_counter==1
        assert writer.checkpoint.state.day==1 and writer.checkpoint.state.recovery_count==1


def test_claims_delayed_grants_and_projection_reads_do_not_mutate(isolated_root):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        closed_fixture(writer)
        before=raw_inventory(writer)
        before_jsonl=writer.paths.jsonl.read_bytes()
        with ResearchProjections(run.run_id) as projections:
            events=projections.events().events
            projections.evidence()
            projections.manifest()
            prehistory=projections.prehistory().prehistory_sources
            assert all(p.behavioral is False for p in prehistory)
            recovery=next(e for e in events if e.event_type=='phase05.recovery_verified')
            occurrence=next(e for e in events if e.event_type=='phase05.synthetic_occurrence_recorded')
            actor_views={p.principal_ordinal:projections.bind_actor(p).read() for p in writer.principals if p.principal_kind=='actor'}
            for ordinal,view in actor_views.items():
                assert all(o.principal_id==view.principal_id for o in view.actor_observations)
                assert not any(o.source_event_id==recovery.event_id for o in view.actor_observations)
                private=[o for o in view.actor_observations if o.source_event_id==occurrence.event_id]
                if ordinal==0: assert private[0].observed_at_sequence==occurrence.sequence
                elif ordinal==1: assert private[0].observed_at_sequence>occurrence.sequence
                else: assert private==[]
                for observation in view.actor_observations:
                    if observation.source_semantic_class=='claim_record':
                        assert observation.projection.record_kind=='claim'
                        if type(observation.projection) is s.SyntheticClaimRecipientProjectionV1:
                            assert 'about_observation_id' not in type(observation.projection).model_fields
        assert raw_inventory(writer)==before
        assert writer.paths.jsonl.read_bytes()==before_jsonl


def test_source_type_ownership_temporal_checks_and_future_trace(isolated_root):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        closed_fixture(writer)
        view=SourceView(run,writer.principals,writer.store,records=writer._verified_sources)
        actors=sorted((p for p in writer.principals if p.principal_kind=='actor'),key=lambda p:p.principal_ordinal)
        observation=next(o for o in writer.store.all('actor_observations') if o.principal_id==actors[0].principal_id)
        at=dict(sequence=writer.checkpoint.head.last_sequence,time_us=writer.checkpoint.state.simulation_time_us)
        assert view.visible(observation.observation_id,actors[0].principal_id,**at).source_type=='observation'
        with pytest.raises(Phase05Error,match='source_owner_mismatch'):
            view.visible(observation.observation_id,actors[1].principal_id,**at)
        with pytest.raises(Phase05Error,match='source_type_invalid'):
            view.visible(observation.source_event_id,actors[0].principal_id,**at)
        with pytest.raises(Phase05Error,match='source_future'):
            view.visible(observation.observation_id,actors[0].principal_id,sequence=0,time_us=run.run_input.epoch_time_us)
        with pytest.raises(Phase05Error,match='source_not_found'):
            view.get('event_sha256:'+'00'*32)
        # The substrate can resolve a later structural locator to a recorded
        # evidence ID without adding a new Phase 5 permission or behavioral field.
        evidence=next(e for e in writer.store.all('evidence_references') if e.principal_id==actors[0].principal_id)
        own=view.get(evidence.target_source_id)
        assert own.source_type=='observation'
        locator=s.make(s.ExistingSourceLocatorV1,locator_kind='existing_source',source_id=evidence.evidence_reference_id)
        assert view.get(locator.source_id).underlying_record_id==evidence.evidence_reference_id
        assert view.get(observation.source_event_id).source_type=='event'


def test_different_grants_change_observation_identity(isolated_root):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        closed_fixture(writer)
        occurrence=next(e for e in writer._verified_events.values() if e.event_type=='phase05.synthetic_occurrence_recorded')
        later=next(e for e in writer._verified_events.values() if e.event_type=='phase05.visibility_granted')
        actor=later.payload.grantee_principal_id
        first,obs1=_grant(occurrence,later,actor,'phase05.synthetic-occurrence.actor-projection-v1','explicit_engine_rule')
        engine=next(p for p in writer.principals if p.principal_kind=='engine')
        repeated=writer.freeze([(engine,'phase05.grant_visibility.command-v1')])
        repeated.invocations[0].submit(later.payload)
        receipt=writer.commit(repeated)
        later=writer._event(receipt.first_sequence)
        second,obs2=_grant(occurrence,later,actor,'phase05.synthetic-occurrence.actor-projection-v1','explicit_engine_rule')
        assert first.grant_id!=second.grant_id and obs1.observation_id!=obs2.observation_id
        assert obs1.projection==obs2.projection
        with pytest.raises(Phase05Error):
            s.ActorObservationV1.model_validate({**obs2.model_dump(),'observation_id':obs1.observation_id})
