"""Checkpoint C persistence gates using isolated, public synthetic Phase 5 rows."""

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import sys

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DatabaseError
from sqlalchemy.orm import Session, registry

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'unit'))
from test_phase05_repository import test_run, execution_inputs, isolated_root, initialize_event, occurrence
from test_phase05_atomic_writer import collect_all_principals, raw_inventory

from bitcoin_village.domain import event_schemas as s
from bitcoin_village.engine.writer import EngineWriter
from bitcoin_village.persistence import database, migrations, repository
from bitcoin_village.persistence.canonical import (
    HashWork, Phase05Error, canonical_json, standalone_json, parse_standalone_json,
    raw_digest, sha256,
)
from bitcoin_village.persistence.models import TABLES, PRIMARY_KEYS
from bitcoin_village.persistence.repository import RowStore, audit_repository, logical_snapshot, logical_state_hash
from bitcoin_village.persistence.snapshot import create_snapshot, backup_database, verify_snapshot


@pytest.fixture(scope='module')
def committed_repository(tmp_path_factory):
    from bitcoin_village.engine.replay import _checkpoint
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(database,'PROJECT_ROOT',tmp_path_factory.mktemp('phase05-c-source'))
        run,live=test_run()
        with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
            initialize_event(writer)
            frozen,_,_=collect_all_principals(writer,actors=1)
            writer.commit(frozen)
            writer.materialize()
            snapshot=create_snapshot(writer)
            writer._connection.exec_driver_sql('BEGIN IMMEDIATE')
            writer.store.insert('replay_checkpoints',_checkpoint(snapshot.logical,writer.checkpoint))
            writer._connection.commit()
            paths=writer.paths
        database.require_no_sidecars(paths.database)
        return run,paths,snapshot


@pytest.fixture
def copied_repository(committed_repository,isolated_root):
    run,source,snapshot=committed_repository
    paths=database.RepositoryPaths(run.run_id,create=True)
    # The fixture source is closed and explicitly sidecar-free. These are only
    # synthetic Phase 5 test files, never an external/Phase 4 repository.
    database.require_no_sidecars(source.database)
    shutil.copy2(source.database,paths.database)
    shutil.copy2(source.jsonl,paths.jsonl)
    return run,paths,snapshot


@pytest.mark.parametrize('operation',['update','delete','replace','orm'])
def test_every_append_only_table_rejects_mutation(copied_repository,operation,record_property):
    run,paths,_=copied_repository
    engine=database.database_engine(paths.database,readonly=False)
    guarded=migrations.revision_module(migrations.HEAD).APPEND_ONLY
    tested=[]
    try:
        with engine.connect() as connection:
            for name in guarded:
                relation=TABLES[name]
                row=connection.execute(select(relation).limit(1)).mappings().one()
                connection.rollback()
                before=tuple(connection.execute(select(relation)))
                connection.rollback()
                if operation=='orm':
                    mappings=registry()
                    model=type('GuardedRow',(),{})
                    mappings.map_imperatively(model,relation)
                    try:
                        with Session(connection) as session:
                            obj=session.scalars(select(model).limit(1)).one()
                            obj.record_json='{}'
                            with pytest.raises(DatabaseError): session.flush()
                            session.rollback()
                    finally: mappings.dispose()
                else:
                    statement={'update':relation.update().values(record_json='{}'),
                        'delete':relation.delete(),
                        'replace':relation.insert().prefix_with('OR REPLACE').values(**dict(row))}[operation]
                    with pytest.raises(DatabaseError): connection.execute(statement)
                    connection.rollback()
                assert tuple(connection.execute(select(relation)))==before
                connection.rollback()
                tested.append(name)
    finally: engine.dispose()
    assert len(tested)==26
    record_property('guarded_tables',json.dumps(tested))


