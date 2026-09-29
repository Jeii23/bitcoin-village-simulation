"""Strict positive and negative coverage for every closed Phase 5 record model."""

import hashlib
import json
from pathlib import Path
from typing import get_args, get_origin, Literal

import pytest
from pydantic import ValidationError
import yaml

from test_phase05_repository import test_run, execution_inputs
from test_phase05_visibility_evidence import closed_fixture

from bitcoin_village.domain import event_schemas as s
from bitcoin_village.engine.writer import EngineWriter
from bitcoin_village.engine.replay import _checkpoint
from bitcoin_village.persistence import database
from bitcoin_village.persistence.canonical import Phase05Error, canonical_json
from bitcoin_village.persistence.migrations import execution_provenance, _journal_for, _active_identity
from bitcoin_village.persistence.repository import audit_repository, logical_snapshot, migration_transition, ResearchProjections
from bitcoin_village.persistence.snapshot import create_snapshot

MODELS=tuple(value for name,value in vars(s).items() if isinstance(value,type)
    and issubclass(value,s.StrictV1) and value is not s.StrictV1 and name.endswith('V1'))


@pytest.fixture(scope='module')
def samples(tmp_path_factory):
    samples={}
    def visit(value):
        if isinstance(value,s.StrictV1):
            samples.setdefault(type(value),value)
            for name in type(value).model_fields: visit(getattr(value,name))
        elif isinstance(value,(list,tuple)):
            for child in value: visit(child)
        elif isinstance(value,dict):
            for child in value.values(): visit(child)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(database,'PROJECT_ROOT',tmp_path_factory.mktemp('phase05-schema-samples'))
        run,live=test_run()
        with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
            closed_fixture(writer)
            audited=audit_repository(writer.store,run=run,live=live)
            writer._connection.rollback()
            logical=logical_snapshot(audited)
            visit(logical)
            snapshot=create_snapshot(writer)
            visit(snapshot.manifest)
            visit(snapshot.inventory)
            transition,after=migration_transition(run,audited.checkpoint,audited.generation,'p05_0001_event_store')
            visit(transition)
            visit(_journal_for(transition))
            visit(_active_identity(transition.transition.delta.migration_operation_id))
            visit(_checkpoint(logical,audited.checkpoint))
            visit(s.make(s.MigrationOperationIdentityInputV1,run_id=run.run_id,
                source_generation_id=audited.checkpoint.schema_meta.database_generation_id,
                candidate_generation_id=after.schema_meta.database_generation_id,
                current_schema_revision_before=audited.checkpoint.schema_meta.current_schema_revision,
                current_schema_manifest_sha256_before=audited.checkpoint.schema_meta.current_schema_manifest_sha256,
                current_schema_revision_after=after.schema_meta.current_schema_revision,
                current_schema_manifest_sha256_after=after.schema_meta.current_schema_manifest_sha256,
                source_repository_terminal=audited.checkpoint.head.repository_terminal_sha256))
            visit(execution_provenance()[2])
            visit(s.make(s.ReplayAttemptV1,target_repository_terminal=logical.sequence_head.repository_terminal_sha256,attempt_ordinal=0))
            row=logical.outbox_entries[0]
            visit(s.OutboxRecordV1.model_validate({**row.model_dump(),'delivery_state':'pending',
                'attempt_count':0,'materialized_offset':None,'materialized_length':None}))
            registry=logical.registries
            event=registry.event_types[0]
            visit(s.make(s.EventRegistryHashRowV1,event=event,
                payload=next(p for p in registry.payload_schemas if p.payload_schema_id==event.payload_schema_id),
                visibility=next(v for v in registry.visibility_rules if v.visibility_rule_id==event.visibility_rule_id),
                evidence=tuple(e for e in registry.evidence_role_rules if e.event_type==event.event_type),
                causal=tuple(c for c in registry.causal_link_types if event.event_type in c.event_types),
                correlation=tuple(c for c in registry.correlation_link_types if event.event_type in c.event_types)))
            with ResearchProjections(run.run_id) as projections:
                visit(projections.events())
                visit(projections.manifest())
                visit(projections.prehistory())
                visit(projections.evidence())
                actor=next(p for p in writer.principals if p.principal_kind=='actor')
                visit(projections.bind_actor(actor).read())
            m=snapshot.manifest
            # The verified SQLite snapshot is a logical replica of its source.
            visit(s.make(s.ReplayManifestV1,source_run_id=run.run_id,
                target_transition_ordinal=m.target_transition_ordinal,target_repository_terminal=m.repository_terminal,
                target_event_sequence=m.target_event_sequence,target_event_hash=m.event_terminal,
                replay_policy_id=m.replay_policy_id,run_creation_schema_revision=m.run_creation_schema_revision,
                run_creation_migration_manifest_sha256=m.run_creation_migration_manifest_sha256,
                source_generation_id=m.database_generation_id,candidate_generation_id=m.database_generation_id,
                source_current_schema_revision=m.current_schema_revision,source_current_schema_manifest_sha256=m.current_schema_manifest_sha256,
                candidate_current_schema_revision=m.current_schema_revision,candidate_current_schema_manifest_sha256=m.current_schema_manifest_sha256,
                candidate_repository_terminal=m.repository_terminal,candidate_logical_state_sha256=m.logical_state_sha256,
                candidate_jsonl_terminal=m.export_terminal,candidate_jsonl_size=m.export_size,
                equality_status='verified',publication_status='ready'))
        fixture=Path(__file__).resolve().parents[2]/'scenarios/events/phase05_deterministic_fixture_v1.yaml'
        visit(s.Phase05DeterministicFixtureV1.model_validate(yaml.safe_load(fixture.read_bytes())))
    # Explicit identity/control projections are strict subsets of concrete records.
    for model in MODELS:
        if model in samples: continue
        fields=set(model.model_fields)-{'schema_version'}
        for candidate in tuple(samples.values()):
            if fields <= set(type(candidate).model_fields):
                try:
                    value=s.make(model,**{name:getattr(candidate,name) for name in fields})
                except (Phase05Error,ValidationError): continue
                visit(value)
                break
    assert set(MODELS)<=set(samples),sorted(model.__name__ for model in set(MODELS)-set(samples))
    samples['database_path']=snapshot.path/database.DATABASE_NAME
    return samples


