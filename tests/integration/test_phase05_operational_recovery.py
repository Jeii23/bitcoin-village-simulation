"""Checkpoint D: snapshots, recovery backups, exact replay and live continuation."""

from pathlib import Path
import json
import os
import shutil
import sqlite3
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'unit'))
from test_phase05_repository import test_run, execution_inputs, isolated_root, initialize_event, occurrence

from bitcoin_village.domain import event_schemas as s
from bitcoin_village.engine.randomness import Randomness
from bitcoin_village.engine.writer import EngineWriter
from bitcoin_village.engine.replay import replay_snapshot, replay_restored_snapshot
from bitcoin_village.persistence import database as db
from bitcoin_village.persistence.canonical import Phase05Error, standalone_json, sha256
from bitcoin_village.persistence.repository import RowStore, audit_repository, logical_snapshot, logical_state_hash
from bitcoin_village.persistence.snapshot import (
    BUNDLE_NAMES, LOGICAL_NAME, MANIFEST_NAME, INVENTORY_NAME,
    create_snapshot, verify_snapshot, restore_snapshot, verify_restored_snapshot,
)


def live_for(run, seed=None):
    return Randomness(bytearray(range(32)) if seed is None else seed,
        execution_id=run.run_id,matched=run.matched_scenario,exogenous=run.exogenous_context,
        treatment=run.treatment,treatment_context=run.treatment_context)


def state(writer):
    audited=audit_repository(writer.store,run=writer.run,
        trusted_terminal=writer.checkpoint.head.repository_terminal_sha256)
    logical=logical_snapshot(audited)
    writer._connection.rollback()
    writer.materialize()
    return standalone_json(logical),logical_state_hash(logical),writer.paths.jsonl.read_bytes()


def file_inventory(root):
    return {str(path.relative_to(root)):sha256(path.read_bytes())
        for path in root.rglob('*') if path.is_file()}


@pytest.fixture(scope='module')
def operational_source(tmp_path_factory):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(db,'PROJECT_ROOT',tmp_path_factory.mktemp('d-source'))
        run,live=test_run()
        with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
            initialize_event(writer)
            occurrence(writer)
            snapshot=create_snapshot(writer)
            original=state(writer)
            paths=writer.paths
        return run,paths,snapshot,original


@pytest.fixture
def operational_copy(operational_source,isolated_root):
    run,source,snapshot,original=operational_source
    paths=db.RepositoryPaths(run.run_id,create=True)
    # Only a closed/checkpointed Phase 5 repository and its approved bundle.
    db.require_no_sidecars(source.database)
    for name in (db.DATABASE_NAME,db.JSONL_NAME): shutil.copy2(source.root/name,paths.root/name)
    shutil.copytree(snapshot.path,paths.snapshots/snapshot.manifest.snapshot_id)
    return run,paths,snapshot,original


def test_snapshot_identity_bytes_exclude_publication_bookkeeping(operational_copy):
    run,paths,source,original=operational_copy
    with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
        first=create_snapshot(writer)
        assert first.manifest==source.manifest and standalone_json(first.logical)==original[0]
        writer._connection.exec_driver_sql("UPDATE event_outbox SET attempt_count=attempt_count+7")
        writer._connection.commit()
        second=create_snapshot(writer)
        assert second.manifest==first.manifest and second.logical==first.logical
        assert writer.checkpoint.head.repository_terminal_sha256==first.manifest.repository_terminal
        occurrence(writer,value=2)
        changed=create_snapshot(writer)
        assert changed.manifest.snapshot_id!=first.manifest.snapshot_id
        assert changed.manifest.logical_state_sha256!=first.manifest.logical_state_sha256
        assert writer.last_commit_work['full_logical_hashes']==0


@pytest.mark.parametrize('artifact',sorted(BUNDLE_NAMES))
def test_each_snapshot_artifact_tamper_fails_before_restore(operational_copy,artifact):
    _,paths,source,_=operational_copy
    path=paths.snapshots/source.manifest.snapshot_id/artifact
    path.write_bytes(path.read_bytes()+b'x')
    before=file_inventory(paths.root)
    with pytest.raises(Phase05Error):
        restore_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=source.manifest.repository_terminal)
    assert file_inventory(paths.root)==before


