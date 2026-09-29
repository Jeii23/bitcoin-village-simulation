"""Typed row storage, immutable sources, and repository transition integrity."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Iterable

from sqlalchemy import and_, select, text
from sqlalchemy.exc import SQLAlchemyError

from bitcoin_village.domain import event_schemas as s
from bitcoin_village.engine.clock import initial_state, apply_event
from bitcoin_village.engine.randomness import prehistory_source_id, verify_principal_mapping
from .canonical import HashWork, Phase05Error, canonical_json, content_hash, content_identifier, domain_bytes, parse_json, raw_digest, safe_boundary, sha256
from .database import RepositoryPaths, WriterLock, database_engine
from .migrations import HEAD, apply_revision, generation_id, operation_id, manifest_hash, migration_manifest, validate_schema
from .models import TABLES, RECORD_MODELS, PRIMARY_KEYS, INDEX_COLUMNS, REGISTRY_TABLES, OPERATIONAL_TABLES, EVENT_RULES, closed_registries, registry_hashes


def chain_anchor(run: s.SimulationRunV1, kind: str) -> str:
    domains={'event':'bvs-phase05-event-chain-anchor-v1','export':'bvs-phase05-jsonl-chain-anchor-v1','repository':'bvs-phase05-repository-chain-anchor-v1'}
    return sha256(domain_bytes(domains[kind])+raw_digest(run.run_id,'run_sha256:')+raw_digest(run.run_input.run_creation_migration_manifest_sha256,'sha256:'))


def transition_record(transition: s.RepositoryTransitionV1) -> s.RepositoryTransitionRecordV1:
    digest=sha256(domain_bytes('bvs-phase05-repository-transition-v1')+canonical_json(transition))
    terminal=sha256(domain_bytes('bvs-phase05-repository-transition-chain-v1')+raw_digest(transition.repository_terminal_before,'sha256:')+raw_digest(digest,'sha256:'))
    return s.make(s.RepositoryTransitionRecordV1,transition=transition,transition_sha256=digest,repository_terminal_after=terminal)


def _row_values(table: str, record: s.StrictV1, run_id: str):
    values={}
    for name in (*PRIMARY_KEYS[table],*INDEX_COLUMNS[table]):
        if table=='schema_meta' and name=='run_id': value=run_id
        elif table=='repository_transitions': value=getattr(record.transition,name)
        elif table=='commit_batches' and name=='schedule_id': value=record.ordering_schedule.schedule_id
        elif table=='commit_requests' and name=='batch_id': value=record.batch.batch_id
        else: value=getattr(record,name)
        values[name]=value
    values['record_json']=canonical_json(record).decode('ascii')
    if table=='event_outbox':
        values.update(delivery_state='pending',attempt_count=0,materialized_offset=None,materialized_length=None)
    return values


def row_key(table: str, record: s.StrictV1, run_id: str) -> tuple:
    values=_row_values(table,record,run_id)
    return tuple(values[name] for name in PRIMARY_KEYS[table])


def source_record(record: s.StrictV1, *, source_type: str, run_id: str, sequence: int, time_us: int,
                  owner: str | None, information_class: str) -> s.ImmutableSourceV1:
    id_fields={'event':'event_id','observation':'observation_id','prehistory':'source_id','evidence_reference':'evidence_reference_id','causal_link':'causal_link_id','correlation_link':'correlation_link_id'}
    identity=getattr(record,id_fields[source_type])
    return s.make(s.ImmutableSourceV1,source_id=identity,run_id=run_id,source_type=source_type,
        created_at_sequence=sequence,created_at_time_us=time_us,owner_principal_id=owner,
        information_class=information_class,content_sha256=content_hash(record),
        underlying_record_type=source_type,underlying_record_id=identity)


def standalone_source(identity: s.ImmutableSourceIdentityInputV1) -> s.ImmutableSourceV1:
    """The reviewed content-ID primitive; it grants no repository insertion right."""
    identity=s.ImmutableSourceIdentityInputV1.model_validate(identity.model_dump())
    if identity.underlying_record_id is not None:
        raise Phase05Error('source_type_invalid')
    return s.ImmutableSourceV1.model_validate({**identity.model_dump(),
        'source_id':content_identifier('source_sha256:','bvs-phase05-immutable-source-id-v1',identity)})


class RowStore:
    """Internal storage port; only the engine writer owns a writable connection."""
    def __init__(self, connection, run_id: str):
        self.connection=connection
        self.run_id=run_id
        self.write_steps=0
        self.fail_after=None

    def _failure_point(self):
        self.write_steps+=1
        if self.fail_after==self.write_steps:
            raise Phase05Error('repository_invalid')

    def get(self, table: str, *key):
        relation=TABLES[table]
        if len(key)!=len(PRIMARY_KEYS[table]):
            raise Phase05Error('repository_invalid')
        row=self.connection.execute(select(relation).where(and_(*(relation.c[name]==value for name,value in zip(PRIMARY_KEYS[table],key))))).mappings().one_or_none()
        if row is None: return None
        return self.decode(table,row)

    def decode(self, table: str, row):
        try:
            record=RECORD_MODELS[table].model_validate(parse_json(row['record_json'].encode('ascii')))
            expected=_row_values(table,record,self.run_id)
            if any(row[name]!=expected[name] for name in (*PRIMARY_KEYS[table],*INDEX_COLUMNS[table])):
                raise Phase05Error('repository_invalid')
            return record
        except Phase05Error: raise
        except Exception:
            raise Phase05Error('repository_invalid') from None

    def all(self, table: str):
        relation=TABLES[table]
        rows=self.connection.execute(select(relation).order_by(*(relation.c[key] for key in PRIMARY_KEYS[table]))).mappings()
        return tuple(self.decode(table,row) for row in rows)

    def insert(self, table: str, record: s.StrictV1):
        if type(record) is not RECORD_MODELS[table]:
            raise Phase05Error('repository_invalid')
        key=row_key(table,record,self.run_id)
        existing=self.get(table,*key)
        if existing is not None:
            # Ordinary inserts never silently accept duplicate authoritative rows.
            raise Phase05Error('identifier_collision')
        try:
            self.connection.execute(TABLES[table].insert().values(**_row_values(table,record,self.run_id)))
            self._failure_point()
        except SQLAlchemyError:
            raise Phase05Error('repository_invalid') from None

    def update_control(self, table: str, record: s.StrictV1):
        if table not in ('schema_meta','engine_state','sequence_head') or type(record) is not RECORD_MODELS[table]:
            raise Phase05Error('repository_invalid')
        relation=TABLES[table]
        values=_row_values(table,record,self.run_id)
        try:
            result=self.connection.execute(relation.update().where(relation.c.run_id==self.run_id).values(**values))
            if result.rowcount!=1: raise Phase05Error('repository_invalid')
            self._failure_point()
        except SQLAlchemyError:
            raise Phase05Error('repository_invalid') from None


@dataclass(frozen=True)
class Checkpoint:
    state: s.EngineStateV1
    head: s.SequenceHeadV1
    schema_meta: s.SchemaMetaV1


@dataclass
class AuditCounts:
    transitions: int = 0
    rows: int = 0
    reference_edges: int = 0
    transition_bytes: int = 0
    row_bytes: int = 0
    coverage_passes: int = 0
    logical_hashes: int = 0
    sha_calls: int = 0
    sha_bytes: int = 0
    hash_cache_hits: int = 0
    receipts: int = 0


class SourceView:
    """Indexed committed sources plus a bounded current delta."""
    def __init__(self, run: s.SimulationRunV1, principals, store: RowStore | None = None,
                 records=None, *, audit: bool = False):
        self.run=run
        self.principals={p.principal_id:p for p in principals}
        self.store=store
        self.records={} if records is None else records
        self.pending={}
        self.audit=audit
        self.evidence_edges=[]
        self.causal_edges=[]
        self.correlation_pairs=set()

    def _validate_source(self, record: s.ImmutableSourceV1):
        if record.run_id != self.run.run_id:
            raise Phase05Error('source_owner_mismatch')
        prefixes = {'event': 'event', 'observation': 'observation', 'prehistory': 'prehistory',
            'evidence_reference': 'evidence', 'causal_link': 'causal_link', 'correlation_link': 'correlation_link'}
        prefix = prefixes.get(record.source_type) if record.underlying_record_id is not None else 'source'
        if (prefix is None or not record.source_id.startswith(prefix + '_sha256:')
            or record.source_type != record.underlying_record_type
            or (record.underlying_record_id is not None and record.source_id != record.underlying_record_id)):
            raise Phase05Error('source_type_invalid')

    def get(self, source_id: str) -> s.ImmutableSourceV1:
        record=self.pending.get(source_id) or self.records.get(source_id)
        if record is None and self.store is not None:
            record=self.store.get('immutable_sources',source_id)
        if record is None: raise Phase05Error('source_not_found')
        self._validate_source(record)
        return record

    def add(self, source: s.ImmutableSourceV1):
        self._validate_source(source)
        if source.source_id in self.pending or source.source_id in self.records:
            raise Phase05Error('identifier_collision')
        self.pending[source.source_id]=source

    def visible(self, source_id: str, principal_id: str, *, sequence: int, time_us: int):
        source=self.get(source_id)
        principal=self.principals.get(principal_id)
        if principal is None or principal.run_id != self.run.run_id: raise Phase05Error('source_owner_mismatch')
        if (source.created_at_time_us,source.created_at_sequence)>(time_us,sequence):
            raise Phase05Error('source_future')
        if principal.principal_kind=='actor':
            if source.source_type!='observation': raise Phase05Error('source_type_invalid')
            if source.owner_principal_id!=principal_id: raise Phase05Error('source_owner_mismatch')
            if source.information_class not in ('public','actor_private'): raise Phase05Error('source_invisible')
        elif source.source_type not in ('event','prehistory'):
            raise Phase05Error('source_type_invalid')
        return source

    def validate_evidence(self, evidence: s.EvidenceReferenceV1, event: s.EventV1):
        rule=EVENT_RULES[event.event_type]
        target=self.visible(evidence.target_source_id,evidence.principal_id,sequence=event.sequence,time_us=event.timestamp.simulation_time_us)
        cited=self.visible(evidence.evidence_source_id,evidence.principal_id,sequence=event.sequence,time_us=event.timestamp.simulation_time_us)
        principal=self.principals[evidence.principal_id]
        if principal.principal_kind=='engine' and target.source_type!='event':
            raise Phase05Error('source_type_invalid')
        if evidence.principal_id!=event.emitter_principal_id or evidence.run_id!=event.run_id or evidence.created_by_event_id!=event.event_id or evidence.created_at_sequence!=event.sequence or evidence.created_at_time_us!=event.timestamp.simulation_time_us or principal.principal_kind!=rule.emitter_kind or evidence.evidence_role not in rule.evidence_roles:
            raise Phase05Error('source_type_invalid')
        if target.source_id==cited.source_id: raise Phase05Error('evidence_cycle')
        self._cycle('evidence_references','target_source_id','evidence_source_id',
            self.evidence_edges,target.source_id,cited.source_id,'evidence_cycle')

    def validate_causal(self, link: s.TypedCausalLinkV1, event: s.EventV1):
        source=self.visible(link.source_id,link.principal_id,sequence=event.sequence,time_us=event.timestamp.simulation_time_us)
        target=self.visible(link.target_id,link.principal_id,sequence=event.sequence,time_us=event.timestamp.simulation_time_us)
        if (source.created_at_time_us,source.created_at_sequence)>=(target.created_at_time_us,target.created_at_sequence):
            raise Phase05Error('causal_order_invalid')
        self._link_common(link,event,EVENT_RULES[event.event_type].causal_link_types)
        self._cycle('typed_causal_links','source_id','target_id',
            self.causal_edges,source.source_id,target.source_id,'causal_cycle')

    def _cycle(self, table, left_column, right_column, pending, left, right, code):
        if not self.audit and self.store is None:
            assert_acyclic((*pending, (left, right)), code)
        if not self.audit and self.store is not None:
            parameters={'start':right,'target':left,
                'pending':canonical_json([list(edge) for edge in pending]).decode('ascii')}
            extra=" UNION ALL SELECT json_extract(value,'$[0]'),json_extract(value,'$[1]') FROM json_each(:pending)"
            query=text('WITH RECURSIVE edges(a,b) AS (SELECT '+left_column+','+right_column+' FROM '+table+extra+'), reachable(id) AS (SELECT :start UNION SELECT e.b FROM edges e JOIN reachable r ON e.a=r.id) SELECT 1 FROM reachable WHERE id=:target LIMIT 1')
            if self.store.connection.execute(query,parameters).first():
                raise Phase05Error(code)
        pending.append((left,right))

    def validate_correlation(self, link: s.TypedCorrelationLinkV1, event: s.EventV1):
        self.visible(link.left_source_id,link.principal_id,sequence=event.sequence,time_us=event.timestamp.simulation_time_us)
        self.visible(link.right_source_id,link.principal_id,sequence=event.sequence,time_us=event.timestamp.simulation_time_us)
        self._link_common(link,event,EVENT_RULES[event.event_type].correlation_link_types)
        pair = (link.left_source_id, link.right_source_id, link.link_type)
        if pair in self.correlation_pairs:
            raise Phase05Error('link_type_invalid')
        if not self.audit and self.store is not None:
            relation=TABLES['typed_correlation_links']
            if self.store.connection.execute(select(relation.c.correlation_link_id).where(
                relation.c.left_source_id==link.left_source_id,relation.c.right_source_id==link.right_source_id,
                relation.c.link_type==link.link_type)).first():
                raise Phase05Error('link_type_invalid')
        self.correlation_pairs.add(pair)

    def _link_common(self, link, event, permissions):
        if link.link_type not in permissions: raise Phase05Error('link_type_invalid')
        if link.run_id!=event.run_id or link.created_by_event_id!=event.event_id or link.created_at_sequence!=event.sequence or link.created_at_time_us!=event.timestamp.simulation_time_us:
            raise Phase05Error('source_future')
        if link.principal_id!=event.emitter_principal_id or self.principals[link.principal_id].principal_kind!=EVENT_RULES[event.event_type].emitter_kind:
            raise Phase05Error('source_owner_mismatch')


def assert_acyclic(edges: Iterable[tuple[str,str]], code: str) -> None:
    graph=defaultdict(list)
    incoming=defaultdict(int)
    for left,right in edges:
        graph[left].append(right)
        incoming[right]+=1
        incoming.setdefault(left,0)
    queue=deque(node for node,count in incoming.items() if count==0)
    visited=0
    while queue:
        node=queue.popleft()
        visited+=1
        for target in graph[node]:
            incoming[target]-=1
            if incoming[target]==0: queue.append(target)
    if visited!=len(incoming): raise Phase05Error(code)


def initialization_records(delta: s.RepositoryInitializationDeltaV1):
    yield 'simulation_runs',delta.run
    for record in delta.principals: yield 'principals',record
    for record in delta.prehistory_sources: yield 'prehistory_sources',record
    for record in delta.immutable_sources: yield 'immutable_sources',record


def commit_records(delta: s.CommitDeltaV1, transition: s.RepositoryTransitionRecordV1):
    request=delta.request
    yield 'ordering_schedules',request.batch.ordering_schedule
    yield 'commit_batches',request.batch
    for record in request.ordered_commands: yield 'commit_commands',record
    yield 'commit_requests',request
    for outbox in delta.outbox_entries:
        bundle=outbox.bundle
        yield 'events',bundle.event
        for table,records in (('visibility_grants',bundle.visibility_grants),('actor_observations',bundle.actor_observations),('evidence_references',bundle.evidence_references),('typed_causal_links',bundle.causal_links),('typed_correlation_links',bundle.correlation_links)):
            for record in records: yield table,record
        yield 'event_outbox',outbox
    for record in delta.new_immutable_sources: yield 'immutable_sources',record
    receipt=s.CommitReceiptV1.model_validate({**delta.receipt.model_dump(),'repository_terminal_after':transition.repository_terminal_after})
    yield 'commit_receipts',receipt


def initialization_transition(run: s.SimulationRunV1, principals):
    from .migrations import verify_execution_provenance
    verify_execution_provenance(run)
    verify_principal_mapping(run,principals)
    manifest=migration_manifest()
    if run.run_input.run_creation_schema_revision!=HEAD or run.run_input.run_creation_migration_manifest_sha256!=manifest_hash(manifest):
        raise Phase05Error('run_creation_schema_mismatch')
    registries=closed_registries()
    if registry_hashes(registries)!=(run.run_input.command_registry_sha256,run.run_input.event_registry_sha256,run.run_input.projection_registry_sha256):
        raise Phase05Error('registry_closed')
    generation=s.make(s.DatabaseGenerationIdentityInputV1,run_id=run.run_id,generation_ordinal=0,parent_generation_id=None,current_schema_revision=HEAD,current_schema_manifest_sha256=manifest_hash(manifest))
    schema=s.make(s.SchemaMetaV1,database_generation_id=generation_id(generation),run_creation_schema_revision=HEAD,run_creation_migration_manifest_sha256=manifest_hash(manifest),current_schema_revision=HEAD,current_schema_manifest_sha256=manifest_hash(manifest))
    state=initial_state(run)
    head=s.make(s.SequenceHeadTransitionProjectionV1,run_id=run.run_id,next_sequence=1,last_sequence=0,last_event_hash=chain_anchor(run,'event'),last_export_hash=chain_anchor(run,'export'),last_commit_receipt_id=None,terminal_transition_kind='initialization',last_transition_ordinal=0)
    prehistory=[]
    for number,kind in ((3,'phase3_bootstrap_checkpoint'),(4,'phase4_actor_wallet_adoption')):
        identity=getattr(run.run_input,f'phase{number}_prehistory_source_id')
        digest=getattr(run.run_input,f'phase{number}_prehistory_source_sha256')
        if identity!=prehistory_source_id(kind,digest): raise Phase05Error('prehistory_boundary_invalid')
        prehistory.append(s.make(s.PrehistorySourceV1,source_id=identity,run_id=run.run_id,source_kind=kind,source_sha256=digest,final_block_height=102,behavioral_measurement_start_height=103,behavioral=False))
    prehistory=tuple(sorted(prehistory,key=lambda p:p.source_id))
    sources=tuple(source_record(p,source_type='prehistory',run_id=run.run_id,sequence=0,time_us=run.run_input.epoch_time_us,owner=None,information_class='restricted_research') for p in prehistory)
    delta=s.make(s.RepositoryInitializationDeltaV1,run=run,schema_meta=schema,generation=generation,migration_manifest=manifest,registries=registries,principals=tuple(sorted(principals,key=lambda p:p.principal_id)),prehistory_sources=prehistory,immutable_sources=sources,engine_state=state,sequence_head=head)
    transition=transition_record(s.make(s.RepositoryTransitionV1,run_id=run.run_id,transition_ordinal=0,transition_kind='initialization',repository_terminal_before=chain_anchor(run,'repository'),delta=delta))
    full_head=s.SequenceHeadV1.model_validate({**head.model_dump(),'repository_terminal_sha256':transition.repository_terminal_after})
    return transition, Checkpoint(state,full_head,schema)


def initialize(store: RowStore, run: s.SimulationRunV1, principals) -> Checkpoint:
    transition, checkpoint = initialization_transition(run, principals)
    delta = transition.transition.delta
    for table,record in initialization_records(delta): store.insert(table,record)
    store.insert('schema_meta',checkpoint.schema_meta)
    store.insert('engine_state',checkpoint.state)
    store.insert('sequence_head',checkpoint.head)
    store.insert('repository_transitions',transition)
    return checkpoint


def migration_transition(run, checkpoint, source_generation, target_revision):
    """The sole reviewed data-bearing revision pair, with no event mutation."""
    before = checkpoint.schema_meta
    first = 'p05_0001_event_store'
    if (before.current_schema_revision, target_revision) not in ((HEAD, first), (first, HEAD)):
        raise Phase05Error('schema_revision_mismatch')
    if generation_id(source_generation) != before.database_generation_id:
        raise Phase05Error('repository_invalid')
    previous_manifest = migration_manifest(before.current_schema_revision)
    next_manifest = migration_manifest(target_revision)
    if manifest_hash(previous_manifest) != before.current_schema_manifest_sha256:
        raise Phase05Error('schema_revision_mismatch')
    generation = s.make(s.DatabaseGenerationIdentityInputV1, run_id=run.run_id,
        generation_ordinal=source_generation.generation_ordinal+1,
        parent_generation_id=before.database_generation_id,
        current_schema_revision=target_revision,
        current_schema_manifest_sha256=manifest_hash(next_manifest))
    after = s.make(s.SchemaMetaV1, database_generation_id=generation_id(generation),
        run_creation_schema_revision=before.run_creation_schema_revision,
        run_creation_migration_manifest_sha256=before.run_creation_migration_manifest_sha256,
        current_schema_revision=target_revision, current_schema_manifest_sha256=manifest_hash(next_manifest))
    direction = 'upgrade' if target_revision == HEAD else 'downgrade'
    operation = s.make(s.MigrationOperationIdentityInputV1, run_id=run.run_id,
        source_generation_id=before.database_generation_id, candidate_generation_id=after.database_generation_id,
        source_repository_terminal=checkpoint.head.repository_terminal_sha256,
        current_schema_revision_before=before.current_schema_revision,
        current_schema_revision_after=target_revision,
        current_schema_manifest_sha256_before=before.current_schema_manifest_sha256,
        current_schema_manifest_sha256_after=after.current_schema_manifest_sha256)
    head = s.make(s.SequenceHeadTransitionProjectionV1, run_id=run.run_id,
        next_sequence=checkpoint.head.next_sequence, last_sequence=checkpoint.head.last_sequence,
        last_event_hash=checkpoint.head.last_event_hash, last_export_hash=checkpoint.head.last_export_hash,
        last_commit_receipt_id=checkpoint.head.last_commit_receipt_id,
        terminal_transition_kind='migration', last_transition_ordinal=checkpoint.head.last_transition_ordinal+1)
    delta = s.make(s.RepositoryMigrationDeltaV1, migration_operation_id=operation_id(operation),
        direction=direction, source_generation=source_generation, candidate_generation=generation,
        schema_meta_before=before, schema_meta_after=after,
        migration_manifest_before=previous_manifest, migration_manifest_after=next_manifest,
        engine_state_sha256=checkpoint.state.state_sha256,
        sequence_head_before=s.project(s.SequenceHeadTransitionProjectionV1, checkpoint.head),
        sequence_head_after=head)
    transition = transition_record(s.make(s.RepositoryTransitionV1, run_id=run.run_id,
        transition_ordinal=head.last_transition_ordinal, transition_kind='migration',
        repository_terminal_before=checkpoint.head.repository_terminal_sha256, delta=delta))
    full_head = s.SequenceHeadV1.model_validate({**head.model_dump(),
        'repository_terminal_sha256':transition.repository_terminal_after})
    return transition, Checkpoint(checkpoint.state, full_head, after)


@dataclass(frozen=True)
class AuditedRepository:
    checkpoint: Checkpoint
    counts: AuditCounts
    membership: dict
    schedules: tuple
    inventory: dict
    generation: s.DatabaseGenerationIdentityInputV1


@safe_boundary()
def audit_repository(store: RowStore, *, run: s.SimulationRunV1, live=None,
                     trusted_terminal: str | None = None) -> AuditedRepository:
    """One transition walk and one inventory/graph pass; no prefix snapshots."""
    with HashWork(cache_enabled=True) as work:
        result = _audit_repository(store, run=run, live=live, trusted_terminal=trusted_terminal)
        result.counts.sha_calls = work.calls
        result.counts.sha_bytes = work.bytes_hashed
        result.counts.hash_cache_hits = work.cache_hits
        result.counts.logical_hashes = work.logical_hashes
        return result


def _audit_repository(store, *, run, live, trusted_terminal):
    from bitcoin_village.engine.writer import build_commit, validate_schedule

    counts = AuditCounts()
    inventory = {}
    row_bytes = {}
    covered = set()
    for table in TABLES:
        if table in OPERATIONAL_TABLES:
            continue
        records = store.all(table)
        inventory[table] = records
        for record in records:
            identity = (table, row_key(table, record, run.run_id))
            raw = canonical_json(record)
            if identity in row_bytes:
                raise Phase05Error('identifier_collision')
            # A single cache owns the canonical content hash of every stored row.
            row_bytes[identity] = (raw, sha256(raw))
            counts.rows += 1
            counts.row_bytes += len(raw)

    def cover(table, record):
        identity = (table, row_key(table, record, run.run_id))
        actual = row_bytes.get(identity)
        if actual is None or identity in covered:
            raise Phase05Error('repository_invalid')
        if actual[0] != canonical_json(record):
            if table == 'commit_receipts':
                saved = next(r for r in inventory[table] if r.receipt_id == record.receipt_id)
                if saved.repository_terminal_after != record.repository_terminal_after:
                    raise Phase05Error('receipt_terminal_mismatch')
            raise Phase05Error('repository_invalid')
        covered.add(identity)

    if inventory['simulation_runs'] != (run,) or len(inventory['schema_meta']) != 1:
        raise Phase05Error('repository_invalid')
    current_meta = inventory['schema_meta'][0]
    validate_schema(store.connection, current_meta.current_schema_revision)
    principals = inventory['principals']
    verify_principal_mapping(run, principals, live)
    transitions = inventory['repository_transitions']
    if not transitions:
        raise Phase05Error('repository_invalid')
    expected_initial, checkpoint = initialization_transition(run, principals)
    generation = expected_initial.transition.delta.generation
    if transitions[0] != expected_initial:
        raise Phase05Error('repository_invalid')
    for table, record in initialization_records(expected_initial.transition.delta):
        cover(table, record)
    for table in REGISTRY_TABLES:
        for record in getattr(expected_initial.transition.delta.registries, table):
            cover(table, record)

    sources = {r.source_id:r for r in expected_initial.transition.delta.immutable_sources}
    events_by_id = {}
    events_by_sequence = {}
    membership = {}
    slots = {}
    evidence_edges = []
    causal_edges = []
    correlations = set()
    draws = {}

    def record_draw(draw):
        key = (draw.randomness_class, draw.randomness_context_id, draw.domain, canonical_json(draw.coordinates))
        previous = draws.setdefault(key, draw.output_hex)
        if previous != draw.output_hex:
            raise Phase05Error('randomness_draw_conflict')

    def event_lookup(identity):
        return events_by_sequence.get(identity) if type(identity) is int else events_by_id.get(identity)

    for ordinal, record in enumerate(transitions):
        transition = record.transition
        counts.transitions += 1
        counts.transition_bytes += len(canonical_json(transition))
        if transition.run_id != run.run_id or transition.transition_ordinal != ordinal:
            raise Phase05Error('repository_invalid')
        if ordinal:
            if transition.repository_terminal_before != checkpoint.head.repository_terminal_sha256:
                raise Phase05Error('repository_invalid')
            if transition.transition_kind == 'commit':
                delta = transition.delta
                schedule = delta.request.batch.ordering_schedule
                validate_schedule(schedule, run, principals, live)
                key = canonical_json(schedule.coordinates)
                if schedule.schedule_slot != slots.get(key, 0):
                    raise Phase05Error('commit_order_invalid')
                slots[key] = schedule.schedule_slot+1
                for rank in schedule.seeded_principal_ranks:
                    record_draw(rank.draw)
                view = SourceView(run, principals, records=sources, audit=True)
                derived, expected, receipt, after = build_commit(delta.request, checkpoint, run,
                    principals, view, event_lookup, live=live)
                if expected != record:
                    raise Phase05Error('repository_invalid')
                for table, row in commit_records(derived, expected):
                    cover(table, row)
                counts.receipts += 1
                for outbox in derived.outbox_entries:
                    bundle = outbox.bundle
                    event = bundle.event
                    events_by_id[event.event_id] = event
                    events_by_sequence[event.sequence] = event
                    for draw in event.random_draws:
                        record_draw(draw)
                    evidence_edges.extend((e.target_source_id,e.evidence_source_id) for e in bundle.evidence_references)
                    causal_edges.extend((e.source_id,e.target_id) for e in bundle.causal_links)
                    for link in bundle.correlation_links:
                        pair = (link.left_source_id,link.right_source_id,link.link_type)
                        if pair in correlations:
                            raise Phase05Error('link_type_invalid')
                        correlations.add(pair)
                sources.update(view.pending)
                checkpoint = after
            elif transition.transition_kind == 'migration':
                expected, after = migration_transition(run, checkpoint, generation,
                    transition.delta.schema_meta_after.current_schema_revision)
                if expected != record:
                    raise Phase05Error('repository_invalid')
                generation = expected.transition.delta.candidate_generation
                checkpoint = after
            else:
                raise Phase05Error('repository_invalid')
        cover('repository_transitions', record)
        membership[ordinal] = record.transition_sha256

    cover('schema_meta', checkpoint.schema_meta)
    cover('engine_state', checkpoint.state)
    cover('sequence_head', checkpoint.head)
    # This is the only complete row-coverage enumeration and graph traversal.
    counts.coverage_passes += 1
    if any(identity not in covered for identity in row_bytes):
        raise Phase05Error('repository_invalid')
    assert_acyclic(evidence_edges, 'evidence_cycle')
    assert_acyclic(causal_edges, 'causal_cycle')
    counts.reference_edges = len(evidence_edges)+len(causal_edges)+len(correlations)
    if trusted_terminal is not None and checkpoint.head.repository_terminal_sha256 != trusted_terminal:
        raise Phase05Error('repository_invalid')
    return AuditedRepository(checkpoint, counts, membership, inventory['ordering_schedules'], inventory, generation)


def logical_snapshot(audited: AuditedRepository) -> s.LogicalRepositorySnapshotV1:
    """Explicit full-state gate only; never called by ordinary commits or audits."""
    rows = audited.inventory
    checkpoint = audited.checkpoint
    return s.make(s.LogicalRepositorySnapshotV1,
        migration_manifest=migration_manifest(checkpoint.schema_meta.current_schema_revision),
        schema_meta=checkpoint.schema_meta, registries=closed_registries(), run=rows['simulation_runs'][0],
        principals=rows['principals'], prehistory_sources=rows['prehistory_sources'],
        engine_state=checkpoint.state, sequence_head=checkpoint.head,
        ordering_schedules=rows['ordering_schedules'], commit_batches=rows['commit_batches'],
        commit_commands=rows['commit_commands'], commit_requests=rows['commit_requests'],
        immutable_sources=rows['immutable_sources'], events=tuple(sorted(rows['events'],key=lambda r:r.sequence)),
        visibility_grants=tuple(sorted(rows['visibility_grants'],key=lambda r:(r.available_from_sequence,r.principal_id,r.grant_id))),
        actor_observations=tuple(sorted(rows['actor_observations'],key=lambda r:(r.observed_at_sequence,r.principal_id,r.observation_id))),
        evidence_references=rows['evidence_references'], causal_links=rows['typed_causal_links'],
        correlation_links=rows['typed_correlation_links'],
        commit_receipts=tuple(sorted(rows['commit_receipts'],key=lambda r:r.first_sequence)),
        outbox_entries=tuple(sorted(rows['event_outbox'],key=lambda r:r.event_sequence)),
        repository_transitions=rows['repository_transitions'])


def logical_state_hash(snapshot: s.LogicalRepositorySnapshotV1) -> str:
    return sha256(domain_bytes('bvs-phase05-logical-state-v1')+canonical_json(snapshot))


class ResearchProjections:
    """Trusted research reads; actor callers receive a bound observation port only."""
    @safe_boundary()
    def __init__(self, run_id: str):
        self._paths = RepositoryPaths(run_id)
        self._engine = database_engine(self._paths.database, readonly=True)
        self._connection = self._engine.connect()
        self._store = RowStore(self._connection, run_id)

    def __enter__(self): return self
    def __exit__(self, *_): self.close()

    def close(self):
        self._connection.close()
        self._engine.dispose()

    @safe_boundary()
    def events(self):
        return s.make(s.AuthoritativeEventProjectionV1,
            events=tuple(sorted(self._store.all('events'), key=lambda r:r.sequence)))

    @safe_boundary()
    def bind_actor(self, principal: s.PrincipalV1):
        if type(principal) is not s.PrincipalV1 or principal.principal_kind != 'actor' or self._store.get('principals',principal.principal_id) != principal:
            raise Phase05Error('source_owner_mismatch')
        return ActorObservationPort(self._store, principal.principal_id)

    @safe_boundary()
    def evidence(self):
        return s.make(s.EvidenceGraphProjectionV1, immutable_sources=self._store.all('immutable_sources'),
            evidence_references=self._store.all('evidence_references'),
            causal_links=self._store.all('typed_causal_links'), correlation_links=self._store.all('typed_correlation_links'))

    @safe_boundary()
    def manifest(self):
        return s.make(s.RepositoryManifestProjectionV1, run=self._store.get('simulation_runs',self._store.run_id),
            schema_meta=self._store.get('schema_meta',self._store.run_id), sequence_head=self._store.get('sequence_head',self._store.run_id))

    @safe_boundary()
    def prehistory(self):
        return s.make(s.PrehistoryProjectionV1, prehistory_sources=self._store.all('prehistory_sources'))


class ActorObservationPort:
    def __init__(self, store, principal_id):
        self._store = store
        self._principal_id = principal_id

    @safe_boundary()
    def read(self):
        def owned(table):
            relation = TABLES[table]
            result = self._store.connection.execute(select(relation).where(
                relation.c.principal_id==self._principal_id)).mappings()
            return tuple(self._store.decode(table,row) for row in result)
        return s.make(s.PrincipalObservationProjectionV1, principal_id=self._principal_id,
            visibility_grants=tuple(sorted(owned('visibility_grants'),key=lambda r:(r.available_from_sequence,r.grant_id))),
            actor_observations=tuple(sorted(owned('actor_observations'),key=lambda r:(r.observed_at_sequence,r.observation_id))))
