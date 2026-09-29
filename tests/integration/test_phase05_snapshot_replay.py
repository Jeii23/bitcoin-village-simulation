"""Snapshots and seedless replay keep their source immutable."""

from pathlib import Path
import json
import shutil
import sqlite3
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'unit'))
from test_phase05_repository import test_run, execution_inputs, isolated_root, initialize_event, occurrence

from bitcoin_village.engine.writer import EngineWriter
from bitcoin_village.engine.replay import replay_snapshot
from bitcoin_village.persistence.canonical import Phase05Error, sha256
from bitcoin_village.persistence.snapshot import create_snapshot, verify_snapshot


@pytest.fixture(scope='module')
def recorded_draw_snapshot(tmp_path_factory):
    from bitcoin_village.persistence import database
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(database,'PROJECT_ROOT',tmp_path_factory.mktemp('phase05-recorded-draws'))
        run,live=test_run()
        with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
            initialize_event(writer)
            occurrence(writer)
            writer.materialize()
            snapshot=create_snapshot(writer)
            paths=writer.paths
        assert live._closed and not any(live._seed)
        return paths,snapshot


@pytest.mark.parametrize('record_kind',['rank','occurrence'])
@pytest.mark.parametrize('mutation',['context','class','coordinates','output'])
def test_r7_rejects_tampered_recorded_draw_against_trusted_terminal(
        recorded_draw_snapshot,tmp_path,monkeypatch,record_kind,mutation):
    from bitcoin_village.persistence import database, snapshot as snapshots
    from bitcoin_village.persistence.canonical import canonical_json, standalone_json
    source_paths,source=recorded_draw_snapshot
    source_bytes={p.name:p.read_bytes() for p in source.path.iterdir()}
    monkeypatch.setattr(database,'PROJECT_ROOT',tmp_path)
    paths=database.RepositoryPaths(source_paths.run_id,create=True)
    copied=paths.snapshots/source.manifest.snapshot_id
    shutil.copytree(source.path,copied)
    table='ordering_schedules' if record_kind=='rank' else 'events'
    key='schedule_id' if record_kind=='rank' else 'event_id'
    with sqlite3.connect(copied/database.DATABASE_NAME) as connection:
        records=connection.execute('SELECT '+key+',record_json FROM '+table).fetchall()
        identity,record=next((identity,json.loads(raw)) for identity,raw in records
            if record_kind=='rank' or json.loads(raw)['random_draws'])
        rank=record['seeded_principal_ranks'][0] if record_kind=='rank' else None
        draw=rank['draw'] if rank else record['random_draws'][0]
        if mutation=='context':
            prefix=draw['randomness_context_id'].split(':')[0]+':'
            draw['randomness_context_id']=prefix+'ab'*32
        elif mutation=='class':
            draw['randomness_class']='treatment_specific' if record_kind=='rank' else 'exogenous'
        elif mutation=='coordinates':
            draw['coordinates']['draw_index']+=1
        else:
            draw['output_hex']=('0' if draw['output_hex'][0]!='0' else '1')+draw['output_hex'][1:]
            if rank: rank['rank_output_hex']=draw['output_hex']
        # Corrupt only an isolated copy, restoring exact schema/trigger bytes.
        # Refresh its physical checksum so semantic verification is exercised.
        triggers=connection.execute("SELECT name,sql FROM sqlite_schema WHERE type='trigger' AND tbl_name=?",(table,)).fetchall()
        for name,_ in triggers: connection.execute('DROP TRIGGER '+name)
        connection.execute('UPDATE '+table+' SET record_json=? WHERE '+key+'=?',
            (canonical_json(record).decode('ascii'),identity))
        for _,sql in triggers: connection.execute(sql)
    inventory=json.loads((copied/snapshots.INVENTORY_NAME).read_bytes())
    raw=(copied/database.DATABASE_NAME).read_bytes()
    for artifact in inventory['artifacts']:
        if artifact['name']==database.DATABASE_NAME:
            artifact.update(size_bytes=len(raw),sha256=sha256(raw))
    (copied/snapshots.INVENTORY_NAME).write_bytes(standalone_json(inventory))
    audit_called=[]
    original=snapshots._audit_file
    def observed_audit(*args,**kwargs):
        audit_called.append(True)
        return original(*args,**kwargs)
    monkeypatch.setattr(snapshots,'_audit_file',observed_audit)
    with pytest.raises(Phase05Error):
        replay_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=source.manifest.repository_terminal)
    assert audit_called==[True]
    assert not tuple(paths.replay.iterdir())
    assert {p.name:p.read_bytes() for p in source.path.iterdir()}==source_bytes


def test_r7_seedless_replay_does_not_load_original_execution_inputs(recorded_draw_snapshot,monkeypatch):
    import bitcoin_village.config as configuration
    paths,snapshot=recorded_draw_snapshot
    original_read_bytes=Path.read_bytes
    original_read_text=Path.read_text
    def unavailable(*args,**kwargs):
        raise AssertionError('replay attempted live initialization or original input loading')
    def read_bytes(path,*args,**kwargs):
        if path.suffix=='.yaml': unavailable()
        return original_read_bytes(path,*args,**kwargs)
    def read_text(path,*args,**kwargs):
        if path.suffix=='.yaml': unavailable()
        return original_read_text(path,*args,**kwargs)
    monkeypatch.setattr(configuration,'load_scenario_config',unavailable)
    monkeypatch.setattr(EngineWriter,'__init__',unavailable)
    monkeypatch.setattr(Path,'read_bytes',read_bytes)
    monkeypatch.setattr(Path,'read_text',read_text)
    result=replay_snapshot(paths,snapshot.manifest.snapshot_id,trusted_terminal=snapshot.manifest.repository_terminal)
    assert result.manifest.candidate_logical_state_sha256==snapshot.manifest.logical_state_sha256
    assert (result.path/'events-v1.jsonl').read_bytes()==(snapshot.path/'events-v1.jsonl').read_bytes()


def test_snapshot_seedless_replay_interrupt_resume(isolated_root):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        occurrence(writer)
        writer.materialize()
        snapshot=create_snapshot(writer)
        paths=writer.paths
    before={p.name:sha256(p.read_bytes()) for p in snapshot.path.iterdir()}
    with pytest.raises(Phase05Error,match='replay_mismatch'):
        replay_snapshot(paths,snapshot.manifest.snapshot_id,
            trusted_terminal=snapshot.manifest.repository_terminal,stop_after=1)
    result=replay_snapshot(paths,snapshot.manifest.snapshot_id,
        trusted_terminal=snapshot.manifest.repository_terminal)
    assert result.manifest.publication_status=='published'
    assert result.applied_transitions==1
    assert result.manifest.candidate_logical_state_sha256==snapshot.manifest.logical_state_sha256
    assert result.candidate_audit_counts.transitions==3
    assert result.candidate_audit_counts.logical_hashes==0
    assert {p.name:sha256(p.read_bytes()) for p in snapshot.path.iterdir()}==before
    assert (result.path/'events-v1.jsonl').read_bytes()==(snapshot.path/'events-v1.jsonl').read_bytes()
