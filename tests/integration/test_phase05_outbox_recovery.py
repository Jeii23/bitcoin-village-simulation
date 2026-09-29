"""Atomic outbox authority, partial-tail recovery, and corruption rejection."""

from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'unit'))
from test_phase05_repository import test_run, execution_inputs, isolated_root, initialize_event, occurrence

from bitcoin_village.engine.writer import EngineWriter
from bitcoin_village.persistence.canonical import Phase05Error
from bitcoin_village.persistence.outbox import materialize


@pytest.mark.parametrize('point',['before_write','partial_write','after_line'])
def test_outbox_retry_recovers_exact_bytes(isolated_root,point):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        occurrence(writer)
        entries=sorted(writer.store.all('event_outbox'),key=lambda r:r.event_sequence)
        expected=b''.join(bytes.fromhex(r.line_bytes_lowerhex) for r in entries)
        writer._connection.rollback()
        before=writer.checkpoint
        with pytest.raises(Phase05Error): materialize(writer.paths,writer.store,fail_at=point)
        writer.materialize()
        assert writer.paths.jsonl.read_bytes()==expected
        writer.materialize()
        assert writer.paths.jsonl.read_bytes()==expected
        assert writer.checkpoint==before
        rows=writer._connection.exec_driver_sql('SELECT delivery_state,materialized_offset,materialized_length FROM event_outbox ORDER BY event_sequence').all()
        offset=0
        for row,entry in zip(rows,entries):
            assert row==('delivered',offset,len(bytes.fromhex(entry.line_bytes_lowerhex)))
            offset+=row[2]


@pytest.mark.parametrize('kind',['extra','empty','wrong_newline','mismatch','gap','reverse',
    'missing_lf','truncated_record','missing_record','empty_file','unterminated_extra','malformed_tail'])
def test_divergence_preserves_file_and_delivery_rows(isolated_root,kind):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        occurrence(writer)
        writer.materialize()
        original=writer.paths.jsonl.read_bytes()
        lines=original.splitlines(keepends=True)
        damaged={
            'extra':original+lines[0], 'empty':original+b'\n',
            'wrong_newline':original.replace(b'\n',b'\r\n'),
            'mismatch':original.replace(b'public',b'PUBLIC',1),
            'gap':lines[0]+lines[2], 'reverse':b''.join(reversed(lines)),
            'missing_lf':original[:-1], 'truncated_record':original[:-100],
            'missing_record':b''.join(lines[:-1]), 'empty_file':b'',
            'unterminated_extra':original+b'{', 'malformed_tail':lines[0]+b'broken',
        }[kind]
        writer.paths.jsonl.write_bytes(damaged)
        before=tuple(writer._connection.exec_driver_sql('SELECT * FROM event_outbox ORDER BY event_sequence'))
        writer._connection.rollback()
        with pytest.raises(Phase05Error,match='outbox_diverged'): writer.materialize()
        assert writer.paths.jsonl.read_bytes()==damaged
        assert tuple(writer._connection.exec_driver_sql('SELECT * FROM event_outbox ORDER BY event_sequence'))==before


def test_database_commit_before_jsonl_and_uncertain_commit_require_reopen(isolated_root):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        first,receipt=initialize_event(writer)
        writer.fail_at='after_commit'
        with pytest.raises(Phase05Error): occurrence(writer)
        assert writer._unusable
        with pytest.raises(Phase05Error): writer.freeze([])
        paths=writer.paths
        assert paths.jsonl.read_bytes()==b''
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run)) as writer:
        assert writer.checkpoint.head.last_sequence==3
        assert len(paths.jsonl.read_bytes().splitlines())==3
        assert writer._commit_request(first._request)==receipt


@pytest.mark.parametrize('events',[0,1,3])
def test_empty_single_multiple_and_missing_materialization(isolated_root,events):
    from bitcoin_village.persistence.canonical import standalone_json,parse_standalone_json
    from bitcoin_village.persistence.repository import audit_repository,logical_snapshot,logical_state_hash
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        if events: initialize_event(writer)
        if events==3: occurrence(writer)
        entries=sorted(writer.store.all('event_outbox'),key=lambda row:row.event_sequence)
        expected=b''.join(standalone_json(row.bundle) for row in entries)
        assert len(expected.splitlines())==events
        for line in expected.splitlines(keepends=True): parse_standalone_json(line)
        before=logical_state_hash(logical_snapshot(audit_repository(writer.store,run=run)))
        writer._connection.rollback()
        writer.materialize()
        assert writer.paths.jsonl.read_bytes()==expected
        writer.paths.jsonl.unlink()
        writer.materialize()
        assert writer.paths.jsonl.read_bytes()==expected
        assert logical_state_hash(logical_snapshot(audit_repository(writer.store,run=run)))==before


