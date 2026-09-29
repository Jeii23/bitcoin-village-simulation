"""R1–R7 with real fixture/configuration/source artifacts and approved prehistory.

The external input is the sanitized verification retained by the approved Phase
4 gate. No Phase 4 database, capability bundle, or wallet is opened by this test.
"""

import json
import os
from pathlib import Path
import sys

import pytest
import yaml

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests'/'unit'))
from test_phase05_repository import occurrence
from test_phase05_visibility_evidence import closed_fixture

from bitcoin_village.config import load_scenario_config, scenario_config_hash
from bitcoin_village.domain import event_schemas as s
from bitcoin_village.engine import randomness as r
from bitcoin_village.engine.writer import EngineWriter
from bitcoin_village.engine.replay import replay_snapshot
from bitcoin_village.persistence import database
from bitcoin_village.persistence.canonical import Phase05Error, canonical_json, clear, content_hash, sha256
from bitcoin_village.persistence.migrations import HEAD, execution_provenance, migration_manifest, manifest_hash, migrate_repository
from bitcoin_village.persistence.models import closed_registries, registry_hashes
from bitcoin_village.persistence.repository import audit_repository, logical_snapshot
from bitcoin_village.persistence.snapshot import create_snapshot


class _OperatorSeed:
    """Test operator's bounded seed owner; no public-vector seed is used here."""
    def __init__(self):
        supplied=bytearray(32)
        fd=os.memfd_create('phase05-operator-input',os.MFD_CLOEXEC)
        try:
            with open('/dev/urandom','rb',buffering=0) as source:
                if source.readinto(supplied)!=32: raise RuntimeError('operator_input_unavailable')
            os.fchmod(fd,0o600)
            if os.write(fd,supplied)!=32: raise RuntimeError('operator_input_unavailable')
            os.lseek(fd,0,os.SEEK_SET)
            self._buffer=r.read_seed(fd)
        finally:
            clear(supplied)
            os.close(fd)

    def __repr__(self): return '_OperatorSeed([redacted])'
    def copy(self): return bytearray(self._buffer)
    def close(self): clear(self._buffer)


def fixture_input(block,condition):
    path=ROOT/'scenarios/events/phase05_deterministic_fixture_v1.yaml'
    raw=path.read_bytes()
    assert len(raw)<65536
    fixture=s.Phase05DeterministicFixtureV1.model_validate(yaml.safe_load(raw))
    matched=s.MatchedScenarioInputV1.model_validate({**fixture.matched_scenario.model_dump(),'block_ordinal':block})
    treatment=s.TreatmentIdentityInputV1.model_validate({**fixture.treatment.model_dump(),'condition_ordinal':condition})
    return s.Phase05DeterministicFixtureV1.model_validate({**fixture.model_dump(),'matched_scenario':matched,'treatment':treatment})


def verified_prehistory(fixture):
    path=ROOT/'.tools/phase-04/state/verify-bvs-p4-test-e2e-33c0d9-a.json'
    if not path.is_file():
        pytest.fail('approved_phase04_sanitized_verification_artifact_unavailable')
    raw=path.read_bytes()
    assert len(raw)<65536
    assert sha256(raw)==fixture.prehistory.verification_artifact_sha256
    verified=json.loads(raw)
    assert verified['checkpoint']['manifest_hash']==fixture.prehistory.phase3_source_sha256
    assert verified['adoption']['manifest_hash']==fixture.prehistory.phase4_source_sha256
    assert verified['checkpoint']['final_height']==verified['adoption']['final_height']==102
    assert verified['checkpoint']['behavioral_measurement_start_height']==103
    assert verified['checkpoint']['validity_status']==verified['adoption']['status']=='verified'
    assert verified['chain_unchanged'] is True
    assert verified['adoption']['chain_unchanged'] is True
    assert verified['mempool_size']==0
    # The matching pair must also be the pair accepted in committed Phase 4 evidence.
    accepted=(ROOT/'docs/evidence/phase-04.md').read_text()
    assert fixture.prehistory.phase3_source_sha256 in accepted
    assert fixture.prehistory.phase4_source_sha256 in accepted
    assert fixture.matched_scenario.scenario.epoch_time_us==int((ROOT/'docker/bitcoin-core/mocktime.initial').read_text())*1_000_000+102*600*1_000_000


def live_run(fixture,seed):
    try:
        return _live_run(fixture,seed)
    finally:
        clear(seed)


