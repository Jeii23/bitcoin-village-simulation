"""A–E scheduling, atomic rollback, and one-writer tests."""

from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import multiprocessing
from pathlib import Path
import sys
import subprocess

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'unit'))
from test_phase05_repository import test_run, execution_inputs, isolated_root, initialize_event, occurrence

from bitcoin_village.domain import event_schemas as s
from bitcoin_village.engine.writer import EngineWriter, build_commit
from bitcoin_village.persistence import database
from bitcoin_village.persistence.canonical import Phase05Error, canonical_json
from bitcoin_village.persistence.models import TABLES, PRIMARY_KEYS
from bitcoin_village.persistence.repository import SourceView, commit_records, ResearchProjections


def _payload_transport(raw):
    """A separate producer process returns only payload bytes."""
    return raw


def raw_inventory(writer):
    result={name:tuple(writer._connection.exec_driver_sql('SELECT * FROM '+name+' ORDER BY '+','.join(PRIMARY_KEYS[name]))) for name in TABLES}
    writer._connection.rollback()
    return result


def collect_all_principals(writer,*,changed_actor=None,arrival='forward',two_claims=False,actors=15):
    observations={row.principal_id:row.observation_id for row in writer.store.all('actor_observations')}
    writer._connection.rollback()
    principals=sorted(writer.principals,key=lambda p:(p.principal_kind=='actor',p.principal_ordinal))
    principals=[p for p in principals if p.principal_kind=='engine' or p.principal_ordinal<actors]
    commands=[]
    for principal in principals:
        schema='phase05.record_claim.command-v1' if principal.principal_kind=='actor' else 'phase05.record_occurrence_and_transition.command-v1'
        commands.append((principal,schema))
        if two_claims and principal.principal_kind=='actor': commands.append((principal,schema))
    frozen=writer.freeze(commands)
    payloads=[]
    for port in frozen.invocations:
        principal=next(p for p in principals if p.principal_id==port._slot.producer_principal_id)
        if principal.principal_kind=='actor':
            value=17+port._slot.command_local_ordinal
            if principal.principal_ordinal==changed_actor: value=18-port._slot.command_local_ordinal
            payload=s.make(s.SyntheticClaimPayloadV1,claim_code='fixture_claim_v1',claimed_value=value,
                about_observation_id=observations[principal.principal_id])
        else:
            before=writer.checkpoint.state.fixture_counter
            payload=s.make(s.SyntheticOccurrenceAndTransitionCommandPayloadV1,
                occurrence=s.make(s.SyntheticOccurrencePayloadV1,occurrence_code='fixture_signal_v1',public_value=23),
                transition=s.make(s.SyntheticStateTransitionPayloadV1,counter_id='fixture_counter',previous_value=before,delta=1,new_value=before+1))
        payloads.append(payload)
    indices=list(range(len(payloads)))
    if arrival=='reverse': indices.reverse()
    elif arrival=='shuffle': indices=indices[::2]+indices[1::2]
    if arrival=='thread':
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures=[pool.submit(frozen.invocations[i].submit,payloads[i]) for i in reversed(indices)]
            for future in futures: future.result()
    elif arrival=='process':
        with ProcessPoolExecutor(max_workers=2,mp_context=multiprocessing.get_context('spawn')) as pool:
            futures={pool.submit(_payload_transport,canonical_json(payloads[i])):i for i in reversed(indices)}
            for future in as_completed(futures):
                i=futures[future]
                payload=type(payloads[i]).model_validate_json(future.result())
                frozen.invocations[i].submit(payload)
    else:
        for i in indices: frozen.invocations[i].submit(payloads[i])
    request=writer.collect(frozen)
    semantic={p.principal_id:(p.principal_kind,p.principal_ordinal) for p in principals}
    order=tuple((semantic[c.producer_principal_id],c.command_local_ordinal) for c in request.ordered_commands)
    return frozen,request,order