@pytest.mark.parametrize('model',MODELS,ids=lambda cls:cls.__name__)
def test_every_v1_schema_is_strict_closed_frozen_and_canonical(samples,model):
    value=samples[model]
    encoded=canonical_json(value)
    assert model.model_validate_json(encoded)==value
    assert canonical_json(model.model_validate(value.model_dump()))==encoded
    with pytest.raises((ValidationError,Phase05Error)):
        model.model_validate({**value.model_dump(),'unregistered_field':'forbidden_schema_canary'})
    with pytest.raises((ValidationError,Phase05Error)):
        setattr(value,next(iter(model.model_fields)),None)
    for name,field in model.model_fields.items():
        original=getattr(value,name)
        invalid=[]
        if type(original) is int: invalid=[True,1.25,str(original),1<<64,-(1<<64)]
        elif type(original) is bool: invalid=[int(original),'true']
        elif type(original) is str: invalid=['e\u0301',42,1.25]
        elif type(original) is tuple: invalid=[set(),{},[None]*65537]
        if get_origin(field.annotation) is Literal: invalid.append('unregistered_literal')
        for replacement in invalid:
            with pytest.raises((ValidationError,Phase05Error)):
                model.model_validate({**value.model_dump(),name:replacement})


@pytest.mark.parametrize('contract',s.IDENTIFIER_CONTRACTS,ids=lambda value:value[0].__name__)
def test_content_ids_use_independent_exact_domains_and_projections(samples,contract):
    model,field,prefix,domain,identity_type=contract
    record=samples[model]
    identity=s.make(identity_type,**{name:getattr(record,name) for name in identity_type.model_fields if name!='schema_version'})
    # Independent standard-library encoding and hashing, not production helpers.
    raw=json.dumps(identity.model_dump(mode='json'),sort_keys=True,ensure_ascii=True,separators=(',',':')).encode('ascii')
    expected=prefix+hashlib.sha256(domain.encode('ascii')+b'\0'+raw).hexdigest()
    assert getattr(record,field)==expected
    replacement=prefix+('0' if expected[len(prefix)]!='0' else '1')+expected[len(prefix)+1:]
    with pytest.raises((ValidationError,Phase05Error)):
        model.model_validate({**record.model_dump(),field:replacement})
    assert field not in type(identity).model_fields
    if model in (s.CommitReceiptV1,s.CommitReceiptTerminalProjectionV1):
        assert 'repository_terminal_after' not in type(identity).model_fields


