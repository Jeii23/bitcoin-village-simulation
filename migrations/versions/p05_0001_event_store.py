"""Manually reviewed Phase 5 event-store schema and closed registry initialization."""
from alembic import op
from sqlalchemy import text

revision = 'p05_0001_event_store'
down_revision = None
branch_labels = None
depends_on = None

UPGRADE_SQL = (
    'CREATE TABLE schema_meta (run_id TEXT PRIMARY KEY NOT NULL REFERENCES simulation_runs(run_id), database_generation_id TEXT NOT NULL, run_creation_schema_revision TEXT NOT NULL, run_creation_migration_manifest_sha256 TEXT NOT NULL, current_schema_revision TEXT NOT NULL, current_schema_manifest_sha256 TEXT NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE simulation_runs (run_id TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE principals (principal_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL REFERENCES simulation_runs(run_id), principal_kind TEXT NOT NULL CHECK(principal_kind IN (\'engine\',\'actor\')), principal_ordinal INTEGER NOT NULL CHECK((principal_kind=\'engine\' AND principal_ordinal=0) OR (principal_kind=\'actor\' AND principal_ordinal BETWEEN 0 AND 14)), record_json TEXT NOT NULL, UNIQUE(run_id, principal_kind, principal_ordinal)) STRICT',
    'CREATE TABLE prehistory_sources (source_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL REFERENCES simulation_runs(run_id), record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE engine_state (run_id TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE sequence_head (run_id TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE command_schemas (command_schema_id TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE event_types (event_type TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE payload_schemas (payload_schema_id TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE projection_schemas (projection_schema_id TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE visibility_rules (visibility_rule_id TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE evidence_role_rules (event_type TEXT NOT NULL, principal_kind TEXT NOT NULL, evidence_role TEXT NOT NULL, target_source_type TEXT NOT NULL, evidence_source_type TEXT NOT NULL, record_json TEXT NOT NULL, PRIMARY KEY(event_type, principal_kind, evidence_role, target_source_type, evidence_source_type)) STRICT',
    'CREATE TABLE causal_link_types (link_type TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE correlation_link_types (link_type TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE immutable_sources (source_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL REFERENCES simulation_runs(run_id), source_type TEXT NOT NULL, created_at_sequence INTEGER NOT NULL CHECK(created_at_sequence>=0), created_at_time_us INTEGER NOT NULL CHECK(created_at_time_us>=0), record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE ordering_schedules (schedule_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL REFERENCES simulation_runs(run_id), schedule_slot INTEGER NOT NULL CHECK(schedule_slot>=0), record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE commit_batches (batch_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL, schedule_id TEXT NOT NULL UNIQUE REFERENCES ordering_schedules(schedule_id), record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE commit_commands (command_id TEXT PRIMARY KEY NOT NULL, batch_id TEXT NOT NULL REFERENCES commit_batches(batch_id), producer_principal_id TEXT NOT NULL REFERENCES principals(principal_id), command_schema_id TEXT NOT NULL REFERENCES command_schemas(command_schema_id), command_local_ordinal INTEGER NOT NULL CHECK(command_local_ordinal>=0), record_json TEXT NOT NULL, UNIQUE(batch_id,producer_principal_id,command_local_ordinal)) STRICT',
    'CREATE TABLE commit_requests (commit_request_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL, batch_id TEXT NOT NULL UNIQUE REFERENCES commit_batches(batch_id), record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE events (event_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL, sequence INTEGER NOT NULL CHECK(sequence>=1), commit_request_id TEXT NOT NULL REFERENCES commit_requests(commit_request_id), event_type TEXT NOT NULL REFERENCES event_types(event_type), emitter_principal_id TEXT NOT NULL REFERENCES principals(principal_id), record_json TEXT NOT NULL, UNIQUE(run_id,sequence)) STRICT',
    'CREATE TABLE visibility_grants (grant_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL, source_event_id TEXT NOT NULL REFERENCES events(event_id), granted_by_event_id TEXT NOT NULL REFERENCES events(event_id), principal_id TEXT NOT NULL REFERENCES principals(principal_id), projection_schema_id TEXT NOT NULL REFERENCES projection_schemas(projection_schema_id), available_from_sequence INTEGER NOT NULL CHECK(available_from_sequence>=1), record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE actor_observations (observation_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL, grant_id TEXT NOT NULL UNIQUE REFERENCES visibility_grants(grant_id), principal_id TEXT NOT NULL REFERENCES principals(principal_id), source_event_id TEXT NOT NULL REFERENCES events(event_id), observed_at_sequence INTEGER NOT NULL CHECK(observed_at_sequence>=1), record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE evidence_references (evidence_reference_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL, principal_id TEXT NOT NULL REFERENCES principals(principal_id), target_source_id TEXT NOT NULL REFERENCES immutable_sources(source_id), evidence_source_id TEXT NOT NULL REFERENCES immutable_sources(source_id), created_by_event_id TEXT NOT NULL REFERENCES events(event_id), record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE typed_causal_links (causal_link_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL, principal_id TEXT NOT NULL REFERENCES principals(principal_id), source_id TEXT NOT NULL REFERENCES immutable_sources(source_id), target_id TEXT NOT NULL REFERENCES immutable_sources(source_id), link_type TEXT NOT NULL REFERENCES causal_link_types(link_type), created_by_event_id TEXT NOT NULL REFERENCES events(event_id), record_json TEXT NOT NULL, CHECK(source_id<>target_id), UNIQUE(run_id,principal_id,source_id,target_id,link_type)) STRICT',
    'CREATE TABLE typed_correlation_links (correlation_link_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL, principal_id TEXT NOT NULL REFERENCES principals(principal_id), left_source_id TEXT NOT NULL REFERENCES immutable_sources(source_id), right_source_id TEXT NOT NULL REFERENCES immutable_sources(source_id), link_type TEXT NOT NULL REFERENCES correlation_link_types(link_type), created_by_event_id TEXT NOT NULL REFERENCES events(event_id), record_json TEXT NOT NULL, CHECK(left_source_id<>right_source_id), UNIQUE(run_id,left_source_id,right_source_id,link_type)) STRICT',
    'CREATE TABLE commit_receipts (receipt_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL, commit_request_id TEXT NOT NULL UNIQUE REFERENCES commit_requests(commit_request_id), first_sequence INTEGER NOT NULL CHECK(first_sequence>=1), repository_transition_ordinal INTEGER NOT NULL CHECK(repository_transition_ordinal>=1), record_json TEXT NOT NULL, UNIQUE(run_id,repository_transition_ordinal)) STRICT',
    'CREATE TABLE repository_transitions (run_id TEXT NOT NULL, transition_ordinal INTEGER NOT NULL CHECK(transition_ordinal>=0), record_json TEXT NOT NULL, PRIMARY KEY(run_id,transition_ordinal)) STRICT',
    'CREATE TABLE event_outbox (outbox_id TEXT PRIMARY KEY NOT NULL, run_id TEXT NOT NULL, event_sequence INTEGER NOT NULL CHECK(event_sequence>=1), event_id TEXT NOT NULL UNIQUE REFERENCES events(event_id), record_json TEXT NOT NULL, delivery_state TEXT NOT NULL CHECK(delivery_state IN (\'pending\',\'delivered\')), attempt_count INTEGER NOT NULL CHECK(attempt_count>=0), materialized_offset INTEGER, materialized_length INTEGER, UNIQUE(run_id,event_sequence)) STRICT',
    'CREATE TABLE migration_journals (migration_operation_id TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE snapshot_manifests (snapshot_id TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE replay_manifests (target_repository_terminal TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE TABLE replay_checkpoints (replay_checkpoint_id TEXT PRIMARY KEY NOT NULL, record_json TEXT NOT NULL) STRICT',
    'CREATE INDEX source_coordinate_idx ON immutable_sources(run_id,created_at_time_us,created_at_sequence)',
    'CREATE INDEX event_request_idx ON events(commit_request_id,sequence)',
    'CREATE INDEX observation_principal_idx ON actor_observations(principal_id,observed_at_sequence)',
    'CREATE INDEX evidence_forward_idx ON evidence_references(target_source_id,evidence_source_id)',
    'CREATE INDEX causal_forward_idx ON typed_causal_links(source_id,target_id)',
    'CREATE INDEX grant_principal_idx ON visibility_grants(principal_id,available_from_sequence)',
)

