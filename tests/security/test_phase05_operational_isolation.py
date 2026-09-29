"""Checkpoint D: operational allowlists and secret-safe failures, offline only."""

import base64
import builtins
import io
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import sys
import traceback

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'integration'))
from test_phase05_operational_recovery import (
    operational_source, operational_copy, isolated_root, file_inventory, live_for,
    execution_inputs, initialize_event, occurrence, test_run, EngineWriter, db, Phase05Error,
)
from bitcoin_village.engine.randomness import read_seed
from bitcoin_village.engine.replay import replay_snapshot, replay_restored_snapshot
from bitcoin_village.persistence.snapshot import create_snapshot, restore_snapshot, backup_database, BUNDLE_NAMES
from bitcoin_village.persistence.outbox import materialize, rebuild_materialization


def test_operational_artifacts_exclude_live_seed_and_derived_keys(isolated_root,capsys,caplog):
    descriptor=os.memfd_create('phase05-d-anonymous-input',os.MFD_CLOEXEC)
    try:
        os.fchmod(descriptor,0o600)
        secret=os.urandom(32)
        os.write(descriptor,secret)
        os.lseek(descriptor,0,os.SEEK_SET)
        seed=read_seed(descriptor)
    finally: os.close(descriptor)
    run,live=test_run(seed=seed)
    assert not any(seed)
    buffers=(live._seed,live._identity_key,live._exogenous_key,live._treatment_key)
    needles=tuple(encoded for buffer in buffers for encoded in (
        bytes(buffer),buffer.hex().encode(),base64.b64encode(buffer)))
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        occurrence(writer)
        snapshot=create_snapshot(writer)
        paths=writer.paths
        assert repr(live)=='Randomness(closed=False)'
        # Inspect active physical sidecars too, before SQLite closes/checkpoints them.
        assert Path(str(paths.database)+'-wal').exists()
        for path in (paths.database,paths.jsonl,Path(str(paths.database)+'-wal'),Path(str(paths.database)+'-shm')):
            assert all(needle not in path.read_bytes() for needle in needles)
    assert live._closed and all(not any(buffer) for buffer in buffers)
    restore_snapshot(paths,snapshot.manifest.snapshot_id,trusted_terminal=snapshot.manifest.repository_terminal)
    replay_snapshot(paths,snapshot.manifest.snapshot_id,trusted_terminal=snapshot.manifest.repository_terminal)
    replay_restored_snapshot(paths,snapshot.manifest.snapshot_id,trusted_terminal=snapshot.manifest.repository_terminal)
    for path in paths.root.rglob('*'):
        if path.is_file():
            raw=path.read_bytes()
            assert all(needle not in raw for needle in needles),path.name
    captured=capsys.readouterr()
    diagnostics=(captured.out+captured.err+caplog.text).encode()
    assert all(needle not in diagnostics for needle in needles)
    assert not tuple((paths.root.parent/'private-input').iterdir())


def test_snapshot_restore_replay_never_recursively_collect_private_siblings(operational_copy,monkeypatch):
    run,paths,source,_=operational_copy
    private=paths.root.parent/'phase-04-private'
    private.mkdir(mode=0o700)
    canaries={
        'actor-wallets.sqlite3':b'phase4-private-ownership-map-canary',
        'actor-wallets.sqlite3-wal':b'phase4-private-wal-canary',
        'actor-wallets.sqlite3-shm':b'phase4-private-shm-canary',
        'wallet.dat':b'wallet-secret-canary',
        'seed':b'private-wallet-seed-canary',
        'capability':b'private-capability-canary',
        'rpc-credential':b'rpc-credential-canary',
        'provider-credential':b'provider-credential-canary',
    }
    for name,raw in canaries.items(): db.write_new(private/name,raw)
    private_before=file_inventory(private)
    access=[]
    def guard(path):
        if isinstance(path,int): return
        value=str(path)
        assert 'phase-04-private' not in value, 'private sibling access attempted'
        assert '/var/lib/bitcoin' not in value and '/run/secrets' not in value
        access.append(value)
    def forbidden(*args,**kwargs): raise AssertionError('external or recursive operation attempted')
    with monkeypatch.context() as patch:
        for module,name in ((builtins,'open'),(io,'open'),(os,'open'),(os,'scandir')):
            original=getattr(module,name)
            def guarded(path,*args,_original=original,**kwargs):
                guard(path)
                return _original(path,*args,**kwargs)
            patch.setattr(module,name,guarded)
        original_connect=sqlite3.connect
        def connect(path,*args,**kwargs):
            guard(path)
            assert '/phase-05/' in str(path)
            connection=original_connect(path,*args,**kwargs)
            def authorize(action,*_):
                assert action!=sqlite3.SQLITE_ATTACH
                return sqlite3.SQLITE_OK
            connection.set_authorizer(authorize)
            return connection
        patch.setattr(sqlite3,'connect',connect)
        patch.setattr(socket,'create_connection',forbidden)
        patch.setattr(socket.socket,'connect',forbidden)
        patch.setattr(shutil,'copytree',forbidden)
        patch.setattr(os,'walk',forbidden)
        patch.setattr(Path,'rglob',forbidden)
        with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
            occurrence(writer,value=9)
            snapshot=create_snapshot(writer)
        restored=restore_snapshot(paths,snapshot.manifest.snapshot_id,trusted_terminal=snapshot.manifest.repository_terminal)
        result=replay_restored_snapshot(paths,snapshot.manifest.snapshot_id,trusted_terminal=snapshot.manifest.repository_terminal)
        direct=replay_snapshot(paths,snapshot.manifest.snapshot_id,trusted_terminal=snapshot.manifest.repository_terminal)
    assert access and file_inventory(private)==private_before
    assert {p.name for p in snapshot.path.iterdir()}==BUNDLE_NAMES
    assert {p.name for p in restored.path.iterdir()}==BUNDLE_NAMES
    for root in (snapshot.path,restored.path,result.path,direct.path):
        for path in root.rglob('*'):
            if path.is_file(): assert all(raw not in path.read_bytes() for raw in canaries.values())