@pytest.mark.parametrize('name',['event_outbox','schema_meta','engine_state','sequence_head'])
@pytest.mark.parametrize('operation',['immutable_update','delete','replace'])
def test_immutable_control_identity_and_outbox_guards(copied_repository,name,operation):
    _,paths,_=copied_repository
    engine=database.database_engine(paths.database,readonly=False)
    try:
        with engine.connect() as connection:
            relation=TABLES[name]
            row=connection.execute(select(relation).limit(1)).mappings().one()
            connection.rollback()
            if operation=='immutable_update':
                if name=='sequence_head':
                    # Its contents are mutable heads; only replacement/deletion
                    # is blocked. Transition audit checks their exact values.
                    connection.execute(relation.update().values(record_json=row['record_json']))
                    connection.rollback()
                    return
                if name=='event_outbox': values={'record_json':row['record_json']}
                elif name=='schema_meta': values={'run_creation_schema_revision':'p05_0001_event_store'}
                else:
                    record=json.loads(row['record_json'])
                    record['epoch_time_us']+=1
                    values={'record_json':canonical_json(record).decode('ascii')}
                statement=relation.update().values(**values)
            elif operation=='delete': statement=relation.delete()
            else: statement=relation.insert().prefix_with('OR REPLACE').values(**dict(row))
            with pytest.raises(DatabaseError): connection.execute(statement)
            connection.rollback()
    finally: engine.dispose()


def test_publication_bookkeeping_is_mutable_but_logical_history_is_not(copied_repository):
    run,paths,_=copied_repository
    engine=database.database_engine(paths.database,readonly=False)
    try:
        with engine.connect() as connection:
            store=RowStore(connection,run.run_id)
            before=audit_repository(store,run=run)
            logical=logical_state_hash(logical_snapshot(before))
            connection.rollback()
            connection.exec_driver_sql('BEGIN IMMEDIATE')
            connection.exec_driver_sql("UPDATE event_outbox SET delivery_state='pending',attempt_count=attempt_count+1,materialized_offset=NULL,materialized_length=NULL")
            connection.commit()
            after=audit_repository(store,run=run)
            assert after.checkpoint==before.checkpoint
            assert logical_state_hash(logical_snapshot(after))==logical
            connection.rollback()
            from bitcoin_village.persistence.outbox import materialize
            materialize(paths,store)
            assert logical_state_hash(logical_snapshot(audit_repository(store,run=run)))==logical
    finally: engine.dispose()


def _tamper(paths,table,mutate):
    connection=sqlite3.connect(paths.database)
    try:
        triggers=connection.execute("SELECT name,sql FROM sqlite_schema WHERE type='trigger' AND tbl_name=?",(table,)).fetchall()
        for name,_ in triggers: connection.execute('DROP TRIGGER '+name)
        key=PRIMARY_KEYS[table]
        columns=','.join(key)
        row=connection.execute('SELECT '+columns+',record_json FROM '+table+' ORDER BY '+columns+' LIMIT 1').fetchone()
        record=json.loads(row[-1])
        mutate(record)
        connection.execute('UPDATE '+table+' SET record_json=? WHERE '+' AND '.join(name+'=?' for name in key),
            (canonical_json(record).decode('ascii'),*row[:-1]))
        for _,sql in triggers: connection.execute(sql)
        connection.commit()
    finally: connection.close()


@pytest.mark.parametrize('kind',[
    'event','receipt_included','receipt_terminal_copy','transition','outbox','sequence_head',
    'engine_state','migration_provenance','run_identity','request_reference',
])
def test_integrity_and_open_reject_tampering_with_exact_guards_restored(copied_repository,kind,monkeypatch):
    run,paths,_=copied_repository
    table,field={
        'event':('events','previous_event_hash'),
        'receipt_included':('commit_receipts','repository_terminal_before'),
        'receipt_terminal_copy':('commit_receipts','repository_terminal_after'),
        'transition':('repository_transitions','repository_terminal_after'),
        'outbox':('event_outbox','line_sha256'),
        'sequence_head':('sequence_head','last_event_hash'),
        'engine_state':('engine_state','state_sha256'),
        'migration_provenance':('schema_meta','current_schema_manifest_sha256'),
        'run_identity':('simulation_runs','run_input_sha256'),
        'request_reference':('commit_requests','expected_command_set_sha256'),
    }[kind]
    def change(record):
        assert field in record
        record[field]='sha256:'+'ab'*32
    _tamper(paths,table,change)
    def forbidden(*args,**kwargs): raise AssertionError('open/audit invoked full logical hashing')
    monkeypatch.setattr(repository,'logical_snapshot',forbidden)
    monkeypatch.setattr(repository,'logical_state_hash',forbidden)
    engine=database.database_engine(paths.database,readonly=True)
    try:
        with engine.connect() as connection:
            migrations.validate_schema(connection,migrations.HEAD)
            with pytest.raises(Phase05Error): audit_repository(RowStore(connection,run.run_id),run=run)
    finally: engine.dispose()
    damaged=paths.database.read_bytes()
    original_jsonl=paths.jsonl.read_bytes()
    _,live=test_run()
    with pytest.raises(Phase05Error): EngineWriter(run,live,**execution_inputs(run))
    assert paths.database.read_bytes()==damaged and paths.jsonl.read_bytes()==original_jsonl


