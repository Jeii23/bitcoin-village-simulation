"""Manual append-only and immutable-column guards; this is the sole Phase 5 head."""
from alembic import op

revision = 'p05_0002_append_only_guards'
down_revision = 'p05_0001_event_store'
branch_labels = None
depends_on = None

APPEND_ONLY = ('simulation_runs','principals','prehistory_sources','command_schemas','event_types','payload_schemas','projection_schemas','visibility_rules','evidence_role_rules','causal_link_types','correlation_link_types','immutable_sources','ordering_schedules','commit_batches','commit_commands','commit_requests','events','visibility_grants','actor_observations','evidence_references','typed_causal_links','typed_correlation_links','commit_receipts','repository_transitions','snapshot_manifests','replay_checkpoints')
REGISTRIES = ('command_schemas','event_types','payload_schemas','projection_schemas','visibility_rules','evidence_role_rules','causal_link_types','correlation_link_types')
UPGRADE_SQL = tuple('CREATE TRIGGER '+table+'_'+action.lower()+'_guard BEFORE '+action+' ON '+table+" BEGIN SELECT RAISE(ABORT,'repository_invalid'); END" for table in APPEND_ONLY for action in ('UPDATE','DELETE')) + tuple('CREATE TRIGGER '+table+'_insert_guard BEFORE INSERT ON '+table+" BEGIN SELECT RAISE(ABORT,'registry_closed'); END" for table in REGISTRIES) + (
    "CREATE TRIGGER event_outbox_immutable_guard BEFORE UPDATE OF outbox_id,run_id,event_sequence,event_id,record_json ON event_outbox BEGIN SELECT RAISE(ABORT,'repository_invalid'); END",
    "CREATE TRIGGER event_outbox_delete_guard BEFORE DELETE ON event_outbox BEGIN SELECT RAISE(ABORT,'repository_invalid'); END",
    "CREATE TRIGGER schema_meta_creation_guard BEFORE UPDATE ON schema_meta WHEN NEW.run_id<>OLD.run_id OR NEW.run_creation_schema_revision<>OLD.run_creation_schema_revision OR NEW.run_creation_migration_manifest_sha256<>OLD.run_creation_migration_manifest_sha256 OR json_extract(NEW.record_json,'$.run_creation_schema_revision') IS NOT json_extract(OLD.record_json,'$.run_creation_schema_revision') OR json_extract(NEW.record_json,'$.run_creation_migration_manifest_sha256') IS NOT json_extract(OLD.record_json,'$.run_creation_migration_manifest_sha256') BEGIN SELECT RAISE(ABORT,'run_creation_schema_mismatch'); END",
    "CREATE TRIGGER schema_meta_delete_guard BEFORE DELETE ON schema_meta BEGIN SELECT RAISE(ABORT,'repository_invalid'); END",
    "CREATE TRIGGER engine_state_identity_guard BEFORE UPDATE ON engine_state WHEN NEW.run_id<>OLD.run_id OR json_extract(NEW.record_json,'$.epoch_time_us') IS NOT json_extract(OLD.record_json,'$.epoch_time_us') OR json_extract(NEW.record_json,'$.run_id') IS NOT json_extract(OLD.record_json,'$.run_id') OR json_extract(NEW.record_json,'$.phase_id') IS NOT json_extract(OLD.record_json,'$.phase_id') OR json_extract(NEW.record_json,'$.phase_ordinal') IS NOT json_extract(OLD.record_json,'$.phase_ordinal') BEGIN SELECT RAISE(ABORT,'repository_invalid'); END",
    "CREATE TRIGGER engine_state_delete_guard BEFORE DELETE ON engine_state BEGIN SELECT RAISE(ABORT,'repository_invalid'); END",
    "CREATE TRIGGER sequence_head_delete_guard BEFORE DELETE ON sequence_head BEGIN SELECT RAISE(ABORT,'repository_invalid'); END",
    "CREATE TRIGGER migration_journals_final_update_guard BEFORE UPDATE ON migration_journals WHEN json_extract(OLD.record_json,'$.state')='complete' BEGIN SELECT RAISE(ABORT,'repository_invalid'); END",
    "CREATE TRIGGER migration_journals_delete_guard BEFORE DELETE ON migration_journals BEGIN SELECT RAISE(ABORT,'repository_invalid'); END",
)
TRIGGER_NAMES = tuple(statement.split()[2] for statement in UPGRADE_SQL)
DOWNGRADE_SQL = tuple('DROP TRIGGER '+name for name in reversed(TRIGGER_NAMES))


def upgrade():
    for statement in UPGRADE_SQL:
        op.execute(statement)


def downgrade():
    for statement in DOWNGRADE_SQL:
        op.execute(statement)
