"""Reviewed Phase 5 main-only migration publication and recovery."""

from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'unit'))
from test_phase05_repository import test_run, execution_inputs, isolated_root, initialize_event, occurrence

from bitcoin_village.engine.writer import EngineWriter
from bitcoin_village.persistence.canonical import Phase05Error, canonical_json
from bitcoin_village.persistence.migrations import HEAD, migrate_repository
from bitcoin_village.persistence.repository import audit_repository, logical_snapshot, logical_state_hash
from bitcoin_village.persistence.snapshot import create_snapshot, verify_snapshot


def test_data_bearing_round_trip_preserves_history(isolated_root):
    from bitcoin_village.engine.replay import replay_snapshot
    from bitcoin_village.domain import event_schemas as s
    from bitcoin_village.persistence.canonical import parse_standalone_json,standalone_json
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        occurrence(writer)
        writer.materialize()
        before=create_snapshot(writer)
        first=writer.store.all('repository_transitions')
        receipts=writer.store.all('commit_receipts')
        writer._connection.rollback()
        down=migrate_repository(writer,'p05_0001_event_store')
        assert down.state=='complete'
        assert writer.checkpoint.head.last_sequence==3
        assert writer.checkpoint.schema_meta.current_schema_revision=='p05_0001_event_store'
        up=migrate_repository(writer,HEAD)
        assert up.state=='complete'
        assert writer.store.all('repository_transitions')[:len(first)]==first
        assert writer.store.all('commit_receipts')==receipts
        assert writer.paths.jsonl.read_bytes()==(before.path/'events-v1.jsonl').read_bytes()
        writer._connection.rollback()
        after=create_snapshot(writer)
        assert after.manifest.repository_terminal!=before.manifest.repository_terminal
        assert after.manifest.logical_state_sha256!=before.manifest.logical_state_sha256
        assert after.manifest.run_creation_migration_manifest_sha256==before.manifest.run_creation_migration_manifest_sha256
        assert after.manifest.current_schema_manifest_sha256==before.manifest.current_schema_manifest_sha256
        assert after.manifest.target_transition_ordinal==before.manifest.target_transition_ordinal+2
        records=after.logical.repository_transitions
        assert all(type(row.transition.delta) is s.RepositoryMigrationDeltaV1 for row in records[-2:])
        for previous,current in zip(records,records[1:]):
            assert current.transition.repository_terminal_before==previous.repository_terminal_after
        for journal in (writer.paths.migration/'operations').glob('*/migration-journal-v1.json'):
            raw=journal.read_bytes()
            assert standalone_json(parse_standalone_json(raw))==raw
        result=replay_snapshot(writer.paths,after.manifest.snapshot_id,
            trusted_terminal=after.manifest.repository_terminal)
        assert result.manifest.candidate_logical_state_sha256==after.manifest.logical_state_sha256
        assert result.manifest.candidate_repository_terminal==after.manifest.repository_terminal
        assert (result.path/'events-v1.jsonl').read_bytes()==writer.paths.jsonl.read_bytes()
        for path in (*after.path.glob('*.json'),*result.path.glob('*.json')):
            raw=path.read_bytes()
            assert standalone_json(parse_standalone_json(raw,maximum=512*1024*1024))==raw