def test_pending_wal_is_included_by_backup_and_snapshot(isolated_root):
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        raw=writer._connection.connection.driver_connection
        raw.execute('PRAGMA wal_autocheckpoint=0')
        raw.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        main=writer.paths.database.read_bytes()
        occurrence(writer)
        assert writer.paths.database.read_bytes()==main
        assert Path(str(writer.paths.database)+'-wal').stat().st_size>32
        with pytest.raises(Phase05Error,match='migration_sidecar_conflict'):
            database.sqlite_connection(writer.paths.database,readonly=True,immutable=True)
        destination=writer.paths.root/'wal-backed-test.sqlite3'
        backup_database(writer.paths.database,destination)
        database.require_no_sidecars(destination)
        database.require_journal_mode(destination,'delete')
        connection=database.sqlite_connection(destination,readonly=True,wal=False,immutable=True)
        try: assert connection.execute('SELECT count(*) FROM events').fetchone()==(3,)
        finally: connection.close()
        writer.materialize()
        snapshot=create_snapshot(writer)
        assert snapshot.manifest.target_event_sequence==3
        assert len(snapshot.logical.events)==3
        assert verify_snapshot(writer.paths,snapshot.manifest.snapshot_id,
            trusted_terminal=writer.checkpoint.head.repository_terminal_sha256).logical==snapshot.logical


def test_snapshot_main_only_validation_rejects_wal_mode(copied_repository):
    run,paths,_=copied_repository
    from bitcoin_village.persistence.snapshot import _audit_file
    database.require_journal_mode(paths.database,'wal')
    database.require_no_sidecars(paths.database)
    with pytest.raises(Phase05Error,match='repository_invalid'):
        _audit_file(paths.database,run,None)
    database.require_no_sidecars(paths.database)


def test_transition_formulas_are_non_circular_and_logical_hash_is_separate(copied_repository):
    run,paths,_=copied_repository
    engine=database.database_engine(paths.database,readonly=True)
    try:
        with engine.connect() as connection:
            with HashWork() as work:
                audited=audit_repository(RowStore(connection,run.run_id),run=run)
                assert work.logical_hashes==0 and audited.counts.logical_hashes==0
            records=audited.inventory['repository_transitions']
            assert type(records[0].transition.delta) is s.RepositoryInitializationDeltaV1
            assert all(type(row.transition.delta) is s.CommitDeltaV1 for row in records[1:])
            previous=repository.chain_anchor(run,'repository')
            for record in records:
                raw=canonical_json(record.transition)
                assert b'repository_terminal_after' not in raw
                assert record.transition.repository_terminal_before==previous
                digest='sha256:'+hashlib.sha256(b'bvs-phase05-repository-transition-v1\0'+raw).hexdigest()
                expected='sha256:'+hashlib.sha256(b'bvs-phase05-repository-transition-chain-v1\0'+
                    bytes.fromhex(previous[7:])+bytes.fromhex(digest[7:])).hexdigest()
                assert record.transition_sha256==digest and record.repository_terminal_after==expected
                previous=expected
            with HashWork() as work:
                logical=logical_state_hash(logical_snapshot(audited))
                assert work.logical_hashes==1
            assert logical!=previous
    finally: engine.dispose()