@pytest.mark.parametrize('arrival',['forward','reverse','shuffle','thread','process'])
def test_d_arrival_preserves_every_authoritative_byte(tmp_path,monkeypatch,arrival):
    results=[]
    for label,mode in (('baseline','forward'),('permuted',arrival)):
        root=tmp_path/label
        root.mkdir()
        monkeypatch.setattr(database,'PROJECT_ROOT',root)
        run,live=test_run()
        with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
            initialize_event(writer)
            frozen,request,order=collect_all_principals(writer,arrival=mode)
            receipt=writer.commit(frozen)
            writer.materialize()
            results.append((canonical_json(request),canonical_json(receipt),writer.paths.jsonl.read_bytes(),order))
    assert results[0]==results[1]


def test_a_b_c_payload_independence_preserves_all_principal_ranks(tmp_path,monkeypatch):
    results=[]
    for label,changed in (('baseline',None),('changed',7)):
        root=tmp_path/label
        root.mkdir()
        monkeypatch.setattr(database,'PROJECT_ROOT',root)
        run,live=test_run()
        with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
            initialize_event(writer)
            frozen,request,order=collect_all_principals(writer,changed_actor=changed,two_claims=True)
            results.append((frozen.schedule,request,order))
    assert results[0][0]==results[1][0]
    assert results[0][2]==results[1][2]
    assert results[0][1].commit_request_id!=results[1][1].commit_request_id
    changed_id=next(r.principal_id for r in results[0][0].seeded_principal_ranks if r.draw.coordinates.entity_kind=='actor' and r.draw.coordinates.entity_ordinal==7)
    before=[c.command_payload_sha256 for c in results[0][1].ordered_commands if c.producer_principal_id==changed_id]
    after=[c.command_payload_sha256 for c in results[1][1].ordered_commands if c.producer_principal_id==changed_id]
    assert before==list(reversed(after)) and before[0]!=before[1]
    for request in (results[0][1],results[1][1]):
        for principal in {c.producer_principal_id for c in request.ordered_commands}:
            commands=[c for c in request.ordered_commands if c.producer_principal_id==principal]
            assert [c.command_local_ordinal for c in commands]==list(range(len(commands)))


def test_e_seed_sensitivity_keeps_semantic_slots(tmp_path,monkeypatch):
    results=[]
    for index in range(2):
        root=tmp_path/str(index)
        root.mkdir()
        monkeypatch.setattr(database,'PROJECT_ROOT',root)
        run,live=test_run(seed=bytearray(range(index,index+32)))  # Public synthetic unit inputs.
        with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
            initialize_event(writer)
            frozen,request,order=collect_all_principals(writer)
            ranks={(r.draw.coordinates.entity_kind,r.draw.coordinates.entity_ordinal):r.rank_output_hex for r in frozen.schedule.seeded_principal_ranks}
            results.append((ranks,order))
    assert set(results[0][0])==set(results[1][0])
    assert results[0][0]!=results[1][0]
    assert sorted(results[0][1])==sorted(results[1][1])


def test_every_atomic_write_step_rolls_back(isolated_root,record_property):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        frozen,request,_=collect_all_principals(writer,actors=1)
        before=raw_inventory(writer)
        view=SourceView(run,writer.principals,writer.store,records=writer._verified_sources)
        delta,transition,_,_=build_commit(request,writer.checkpoint,run,writer.principals,view,writer._event,live=live)
        steps=len(tuple(commit_records(delta,transition)))+3
        writer._connection.rollback()
        for step in range(1,steps+1):
            writer.store.fail_after=step
            with pytest.raises(Phase05Error): writer.commit(frozen)
            assert raw_inventory(writer)==before
            assert writer.checkpoint.head.last_sequence==1
        writer.store.fail_after=None
        receipt=writer.commit(frozen)
        assert receipt.first_sequence==2 and receipt.last_sequence==4
        assert writer.store.write_steps==steps
        record_property('atomic_failure_stages',steps)
        record_property('atomic_record_tables',','.join(sorted({table for table,_ in commit_records(delta,transition)})))


