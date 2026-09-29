"""Checkpoint D fixed-path, private-mode, bounded-read and durability contract."""

import errno
import os
from pathlib import Path
import stat

import pytest

from test_phase05_operational_recovery import (
    operational_source, operational_copy, isolated_root, file_inventory,
    live_for, execution_inputs, EngineWriter, db, Phase05Error,
)
from bitcoin_village.persistence.snapshot import verify_snapshot, restore_snapshot, BUNDLE_NAMES


@pytest.mark.parametrize('identifier',[
    '/tmp/escape','../escape','run_sha256:'+'ab'*32+'/../escape',
    'run_sha256:'+'ab'*32+'\n','run_sha256:'+'AB'*32,'run_sha256:'+'ab'*31,
])
def test_engine_derived_run_paths_reject_caller_paths(isolated_root,identifier):
    with pytest.raises(Phase05Error): db.RepositoryPaths(identifier,create=True)
    assert not (isolated_root/'runs').exists()


@pytest.mark.parametrize('identifier',['/tmp/escape','../escape','snapshot_sha256:'+'ab'*32+'/..'])
def test_snapshot_and_restore_reject_caller_paths(operational_copy,identifier):
    _,paths,source,_=operational_copy
    before=file_inventory(paths.root)
    for operation in (verify_snapshot,restore_snapshot):
        with pytest.raises(Phase05Error): operation(paths,identifier,trusted_terminal=source.manifest.repository_terminal)
    assert file_inventory(paths.root)==before


@pytest.mark.parametrize('name',['runs','run','phase-05','migration','snapshots','replay','private-input'])
def test_protected_directory_symlink_substitution_is_rejected(operational_copy,tmp_path,name):
    _,paths,source,_=operational_copy
    targets={'runs':paths.root.parent.parent,'run':paths.root.parent,'phase-05':paths.root,
        'migration':paths.migration,'snapshots':paths.snapshots,'replay':paths.replay,
        'private-input':paths.root.parent/'private-input'}
    target=targets[name]
    retained=target.with_name(target.name+'.retained')
    target.rename(retained)
    target.symlink_to(retained,target_is_directory=True)
    before=file_inventory(retained)
    with pytest.raises(Phase05Error): verify_snapshot(paths,source.manifest.snapshot_id,
        trusted_terminal=source.manifest.repository_terminal)
    assert file_inventory(retained)==before


@pytest.mark.parametrize('name',sorted(BUNDLE_NAMES))
def test_snapshot_protected_file_symlink_is_rejected(operational_copy,name):
    _,paths,source,_=operational_copy
    path=paths.snapshots/source.manifest.snapshot_id/name
    retained=paths.root/('retained-'+name)
    path.rename(retained)
    path.symlink_to(retained)
    before=retained.read_bytes()
    with pytest.raises(Phase05Error): verify_snapshot(paths,source.manifest.snapshot_id,
        trusted_terminal=source.manifest.repository_terminal)
    assert retained.read_bytes()==before


@pytest.mark.parametrize('name',[db.DATABASE_NAME,db.JSONL_NAME,db.LOCK_NAME])
def test_live_protected_file_symlink_rejected_before_open(operational_copy,name):
    run,paths,_,_=operational_copy
    path=paths.root/name
    if not path.exists(): db.write_new(path,b'')
    retained=paths.root/('retained-'+name)
    path.rename(retained)
    path.symlink_to(retained)
    before=retained.read_bytes()
    with pytest.raises(Phase05Error): EngineWriter(run,live_for(run),**execution_inputs(run))
    assert retained.read_bytes()==before


@pytest.mark.parametrize('kind',['directory','file'])
@pytest.mark.parametrize('mode',[0o777,0o755,0o644,0o640])
def test_wrong_private_modes_fail_closed(tmp_path,kind,mode):
    path=tmp_path/'protected'
    if kind=='directory': path.mkdir(mode=0o700)
    else: db.write_new(path,b'fixed')
    path.chmod(mode)
    with pytest.raises(Phase05Error): (db.directory if kind=='directory' else db.private_file)(path)