# Reverse dependency order is explicit; authoritative data can never take this path.
DROP_TABLES = ('replay_checkpoints','replay_manifests','snapshot_manifests','migration_journals','event_outbox','repository_transitions','commit_receipts','typed_correlation_links','typed_causal_links','evidence_references','actor_observations','visibility_grants','events','commit_requests','commit_commands','commit_batches','ordering_schedules','immutable_sources','correlation_link_types','causal_link_types','evidence_role_rules','visibility_rules','projection_schemas','payload_schemas','event_types','command_schemas','sequence_head','engine_state','prehistory_sources','principals','simulation_runs','schema_meta')
DOWNGRADE_SQL = tuple('DROP TABLE '+name for name in DROP_TABLES)


def upgrade():
    from bitcoin_village.persistence.canonical import canonical_json
    from bitcoin_village.persistence.models import PRIMARY_KEYS, REGISTRY_TABLES, closed_registries
    for statement in UPGRADE_SQL:
        op.execute(statement)
    registries=closed_registries()
    for table in REGISTRY_TABLES:
        keys=PRIMARY_KEYS[table]
        names=(*keys,'record_json')
        statement=text('INSERT INTO '+table+' ('+','.join(names)+') VALUES ('+','.join(':'+name for name in names)+')')
        for row in getattr(registries,table):
            values={key:getattr(row,key) for key in keys}
            values['record_json']=canonical_json(row).decode('ascii')
            op.get_bind().execute(statement,values)


def downgrade():
    if op.get_bind().execute(text('SELECT count(*) FROM simulation_runs')).scalar_one():
        raise RuntimeError('migration_downgrade_would_lose_data')
    for statement in DOWNGRADE_SQL:
        op.execute(statement)
