"""Checkpoint D crash matrix: real process exits and retained recovery candidates."""

import os
from pathlib import Path
import signal
import time

import pytest

from test_phase05_operational_recovery import (
    operational_source, operational_copy, isolated_root, live_for, file_inventory,
    execution_inputs, occurrence, EngineWriter, db, Phase05Error,
)
from bitcoin_village.engine.replay import replay_snapshot
from bitcoin_village.persistence.outbox import materialize
from bitcoin_village.persistence.repository import audit_repository, logical_snapshot, logical_state_hash
from bitcoin_village.persistence.snapshot import create_snapshot, restore_snapshot, verify_snapshot
from bitcoin_village.persistence.migrations import migrate_repository, BASE_REVISION


def process_crash(action, point):
    """Exit without finally/connection cleanup; a clean exception is a different test."""
    child=os.fork()
    if child==0:
        def die(current):
            if current==point: os._exit(71)
        try:
            action(die)
        except BaseException:
            os._exit(90)
        os._exit(91)
    deadline=time.monotonic()+60
    while True:
        found,status=os.waitpid(child,os.WNOHANG)
        if found:
            assert os.waitstatus_to_exitcode(status)==71, (point,os.waitstatus_to_exitcode(status))
            return
        if time.monotonic()>deadline:
            os.kill(child,signal.SIGKILL)
            os.waitpid(child,0)
            pytest.fail('bounded crash fixture timed out')
        time.sleep(.02)


@pytest.mark.parametrize('point',['before_begin','after_writes','before_commit','after_commit'])
def test_process_crash_sqlite_transaction_is_absent_or_whole(operational_copy,point):
    run,paths,_,original=operational_copy
    def action(hook):
        writer=EngineWriter(run,live_for(run),**execution_inputs(run))
        writer.fail_at=hook
        occurrence(writer,value=7)
    process_crash(action,point)
    with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
        expected=5 if point=='after_commit' else 3
        assert writer.checkpoint.head.last_sequence==expected
        audited=audit_repository(writer.store,run=run,live=writer.live)
        logical=logical_snapshot(audited)
        assert len(logical.events)==expected
        if expected==3: assert logical_state_hash(logical)==original[1]
        writer._connection.rollback()
        raw=paths.jsonl.read_bytes()
        writer.materialize()
        assert paths.jsonl.read_bytes()==raw
        assert len(raw.splitlines())==expected


@pytest.mark.parametrize('point',[
    'before_open','after_open','before_write','during_append','after_append',
    'before_file_fsync','after_file_fsync','before_directory_fsync','after_directory_fsync',
    'before_acknowledgement','before_acknowledgement_commit','after_acknowledgement',
])
@pytest.mark.parametrize('missing',[False,True])
def test_process_crash_outbox_backlog_restarts_exactly_once(operational_copy,point,missing):
    run,paths,_,_=operational_copy
    def action(hook):
        writer=EngineWriter(run,live_for(run),**execution_inputs(run))
        occurrence(writer,value=7)
        if missing: paths.jsonl.unlink()
        materialize(paths,writer.store,fail_at=hook)
    process_crash(action,point)
    with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
        assert writer.checkpoint.head.last_sequence==5
        entries=sorted(writer.store.all('event_outbox'),key=lambda row:row.event_sequence)
        expected=b''.join(bytes.fromhex(row.line_bytes_lowerhex) for row in entries)
        rows=tuple(writer._connection.exec_driver_sql('SELECT * FROM event_outbox ORDER BY event_sequence'))
        writer._connection.rollback()
        for _ in range(3): writer.materialize()
        assert paths.jsonl.read_bytes()==expected
        assert tuple(writer._connection.exec_driver_sql('SELECT * FROM event_outbox ORDER BY event_sequence'))==rows


@pytest.mark.parametrize('point,resumable',[
    ('logical.before_open',True),('logical.during_write',False),('logical.after_write',True),
    ('logical.before_file_fsync',True),('logical.after_file_fsync',True),
    ('logical.before_directory_fsync',True),('after_logical',True),
    ('database.before_backup',True),('database.backup_copy',False),('database.after_backup',False),
    ('database.before_file_fsync',True),('database.after_file_fsync',True),
    ('database.before_directory_fsync',True),('jsonl.during_write',False),
    ('manifest.during_write',False),('inventory.during_write',False),
    ('inventory.after_write',True),('before_pending_fsync',True),('before_publish',True),
    ('after_rename',True),('before_parent_fsync',True),('after_publish',True),
    ('before_registration_commit',True),('after_registration_commit',True),
])
def test_process_crash_snapshot_is_verified_or_preserved(operational_copy,point,resumable):
    run,paths,source,_=operational_copy
    source_before=file_inventory(paths.snapshots/source.manifest.snapshot_id)
    def action(hook):
        writer=EngineWriter(run,live_for(run),**execution_inputs(run))
        occurrence(writer,value=7)
        create_snapshot(writer,fail_at=hook)
    process_crash(action,point)
    with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
        assert writer.checkpoint.head.last_sequence==5
        before=file_inventory(paths.snapshots)
        if not resumable:
            with pytest.raises(Phase05Error): create_snapshot(writer)
            assert file_inventory(paths.snapshots)==before
        else:
            result=create_snapshot(writer)
            assert len(result.logical.events)==5
            assert verify_snapshot(paths,result.manifest.snapshot_id,
                trusted_terminal=writer.checkpoint.head.repository_terminal_sha256).manifest==result.manifest
            assert writer.store.get('snapshot_manifests',result.manifest.snapshot_id)==result.manifest
            writer._connection.rollback()
            assert create_snapshot(writer).manifest==result.manifest
    assert file_inventory(paths.snapshots/source.manifest.snapshot_id)==source_before