@pytest.mark.parametrize('kind',['directory','file'])
def test_expected_owner_guard_without_privileged_chown(tmp_path,monkeypatch,kind):
    path=tmp_path/'protected'
    if kind=='directory': path.mkdir(mode=0o700)
    else: db.write_new(path,b'fixed')
    assert path.stat().st_uid==os.geteuid()
    # Exercise the exact owner comparison by changing the expected identity;
    # no elevated ownership mutation or hostile-local-user model is required.
    monkeypatch.setattr(os,'geteuid',lambda: path.stat().st_uid+1)
    with pytest.raises(Phase05Error): (db.directory if kind=='directory' else db.private_file)(path)


def test_created_tree_modes_umask_and_owner(operational_copy):
    _,paths,source,_=operational_copy
    restore_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=source.manifest.repository_terminal)
    previous=os.umask(0o077)
    assert previous==0o077
    for path in (paths.root.parent.parent,*paths.root.parent.parent.rglob('*')):
        info=path.lstat()
        assert info.st_uid==os.geteuid()
        assert stat.S_IMODE(info.st_mode)==(0o700 if path.is_dir() else 0o600)


@pytest.mark.parametrize('maximum',[0,1,4])
def test_bounded_read_rejects_oversize_without_returning_content(tmp_path,maximum):
    path=tmp_path/'fixed.json'
    db.write_new(path,b'12345')
    with pytest.raises(Phase05Error): db.read_private(path,maximum=maximum)
    assert db.read_private(path,maximum=5)==b'12345'


@pytest.mark.parametrize('point,resumable',[
    ('temporary.before_open',True),('temporary.after_open',False),('temporary.during_write',False),
    ('temporary.after_write',True),('temporary.before_file_fsync',True),
    ('temporary.after_file_fsync',True),('temporary.before_directory_fsync',True),
    ('temporary.after_directory_fsync',True),('before_file_fsync',True),('after_file_fsync',True),
    ('before_replace',True),('after_replace',True),('before_directory_fsync',True),('after_directory_fsync',True),
])
def test_fixed_atomic_file_boundaries_preserve_old_or_exact_new(tmp_path,point,resumable):
    path=tmp_path/'replay-checkpoint-v1.json'
    db.write_new(path,b'old\n')
    with pytest.raises(Phase05Error): db.atomic_private(path,b'new-value\n',fail_at=point)
    assert path.read_bytes() in (b'old\n',b'new-value\n')
    temporary=path.with_name(path.name+'.tmp')
    before=temporary.read_bytes() if temporary.exists() else None
    if resumable:
        db.atomic_private(path,b'new-value\n')
        assert path.read_bytes()==b'new-value\n' and not temporary.exists()
    else:
        with pytest.raises(Phase05Error): db.atomic_private(path,b'new-value\n')
        assert path.read_bytes()==b'old\n' and temporary.read_bytes()==before


def test_matching_retained_temporary_is_fsynced_before_replace(tmp_path,monkeypatch):
    path=tmp_path/'migration-journal-v1.json'
    db.write_new(path,b'old\n')
    db.write_new(path.with_name(path.name+'.tmp'),b'new\n')
    observed=[]
    fsync_file,replace,fsync_directory=db.fsync_file,os.replace,db.fsync_directory
    def sync_file(value): observed.append(('file',value)); return fsync_file(value)
    def publish(source,destination):
        assert source.parent==destination.parent==tmp_path
        assert source.stat().st_dev==destination.parent.stat().st_dev
        observed.append(('replace',destination)); return replace(source,destination)
    def sync_directory(value): observed.append(('directory',value)); return fsync_directory(value)
    monkeypatch.setattr(db,'fsync_file',sync_file)
    monkeypatch.setattr(os,'replace',publish)
    monkeypatch.setattr(db,'fsync_directory',sync_directory)
    db.atomic_private(path,b'new\n')
    assert [kind for kind,_ in observed]==['file','replace','directory']


def test_cross_device_replace_fails_without_changing_final(tmp_path,monkeypatch):
    path=tmp_path/'active-attempt-v1.json'
    db.write_new(path,b'old\n')
    def cross_device(*_): raise OSError(errno.EXDEV,'private-path-canary')
    monkeypatch.setattr(os,'replace',cross_device)
    with pytest.raises(Phase05Error,match='repository_invalid') as failure: db.atomic_private(path,b'new\n')
    assert 'private-path-canary' not in str(failure.value)
    assert path.read_bytes()==b'old\n'
    assert path.with_name(path.name+'.tmp').read_bytes()==b'new\n'