def test_journal_bookkeeping_can_advance_but_completed_record_is_append_only(copied_repository):
    run,paths,_=copied_repository
    engine=database.database_engine(paths.database,readonly=False)
    try:
        with engine.connect() as connection:
            store=RowStore(connection,run.run_id)
            audit=audit_repository(store,run=run)
            transition,_=repository.migration_transition(run,audit.checkpoint,audit.generation,migrations.BASE_REVISION)
            journal=migrations._journal_for(transition)
            connection.rollback()
            connection.exec_driver_sql('BEGIN IMMEDIATE')
            store.insert('migration_journals',journal)
            relation=TABLES['migration_journals']
            for state in ('source_checkpointed','complete'):
                journal=s.MigrationJournalV1.model_validate({**journal.model_dump(),'state':state})
                connection.execute(relation.update().values(record_json=canonical_json(journal).decode('ascii')))
            connection.commit()
            row=dict(connection.execute(select(relation)).mappings().one())
            connection.rollback()
            for statement in (relation.update().values(record_json=row['record_json']),relation.delete(),
                    relation.insert().prefix_with('OR REPLACE').values(**row)):
                with pytest.raises(DatabaseError): connection.execute(statement)
                connection.rollback()
            assert audit_repository(store,run=run).checkpoint==audit.checkpoint
    finally: engine.dispose()


@pytest.mark.parametrize('name',['snapshot-manifest-v1.json','snapshot-artifacts-v1.json','logical-state-v1.json'])
@pytest.mark.parametrize('ending',['missing_lf','double_lf','crlf'])
def test_snapshot_standalone_framing_is_checked_at_read_boundary(copied_repository,name,ending):
    _,paths,source=copied_repository
    copied=paths.snapshots/source.manifest.snapshot_id
    shutil.copytree(source.path,copied)
    path=copied/name
    raw=path.read_bytes()
    replacement={'missing_lf':raw[:-1],'double_lf':raw+b'\n','crlf':raw[:-1]+b'\r\n'}[ending]
    path.write_bytes(replacement)
    if name=='logical-state-v1.json':
        inventory_path=copied/'snapshot-artifacts-v1.json'
        inventory=parse_standalone_json(inventory_path.read_bytes())
        for item in inventory['artifacts']:
            if item['name']==name: item.update(size_bytes=len(replacement),sha256=sha256(replacement))
        inventory_path.write_bytes(standalone_json(inventory))
    before={p.name:p.read_bytes() for p in copied.iterdir()}
    with pytest.raises(Phase05Error):
        verify_snapshot(paths,source.manifest.snapshot_id,trusted_terminal=source.manifest.repository_terminal)
    assert {p.name:p.read_bytes() for p in copied.iterdir()}==before


def test_retry_of_uncertain_committed_request_after_restart(isolated_root,monkeypatch):
    import bitcoin_village.engine.writer as engine_module
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run),create=True) as writer:
        initialize_event(writer)
        writer.fail_at='after_commit'
        with pytest.raises(Phase05Error): occurrence(writer)
        assert writer._unusable
        request=writer._queue[0]._request
        receipt=next(row for row in writer.store.all('commit_receipts')
            if row.commit_request_id==request.commit_request_id)
        assert receipt.first_sequence==2 and receipt.last_sequence==3
        assert writer.paths.jsonl.read_bytes()==b''
    run,live=test_run()
    with EngineWriter(run,live,**execution_inputs(run)) as writer:
        before=raw_inventory(writer)
        checkpoint=writer.checkpoint
        jsonl=writer.paths.jsonl.read_bytes()
        def forbidden(*args,**kwargs): pytest.fail('retry reran a handler or inserted rows')
        monkeypatch.setattr(engine_module,'command_handler',forbidden)
        monkeypatch.setattr(writer.store,'insert',forbidden)
        assert writer._commit_request(request)==receipt
        changed=request.model_copy(update={'request_sha256':'sha256:'+'ab'*32})
        with pytest.raises(Phase05Error,match='idempotency_conflict'):
            writer._commit_request(changed)
        assert writer.checkpoint==checkpoint and raw_inventory(writer)==before
        assert writer.paths.jsonl.read_bytes()==jsonl and len(jsonl.splitlines())==3
