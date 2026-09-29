"""Isolated structural repository tests; these inputs are not live run evidence."""

import hashlib
from pathlib import Path
import yaml

import pytest

from bitcoin_village.domain import event_schemas as s
from bitcoin_village.config import load_scenario_config, scenario_config_hash
from bitcoin_village.engine import randomness as r
from bitcoin_village.engine.clock import PHASE3_EPOCH_US
from bitcoin_village.engine.writer import EngineWriter
from bitcoin_village.persistence import database
from bitcoin_village.persistence.canonical import canonical_json, content_hash, sha256
from bitcoin_village.persistence.migrations import HEAD, execution_provenance, manifest_hash, migration_manifest
from bitcoin_village.persistence.models import closed_registries, registry_hashes
from bitcoin_village.persistence.repository import audit_repository, logical_snapshot, logical_state_hash


def _fixture_values(matched=None,treatment=None):
    root=Path(__file__).resolve().parents[2]
    fixture=s.Phase05DeterministicFixtureV1.model_validate(yaml.safe_load(
        (root/'scenarios/events/phase05_deterministic_fixture_v1.yaml').read_bytes()))
    fixture=s.Phase05DeterministicFixtureV1.model_validate({**fixture.model_dump(),
        'matched_scenario':matched or fixture.matched_scenario,'treatment':treatment or fixture.treatment})
    configuration=load_scenario_config(root/'scenarios/profiles/research_v1.yaml')
    return fixture,configuration


def execution_inputs(run):
    fixture,configuration=_fixture_values(run.matched_scenario,run.treatment)
    return dict(fixture=fixture,configuration=configuration)


def test_run(*, block=0, condition=0, seed=None):
    # Labelled public synthetic unit-test material, never the live fixture seed.
    seed = bytearray(range(32)) if seed is None else seed
    commitment = r.seed_commitment(seed)
    matched = s.make(s.MatchedScenarioInputV1, block_ordinal=block,
        scenario=s.make(s.Phase05ExogenousScenarioV1, epoch_time_us=PHASE3_EPOCH_US,
            clock_policy_id='phase05-simulation-clock-v1', phase_id='phase05_fixture',
            phase_ordinal=5, actor_ordinals=tuple(range(15))))
    exo = s.make(s.ExogenousRandomnessContextV1, matched_scenario_id=r.matched_scenario_id(matched),
        master_seed_commitment=commitment, randomness_policy_id=r.POLICY)
    treatment = s.make(s.TreatmentIdentityInputV1, treatment_schema_id='phase05-synthetic-treatment-v1', condition_ordinal=condition)
    tx = s.make(s.TreatmentRandomnessContextV1, exogenous_randomness_context_id=r.exogenous_context_id(exo), treatment_id=r.treatment_id(treatment))
    fixture,base=_fixture_values(matched,treatment)
    config = s.make(s.Phase05ConfigurationInputV1, base_configuration_sha256='sha256:'+scenario_config_hash(base), treatment=treatment)
    command,event,projection = registry_hashes(closed_registries())
    p3,p4 = fixture.prehistory.phase3_source_sha256,fixture.prehistory.phase4_source_sha256
    source,lock,_=execution_provenance()
    inp = s.make(s.SimulationRunInputV1, scenario_schema_id='phase05-deterministic-fixture-v1',
        scenario_sha256=content_hash(fixture), configuration_sha256=content_hash(config),
        source_tree_sha256=source, dependency_lock_sha256=lock,
        phase3_prehistory_source_id=r.prehistory_source_id('phase3_bootstrap_checkpoint',p3),phase3_prehistory_source_sha256=p3,
        phase4_prehistory_source_id=r.prehistory_source_id('phase4_actor_wallet_adoption',p4),phase4_prehistory_source_sha256=p4,
        final_block_height=102,behavioral_measurement_start_height=103,epoch_time_us=PHASE3_EPOCH_US,
        clock_policy_id='phase05-simulation-clock-v1', randomness_policy_id=r.POLICY,
        matched_scenario_id=r.matched_scenario_id(matched), exogenous_randomness_context_id=r.exogenous_context_id(exo),
        treatment_id=r.treatment_id(treatment), canonicalization_policy_id='canonical_json_nfc_ascii_sorted_v1',
        event_registry_sha256=event, projection_registry_sha256=projection, command_registry_sha256=command,
        run_creation_migration_manifest_sha256=manifest_hash(migration_manifest()),
        run_creation_schema_revision=HEAD, master_seed_commitment=commitment)
    run = s.make(s.SimulationRunV1, run_id=r.run_id(inp), run_input=inp, run_input_sha256=content_hash(inp),
        matched_scenario=matched, exogenous_context=exo, treatment=treatment, configuration=config,
        treatment_context=tx,status='initialized')
    live = r.Randomness(seed, execution_id=run.run_id, matched=matched, exogenous=exo,
        treatment=treatment,treatment_context=tx)
    return run, live