def test_snapshot_content_identity_cannot_be_relabelled(operational_copy):
    _,paths,source,_=operational_copy
    old=paths.snapshots/source.manifest.snapshot_id
    identifier='snapshot_sha256:'+'ab'*32
    new=old.with_name(identifier)
    old.rename(new)
    for name in (MANIFEST_NAME,INVENTORY_NAME):
        value=json.loads((new/name).read_bytes())
        value['snapshot_id']=identifier
        (new/name).write_bytes(standalone_json(value))
    with pytest.raises(Phase05Error,match='identifier_collision'):
        verify_snapshot(paths,identifier,trusted_terminal=source.manifest.repository_terminal)


@pytest.mark.parametrize('stage',['initialized','committed','wal','backlog'])
def test_backup_restore_audit_and_replay_exact_same_run(isolated_root,stage):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        if stage!='initialized': initialize_event(writer)
        if stage in ('wal','backlog'):
            raw=writer._connection.connection.driver_connection
            raw.execute('PRAGMA wal_autocheckpoint=0')
            raw.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            main_before=writer.paths.database.read_bytes()
            occurrence(writer)
            assert writer.paths.database.read_bytes()==main_before
            assert Path(str(writer.paths.database)+'-wal').stat().st_size>32
        if stage=='backlog':
            assert writer.paths.jsonl.read_bytes()==b''
            assert writer._connection.exec_driver_sql("SELECT count(*) FROM event_outbox WHERE delivery_state='pending'").scalar_one()==3
            writer._connection.rollback()
        snapshot=create_snapshot(writer)
        paths=writer.paths
    before=file_inventory(snapshot.path)
    source_main=paths.database.read_bytes()
    restored=restore_snapshot(paths,snapshot.manifest.snapshot_id,trusted_terminal=snapshot.manifest.repository_terminal)
    assert restored.path!=snapshot.path and restored.path!=paths.root
    assert restored.manifest==snapshot.manifest and restored.logical==snapshot.logical
    assert restored.audited.checkpoint==snapshot.audited.checkpoint
    assert file_inventory(restored.path)==before
    assert restore_snapshot(paths,snapshot.manifest.snapshot_id,
        trusted_terminal=snapshot.manifest.repository_terminal).path==restored.path
    result=replay_restored_snapshot(paths,snapshot.manifest.snapshot_id,
        trusted_terminal=snapshot.manifest.repository_terminal)
    assert result.manifest.candidate_logical_state_sha256==snapshot.manifest.logical_state_sha256
    assert result.manifest.candidate_repository_terminal==snapshot.manifest.repository_terminal
    assert (result.path/db.JSONL_NAME).read_bytes()==(restored.path/db.JSONL_NAME).read_bytes()
    assert file_inventory(snapshot.path)==before and paths.database.read_bytes()==source_main
    assert not Path(str(restored.path/db.DATABASE_NAME)+'-wal').exists()


def test_restored_replay_uses_restored_database_without_original_bundle(operational_copy):
    _,paths,source,_=operational_copy
    restored=restore_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=source.manifest.repository_terminal)
    original=paths.snapshots/source.manifest.snapshot_id
    original.rename(paths.snapshots/'preserved-source')
    result=replay_restored_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=source.manifest.repository_terminal)
    assert result.manifest.candidate_logical_state_sha256==restored.manifest.logical_state_sha256


@pytest.mark.parametrize('bad',['missing_seed','wrong_seed','fixture','configuration','source','dependencies','closed_seed'])
def test_continuation_rejects_mismatch_before_repository_mutation(operational_copy,monkeypatch,bad):
    from bitcoin_village.persistence import migrations
    run,paths,_,_=operational_copy
    inputs=execution_inputs(run)
    before=file_inventory(paths.root)
    if bad=='wrong_seed':
        seed=bytearray(b'X'*32)
        with pytest.raises(Phase05Error): live_for(run,seed=seed)
        assert not any(seed)
    else:
        live=live_for(run)
        if bad=='missing_seed': live.close(); live=None
        elif bad=='closed_seed': live.close()
        elif bad=='fixture':
            inputs['fixture']=s.Phase05DeterministicFixtureV1.model_validate({
                **inputs['fixture'].model_dump(),'occurrence_public_value':99})
        elif bad=='configuration':
            from bitcoin_village.config import ScenarioConfigV1
            data=inputs['configuration'].model_dump()
            # A different valid profile gives a different base commitment.
            data['scenario_id']=data['scenario_id']+'-changed'
            inputs['configuration']=ScenarioConfigV1.model_validate(data)
        elif bad in ('source','dependencies'):
            source,lock,tree=migrations.execution_provenance()
            monkeypatch.setattr(migrations,'execution_provenance',lambda:
                ('sha256:'+'ab'*32,lock,tree) if bad=='source' else (source,'sha256:'+'ab'*32,tree))
        with pytest.raises(Phase05Error): EngineWriter(run,live,**inputs)
        if live is not None: assert live._closed and not any(live._seed)
    assert file_inventory(paths.root)==before