def _live_run(fixture,seed):
    verified_prehistory(fixture)
    exo=s.make(s.ExogenousRandomnessContextV1,matched_scenario_id=r.matched_scenario_id(fixture.matched_scenario),
        master_seed_commitment=r.seed_commitment(seed),randomness_policy_id=r.POLICY)
    tx=s.make(s.TreatmentRandomnessContextV1,exogenous_randomness_context_id=r.exogenous_context_id(exo),treatment_id=r.treatment_id(fixture.treatment))
    configuration=load_scenario_config(ROOT/'scenarios/profiles/research_v1.yaml')
    config=s.make(s.Phase05ConfigurationInputV1,base_configuration_sha256='sha256:'+scenario_config_hash(configuration),treatment=fixture.treatment)
    source,lock,_=execution_provenance()
    command,event,projection=registry_hashes(closed_registries())
    p3,p4=fixture.prehistory.phase3_source_sha256,fixture.prehistory.phase4_source_sha256
    inp=s.make(s.SimulationRunInputV1,scenario_schema_id=fixture.schema_version,scenario_sha256=content_hash(fixture),
        configuration_sha256=content_hash(config),source_tree_sha256=source,dependency_lock_sha256=lock,
        phase3_prehistory_source_id=r.prehistory_source_id('phase3_bootstrap_checkpoint',p3),phase3_prehistory_source_sha256=p3,
        phase4_prehistory_source_id=r.prehistory_source_id('phase4_actor_wallet_adoption',p4),phase4_prehistory_source_sha256=p4,
        final_block_height=102,behavioral_measurement_start_height=103,epoch_time_us=fixture.matched_scenario.scenario.epoch_time_us,
        clock_policy_id='phase05-simulation-clock-v1',randomness_policy_id=r.POLICY,
        matched_scenario_id=r.matched_scenario_id(fixture.matched_scenario),exogenous_randomness_context_id=r.exogenous_context_id(exo),
        treatment_id=r.treatment_id(fixture.treatment),canonicalization_policy_id='canonical_json_nfc_ascii_sorted_v1',
        event_registry_sha256=event,projection_registry_sha256=projection,command_registry_sha256=command,
        run_creation_migration_manifest_sha256=manifest_hash(migration_manifest()),run_creation_schema_revision=HEAD,
        master_seed_commitment=exo.master_seed_commitment)
    run=s.make(s.SimulationRunV1,run_id=r.run_id(inp),run_input=inp,run_input_sha256=content_hash(inp),
        matched_scenario=fixture.matched_scenario,exogenous_context=exo,treatment=fixture.treatment,
        configuration=config,treatment_context=tx,status='initialized')
    live=r.Randomness(seed,execution_id=run.run_id,matched=run.matched_scenario,exogenous=exo,
        treatment=run.treatment,treatment_context=tx)
    return run,live


