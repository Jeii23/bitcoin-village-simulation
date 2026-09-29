"""Closed Phase 5 registry rows and manually declared relational storage models."""

from __future__ import annotations

import json
from types import MappingProxyType

from sqlalchemy import Column, ForeignKeyConstraint, Integer, MetaData, Table, Text

from bitcoin_village.domain import event_schemas as s
from .canonical import canonical_json, domain_bytes, sha256


def schema_artifact_bytes(model: type[s.StrictV1]) -> bytes:
    # JSON Schema is a schema artifact, not an authoritative application record.
    return (json.dumps(model.model_json_schema(), sort_keys=True, separators=(',', ':'), ensure_ascii=True)+'\n').encode('ascii')


PAYLOAD_MODELS = (s.RunInitializedPayloadV1, s.ClockAdvancedPayloadV1, s.SyntheticOccurrencePayloadV1,
                  s.SyntheticStateTransitionPayloadV1, s.SyntheticClaimPayloadV1,
                  s.VisibilityGrantedPayloadV1, s.RecoveryVerifiedPayloadV1,
                  s.SyntheticOccurrenceAndTransitionCommandPayloadV1)
PROJECTION_MODELS = (s.RunInitializedActorProjectionV1, s.ClockAdvancedActorProjectionV1,
                     s.SyntheticOccurrenceActorProjectionV1, s.SyntheticStateTransitionActorProjectionV1,
                     s.SyntheticClaimOwnerProjectionV1, s.SyntheticClaimRecipientProjectionV1,
                     s.VisibilityGrantedActorProjectionV1)
COMMAND_PAYLOAD_TYPES = MappingProxyType(dict(zip((
    'phase05.initialize_run.command-v1', 'phase05.advance_clock.command-v1',
    'phase05.record_occurrence_and_transition.command-v1', 'phase05.record_claim.command-v1',
    'phase05.grant_visibility.command-v1', 'phase05.record_recovery.command-v1'),
    (s.RunInitializedPayloadV1, s.ClockAdvancedPayloadV1, s.SyntheticOccurrenceAndTransitionCommandPayloadV1,
     s.SyntheticClaimPayloadV1, s.VisibilityGrantedPayloadV1, s.RecoveryVerifiedPayloadV1))))
EVENT_PAYLOAD_TYPES = MappingProxyType(dict(zip((
    'phase05.run_initialized', 'phase05.clock_advanced', 'phase05.synthetic_occurrence_recorded',
    'phase05.synthetic_state_transitioned', 'phase05.synthetic_claim_recorded',
    'phase05.visibility_granted', 'phase05.recovery_verified'), PAYLOAD_MODELS[:-1])))


def _literal(model, field='schema_version'):
    return s.get_args(model.model_fields[field].annotation)[0]


def _event(event_type, semantic, information, emitter, subjects, transition, visibility,
           projections, evidence, causal, correlation, random=()):
    return s.make(s.EventTypeRowV1, event_type=event_type, payload_schema_id=_literal(EVENT_PAYLOAD_TYPES[event_type]),
                  semantic_class=semantic, information_class=information, emitter_kind=emitter,
                  subject_count=subjects, state_transition_id=transition,
                  visibility_rule_id='phase05.visibility.'+visibility+'-v1',
                  projection_schema_ids=tuple('phase05.'+p+'-v1' for p in projections),
                  evidence_roles=evidence, causal_link_types=causal, correlation_link_types=correlation,
                  random_domains=random)


_CORR = ('same_commit', 'same_command', 'same_simulation_step')
_ENGINE_EVIDENCE = ('context', 'outcome', 'provenance')
EVENT_ROWS = tuple(sorted((
    _event('phase05.run_initialized','engine_control','public','engine',0,'activate','public-all-at-source',('run-initialized.actor-projection',),(),(),()),
    _event('phase05.clock_advanced','engine_control','public','engine',0,'advance_clock','public-all-at-source',('clock-advanced.actor-projection',),(),(),('same_commit','same_simulation_step')),
    _event('phase05.synthetic_occurrence_recorded','objective_occurrence','actor_private','engine',1,'sequence_only','subject-at-source-explicit-delay',('synthetic-occurrence.actor-projection',),_ENGINE_EVIDENCE,('causes','enables','responds_to'),_CORR,('phase05_synthetic_occurrence_v1',)),
    _event('phase05.synthetic_state_transitioned','objective_state_transition','public','engine',1,'fixture_counter','public-all-at-source',('synthetic-state-transition.actor-projection',),_ENGINE_EVIDENCE,('causes','enables'),_CORR),
    _event('phase05.synthetic_claim_recorded','claim_record','actor_private','actor',1,'sequence_only','actor-participants-at-source',('synthetic-claim.owner-projection','synthetic-claim.recipient-projection'),('context','supporting','contradicting','provenance'),('responds_to',),('same_commit','same_simulation_step')),
    _event('phase05.visibility_granted','engine_control','actor_private','engine',1,'sequence_only','named-source-explicit-delay',('visibility-granted.actor-projection','synthetic-occurrence.actor-projection'),(),('enables',),('same_commit','same_simulation_step')),
    _event('phase05.recovery_verified','recovery_record','restricted_research','engine',0,'recovery_count','restricted-no-actor',(),('provenance',),('recovers_from',),('same_commit','same_simulation_step')),
), key=lambda e:e.event_type))
EVENT_RULES = MappingProxyType({row.event_type:row for row in EVENT_ROWS})