def test_missing_duplicate_conflicting_late_and_overtaking(isolated_root):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        actor=next(p for p in writer.principals if p.principal_kind=='actor')
        observation=next(o for o in writer.store.all('actor_observations') if o.principal_id==actor.principal_id)
        writer._connection.rollback()
        first=writer.freeze([(actor,'phase05.record_claim.command-v1')])
        second=writer.freeze([(actor,'phase05.record_claim.command-v1')])
        payload=s.make(s.SyntheticClaimPayloadV1,claim_code='fixture_claim_v1',claimed_value=1,about_observation_id=observation.observation_id)
        before=raw_inventory(writer)
        with pytest.raises(Phase05Error,match='commit_batch_incomplete'): writer.commit(first)
        first.invocations[0].submit(payload)
        with pytest.raises(Phase05Error,match='commit_command_duplicate'): first.invocations[0].submit(payload)
        with pytest.raises(Phase05Error,match='commit_batch_conflicting'):
            first.invocations[0].submit(s.make(s.SyntheticClaimPayloadV1,claim_code='fixture_claim_v1',claimed_value=2,about_observation_id=observation.observation_id))
        second.invocations[0].submit(payload)
        with pytest.raises(Phase05Error,match='commit_order_invalid'): writer.commit(second)
        assert raw_inventory(writer)==before
        writer.commit(first)
        with pytest.raises(Phase05Error,match='commit_command_late'): first.invocations[0].submit(payload)
        writer.commit(second)


def test_one_writer_other_process_and_readers(isolated_root):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        code="""import sys
from pathlib import Path
sys.path.insert(0,'src')
sys.path.insert(0,'tests/unit')
from test_phase05_repository import test_run, execution_inputs
from bitcoin_village.persistence import database
from bitcoin_village.engine.writer import EngineWriter
from bitcoin_village.persistence.canonical import Phase05Error
database.PROJECT_ROOT=Path(sys.argv[1])
run,live=test_run()
try:
    EngineWriter(run,live,**execution_inputs(run))
except Phase05Error as error:
    print(error.code)
    assert live._closed and not any(live._seed)
else:
    raise SystemExit(1)
"""
        child=subprocess.run([sys.executable,'-c',code,str(isolated_root)],capture_output=True,text=True,check=True)
        assert child.stdout.strip()=='writer_already_active' and child.stderr==''
        with ResearchProjections(run.run_id) as projections:
            assert len(projections.events().events)==1
            with pytest.raises(Exception): projections._connection.exec_driver_sql('DELETE FROM events')
            from sqlalchemy.exc import DatabaseError
            assert projections._connection.exec_driver_sql('PRAGMA query_only').scalar_one()==1
            with pytest.raises(DatabaseError):
                projections._connection.exec_driver_sql('UPDATE event_outbox SET attempt_count=attempt_count+1')


def test_r6_frozen_scheduler_uses_semantic_ties_across_treatments(tmp_path,monkeypatch):
    from bitcoin_village.engine import randomness as r
    original=r.Randomness.exogenous
    results=[]
    for condition in (0,1):
        root=tmp_path/str(condition)
        root.mkdir()
        monkeypatch.setattr(database,'PROJECT_ROOT',root)
        run,live=test_run(condition=condition)
        with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
            initialize_event(writer)
            def tied(owner,coordinates):
                actual=original(owner,coordinates)
                return s.DeterministicRandomDrawV1.model_validate({**actual.model_dump(),'output_hex':'0'*64})
            with monkeypatch.context() as patch:
                patch.setattr(r.Randomness,'exogenous',tied)
                frozen,request,order=collect_all_principals(writer,two_claims=True,arrival='reverse')
                assert {rank.rank_output_hex for rank in frozen.schedule.seeded_principal_ranks}=={'0'*64}
                results.append((frozen.schedule,request,order))
    assert results[0][2]==results[1][2]==tuple((slot,ordinal) for slot in r.SEMANTIC_SLOTS
        for ordinal in range(1 if slot[0]=='engine' else 2))
    assert results[0][0].schedule_id!=results[1][0].schedule_id
    assert {c.command_id for c in results[0][1].ordered_commands}.isdisjoint(c.command_id for c in results[1][1].ordered_commands)