test_run.__test__ = False


def initialize_event(writer):
    run = writer.run
    meta = writer.checkpoint.schema_meta
    batch = writer.freeze([(next(p for p in writer.principals if p.principal_kind=='engine'), 'phase05.initialize_run.command-v1')])
    batch.invocations[0].submit(s.make(s.RunInitializedPayloadV1,
        run_input_sha256=run.run_input_sha256,epoch_time_us=run.run_input.epoch_time_us,
        final_block_height=102,behavioral_measurement_start_height=103,
        run_creation_schema_revision=meta.run_creation_schema_revision,
        run_creation_migration_manifest_sha256=meta.run_creation_migration_manifest_sha256,
        current_schema_revision=meta.current_schema_revision,current_schema_manifest_sha256=meta.current_schema_manifest_sha256,
        prehistory_source_ids=(run.run_input.phase3_prehistory_source_id,run.run_input.phase4_prehistory_source_id)))
    return batch, writer.commit(batch)


def occurrence(writer, value=1):
    before = writer.checkpoint.state.fixture_counter
    batch = writer.freeze([(next(p for p in writer.principals if p.principal_kind=='engine'), 'phase05.record_occurrence_and_transition.command-v1')])
    batch.invocations[0].submit(s.make(s.SyntheticOccurrenceAndTransitionCommandPayloadV1,
        occurrence=s.make(s.SyntheticOccurrencePayloadV1,occurrence_code='fixture_signal_v1',public_value=value),
        transition=s.make(s.SyntheticStateTransitionPayloadV1,counter_id='fixture_counter',previous_value=before,delta=1,new_value=before+1)))
    return batch, writer.commit(batch)


@pytest.fixture
def isolated_root(tmp_path, monkeypatch):
    monkeypatch.setattr(database,'PROJECT_ROOT',tmp_path)
    return tmp_path


def test_initialization_commit_audit_and_reopen(isolated_root):
    run,live = test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        assert writer.checkpoint.head.last_sequence == 0
        assert len(writer.store.all('prehistory_sources')) == 2
        assert not writer.store.all('events')
        first,receipt = initialize_event(writer)
        assert receipt.first_sequence == receipt.last_sequence == 1
        second,_ = occurrence(writer)
        writer.materialize()
        audit = audit_repository(writer.store,run=run,live=live)
        assert audit.checkpoint == writer.checkpoint
        assert audit.counts.transitions == 3 and audit.counts.receipts == 2
        assert audit.counts.logical_hashes == 0 and audit.counts.coverage_passes == 1
        logical = logical_state_hash(logical_snapshot(audit))
        assert writer.commit(first) == receipt
        jsonl = writer.paths.jsonl.read_bytes()
        assert len(jsonl.splitlines()) == 3
    run,live = test_run()
    with EngineWriter(run,live,**execution_inputs(run)) as writer:
        audit = audit_repository(writer.store,run=run,live=None,
            trusted_terminal=writer.checkpoint.head.repository_terminal_sha256)
        assert logical_state_hash(logical_snapshot(audit)) == logical
        assert writer.paths.jsonl.read_bytes() == jsonl
        assert writer._commit_request(first._request) == receipt


def test_n_2n_real_work_counts_without_history_hashing(isolated_root,monkeypatch,record_property):
    from dataclasses import asdict
    import json
    import bitcoin_village.persistence.repository as repository
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        base=audit_repository(writer.store,run=run).counts
        writer._connection.rollback()
        original_all=writer.store.all
        def forbidden(*args,**kwargs):
            raise AssertionError('full history enumeration/hash on ordinary commit path')
        monkeypatch.setattr(repository,'logical_snapshot',forbidden)
        counts={}
        work={}
        for n in range(1,7):
            monkeypatch.setattr(writer.store,'all',forbidden)
            occurrence(writer,value=5)
            assert writer.last_commit_work['historical_rows_serialized']==0
            assert writer.last_commit_work['full_logical_hashes']==0
            assert writer.last_commit_work['sha_calls']>0
            if n in (3,6):
                work[n]=dict(writer.last_commit_work)
                monkeypatch.setattr(writer.store,'all',original_all)
                counts[n]=audit_repository(writer.store,run=run).counts
                writer._connection.rollback()
        assert counts[6].rows-base.rows==2*(counts[3].rows-base.rows)
        assert counts[6].transitions-base.transitions==2*(counts[3].transitions-base.transitions)
        assert counts[6].reference_edges-base.reference_edges==2*(counts[3].reference_edges-base.reference_edges)
        assert counts[6].receipts-base.receipts==2*(counts[3].receipts-base.receipts)
        for key in ('row_bytes','transition_bytes','sha_bytes','sha_calls'):
            ratio=(getattr(counts[6],key)-getattr(base,key))/(getattr(counts[3],key)-getattr(base,key))
            assert 1.9<=ratio<=2.1,(key,ratio)
        for value in counts.values():
            assert value.coverage_passes==1 and value.logical_hashes==0 and value.hash_cache_hits>0
        assert work[6]['new_rows']==work[3]['new_rows']
        assert work[6]['sha_calls']==work[3]['sha_calls']
        assert .98<work[6]['sha_bytes']/work[3]['sha_bytes']<1.02
        record_property('operation_counts',json.dumps({'baseline':asdict(base),
            'n':3,'2n':6,'audits':{n:asdict(value) for n,value in counts.items()},
            'commits':work},sort_keys=True))