def test_receipt_after_terminal_is_excluded_but_every_other_field_is_bound(samples):
    receipt=samples[s.CommitReceiptV1]
    identity=s.project(s.CommitReceiptIdentityInputV1,receipt)
    terminal=s.project(s.CommitReceiptTerminalProjectionV1,receipt)
    assert set(type(identity).model_fields)==set(type(receipt).model_fields)-{'receipt_id','repository_terminal_after'}
    assert set(type(terminal).model_fields)==set(type(receipt).model_fields)-{'repository_terminal_after'}
    modified=s.CommitReceiptV1.model_validate({**receipt.model_dump(),'repository_terminal_after':'sha256:'+'ab'*32})
    assert s.project(s.CommitReceiptTerminalProjectionV1,modified)==terminal
    assert canonical_json(s.project(s.CommitReceiptIdentityInputV1,modified))==canonical_json(identity)


def test_full_identifier_reuse_with_different_content_never_overwrites(samples):
    from bitcoin_village.persistence.models import TABLES, PRIMARY_KEYS
    from bitcoin_village.persistence.repository import RowStore
    run=samples[s.SimulationRunV1]
    engine=database.database_engine(samples['database_path'],readonly=True,wal=False)
    checked=set()
    try:
        with engine.connect() as connection:
            store=RowStore(connection,run.run_id)
            before=connection.exec_driver_sql('SELECT total_changes()').scalar_one()
            for table in TABLES:
                records=store.all(table)
                if not records: continue
                record=records[0]
                # Fault injection after derivation: retain every full primary
                # identifier but alter canonical content. It is intentionally
                # model_copy, not a claim to have found a cryptographic collision;
                # strict input/schema rejection is exercised independently above.
                collision=record.model_copy(update={'schema_version':'forced_collision_vector_v1'})
                assert canonical_json(collision)!=canonical_json(record)
                assert all(getattr(collision,key,None)==getattr(record,key,None) for key in PRIMARY_KEYS[table])
                with pytest.raises(Phase05Error,match='identifier_collision'):
                    store.insert(table,collision)
                assert store.all(table)==records
                checked.add(table)
            assert connection.exec_driver_sql('SELECT total_changes()').scalar_one()==before
    finally: engine.dispose()
    assert {'simulation_runs','principals','prehistory_sources','immutable_sources','ordering_schedules',
        'commit_batches','commit_commands','commit_requests','events','visibility_grants','actor_observations',
        'evidence_references','typed_causal_links','typed_correlation_links','commit_receipts','event_outbox'}<=checked