def closed_registries() -> s.ClosedRegistrySnapshotV1:
    commands=[]
    for command, model in sorted(COMMAND_PAYLOAD_TYPES.items()):
        if model is s.SyntheticOccurrenceAndTransitionCommandPayloadV1:
            events=('phase05.synthetic_occurrence_recorded','phase05.synthetic_state_transitioned')
        else:
            events=tuple(name for name, payload in EVENT_PAYLOAD_TYPES.items() if payload is model)
        commands.append(s.make(s.CommandSchemaRowV1, command_schema_id=command, payload_schema_id=_literal(model), producer_kind='actor' if model is s.SyntheticClaimPayloadV1 else 'engine', event_types=events))
    payloads=tuple(sorted((s.make(s.PayloadSchemaRowV1, payload_schema_id=_literal(model), field_names=tuple(model.model_fields), json_schema_sha256=sha256(schema_artifact_bytes(model))) for model in PAYLOAD_MODELS),key=lambda p:p.payload_schema_id))
    projections=tuple(sorted((s.make(s.ProjectionSchemaRowV1, projection_schema_id=_literal(model), event_type=_literal(model,'event_type'), field_names=tuple(model.model_fields), json_schema_sha256=sha256(schema_artifact_bytes(model))) for model in PROJECTION_MODELS),key=lambda p:p.projection_schema_id))
    visibility=tuple(s.make(s.VisibilityRuleRowV1, visibility_rule_id=rule, event_types=tuple(row.event_type for row in EVENT_ROWS if row.visibility_rule_id==rule)) for rule in sorted({row.visibility_rule_id for row in EVENT_ROWS}))
    evidence=[]
    for row in EVENT_ROWS:
        for role in row.evidence_roles:
            if row.emitter_kind=='actor':
                pairs=(('observation','observation'),)
            else:
                pairs=(('event','event'),('event','prehistory'))
            for target,source in pairs:
                evidence.append(s.make(s.EvidenceRoleRuleV1, event_type=row.event_type, principal_kind=row.emitter_kind, evidence_role=role, target_source_type=target, evidence_source_type=source))
    evidence=tuple(sorted(evidence,key=lambda e:(e.event_type,e.principal_kind,e.evidence_role,e.target_source_type,e.evidence_source_type)))
    causal=tuple(s.make(s.CausalLinkTypeRowV1, link_type=link, event_types=tuple(row.event_type for row in EVENT_ROWS if link in row.causal_link_types)) for link in sorted(s.get_args(s.CausalType)))
    correlations=tuple(s.make(s.CorrelationLinkTypeRowV1, link_type=link, event_types=tuple(row.event_type for row in EVENT_ROWS if link in row.correlation_link_types)) for link in sorted(s.get_args(s.CorrelationType)))
    return s.make(s.ClosedRegistrySnapshotV1,command_schemas=tuple(commands),event_types=EVENT_ROWS,payload_schemas=payloads,projection_schemas=projections,visibility_rules=visibility,evidence_role_rules=evidence,causal_link_types=causal,correlation_link_types=correlations)


def registry_hashes(registries: s.ClosedRegistrySnapshotV1) -> tuple[str,str,str]:
    command=sha256(domain_bytes('bvs-phase05-command-registry-v1')+canonical_json([r.model_dump(mode='json') for r in registries.command_schemas]))
    # Each event entry binds its complete payload, visibility, evidence, and link rows.
    event_entries=[]
    for event in registries.event_types:
        event_entries.append(s.make(s.EventRegistryHashRowV1,event=event,
            payload=next(p for p in registries.payload_schemas if p.payload_schema_id==event.payload_schema_id),
            visibility=next(v for v in registries.visibility_rules if v.visibility_rule_id==event.visibility_rule_id),
            evidence=tuple(e for e in registries.evidence_role_rules if e.event_type==event.event_type),
            causal=tuple(c for c in registries.causal_link_types if event.event_type in c.event_types),
            correlation=tuple(c for c in registries.correlation_link_types if event.event_type in c.event_types)))
    event=sha256(domain_bytes('bvs-phase05-event-registry-v1')+canonical_json([r.model_dump(mode='json') for r in event_entries]))
    projection=sha256(domain_bytes('bvs-phase05-projection-registry-v1')+canonical_json([r.model_dump(mode='json') for r in registries.projection_schemas]))
    return command,event,projection