@pytest.mark.parametrize('change',['fixture_value','treatment','matched_scenario','prehistory','configuration'])
def test_initialization_requires_matching_complete_input_artifacts(isolated_root,change):
    from bitcoin_village.persistence.canonical import Phase05Error
    run,live=test_run()
    inputs=execution_inputs(run)
    fixture=inputs['fixture']
    if change=='fixture_value':
        inputs['fixture']=s.Phase05DeterministicFixtureV1.model_validate({**fixture.model_dump(),'claim_value':fixture.claim_value+1})
    elif change=='treatment':
        value=s.TreatmentIdentityInputV1.model_validate({**fixture.treatment.model_dump(),'condition_ordinal':1})
        inputs['fixture']=s.Phase05DeterministicFixtureV1.model_validate({**fixture.model_dump(),'treatment':value})
    elif change=='matched_scenario':
        value=s.MatchedScenarioInputV1.model_validate({**fixture.matched_scenario.model_dump(),'block_ordinal':1})
        inputs['fixture']=s.Phase05DeterministicFixtureV1.model_validate({**fixture.model_dump(),'matched_scenario':value})
    elif change=='prehistory':
        value=s.Phase05PrehistoryFixtureV1.model_validate({**fixture.prehistory.model_dump(),'phase4_source_sha256':'sha256:'+'aa'*32})
        inputs['fixture']=s.Phase05DeterministicFixtureV1.model_validate({**fixture.model_dump(),'prehistory':value})
    else:
        model=type(inputs['configuration'])
        inputs['configuration']=model.model_validate({**inputs['configuration'].model_dump(),'scenario_id':'another_profile'})
    with pytest.raises(Phase05Error,match='experimental_context_invalid'):
        EngineWriter(run,live,**inputs,create=True)
    assert live._closed and not any(live._seed)
    assert not (isolated_root/'runs').exists()


@pytest.mark.parametrize('change',['seed','block','treatment','principal_collision','source','dependency'])
def test_initialization_rejects_identity_substitution_before_any_storage(isolated_root,monkeypatch,change):
    from bitcoin_village.persistence.canonical import Phase05Error
    run,live=test_run()
    inputs=execution_inputs(run)
    if change in ('seed','block','treatment'):
        live.close()
        other,owner=test_run(block=int(change=='block'),condition=int(change=='treatment'),
            seed=bytearray(range(1,33)) if change=='seed' else None)
        owner.close()
        # Force the original execution ID while deriving keys from a different
        # internally consistent context. Principal mapping alone cannot detect it.
        live=r.Randomness(bytearray(range(1,33)) if change=='seed' else bytearray(range(32)),
            execution_id=run.run_id,matched=other.matched_scenario,exogenous=other.exogenous_context,
            treatment=other.treatment,treatment_context=other.treatment_context)
    elif change=='principal_collision':
        principal=live.principal('engine',0)
        def colliding(owner,kind,ordinal):
            return s.make(s.PrincipalV1,run_id=run.run_id,principal_id=principal.principal_id,
                principal_kind=kind,principal_ordinal=ordinal)
        monkeypatch.setattr(r.Randomness,'principal',colliding)
    else:
        live.close()
        field='source_tree_sha256' if change=='source' else 'dependency_lock_sha256'
        inp=s.SimulationRunInputV1.model_validate({**run.run_input.model_dump(),field:'sha256:'+'ab'*32})
        run=s.SimulationRunV1.model_validate({**run.model_dump(),'run_id':r.run_id(inp),
            'run_input':inp,'run_input_sha256':content_hash(inp)})
        live=r.Randomness(bytearray(range(32)),execution_id=run.run_id,matched=run.matched_scenario,
            exogenous=run.exogenous_context,treatment=run.treatment,treatment_context=run.treatment_context)
    with pytest.raises(Phase05Error): EngineWriter(run,live,**inputs,create=True)
    assert live._closed and not any(live._seed)
    assert not (isolated_root/'runs').exists()