def independent_identifier_vectors():
    """Public mathematical fixtures, not live provenance or a runnable checkpoint.

    This reference path uses only literal dictionaries and the standard library.
    It never invokes a production encoder, ID builder, handler, or schema.
    """
    import hmac
    import struct
    values={}
    inputs={}
    records={}
    def encode(value):
        return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode('ascii')
    def digest(raw): return 'sha256:'+hashlib.sha256(raw).hexdigest()
    def raw(value): return bytes.fromhex(value.split(':')[1])
    def content(value): return digest(encode(value))
    def version(name,**fields): return dict(schema_version=name,**fields)
    def identify(label,model,prefix,domain,data):
        inputs[label]=(model,prefix,domain,data)
        result=prefix+hashlib.sha256(domain.encode()+b'\0'+encode(data)).hexdigest()
        values[label]=result
        return result
    run='run_sha256:'+'44'*32
    creation='sha256:'+'66'*32
    head='p05_0002_append_only_guards'
    seed=bytes(range(32))  # Explicit public synthetic arithmetic seed only.
    key=hmac.digest(seed,b'bvs-phase05-run-identity-key-v1\0'+raw(run),'sha256')
    def principal(kind):
        encoded=kind.encode()
        return 'principal_hmac256:'+hmac.digest(key,b'bvs-phase05-principal-v1\0'+struct.pack('>I',len(encoded))+encoded+struct.pack('>H',0),'sha256').hex()
    engine,actor=principal('engine'),principal('actor')
    values.update(principal_engine=engine,principal_actor=actor,
        wallet_container='wallet_container_hmac256:'+hmac.digest(key,b'bvs-phase05-wallet-container-ref-v1\0'+raw(actor)+struct.pack('>H',0),'sha256').hex())
    prehistory=[]
    for label,kind,source in (('prehistory3','phase3_bootstrap_checkpoint','31'),('prehistory4','phase4_actor_wallet_adoption','41')):
        encoded=kind.encode()
        identifier='prehistory_sha256:'+hashlib.sha256(b'bvs-phase05-prehistory-source-v1\0'+struct.pack('>I',len(encoded))+encoded+bytes.fromhex(source*32)).hexdigest()
        values[label]=identifier
        prehistory.append(identifier)
    coordinates=version('batch-coordinates-v1',simulation_time_us=0,day=0,phase_id='phase05_fixture',phase_ordinal=5,round=0,tick=0)
    schedule_input=version('ordering-schedule-identity-input-v1',run_id=run,coordinates=coordinates,schedule_slot=0)
    schedule_id=identify('schedule','OrderingScheduleIdentityInputV1','schedule_sha256:','bvs-phase05-ordering-schedule-id-v1',schedule_input)
    command_schema='phase05.initialize_run.command-v1'
    draw=version('deterministic-random-draw-v1',randomness_class='exogenous',randomness_context_id='exogenous_context_sha256:'+'11'*32,
        domain='phase05_principal_rank_v1',coordinates=version('exogenous-random-coordinates-v1',simulation_time_us=0,day=0,
        phase_ordinal=5,round=0,tick=0,schedule_slot=0,entity_kind='engine',entity_ordinal=0,draw_index=0),output_hex='00'*32)
    schedule=version('ordering-schedule-v1',schedule_id=schedule_id,run_id=run,coordinates=coordinates,schedule_slot=0,
        command_slots=[version('command-schedule-slot-v1',producer_principal_id=engine,command_schema_id=command_schema,command_local_ordinal=0)],
        seeded_principal_ranks=[version('seeded-principal-rank-v1',run_id=run,schedule_id=schedule_id,principal_id=engine,draw=draw,rank_output_hex='00'*32)])
    records['OrderingScheduleV1']=schedule
    payload=version('run-initialized-payload-v1',run_input_sha256='sha256:'+'55'*32,epoch_time_us=0,final_block_height=102,
        behavioral_measurement_start_height=103,run_creation_schema_revision=head,run_creation_migration_manifest_sha256=creation,
        current_schema_revision=head,current_schema_manifest_sha256=creation,prehistory_source_ids=prehistory)
    expected=[version('expected-command-v1',producer_principal_id=engine,command_schema_id=command_schema,
        command_payload=payload,command_payload_sha256=content(payload),command_local_ordinal=0)]
    expected_hash=digest(b'bvs-phase05-expected-command-set-v1\0'+encode(expected))
    values['command_payload_hash']=content(payload)
    values['expected_set_hash']=expected_hash
    batch_input=version('commit-batch-v1',run_id=run,batch_kind='phase05_closed_batch_v1',coordinates=coordinates,
        ordering_schedule=schedule,command_registry_sha256='sha256:'+'77'*32,expected_commands=expected,expected_command_count=1,
        expected_command_set_sha256=expected_hash)
    batch_id=identify('batch','CommitBatchIdentityInputV1','batch_sha256:','bvs-phase05-commit-batch-id-v1',batch_input)
    batch=dict(batch_input,batch_id=batch_id)
    records['CommitBatchV1']=batch
    command_input=dict(run_id=run,batch_id=batch_id,coordinates=coordinates,producer_principal_id=engine,
        command_schema_id=command_schema,command_payload_sha256=content(payload),command_local_ordinal=0)
    command_id=identify('command','CommitCommandIdentityInputV1','command_sha256:','bvs-phase05-command-id-v1',command_input)
    intent=version('registered-event-intent-v1',event_type='phase05.run_initialized',event_ordinal_within_command=0,
        subject_principal_ids=[],payload=payload,payload_sha256=content(payload),random_draws=[],
        visibility_rule_id='phase05.visibility.public-all-at-source-v1',evidence_specs=[],causal_link_specs=[],correlation_link_specs=[])
    command=version('commit-command-v1',**command_input,command_id=command_id,command_payload=payload,
        seeded_principal_rank_hex='00'*32,event_intents=[intent])
    records['CommitCommandV1']=command
    request_input=version('commit-request-v1',run_id=run,batch=batch,expected_command_set_sha256=expected_hash,
        ordered_commands=[command],ordered_command_ids=[command_id],expected_event_count=1)
    request_id=identify('request','CommitRequestContentV1','commit_request_sha256:','bvs-phase05-commit-request-id-v1',request_input)
    request_hash=content(request_input)
    values['request_hash']=request_hash
    records['CommitRequestV1']=dict(request_input,commit_request_id=request_id,request_sha256=request_hash)
    timestamp=dict(coordinates,schema_version='simulation-timestamp-v1',insertion_ordinal=0)
    event_input=version('event-v1',run_id=run,sequence=1,commit_request_id=request_id,timestamp=timestamp,
        emitter_principal_id=engine,subject_principal_ids=[],event_type='phase05.run_initialized',semantic_class='engine_control',
        information_class='public',origin='phase05_simulation',payload=payload,payload_sha256=content(payload),random_draws=[],
        state_before_sha256='sha256:'+'cc'*32,state_after_sha256='sha256:'+'dd'*32)
    event_id='event_sha256:'+hashlib.sha256(b'bvs-phase05-event-id-v1\0'+raw(run)+struct.pack('>Q',1)+raw(content(event_input))).hexdigest()
    values['event']=event_id
    event_chain=dict(event_input,event_id=event_id,previous_event_hash='sha256:'+'ee'*32)
    event_hash=digest(b'bvs-phase05-event-chain-v1\0'+bytes.fromhex('ee'*32)+encode(event_chain))
    values['event_hash']=event_hash
    event=dict(event_chain,event_hash=event_hash)
    records['EventV1']=event
    projection=version('phase05.run-initialized.actor-projection-v1',record_kind='engine_control',event_type='phase05.run_initialized',
        run_id=run,epoch_time_us=0,behavioral_measurement_start_height=103)
    grant_input=version('visibility-grant-v1',run_id=run,source_event_id=event_id,granted_by_event_id=event_id,principal_id=actor,
        grant_basis='public_projection',projection_schema_id=projection['schema_version'],projection_sha256=content(projection),
        information_class='public',available_from_sequence=1,available_from_time_us=0)
    grant_id=identify('grant','VisibilityGrantIdentityInputV1','grant_sha256:','bvs-phase05-visibility-grant-id-v1',grant_input)
    grant=dict(grant_input,grant_id=grant_id)
    records['VisibilityGrantV1']=grant
    observation_input=version('actor-observation-v1',run_id=run,principal_id=actor,source_event_id=event_id,
        created_by_event_id=event_id,grant_id=grant_id,observed_at_sequence=1,observed_at_time_us=0,
        projection_schema_id=projection['schema_version'],projection=projection,projection_sha256=content(projection),
        source_semantic_class='engine_control',information_class='public')
    observation_id=identify('observation','ActorObservationIdentityInputV1','observation_sha256:','bvs-phase05-actor-observation-id-v1',observation_input)
    observation=dict(observation_input,observation_id=observation_id)
    records['ActorObservationV1']=observation
    common=dict(run_id=run,principal_id=actor,created_by_event_id='event_sha256:'+'99'*32,created_at_sequence=2,created_at_time_us=0)
    other='observation_sha256:'+'88'*32
    evidence_input=version('evidence-reference-v1',**common,target_source_id=observation_id,evidence_source_id=other,evidence_role='supporting')
    evidence_id=identify('evidence','EvidenceReferenceIdentityInputV1','evidence_sha256:','bvs-phase05-evidence-reference-id-v1',evidence_input)
    records['EvidenceReferenceV1']=dict(evidence_input,evidence_reference_id=evidence_id)
    causal_input=version('typed-causal-link-v1',**common,source_id=other,target_id=observation_id,link_type='responds_to')
    causal_id=identify('causal','TypedCausalLinkIdentityInputV1','causal_link_sha256:','bvs-phase05-causal-link-id-v1',causal_input)
    records['TypedCausalLinkV1']=dict(causal_input,causal_link_id=causal_id)
    left,right=sorted((other,observation_id))
    correlation_input=version('typed-correlation-link-v1',**common,left_source_id=left,right_source_id=right,link_type='same_simulation_step')
    correlation_id=identify('correlation','TypedCorrelationLinkIdentityInputV1','correlation_link_sha256:','bvs-phase05-correlation-link-id-v1',correlation_input)
    records['TypedCorrelationLinkV1']=dict(correlation_input,correlation_link_id=correlation_id)
    source_input=version('immutable-source-v1',run_id=run,source_type='event',created_at_sequence=1,created_at_time_us=0,
        owner_principal_id=None,information_class='public',content_sha256='sha256:'+'22'*32,underlying_record_type='event',underlying_record_id=None)
    source_id=identify('standalone_source','ImmutableSourceIdentityInputV1','source_sha256:','bvs-phase05-immutable-source-id-v1',source_input)
    records['ImmutableSourceV1']=dict(source_input,source_id=source_id)
    # The bundle is an identifier fixture for one allowlisted projection, not a
    # complete 15-actor publication. Full visibility coverage is tested separately.
    bundle_input=version('committed-event-bundle-v1',event=event,visibility_grants=[grant],actor_observations=[observation],
        evidence_references=[],causal_links=[],correlation_links=[],previous_export_hash='sha256:'+'ff'*32)
    export=digest(b'bvs-phase05-jsonl-chain-v1\0'+bytes.fromhex('ff'*32)+encode(bundle_input))
    bundle=dict(bundle_input,export_hash=export)
    line=encode(bundle)+b'\n'
    values['bundle_hash']=content(bundle)
    values['export_hash']=export
    values['line_hash']=digest(line)
    outbox_input=dict(run_id=run,event_sequence=1,event_id=event_id,bundle_sha256=content(bundle),
        previous_export_hash=bundle['previous_export_hash'],export_hash=export,line_sha256=digest(line))
    outbox_id=identify('outbox','OutboxIdentityInputV1','outbox_sha256:','bvs-phase05-outbox-id-v1',outbox_input)
    records['ImmutableOutboxProjectionV1']=version('outbox-record-v1',**outbox_input,outbox_id=outbox_id,bundle=bundle,line_bytes_lowerhex=line.hex())
    generation_input=dict(run_id=run,generation_ordinal=0,parent_generation_id=None,current_schema_revision=head,current_schema_manifest_sha256=creation)
    generation_id=identify('generation','DatabaseGenerationIdentityInputV1','db_generation_sha256:','bvs-phase05-database-generation-id-v1',generation_input)
    candidate_input=dict(run_id=run,generation_ordinal=1,parent_generation_id=generation_id,current_schema_revision='p05_0001_event_store',current_schema_manifest_sha256='sha256:'+'77'*32)
    candidate_id=identify('candidate_generation','DatabaseGenerationIdentityInputV1','db_generation_sha256:','bvs-phase05-database-generation-id-v1',candidate_input)
    operation_input=dict(run_id=run,source_generation_id=generation_id,candidate_generation_id=candidate_id,
        current_schema_revision_before=head,current_schema_manifest_sha256_before=creation,
        current_schema_revision_after='p05_0001_event_store',current_schema_manifest_sha256_after='sha256:'+'77'*32,
        source_repository_terminal='sha256:'+'13'*32)
    identify('migration_operation','MigrationOperationIdentityInputV1','migration_operation_sha256:','bvs-phase05-migration-operation-id-v1',operation_input)
    receipt_input=version('commit-receipt-v1',run_id=run,commit_request_id=request_id,batch_id=batch_id,request_sha256=request_hash,
        expected_command_set_sha256=expected_hash,ordered_command_ids=[command_id],first_sequence=1,last_sequence=1,
        event_ids=[event_id],event_hashes=[event_hash],outbox_ids=[outbox_id],engine_state_after_sha256='sha256:'+'dd'*32,
        event_chain_terminal_after=event_hash,export_chain_terminal_after=export,repository_terminal_before='sha256:'+'12'*32,
        repository_transition_ordinal=1,database_generation_id=generation_id,current_schema_revision=head,current_schema_manifest_sha256=creation)
    receipt_id=identify('receipt','CommitReceiptIdentityInputV1','commit_receipt_sha256:','bvs-phase05-commit-receipt-id-v1',receipt_input)
    records['CommitReceiptV1']=dict(receipt_input,receipt_id=receipt_id,repository_terminal_after='sha256:'+'13'*32)
    snapshot_input=version('snapshot-manifest-v1',run_id=run,run_input_sha256='sha256:'+'55'*32,
        snapshot_policy_id='phase05-logical-snapshot-v1',run_creation_schema_revision=head,run_creation_migration_manifest_sha256=creation,
        database_generation_id=generation_id,current_schema_revision=head,current_schema_manifest_sha256=creation,
        source_tree_sha256='sha256:'+'20'*32,dependency_lock_sha256='sha256:'+'21'*32,prehistory_source_ids=prehistory,
        target_transition_ordinal=1,target_event_sequence=1,event_terminal=event_hash,export_terminal=export,export_count=1,export_size=len(line),
        engine_state_sha256='sha256:'+'dd'*32,repository_terminal='sha256:'+'13'*32,logical_state_sha256='sha256:'+'22'*32,
        replay_policy_id='phase05-recorded-transition-replay-v1')
    snapshot_id=identify('snapshot','SnapshotManifestIdentityInputV1','snapshot_sha256:','bvs-phase05-snapshot-id-v1',snapshot_input)
    records['SnapshotManifestV1']=dict(snapshot_input,snapshot_id=snapshot_id)
    replay_input=version('replay-checkpoint-v1',run_id=run,replay_policy_id='phase05-recorded-transition-replay-v1',
        target_transition_ordinal=1,target_repository_terminal='sha256:'+'13'*32,target_event_sequence=1,target_event_hash=event_hash,
        applied_transition_ordinal=1,applied_repository_terminal='sha256:'+'13'*32,applied_event_sequence=1,applied_event_hash=event_hash,
        state_sha256='sha256:'+'dd'*32,database_generation_id=generation_id,run_creation_schema_revision=head,
        run_creation_migration_manifest_sha256=creation,current_schema_revision=head,current_schema_manifest_sha256=creation)
    replay_id=identify('replay_checkpoint','ReplayCheckpointIdentityInputV1','replay_sha256:','bvs-phase05-replay-checkpoint-v1',replay_input)
    records['ReplayCheckpointV1']=dict(replay_input,replay_checkpoint_id=replay_id)
    return values,inputs,records