def test_payload_port_rejects_every_authority_field_before_collection(isolated_root):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        actor=next(p for p in writer.principals if p.principal_kind=='actor')
        observation=next(o for o in writer.store.all('actor_observations') if o.principal_id==actor.principal_id)
        writer._connection.rollback()
        frozen=writer.freeze([(actor,'phase05.record_claim.command-v1')])
        payload=s.make(s.SyntheticClaimPayloadV1,claim_code='fixture_claim_v1',claimed_value=1,about_observation_id=observation.observation_id)
        before=raw_inventory(writer)
        for field in ('event_id','observation_id','actor_observation_id','schedule_slot','receipt_id',
            'schedule_id','batch_id','command_id','commit_request_id','expected_command_set_sha256',
            'rank','command_local_ordinal','event_ordinal_within_command','insertion_ordinal','sequence',
            'emitter_principal_id','subject_principal_ids','coordinates','command_schema_id','idempotency_key'):
            with pytest.raises(Phase05Error):
                frozen.invocations[0].submit({**payload.model_dump(),field:0})
            assert frozen.invocations[0]._payload is None
            assert not writer._connection.in_transaction()
        with pytest.raises(Phase05Error): writer.collect(type(frozen)(frozen.schedule,frozen.invocations,object()))
        assert raw_inventory(writer)==before
        frozen.invocations[0].submit(payload)
        assert writer.commit(frozen).first_sequence==2


def test_same_coordinate_conflicting_rank_output_is_rejected(isolated_root):
    from bitcoin_village.engine.writer import validate_schedule
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        frozen,_,_=collect_all_principals(writer)
        value=frozen.schedule.model_dump()
        rank=value['seeded_principal_ranks'][0]
        output=rank['rank_output_hex']
        changed=('0' if output[0]!='0' else '1')+output[1:]
        rank['rank_output_hex']=rank['draw']['output_hex']=changed
        # Schedule identity intentionally excludes its ranks. A well-formed
        # contradictory draw still cannot replace the live same-coordinate draw.
        forged=s.OrderingScheduleV1.model_validate(value)
        before=raw_inventory(writer)
        with pytest.raises(Phase05Error,match='randomness_draw_conflict'):
            validate_schedule(forged,run,writer.principals,live)
        assert raw_inventory(writer)==before


def test_b_semantic_retry_returns_original_receipt_without_handlers_or_inserts(isolated_root, monkeypatch):
    import bitcoin_village.engine.writer as engine_module
    run, live = test_run()
    with EngineWriter(run, live, **execution_inputs(run), create=True) as writer:
        first, receipt = initialize_event(writer)
        assert writer.commit(first) == receipt
        occurrence(writer)
        before = raw_inventory(writer)
        checkpoint = writer.checkpoint
        request = writer.collect(first)
        original_bytes = canonical_json(receipt)
        def forbidden(*args, **kwargs):
            pytest.fail('An exact retry must not run a handler or insert rows')
        with monkeypatch.context() as patch:
            patch.setattr(engine_module, 'command_handler', forbidden)
            patch.setattr(writer.store, 'insert', forbidden)
            assert canonical_json(writer.commit(first)) == original_bytes
        assert writer.checkpoint == checkpoint and raw_inventory(writer) == before
    run, live = test_run()
    with EngineWriter(run, live, **execution_inputs(run)) as writer:
        before = raw_inventory(writer)
        checkpoint = writer.checkpoint
        with monkeypatch.context() as patch:
            patch.setattr(engine_module, 'command_handler', forbidden)
            patch.setattr(writer.store, 'insert', forbidden)
            assert canonical_json(writer._commit_request(request)) == original_bytes
        assert writer.checkpoint == checkpoint and raw_inventory(writer) == before