@pytest.mark.parametrize('kind',['file','directory'])
def test_actual_fsync_failure_is_sanitized_and_retryable(tmp_path,monkeypatch,kind):
    path=tmp_path/'fixed.json'
    db.write_new(path,b'old\n')
    original=os.fsync
    def failed(fd):
        directory=stat.S_ISDIR(os.fstat(fd).st_mode)
        if directory==(kind=='directory'): raise OSError('credential-canary')
        return original(fd)
    with monkeypatch.context() as patch:
        patch.setattr(os,'fsync',failed)
        with pytest.raises(Phase05Error,match='repository_invalid'): db.atomic_private(path,b'new\n')
    db.atomic_private(path,b'new\n')
    assert path.read_bytes()==b'new\n'


@pytest.mark.parametrize('suffix',['-wal','-shm'])
@pytest.mark.parametrize('raw',[b'',b'stale-other-generation'])
def test_snapshot_recovery_sidecars_fail_and_are_preserved(operational_copy,suffix,raw):
    _,paths,source,_=operational_copy
    root=paths.snapshots/source.manifest.snapshot_id
    db.write_new(root/(db.DATABASE_NAME+suffix),raw)
    before=file_inventory(root)
    with pytest.raises(Phase05Error): restore_snapshot(paths,source.manifest.snapshot_id,
        trusted_terminal=source.manifest.repository_terminal)
    assert file_inventory(root)==before


@pytest.mark.parametrize('operation',['restore','replay','restored_replay'])
def test_new_recovery_directory_parent_is_durable_before_publication(operational_copy,monkeypatch,operation):
    from bitcoin_village.persistence import snapshot as snapshots
    from bitcoin_village.engine import replay as replays
    _,paths,source,_=operational_copy
    terminal=source.manifest.repository_terminal
    args=dict(trusted_terminal=terminal)
    if operation=='restored_replay': restore_snapshot(paths,source.manifest.snapshot_id,**args)
    parent=paths.replay/terminal[7:] if operation=='restored_replay' else paths.replay
    synced=[]
    original_sync=db.fsync_directory
    original_rename=os.rename
    def sync(path): synced.append(path); return original_sync(path)
    def rename(source,destination):
        assert parent in synced, 'new recovery directory parent was not fsynced'
        return original_rename(source,destination)
    monkeypatch.setattr(snapshots,'fsync_directory',sync)
    monkeypatch.setattr(replays,'fsync_directory',sync)
    monkeypatch.setattr(os,'rename',rename)
    operation_fn={'restore':restore_snapshot,'replay':replays.replay_snapshot,
        'restored_replay':replays.replay_restored_snapshot}[operation]
    result=operation_fn(paths,source.manifest.snapshot_id,**args)
    assert result.path.is_dir()


@pytest.mark.parametrize('operation',['restore','replay','restored_replay'])
def test_recovery_parent_fsync_failure_prevents_publication_and_retries(operational_copy,monkeypatch,operation):
    from bitcoin_village.persistence import snapshot as snapshots
    from bitcoin_village.engine import replay as replays
    _,paths,source,_=operational_copy
    terminal=source.manifest.repository_terminal
    args=dict(trusted_terminal=terminal)
    if operation=='restored_replay': restore_snapshot(paths,source.manifest.snapshot_id,**args)
    parent=paths.replay/terminal[7:] if operation=='restored_replay' else paths.replay
    original_sync=db.fsync_directory
    def sync(path):
        if path==parent: raise OSError('private-parent-fsync-canary')
        return original_sync(path)
    operation_fn={'restore':restore_snapshot,'replay':replays.replay_snapshot,
        'restored_replay':replays.replay_restored_snapshot}[operation]
    root=paths.replay/terminal[7:]
    final=root/'restore-v1' if operation=='restore' else root/'result-v1'
    if operation=='restored_replay': final=root/'restored-replay-v1'/'result-v1'
    with monkeypatch.context() as patch:
        patch.setattr(snapshots,'fsync_directory',sync)
        patch.setattr(replays,'fsync_directory',sync)
        with pytest.raises(Phase05Error): operation_fn(paths,source.manifest.snapshot_id,**args)
    assert not final.exists()
    result=operation_fn(paths,source.manifest.snapshot_id,**args)
    assert result.path==final