def test_exact_manual_revision_manifest_and_empty_round_trip(isolated_root,record_property):
    import hashlib
    import json
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from bitcoin_village.persistence import migrations as m,database
    manifest=m.migration_manifest()
    scripts=ScriptDirectory.from_config(Config(str(m.MIGRATION_ROOT/'alembic.ini')))
    assert scripts.get_heads()==[m.HEAD]
    assert scripts.get_bases()==[m.BASE_REVISION]
    assert tuple(row.revision for row in manifest.revisions)==(m.BASE_REVISION,m.HEAD)
    assert {path.stem for path in (m.MIGRATION_ROOT/'versions').glob('*.py')}=={m.BASE_REVISION,m.HEAD}
    hashes=[]
    for ordinal,row in enumerate(manifest.revisions):
        module=m.revision_module(row.revision)
        assert row.down_revision==(None if ordinal==0 else m.BASE_REVISION)
        def digest(raw): return 'sha256:'+hashlib.sha256(raw).hexdigest()
        assert row.script_sha256==digest((m.MIGRATION_ROOT/'versions'/(row.revision+'.py')).read_bytes())
        assert row.upgrade_sql_sha256==digest(('\n'.join(module.UPGRADE_SQL)+'\n').encode('ascii'))
        assert row.downgrade_sql_sha256==digest(('\n'.join(module.DOWNGRADE_SQL)+'\n').encode('ascii'))
        hashes.append(row.model_dump(mode='json'))
    record_property('migration_hashes',json.dumps(hashes,sort_keys=True))
    path=isolated_root/'empty.sqlite3'
    for revision in (m.BASE_REVISION,m.HEAD,m.BASE_REVISION,'base',m.HEAD):
        m.apply_revision(path,revision)
        engine=database.database_engine(path,readonly=True)
        try:
            with engine.connect() as connection:
                if revision=='base':
                    assert connection.exec_driver_sql('SELECT count(*) FROM alembic_version').scalar_one()==0
                    assert connection.exec_driver_sql("SELECT name FROM sqlite_schema WHERE type='table'").all()==[('alembic_version',)]
                else:
                    m.validate_schema(connection,revision)
                    assert connection.exec_driver_sql('SELECT count(*) FROM simulation_runs').scalar_one()==0
        finally: engine.dispose()
    for revision in ('head','p05_0003_future','p06_0001_economy'):
        with pytest.raises(Phase05Error,match='schema_revision_mismatch'): m.apply_revision(path,revision)


def test_data_dropping_downgrade_rejected_without_mutation(isolated_root):
    from bitcoin_village.persistence.migrations import apply_revision
    from test_phase05_atomic_writer import raw_inventory
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        before=raw_inventory(writer)
        with pytest.raises(Phase05Error,match='migration_downgrade_would_lose_data'):
            migrate_repository(writer,'base')
        writer._connection.rollback()
        assert raw_inventory(writer)==before
        paths=writer.paths
    with pytest.raises(Phase05Error,match='migration_downgrade_would_lose_data'):
        apply_revision(paths.database,'base')


def test_ordinary_commit_requires_guarded_head(isolated_root):
    from test_phase05_atomic_writer import raw_inventory
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        migrate_repository(writer,'p05_0001_event_store')
        before=raw_inventory(writer)
        with pytest.raises(Phase05Error,match='schema_revision_mismatch'):
            occurrence(writer)
        assert raw_inventory(writer)==before


@pytest.mark.parametrize('point',['prepared','source_checkpointed','candidate_validated','candidate_checkpointed',
    'publication_ready','after_replace','published_validated','wal_reenabled','complete'])
def test_exact_journal_resumes_once(isolated_root,point):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        terminal=writer.checkpoint.head.repository_terminal_sha256
        with pytest.raises(Phase05Error): migrate_repository(writer,'p05_0001_event_store',fail_at=point)
        paths=writer.paths
        assert (paths.migration/'active-operation-v1.json').exists()
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run)) as writer:
        assert writer.checkpoint.head.last_transition_ordinal==2
        assert writer.checkpoint.head.last_sequence==1
        assert writer.checkpoint.schema_meta.current_schema_revision=='p05_0001_event_store'
        assert writer.checkpoint.head.repository_terminal_sha256!=terminal
        assert not (paths.migration/'active-operation-v1.json').exists()
        journals=list((paths.migration/'operations').glob('*/migration-journal-v1.json'))
        assert len(journals)==1
        journal=__import__('json').loads(journals[0].read_bytes())
        assert journal['state']=='complete' and journal['required_candidate_sidecars']==[]


@pytest.mark.parametrize('suffix',['-wal','-shm'])
def test_stale_final_sidecars_preserved_and_rejected(isolated_root,suffix):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        with pytest.raises(Phase05Error):
            migrate_repository(writer,'p05_0001_event_store',fail_at='publication_ready')
        paths=writer.paths
    sidecar=Path(str(paths.database)+suffix)
    sidecar.write_bytes(b'')
    sidecar.chmod(0o600)
    main=paths.database.read_bytes()
    run,live=test_run()
    with pytest.raises(Phase05Error,match='migration_sidecar_conflict'):
        EngineWriter(run,live,**execution_inputs(run))
    assert sidecar.exists() and sidecar.read_bytes()==b''
    assert paths.database.read_bytes()==main