@pytest.mark.parametrize('boundaries',[(),(0,),(1,),(2,),(0,1,2,3)])
def test_continuation_restart_at_multiple_boundaries_is_byte_exact(operational_copy,monkeypatch,tmp_path,boundaries):
    run,paths,_,_=operational_copy
    expected_root=tmp_path/'uninterrupted'
    expected_root.mkdir(mode=0o700)
    with monkeypatch.context() as patch:
        patch.setattr(db,'PROJECT_ROOT',expected_root)
        continuous=db.RepositoryPaths(run.run_id,create=True)
        for name in (db.DATABASE_NAME,db.JSONL_NAME): shutil.copy2(paths.root/name,continuous.root/name)
        with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
            for value in range(4): occurrence(writer,value=value)
            expected=state(writer)
    writer=EngineWriter(run,live_for(run),**execution_inputs(run))
    try:
        for value in range(4):
            if value in boundaries:
                writer.close()
                writer=EngineWriter(run,live_for(run),**execution_inputs(run))
            occurrence(writer,value=value)
        assert state(writer)==expected
    finally: writer.close()


@pytest.mark.parametrize('ordinal',[0,1,2])
def test_replay_resume_at_each_transition_without_live_draws(operational_copy,monkeypatch,ordinal):
    _,paths,source,_=operational_copy
    def forbidden(*args,**kwargs): raise AssertionError('live generation attempted')
    monkeypatch.setattr(Randomness,'__init__',forbidden)
    monkeypatch.setattr(Randomness,'exogenous',forbidden)
    monkeypatch.setattr(Randomness,'treatment',forbidden)
    before=file_inventory(paths.snapshots)
    with pytest.raises(Phase05Error): replay_snapshot(paths,source.manifest.snapshot_id,
        trusted_terminal=source.manifest.repository_terminal,stop_after=ordinal)
    result=replay_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=source.manifest.repository_terminal)
    assert result.manifest.candidate_logical_state_sha256==source.manifest.logical_state_sha256
    assert result.candidate_audit_counts.logical_hashes==0
    assert file_inventory(paths.snapshots)==before


@pytest.mark.parametrize('kind',['checkpoint','candidate','target'])
def test_replay_mismatch_preserves_attempt_and_uses_new_candidate(operational_copy,kind):
    _,paths,source,_=operational_copy
    terminal=source.manifest.repository_terminal
    with pytest.raises(Phase05Error): replay_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=terminal,stop_after=1)
    root=paths.replay/terminal[7:]
    candidate=root/'attempt-0000000000'
    if kind=='candidate': (candidate/db.DATABASE_NAME).write_bytes(b'not sqlite')
    else:
        checkpoint=candidate/'replay-checkpoint-v1.json'
        value=json.loads(checkpoint.read_bytes())
        if kind=='checkpoint': checkpoint.write_bytes(b'broken')
        else:
            value['target_repository_terminal']='sha256:'+'ab'*32
            checkpoint.write_bytes(standalone_json(value))
    damaged=file_inventory(candidate)
    result=replay_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=terminal)
    assert file_inventory(candidate)==damaged
    assert result.applied_transitions==3
    assert not (root/'active-attempt-v1.json').exists()