# Independently calculated from the literal standard-library reference above.
# These are immutable public arithmetic constants, not execution evidence.
IDENTIFIER_GOLDENS = {
    'batch':'batch_sha256:99834fd3b86e381a6fae2b706cedf09832cbf120870595efb0beecc3aafc51ca',
    'bundle_hash':'sha256:b36a54df37f87ca39538c3b661c5020f681698eb08fb375d8806d8ebbc144bca',
    'candidate_generation':'db_generation_sha256:3904827b4d3582330f964fd0dc900f265803e98e10d0dff93228ebdd37218087',
    'causal':'causal_link_sha256:a033f267aa1e912bf9ca526a43206b57e7fca510df0efbe56e6ecf8797d4ffa3',
    'command':'command_sha256:f5cb487fd9db8b5898104c5750cfa6aa6392a33d8cf13859f1e562a59bbc30a6',
    'command_payload_hash':'sha256:b071f18524d026c41437d5a3c7adca7a6e786ba86fc51b865c8e01e6fc5c78c9',
    'correlation':'correlation_link_sha256:c1eeeb1b91d68aafa963350ff4f49b94781e97d6d95e8af891ce6fedc861dd2b',
    'event':'event_sha256:d82ff0895e204753f83c6662a92c81d1b375c503d0ca3bb0056397139fd9158f',
    'event_hash':'sha256:d2a78d39a256fb09efa850924dc2d14c0945c193a7cdd8a610d7e416360f163c',
    'evidence':'evidence_sha256:6e27eb86ba59aba764eedee7144b1dba52231c518492a4af718529a3f4cddc1b',
    'expected_set_hash':'sha256:208dac84bc940a869882a96cd7deb933224f1f945d50621b87cc64dcae2475b5',
    'export_hash':'sha256:5208c4a20949d1acbaf015c8787e824446869c56e4be5a9a6efb66818c235046',
    'generation':'db_generation_sha256:946948b12859544c7686cadfc4847b40501ccb40d41d69218bdf5c3b728f8a7e',
    'grant':'grant_sha256:cfacf622d5fe2652d4093194dcceb0c241766ae109106cd015a66c79fc9e8dbc',
    'line_hash':'sha256:906394a0a32d902b3516e25324f4eacab83c06671d350621732c796b0d02262b',
    'migration_operation':'migration_operation_sha256:ed662992148578c198cf444e26ee39077e69f96ae7711100dbf7942ef9b50ec3',
    'observation':'observation_sha256:d6575e31bf3569a56d2a79a5ed94b2e99064b43cac1d8d93cc11ba2746b6d87e',
    'outbox':'outbox_sha256:726a2114d72a539b7a16d80dc6d7afa50fb790975e77b2f28dd20caeb1f7a754',
    'prehistory3':'prehistory_sha256:976883af943aaa0dc6e94119b2888b99f49b0fe3010d7c276bd927751512b743',
    'prehistory4':'prehistory_sha256:1aef87f1f671df6629fe352dd8ec968afc7b101d85754dbd28483d71625b0fb0',
    'principal_actor':'principal_hmac256:a6b8ba56148fa58262cdea8326a4114c995abe3777d176fadbd81da45fba6309',
    'principal_engine':'principal_hmac256:e25d73c2a7f9b3065e86dcfc0a5391d43f0a75db7d607258f2a66cde8f008ff8',
    'receipt':'commit_receipt_sha256:b1667dce041b327f070877895f9ccdc791ab1416e501bbc2722d6a2beddf2672',
    'replay_checkpoint':'replay_sha256:ddcf2558597b347252b19e67f0e24a4b66cd7901bda86f0cc24eb1791759a476',
    'request':'commit_request_sha256:6bbc64e6b81ffb5cf3b7e0288abfb75e6b868a82815f87e61436d9bc02f2f1c0',
    'request_hash':'sha256:a1b23b5029a7a157570e7768f0ad6e948c71b215226a13bc2c686e8d9ecf64f2',
    'schedule':'schedule_sha256:62904d07cd803fd859d425117cf7c65941a550c5924aa54cd4bbbc5191d06515',
    'snapshot':'snapshot_sha256:1e8d1d9bc8609e2c6755ce2f2b1365107e0e3a3d67a0bb9d07e5d9a260aea73d',
    'standalone_source':'source_sha256:b6aeafcde86f9fbaba109c462f78d6fc8360063418ea333a1e6df98104c1c6c4',
    'wallet_container':'wallet_container_hmac256:4be5b452fac387ccf67ed36a0bbb35e5af13965782b4ea384571e7dc34a27020',
}