# The SQL columns are declared manually; record_json always holds the exact typed record.
metadata=MetaData()
TABLES={}
RECORD_MODELS={}
PRIMARY_KEYS={}
INDEX_COLUMNS={}
FOREIGN_KEYS={}


def _declare(name, model, keys, indexes=(), foreign=()):
    columns=[]
    for field, sqltype in (*keys,*indexes):
        columns.append(Column(field,Integer if sqltype=='INTEGER' else Text,primary_key=field in {k[0] for k in keys},nullable=False))
    columns.append(Column('record_json',Text,nullable=False))
    constraints=[ForeignKeyConstraint([local],[remote]) for local,remote in foreign]
    table=Table(name,metadata,*columns,*constraints,sqlite_strict=True)
    TABLES[name]=table
    RECORD_MODELS[name]=model
    PRIMARY_KEYS[name]=tuple(field for field,_ in keys)
    INDEX_COLUMNS[name]=tuple(field for field,_ in indexes)
    FOREIGN_KEYS[name]=tuple(foreign)


_declare('schema_meta',s.SchemaMetaV1,(('run_id','TEXT'),),tuple((name,'TEXT') for name in (
    'database_generation_id','run_creation_schema_revision','run_creation_migration_manifest_sha256',
    'current_schema_revision','current_schema_manifest_sha256')),(('run_id','simulation_runs.run_id'),))