def test_b_valid_changed_payload_for_committed_schedule_is_domain_conflict(isolated_root, monkeypatch):
    from bitcoin_village.engine.writer import prepare_request
    from bitcoin_village.persistence.canonical import content_hash, content_identifier, domain_bytes, sha256
    run, live = test_run()
    with EngineWriter(run, live, **execution_inputs(run), create=True) as writer:
        initialize_event(writer)
        checkpoint = writer.checkpoint
        prior = writer._event(1)
        batch, request, _ = collect_all_principals(writer, actors=1)
        writer.commit(batch)
        expected = list(request.batch.expected_commands)
        position = next(i for i, row in enumerate(expected) if row.command_schema_id == 'phase05.record_claim.command-v1')
        command = expected[position]
        payload = s.SyntheticClaimPayloadV1.model_validate({**command.command_payload.model_dump(), 'claimed_value': 42})
        expected[position] = s.ExpectedCommandV1.model_validate({**command.model_dump(),
            'command_payload': payload, 'command_payload_sha256': content_hash(payload)})
        identity = s.CommitBatchIdentityInputV1.model_validate({
            **s.project(s.CommitBatchIdentityInputV1, request.batch).model_dump(),
            'expected_commands': tuple(expected),
            'expected_command_set_sha256': sha256(domain_bytes('bvs-phase05-expected-command-set-v1') + canonical_json([row.model_dump(mode='json') for row in expected])),
        })
        changed_batch = s.CommitBatchV1.model_validate({**identity.model_dump(),
            'batch_id': content_identifier('batch_sha256:', 'bvs-phase05-commit-batch-id-v1', identity)})
        changed = prepare_request(changed_batch, checkpoint, run, writer.principals,
            s.make(s.ExistingSourceLocatorV1, locator_kind='existing_source', source_id=prior.event_id), live=live)
        assert changed.commit_request_id != request.commit_request_id
        assert changed.batch.ordering_schedule == request.batch.ordering_schedule
        before = raw_inventory(writer)
        def forbidden(*args, **kwargs):
            pytest.fail('Conflicting schedule reuse must fail before database insertion')
        monkeypatch.setattr(writer.store, 'insert', forbidden)
        with pytest.raises(Phase05Error, match='idempotency_conflict'):
            writer._commit_request(changed)
        # Reusing the original identifier for changed content is also a conflict.
        forged = changed.model_copy(update={'commit_request_id': request.commit_request_id})
        with pytest.raises(Phase05Error, match='idempotency_conflict'):
            writer._commit_request(forged)
        assert raw_inventory(writer) == before


@pytest.mark.parametrize('fault', ['missing_observation', 'impossible_transition'])
def test_b_rejected_decision_retained_without_silent_repair(isolated_root, fault):
    run, live = test_run()
    with EngineWriter(run, live, **execution_inputs(run), create=True) as writer:
        initialize_event(writer)
        if fault == 'missing_observation':
            principal = next(p for p in writer.principals if p.principal_kind == 'actor')
            schema = 'phase05.record_claim.command-v1'
            payload = s.make(s.SyntheticClaimPayloadV1, claim_code='fixture_claim_v1', claimed_value=17,
                about_observation_id='observation_sha256:' + '00' * 32)
            code = 'source_not_found'
        else:
            principal = next(p for p in writer.principals if p.principal_kind == 'engine')
            schema = 'phase05.record_occurrence_and_transition.command-v1'
            payload = s.make(s.SyntheticOccurrenceAndTransitionCommandPayloadV1,
                occurrence=s.make(s.SyntheticOccurrencePayloadV1, occurrence_code='fixture_signal_v1', public_value=3),
                transition=s.make(s.SyntheticStateTransitionPayloadV1, counter_id='fixture_counter', previous_value=7, delta=1, new_value=8))
            code = 'repository_invalid'
        batch = writer.freeze([(principal, schema)])
        batch.invocations[0].submit(payload)
        before = raw_inventory(writer)
        for _ in range(2):
            with pytest.raises(Phase05Error, match=code):
                writer.commit(batch)
            assert batch.invocations[0]._payload == payload
            assert writer._queue[0] is batch
            assert raw_inventory(writer) == before