def test_missing_required_wal_copy_cannot_satisfy_retained_terminal(operational_copy):
    from bitcoin_village.persistence.migrations import _inspect_database
    run,paths,_,_=operational_copy
    with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
        raw=writer._connection.connection.driver_connection
        raw.execute('PRAGMA wal_autocheckpoint=0')
        raw.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        before=paths.database.read_bytes()
        occurrence(writer,value=4)
        terminal=writer.checkpoint.head.repository_terminal_sha256
        assert paths.database.read_bytes()==before
        copied=paths.root/'missing-wal-candidate.sqlite3'
        db.write_new(copied,before)
        with pytest.raises(Phase05Error):
            _inspect_database(copied,run.run_id,terminal=terminal)
        assert copied.read_bytes()==before
        assert not Path(str(copied)+'-wal').exists()
        assert writer.checkpoint.head.last_sequence==5


def test_snapshot_journal_mode_mismatch_fails_even_with_refreshed_checksum(operational_copy):
    _,paths,source,_=operational_copy
    root=paths.snapshots/source.manifest.snapshot_id
    raw=bytearray((root/db.DATABASE_NAME).read_bytes())
    raw[18:20]=b'\x02\x02'
    (root/db.DATABASE_NAME).write_bytes(raw)
    inventory=json.loads((root/INVENTORY_NAME).read_bytes())
    for artifact in inventory['artifacts']:
        if artifact['name']==db.DATABASE_NAME: artifact['sha256']=sha256(raw)
    (root/INVENTORY_NAME).write_bytes(standalone_json(inventory))
    before=file_inventory(root)
    with pytest.raises(Phase05Error): restore_snapshot(paths,source.manifest.snapshot_id,
        trusted_terminal=source.manifest.repository_terminal)
    assert file_inventory(root)==before


def test_restore_result_is_not_a_new_run_or_live_writer(operational_copy,monkeypatch):
    from bitcoin_village.persistence.migrations import apply_revision
    run,paths,source,_=operational_copy
    restored=restore_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=source.manifest.repository_terminal)
    assert restored.logical.run==run
    before=file_inventory(restored.path)
    with pytest.raises(Phase05Error,match='schema_revision_mismatch'):
        apply_revision(restored.path/db.DATABASE_NAME,'p06_0001_future')
    assert file_inventory(restored.path)==before
    assert restored.path!=paths.root


def test_snapshot_pending_for_another_terminal_is_preserved(operational_copy):
    run,paths,_,_=operational_copy
    with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
        occurrence(writer,value=5)
        with pytest.raises(Phase05Error): create_snapshot(writer,fail_at='after_logical')
        pending=paths.snapshots/'snapshot-v1.pending'
        before=file_inventory(pending)
        occurrence(writer,value=6)
        with pytest.raises(Phase05Error): create_snapshot(writer)
        assert file_inventory(pending)==before


def test_all_directory_publications_are_same_filesystem_and_parent_fsynced(operational_copy,monkeypatch):
    from bitcoin_village.persistence import snapshot as snapshots
    from bitcoin_village.engine import replay as replays
    run,paths,_,_=operational_copy
    seen=[]
    original_rename=os.rename
    def rename(source,destination):
        assert source.parent==destination.parent
        assert source.stat().st_dev==destination.parent.stat().st_dev
        seen.append(('rename',destination.parent,destination.name))
        return original_rename(source,destination)
    def synchronizer(original):
        def sync(path):
            seen.append(('fsync',path,None))
            return original(path)
        return sync
    monkeypatch.setattr(os,'rename',rename)
    monkeypatch.setattr(snapshots,'fsync_directory',synchronizer(snapshots.fsync_directory))
    monkeypatch.setattr(replays,'fsync_directory',synchronizer(replays.fsync_directory))
    with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
        occurrence(writer,value=4)
        snapshot=create_snapshot(writer)
    restore_snapshot(paths,snapshot.manifest.snapshot_id,trusted_terminal=snapshot.manifest.repository_terminal)
    replay_snapshot(paths,snapshot.manifest.snapshot_id,trusted_terminal=snapshot.manifest.repository_terminal)
    renamed=[]
    for index,(kind,parent,name) in enumerate(seen):
        if kind=='rename':
            assert seen[index+1][:2]==('fsync',parent)
            renamed.append(name)
    assert renamed==[snapshot.manifest.snapshot_id,'restore-v1','result-v1']