def test_all_identifier_golden_constants_and_independent_reference():
    from bitcoin_village.persistence.canonical import content_identifier, content_hash
    from bitcoin_village.persistence.outbox import line_bytes
    from bitcoin_village.persistence.repository import standalone_source
    from bitcoin_village.persistence.migrations import generation_id,operation_id
    from bitcoin_village.engine import randomness as r
    from test_phase05_clock_randomness import vector_inputs
    values,inputs,records=independent_identifier_vectors()
    assert values==IDENTIFIER_GOLDENS
    for label,(name,prefix,domain,value) in inputs.items():
        model=getattr(s,name).model_validate(value)
        assert content_identifier(prefix,domain,model)==IDENTIFIER_GOLDENS[label]
    parsed={name:getattr(s,name).model_validate(value) for name,value in records.items()}
    assert content_hash(parsed['CommitCommandV1'].command_payload)==values['command_payload_hash']
    assert parsed['CommitRequestV1'].request_sha256==values['request_hash']
    assert parsed['EventV1'].event_id==values['event']
    assert parsed['EventV1'].event_hash==values['event_hash']
    assert line_bytes(parsed['ImmutableOutboxProjectionV1'])==canonical_json(parsed['ImmutableOutboxProjectionV1'].bundle)+b'\n'
    assert standalone_source(s.ImmutableSourceIdentityInputV1.model_validate(inputs['standalone_source'][3])).source_id==values['standalone_source']
    assert generation_id(s.DatabaseGenerationIdentityInputV1.model_validate(inputs['generation'][3]))==values['generation']
    assert operation_id(s.MigrationOperationIdentityInputV1.model_validate(inputs['migration_operation'][3]))==values['migration_operation']
    assert r.prehistory_source_id('phase3_bootstrap_checkpoint','sha256:'+'31'*32)==values['prehistory3']
    assert r.prehistory_source_id('phase4_actor_wallet_adoption','sha256:'+'41'*32)==values['prehistory4']
    matched,exo,treatment,tx,_=vector_inputs()
    with r.Randomness(bytearray(range(32)),execution_id='run_sha256:'+'44'*32,matched=matched,
        exogenous=exo,treatment=treatment,treatment_context=tx) as live:
        assert live.principal('engine',0).principal_id==values['principal_engine']
        assert live.principal('actor',0).principal_id==values['principal_actor']
        assert live.wallet_container_ref(live.principal('actor',0),0)==values['wallet_container']
    for name,record in parsed.items():
        changed={**record.model_dump(),'run_id':'run_sha256:'+'45'*32}
        if name=='ImmutableOutboxProjectionV1':
            with pytest.raises(Phase05Error): line_bytes(s.ImmutableOutboxProjectionV1.model_validate(changed))
        else:
            with pytest.raises((Phase05Error,ValidationError)): type(record).model_validate(changed)