@pytest.mark.parametrize('point,resumable',[
    ('event-engine-v1.sqlite3.before_open',True),('event-engine-v1.sqlite3.during_write',False),
    ('event-engine-v1.sqlite3.after_write',True),('event-engine-v1.sqlite3.before_file_fsync',True),
    ('event-engine-v1.sqlite3.before_directory_fsync',True),
    ('snapshot-artifacts-v1.json.during_write',False),('before_pending_fsync',True),
    ('before_publish',True),('after_rename',True),('before_parent_fsync',True),('after_publish',True),
])
def test_process_crash_restore_preserves_source_and_never_promotes_partial(operational_copy,point,resumable):
    _,paths,source,_=operational_copy
    original=file_inventory(paths.snapshots)
    main=paths.database.read_bytes()
    args=dict(trusted_terminal=source.manifest.repository_terminal)
    process_crash(lambda hook: restore_snapshot(paths,source.manifest.snapshot_id,fail_at=hook,**args),point)
    pending=paths.replay/source.manifest.repository_terminal[7:]/'restore-v1.pending'
    before=file_inventory(pending) if pending.exists() else {}
    if resumable:
        result=restore_snapshot(paths,source.manifest.snapshot_id,**args)
        assert result.logical==source.logical
        assert restore_snapshot(paths,source.manifest.snapshot_id,**args).manifest==source.manifest
    else:
        with pytest.raises(Phase05Error): restore_snapshot(paths,source.manifest.snapshot_id,**args)
        assert file_inventory(pending)==before
    assert file_inventory(paths.snapshots)==original and paths.database.read_bytes()==main


@pytest.mark.parametrize('point',[
    'before_initialization_commit','after_initialization_commit','after_initialization_checkpoint',
    'before_transition_commit','after_transition_commit','after_transition_checkpoint',
    'before_publish','after_rename','after_parent_fsync','after_manifest_publish','after_pointer_removal',
])
def test_process_crash_replay_resumes_or_preserves_attempt(operational_copy,point):
    _,paths,source,_=operational_copy
    original=file_inventory(paths.snapshots)
    terminal=source.manifest.repository_terminal
    process_crash(lambda hook: replay_snapshot(paths,source.manifest.snapshot_id,
        trusted_terminal=terminal,fail_at=hook),point)
    result=replay_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=terminal)
    assert result.manifest.candidate_logical_state_sha256==source.manifest.logical_state_sha256
    assert result.manifest.publication_status=='published'
    assert not (paths.replay/terminal[7:]/'active-attempt-v1.json').exists()
    assert replay_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=terminal).applied_transitions==0
    assert file_inventory(paths.snapshots)==original


@pytest.mark.parametrize('point,resumable',[
    ('before_source_close',True),('prepared',True),('source_checkpointed',True),
    ('candidate_backup.backup_copy',False),('after_candidate_revision',False),
    ('before_candidate_commit',False),('candidate_commit',True),
    ('candidate_validated',True),('candidate_checkpointed',True),
    ('backup.during_write',False),('backup.after_write',True),('backup.before_file_fsync',True),
    ('backup.before_directory_fsync',True),('publication_ready',True),('before_replace',True),
    ('after_replace_before_fsync',True),('after_replace',True),('published_validated',True),
    ('during_wal_reenable',False),('wal_reenabled',True),('complete',True),
])
def test_process_crash_migration_backup_wal_and_publication(operational_copy,point,resumable):
    run,paths,_,_=operational_copy
    def action(hook):
        writer=EngineWriter(run,live_for(run),**execution_inputs(run))
        migrate_repository(writer,BASE_REVISION,fail_at=hook)
    process_crash(action,point)
    if resumable:
        with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
            assert writer.checkpoint.schema_meta.current_schema_revision==BASE_REVISION
            assert writer.checkpoint.head.last_transition_ordinal==3
            assert writer.checkpoint.head.last_sequence==3
            assert not (paths.migration/'active-operation-v1.json').exists()
            operation=next((paths.migration/'operations').iterdir())
            assert (operation/'event-engine-v1.pre-migration.sqlite3').is_file()
    else:
        before=file_inventory(paths.migration)
        with pytest.raises(Phase05Error): EngineWriter(run,live_for(run),**execution_inputs(run))
        assert file_inventory(paths.migration)==before
        assert (paths.migration/'active-operation-v1.json').exists()