@pytest.mark.parametrize('tail',['missing_lf','partial','malformed','wrong_prefix','extra_after_last'])
def test_only_exact_pending_tail_prefix_is_recoverable(isolated_root,tail):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        writer.materialize()
        prefix=writer.paths.jsonl.read_bytes()
        occurrence(writer)
        entries=sorted(writer.store.all('event_outbox'),key=lambda row:row.event_sequence)
        lines=[bytes.fromhex(row.line_bytes_lowerhex) for row in entries]
        damaged={'missing_lf':lines[1][:-1], 'partial':lines[1][:len(lines[1])//2],
            'malformed':b'{malformed', 'wrong_prefix':b'wrong',
            'extra_after_last':b''.join(lines[1:])+b'{'}[tail]
        writer.paths.jsonl.write_bytes(prefix+damaged)
        before=tuple(writer._connection.exec_driver_sql('SELECT * FROM event_outbox ORDER BY event_sequence'))
        writer._connection.rollback()
        if tail in ('missing_lf','partial'):
            writer.materialize()
            assert writer.paths.jsonl.read_bytes()==b''.join(lines)
        else:
            with pytest.raises(Phase05Error,match='outbox_diverged'): writer.materialize()
            assert writer.paths.jsonl.read_bytes()==prefix+damaged
            assert tuple(writer._connection.exec_driver_sql('SELECT * FROM event_outbox ORDER BY event_sequence'))==before


@pytest.mark.parametrize('point',['before_write','partial_write','after_line'])
def test_missing_materialization_rebuild_can_resume(isolated_root,point):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        writer.materialize()
        expected=writer.paths.jsonl.read_bytes()
        writer.paths.jsonl.unlink()
        with pytest.raises(Phase05Error): materialize(writer.paths,writer.store,fail_at=point)
        paths=writer.paths
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run)) as writer:
        assert paths.jsonl.read_bytes()==expected
        before=tuple(writer._connection.exec_driver_sql('SELECT * FROM event_outbox'))
        writer._connection.rollback()
        writer.materialize()
        assert tuple(writer._connection.exec_driver_sql('SELECT * FROM event_outbox'))==before


def test_publication_rejects_active_transaction_without_rollback_or_output(isolated_root):
    from bitcoin_village.persistence.database import database_engine
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        writer._connection.exec_driver_sql('BEGIN IMMEDIATE')
        writer._connection.exec_driver_sql('UPDATE event_outbox SET attempt_count=7')
        with pytest.raises(Phase05Error): writer.materialize()
        assert writer._connection.connection.driver_connection.in_transaction
        assert writer._connection.exec_driver_sql('SELECT attempt_count FROM event_outbox').scalar_one()==7
        assert writer.paths.jsonl.read_bytes()==b''
        reader=database_engine(writer.paths.database,readonly=True)
        try:
            with reader.connect() as connection:
                assert connection.exec_driver_sql('SELECT attempt_count FROM event_outbox').scalar_one()==0
        finally: reader.dispose()
        writer._connection.rollback()
        writer.materialize()


def test_explicit_rebuild_preserves_historical_corruption(isolated_root):
    from bitcoin_village.persistence.outbox import rebuild_materialization
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        writer.materialize()
        expected=writer.paths.jsonl.read_bytes()
        damaged=expected[:-1]
        writer.paths.jsonl.write_bytes(damaged)
        with pytest.raises(Phase05Error,match='outbox_diverged'): writer.materialize()
        result=rebuild_materialization(writer)
        preserved=writer.paths.root/('events-v1.preserved-'+result['preserved_sha256'][7:]+'.jsonl')
        assert preserved.read_bytes()==damaged and writer.paths.jsonl.read_bytes()==expected


def test_uncommitted_outbox_is_neither_visible_nor_publishable(isolated_root,monkeypatch):
    from bitcoin_village.persistence.database import database_engine
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        original_insert=writer.store.insert
        observed=[]
        def during_commit(table,row):
            original_insert(table,row)
            if table!='event_outbox': return
            assert writer._connection.exec_driver_sql('SELECT count(*) FROM event_outbox').scalar_one()==1
            with pytest.raises(Phase05Error): writer.materialize()
            assert writer._connection.connection.driver_connection.in_transaction
            assert writer.paths.jsonl.read_bytes()==b''
            reader=database_engine(writer.paths.database,readonly=True)
            try:
                with reader.connect() as connection:
                    assert connection.exec_driver_sql('SELECT count(*) FROM event_outbox').scalar_one()==0
                    assert connection.exec_driver_sql('SELECT count(*) FROM events').scalar_one()==0
            finally: reader.dispose()
            observed.append(table)
            raise Phase05Error('repository_invalid')
        monkeypatch.setattr(writer.store,'insert',during_commit)
        with pytest.raises(Phase05Error): initialize_event(writer)
        assert observed==['event_outbox']
        assert not writer.store.all('events') and not writer.store.all('event_outbox')
        assert writer.checkpoint.head.last_sequence==0