_declare('simulation_runs',s.SimulationRunV1,(('run_id','TEXT'),))
_declare('principals',s.PrincipalV1,(('principal_id','TEXT'),),(('run_id','TEXT'),('principal_kind','TEXT'),('principal_ordinal','INTEGER')),(('run_id','simulation_runs.run_id'),))
_declare('prehistory_sources',s.PrehistorySourceV1,(('source_id','TEXT'),),(('run_id','TEXT'),),(('run_id','simulation_runs.run_id'),))
_declare('engine_state',s.EngineStateV1,(('run_id','TEXT'),))
_declare('sequence_head',s.SequenceHeadV1,(('run_id','TEXT'),))
_declare('command_schemas',s.CommandSchemaRowV1,(('command_schema_id','TEXT'),))
_declare('event_types',s.EventTypeRowV1,(('event_type','TEXT'),))
_declare('payload_schemas',s.PayloadSchemaRowV1,(('payload_schema_id','TEXT'),))
_declare('projection_schemas',s.ProjectionSchemaRowV1,(('projection_schema_id','TEXT'),))
_declare('visibility_rules',s.VisibilityRuleRowV1,(('visibility_rule_id','TEXT'),))
_declare('evidence_role_rules',s.EvidenceRoleRuleV1,tuple((k,'TEXT') for k in ('event_type','principal_kind','evidence_role','target_source_type','evidence_source_type')))
_declare('causal_link_types',s.CausalLinkTypeRowV1,(('link_type','TEXT'),))
_declare('correlation_link_types',s.CorrelationLinkTypeRowV1,(('link_type','TEXT'),))
_declare('immutable_sources',s.ImmutableSourceV1,(('source_id','TEXT'),),(('run_id','TEXT'),('source_type','TEXT'),('created_at_sequence','INTEGER'),('created_at_time_us','INTEGER')),(('run_id','simulation_runs.run_id'),))
_declare('ordering_schedules',s.OrderingScheduleV1,(('schedule_id','TEXT'),),(('run_id','TEXT'),('schedule_slot','INTEGER')),(('run_id','simulation_runs.run_id'),))
_declare('commit_batches',s.CommitBatchV1,(('batch_id','TEXT'),),(('run_id','TEXT'),('schedule_id','TEXT')),(('schedule_id','ordering_schedules.schedule_id'),))
_declare('commit_commands',s.CommitCommandV1,(('command_id','TEXT'),),(('batch_id','TEXT'),('producer_principal_id','TEXT'),('command_schema_id','TEXT'),('command_local_ordinal','INTEGER')),(('batch_id','commit_batches.batch_id'),('producer_principal_id','principals.principal_id'),('command_schema_id','command_schemas.command_schema_id')))
_declare('commit_requests',s.CommitRequestV1,(('commit_request_id','TEXT'),),(('run_id','TEXT'),('batch_id','TEXT')),(('batch_id','commit_batches.batch_id'),))
_declare('events',s.EventV1,(('event_id','TEXT'),),(('run_id','TEXT'),('sequence','INTEGER'),('commit_request_id','TEXT'),('event_type','TEXT'),('emitter_principal_id','TEXT')),(('commit_request_id','commit_requests.commit_request_id'),('event_type','event_types.event_type'),('emitter_principal_id','principals.principal_id')))
_declare('visibility_grants',s.VisibilityGrantV1,(('grant_id','TEXT'),),tuple((k,'TEXT') for k in ('run_id','source_event_id','granted_by_event_id','principal_id','projection_schema_id'))+(('available_from_sequence','INTEGER'),),(('source_event_id','events.event_id'),('granted_by_event_id','events.event_id'),('principal_id','principals.principal_id'),('projection_schema_id','projection_schemas.projection_schema_id')))
_declare('actor_observations',s.ActorObservationV1,(('observation_id','TEXT'),),(('run_id','TEXT'),('grant_id','TEXT'),('principal_id','TEXT'),('source_event_id','TEXT'),('observed_at_sequence','INTEGER')),(('grant_id','visibility_grants.grant_id'),('principal_id','principals.principal_id'),('source_event_id','events.event_id')))
_declare('evidence_references',s.EvidenceReferenceV1,(('evidence_reference_id','TEXT'),),tuple((k,'TEXT') for k in ('run_id','principal_id','target_source_id','evidence_source_id','created_by_event_id')),(('principal_id','principals.principal_id'),('target_source_id','immutable_sources.source_id'),('evidence_source_id','immutable_sources.source_id'),('created_by_event_id','events.event_id')))
_declare('typed_causal_links',s.TypedCausalLinkV1,(('causal_link_id','TEXT'),),tuple((k,'TEXT') for k in ('run_id','principal_id','source_id','target_id','link_type','created_by_event_id')),(('source_id','immutable_sources.source_id'),('target_id','immutable_sources.source_id'),('principal_id','principals.principal_id'),('link_type','causal_link_types.link_type'),('created_by_event_id','events.event_id')))
_declare('typed_correlation_links',s.TypedCorrelationLinkV1,(('correlation_link_id','TEXT'),),tuple((k,'TEXT') for k in ('run_id','principal_id','left_source_id','right_source_id','link_type','created_by_event_id')),(('left_source_id','immutable_sources.source_id'),('right_source_id','immutable_sources.source_id'),('principal_id','principals.principal_id'),('link_type','correlation_link_types.link_type'),('created_by_event_id','events.event_id')))
_declare('commit_receipts',s.CommitReceiptV1,(('receipt_id','TEXT'),),(('run_id','TEXT'),('commit_request_id','TEXT'),('first_sequence','INTEGER'),('repository_transition_ordinal','INTEGER')),(('commit_request_id','commit_requests.commit_request_id'),))
_declare('repository_transitions',s.RepositoryTransitionRecordV1,(('run_id','TEXT'),('transition_ordinal','INTEGER')))
_declare('event_outbox',s.ImmutableOutboxProjectionV1,(('outbox_id','TEXT'),),(('run_id','TEXT'),('event_sequence','INTEGER'),('event_id','TEXT')),(('event_id','events.event_id'),))
_declare('migration_journals',s.MigrationJournalV1,(('migration_operation_id','TEXT'),))
_declare('snapshot_manifests',s.SnapshotManifestV1,(('snapshot_id','TEXT'),))
_declare('replay_manifests',s.ReplayManifestV1,(('target_repository_terminal','TEXT'),))
_declare('replay_checkpoints',s.ReplayCheckpointV1,(('replay_checkpoint_id','TEXT'),))

TABLES['event_outbox'].append_column(Column('delivery_state',Text,nullable=False))
TABLES['event_outbox'].append_column(Column('attempt_count',Integer,nullable=False))
TABLES['event_outbox'].append_column(Column('materialized_offset',Integer,nullable=True))
TABLES['event_outbox'].append_column(Column('materialized_length',Integer,nullable=True))

TABLES=MappingProxyType(TABLES)
RECORD_MODELS=MappingProxyType(RECORD_MODELS)
PRIMARY_KEYS=MappingProxyType(PRIMARY_KEYS)
INDEX_COLUMNS=MappingProxyType(INDEX_COLUMNS)
FOREIGN_KEYS=MappingProxyType(FOREIGN_KEYS)
REGISTRY_TABLES=('command_schemas','event_types','payload_schemas','projection_schemas','visibility_rules','evidence_role_rules','causal_link_types','correlation_link_types')
OPERATIONAL_TABLES=('migration_journals','snapshot_manifests','replay_manifests','replay_checkpoints')
MUTABLE_TABLES=('schema_meta','engine_state','sequence_head','event_outbox',*OPERATIONAL_TABLES)
APPEND_ONLY_TABLES=tuple(name for name in TABLES if name not in MUTABLE_TABLES)