def test_b_actor_engine_authority_and_secret_safe_submission(isolated_root, monkeypatch):
    from bitcoin_village.persistence.models import COMMAND_PAYLOAD_TYPES
    run, live = test_run()
    with EngineWriter(run, live, **execution_inputs(run), create=True) as writer:
        initialize_event(writer)
        actor = next(p for p in writer.principals if p.principal_kind == 'actor')
        engine = next(p for p in writer.principals if p.principal_kind == 'engine')
        for schema in COMMAND_PAYLOAD_TYPES:
            principal = engine if schema == 'phase05.record_claim.command-v1' else actor
            with pytest.raises(Phase05Error, match='source_owner_mismatch'):
                writer.freeze([(principal, schema)])
        batch = writer.freeze([(actor, 'phase05.record_claim.command-v1')])
        before = raw_inventory(writer)
        # Public synthetic test seed only; the live operator seed is never inspected.
        for payload, code in [({'schema_version': 'unregistered-v1'}, 'command_schema_invalid'),
            ({'seed': bytes(range(32)).hex()}, 'secret_material_forbidden'),
            ({'rpc_password': 'synthetic-forbidden-marker'}, 'secret_material_forbidden')]:
            with pytest.raises(Phase05Error) as error:
                batch.invocations[0].submit(payload)
            assert str(error.value) == code
            assert batch.invocations[0]._payload is None
        def external_failure(*args, **kwargs):
            raise RuntimeError('synthetic-external-error-marker')
        with monkeypatch.context() as patch:
            patch.setattr(type(live), 'assert_safe', external_failure)
            with pytest.raises(Phase05Error) as error:
                batch.invocations[0].submit({})
            assert str(error.value) == 'command_schema_invalid'
            assert error.value.__suppress_context__ is True
        assert raw_inventory(writer) == before


def test_b_mixed_schema_payload_mutations_preserve_committed_semantic_order(tmp_path, monkeypatch):
    from bitcoin_village.engine.clock import clock_payload, DAY_US
    results = []
    for ordinal, (value, delta, arrival) in enumerate(((3, 1, (0, 1)), (42, 2, (1, 0)), (7, 3, (1, 0)))):
        root = tmp_path / str(ordinal)
        root.mkdir()
        monkeypatch.setattr(database, 'PROJECT_ROOT', root)
        run, live = test_run()
        with EngineWriter(run, live, **execution_inputs(run), create=True) as writer:
            initialize_event(writer)
            engine = next(p for p in writer.principals if p.principal_kind == 'engine')
            schemas = ('phase05.record_occurrence_and_transition.command-v1', 'phase05.advance_clock.command-v1')
            assert list(schemas) != sorted(schemas)
            frozen = writer.freeze([(engine, schema) for schema in schemas])
            payloads = (
                s.make(s.SyntheticOccurrenceAndTransitionCommandPayloadV1,
                    occurrence=s.make(s.SyntheticOccurrencePayloadV1, occurrence_code='fixture_signal_v1', public_value=value),
                    transition=s.make(s.SyntheticStateTransitionPayloadV1, counter_id='fixture_counter', previous_value=0, delta=delta, new_value=delta)),
                clock_payload(writer.checkpoint.state, delta_us=DAY_US, to_round=1, to_tick=1),
            )
            for index in arrival:
                frozen.invocations[index].submit(payloads[index])
            request = writer.collect(frozen)
            receipt = writer.commit(frozen)
            assert [command.command_schema_id for command in request.ordered_commands] == list(schemas)
            events = [writer._event(sequence) for sequence in range(receipt.first_sequence, receipt.last_sequence + 1)]
            assert [event.event_type for event in events] == ['phase05.synthetic_occurrence_recorded', 'phase05.synthetic_state_transitioned', 'phase05.clock_advanced']
            assert [event.sequence for event in events] == [2, 3, 4]
            assert [event.timestamp.insertion_ordinal for event in events] == [0, 1, 2]
            assert writer.checkpoint.state.fixture_counter == delta and writer.checkpoint.state.day == 1
            results.append((frozen.schedule, request.commit_request_id))
    assert results[0][0] == results[1][0] == results[2][0]
    assert len({row[1] for row in results}) == 3