@pytest.mark.parametrize('operation',['snapshot','restore','replay','outbox','backup','migration'])
def test_operational_errors_suppress_private_payloads(operational_copy,operation,capsys,caplog):
    run,paths,source,_=operational_copy
    canary='rpc-secret provider-secret private-phase4-map capability-secret master-seed-secret'
    def failure(_): raise ValueError(canary)
    with pytest.raises(Phase05Error) as caught:
        if operation=='snapshot':
            with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
                occurrence(writer,value=8)
                create_snapshot(writer,fail_at=failure)
        elif operation=='restore':
            restore_snapshot(paths,source.manifest.snapshot_id,
                trusted_terminal=source.manifest.repository_terminal,fail_at=failure)
        elif operation=='replay':
            replay_snapshot(paths,source.manifest.snapshot_id,
                trusted_terminal=source.manifest.repository_terminal,fail_at=failure)
        elif operation=='backup':
            backup_database(paths.database,paths.root/'private-backup.sqlite3',fail_at=failure)
        elif operation=='migration':
            from bitcoin_village.persistence.migrations import migrate_repository,BASE_REVISION
            with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
                migrate_repository(writer,BASE_REVISION,fail_at=failure)
        else:
            with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
                occurrence(writer,value=8)
                materialize(paths,writer.store,fail_at=failure)
    displayed=''.join(traceback.format_exception(caught.value))
    captured=capsys.readouterr()
    assert canary not in displayed+captured.out+captured.err+caplog.text
    for path in paths.root.rglob('*'):
        if path.is_file(): assert canary.encode() not in path.read_bytes()


def test_recovery_never_repairs_historical_scientific_corruption(operational_copy):
    from test_phase05_persistence_contract import _tamper
    run,paths,_,_=operational_copy
    with EngineWriter(run,live_for(run),**execution_inputs(run)) as writer:
        # Corrupt a closed-schema row while retaining the exact SQL guards.
        _tamper(paths,'events',lambda row: row.update(event_hash='sha256:'+'ab'*32))
        before=paths.jsonl.read_bytes()
        with pytest.raises(Phase05Error): rebuild_materialization(writer)
        assert paths.jsonl.read_bytes()==before
        assert not tuple(paths.root.glob('events-v1.preserved-*'))
    main=paths.database.read_bytes()
    with pytest.raises(Phase05Error): EngineWriter(run,live_for(run),**execution_inputs(run))
    assert paths.database.read_bytes()==main


def test_operational_artifacts_keep_wallet_stack_out_of_scientific_meaning(operational_copy):
    run,paths,source,_=operational_copy
    with live_for(run) as live:
        references=[live.wallet_container_ref(live.principal('actor',i),0) for i in range(15)]
        assert len(set(references))==15
        assert all(ref.startswith('wallet_container_hmac256:') and len(ref.split(':')[1])==64 for ref in references)
    restored=restore_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=source.manifest.repository_terminal)
    raw=(restored.path/'logical-state-v1.json').read_bytes()
    assert all(word not in raw.lower() for word in (
        b'sparrow',b'core_wallet',b'wallet_policy',b'wallet_assignment',b'psbt',b'broadcast',b'private_key',
    ))
    assert restored.logical==source.logical