def test_r1_r2_r3_r4_r5_r6_r7_matched_committed_runs(tmp_path,monkeypatch):
    operator=_OperatorSeed()
    results=[]
    before_reproduction={}
    try:
        for label,block,condition in (('a',0,0),('a_repeat',0,0),('b',0,1),('independent_block',1,0)):
            print('Checkpoint A fixture:',label,flush=True)
            root=tmp_path/label
            root.mkdir()
            monkeypatch.setattr(database,'PROJECT_ROOT',root)
            fixture=fixture_input(block,condition)
            # These are the actual payload/clock constants consumed by the closed
            # fixture; an accidental fixture-file change must fail, not be ignored.
            assert (fixture.occurrence_public_value,fixture.counter_delta,fixture.claim_value,fixture.clock_delta_us)==(23,1,17,86_400_000_000)
            run,live=live_run(fixture,operator.copy())
            with EngineWriter(run,live,fixture=fixture,configuration=load_scenario_config(ROOT/'scenarios/profiles/research_v1.yaml'),create=True) as writer:
                first=closed_fixture(writer)
                original=writer._commit_request(first._request)
                occurrence(writer)
                assert writer._commit_request(first._request)==original
                writer.materialize()
                before=create_snapshot(writer)
                before_reproduction[label]=(run,before.logical,before.manifest)
                if label=='a_repeat':
                    live.assert_safe(before.logical)
                    continue
                before_bytes=(before.path/'events-v1.jsonl').read_bytes()
                immutable_before=audit_repository(writer.store,run=run,live=live).inventory
                writer._connection.rollback()
                with pytest.raises(Phase05Error,match='replay_mismatch'):
                    replay_snapshot(writer.paths,before.manifest.snapshot_id,trusted_terminal=before.manifest.repository_terminal,stop_after=2)
                replay_before=replay_snapshot(writer.paths,before.manifest.snapshot_id,trusted_terminal=before.manifest.repository_terminal)
                assert replay_before.manifest.candidate_logical_state_sha256==before.manifest.logical_state_sha256
                print('Checkpoint A replay before migration verified:',label,flush=True)
                migrate_repository(writer,'p05_0001_event_store')
                migrate_repository(writer,HEAD)
                assert writer._commit_request(first._request)==original
                writer.materialize()
                after=create_snapshot(writer)
                assert (after.path/'events-v1.jsonl').read_bytes()==before_bytes
                assert after.manifest.target_transition_ordinal==before.manifest.target_transition_ordinal+2
                assert after.manifest.target_event_sequence==before.manifest.target_event_sequence
                with pytest.raises(Phase05Error,match='replay_mismatch'):
                    replay_snapshot(writer.paths,after.manifest.snapshot_id,trusted_terminal=after.manifest.repository_terminal,
                        stop_after=after.manifest.target_transition_ordinal-1)
                replay_after=replay_snapshot(writer.paths,after.manifest.snapshot_id,trusted_terminal=after.manifest.repository_terminal)
                assert replay_after.applied_transitions==1
                assert replay_after.manifest.candidate_logical_state_sha256==after.manifest.logical_state_sha256
                assert (replay_after.path/'events-v1.jsonl').read_bytes()==before_bytes
                audited=audit_repository(writer.store,run=run,live=live)
                logical=logical_snapshot(audited)
                for table in ('events','actor_observations','visibility_grants','immutable_sources','evidence_references',
                    'typed_causal_links','typed_correlation_links','ordering_schedules','commit_requests','commit_receipts','event_outbox'):
                    assert audited.inventory[table]==immutable_before[table]
                exogenous={canonical_json(rank.draw.coordinates):rank.draw.output_hex for schedule in logical.ordering_schedules for rank in schedule.seeded_principal_ranks}
                semantic={p.principal_id:(p.principal_kind,p.principal_ordinal) for p in logical.principals}
                orders=tuple(tuple((semantic[c.producer_principal_id],c.command_local_ordinal) for c in request.ordered_commands)
                    for request in sorted(logical.commit_requests,key=lambda q:next(receipt.first_sequence for receipt in logical.commit_receipts if receipt.commit_request_id==q.commit_request_id)))
                assert {semantic[rank.principal_id] for schedule in logical.ordering_schedules for rank in schedule.seeded_principal_ranks}==set(r.SEMANTIC_SLOTS)
                assert all(draw.randomness_class=='treatment_specific' and draw.randomness_context_id==r.treatment_context_id(run.treatment_context)
                    for event in logical.events for draw in event.random_draws)
                commands={command.command_id:command for request in logical.commit_requests for command in request.ordered_commands}
                for event in logical.events:
                    for draw in event.random_draws:
                        assert draw.coordinates.entity_id in event.subject_principal_ids
                        command=commands[draw.coordinates.decision_id]
                        assert any(draw in intent.random_draws for intent in command.event_intents)
                live.assert_safe((logical,before.manifest,after.manifest,replay_before.manifest,replay_after.manifest))
                results.append((run,logical,exogenous,orders,before.manifest,after.manifest))
                print('Checkpoint A replay after migration verified:',label,flush=True)
        a,b,c=results
        assert before_reproduction['a']==before_reproduction['a_repeat']
        assert a[2]==b[2] and a[3]==b[3]
        assert a[0].run_id!=b[0].run_id
        assert a[0].configuration!=b[0].configuration and a[0].treatment!=b[0].treatment
        assert a[0].run_input.scenario_sha256!=b[0].run_input.scenario_sha256
        assert {p.principal_id for p in a[1].principals}.isdisjoint(p.principal_id for p in b[1].principals)
        assert {q.schedule_id for q in a[1].ordering_schedules}.isdisjoint(q.schedule_id for q in b[1].ordering_schedules)
        assert {command.command_id for request in a[1].commit_requests for command in request.ordered_commands}.isdisjoint(
            command.command_id for request in b[1].commit_requests for command in request.ordered_commands)
        assert a[1].sequence_head.last_event_hash!=b[1].sequence_head.last_event_hash
        assert a[1].sequence_head.repository_terminal_sha256!=b[1].sequence_head.repository_terminal_sha256
        assert a[0].exogenous_context!=c[0].exogenous_context and a[2]!=c[2]
    finally:
        operator.close()
