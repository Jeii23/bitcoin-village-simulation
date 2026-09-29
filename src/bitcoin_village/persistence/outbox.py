"""SQLite-authoritative, append-only JSONL materialization with exact prefix recovery."""

from __future__ import annotations

import fcntl
import os
from sqlalchemy import select

from .canonical import Phase05Error, canonical_json, standalone_json, content_hash, content_identifier, domain_bytes, raw_digest, safe_boundary, sha256, failure_point
from .database import RepositoryPaths, private_file, fsync_directory, directory
from .models import TABLES
from bitcoin_village.domain import event_schemas as s


def line_bytes(row: s.ImmutableOutboxProjectionV1) -> bytes:
    line=standalone_json(row.bundle)
    expected_export=sha256(domain_bytes('bvs-phase05-jsonl-chain-v1')+raw_digest(row.bundle.previous_export_hash,'sha256:')+canonical_json(s.project(s.CommittedEventBundleChainInputV1,row.bundle)))
    identity=s.project(s.OutboxIdentityInputV1,row)
    if (row.line_bytes_lowerhex!=line.hex() or row.line_sha256!=sha256(line)
        or row.bundle_sha256!=content_hash(row.bundle) or row.export_hash!=expected_export
        or row.export_hash!=row.bundle.export_hash or row.previous_export_hash!=row.bundle.previous_export_hash
        or row.event_sequence!=row.bundle.event.sequence or row.event_id!=row.bundle.event.event_id
        or row.run_id!=row.bundle.event.run_id
        or row.outbox_id!=content_identifier('outbox_sha256:','bvs-phase05-outbox-id-v1',identity)):
        raise Phase05Error('outbox_diverged')
    return line


@safe_boundary()
def materialize(paths: RepositoryPaths, store, *, fail_at=None):
    """Delivery bookkeeping never changes an authoritative transition or receipt."""
    from .repository import chain_anchor
    directory(paths.root)
    # SQLAlchemy also autobegins for reads. An actual SQLite transaction must
    # never be discarded or used to publish uncommitted authoritative records.
    if store.connection.connection.driver_connection.in_transaction:
        raise Phase05Error('repository_invalid')
    store.connection.rollback()
    relation=TABLES['event_outbox']
    rows=tuple(store.connection.execute(select(relation).order_by(relation.c.event_sequence)).mappings())
    run=store.get('simulation_runs',store.run_id)
    if run is None: raise Phase05Error('outbox_diverged')
    previous=chain_anchor(run,'export')
    entries=[]
    offset=0
    pending=False
    # Validate all authoritative payloads, their chain, and acknowledgements
    # before creating or changing the derived file.
    for position,row in enumerate(rows,1):
        entry=store.decode('event_outbox',row)
        expected=line_bytes(entry)
        delivered=row['delivery_state']=='delivered'
        if (entry.run_id!=store.run_id or entry.event_sequence!=position
            or entry.previous_export_hash!=previous or len(expected)>16*1024*1024
            or (delivered and (pending or row['attempt_count']<1
                or row['materialized_offset']!=offset or row['materialized_length']!=len(expected)))
            or (not delivered and (row['delivery_state']!='pending'
                or row['materialized_offset'] is not None or row['materialized_length'] is not None))):
            raise Phase05Error('outbox_diverged')
        entries.append((entry,expected,delivered))
        pending=pending or not delivered
        offset+=len(expected)
        previous=entry.export_hash
    store.connection.rollback()
    absent=not os.path.lexists(paths.jsonl)
    if absent and any(delivered for _,_,delivered in entries):
        # Absence explicitly authorizes regeneration from SQLite. Persist the
        # reset before creating the file so an interrupted rebuild is again a
        # pending append, with its prior attempt history retained.
        store.connection.exec_driver_sql('BEGIN IMMEDIATE')
        try:
            store.connection.execute(relation.update().where(relation.c.run_id==store.run_id).values(
                delivery_state='pending',materialized_offset=None,materialized_length=None))
            store.connection.commit()
        except BaseException:
            store.connection.rollback()
            raise
        entries=[(entry,expected,False) for entry,expected,_ in entries]
    failure_point(fail_at,'before_open')
    private_file(paths.jsonl,create=True)
    fd=os.open(paths.jsonl,os.O_RDWR | os.O_NOFOLLOW)
    try:
        failure_point(fail_at,'after_open')
        try:
            fcntl.flock(fd,fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Phase05Error('writer_already_active') from None
        # Verify the complete existing prefix before truncation, append, or DB updates.
        with os.fdopen(os.dup(fd),'rb') as existing:
            complete=0
            complete_count=0
            for index,(_,expected,delivered) in enumerate(entries):
                actual=existing.readline(16*1024*1024+1)
                if len(actual)>16*1024*1024:
                    raise Phase05Error('outbox_diverged')
                if not actual.endswith(b'\n'):
                    # Only a prefix of the next pending append can be repaired.
                    # Losing acknowledged bytes in an existing file is damage.
                    # An entirely absent materialization can be regenerated.
                    if (existing.read(1) or not expected.startswith(actual)
                        or (not absent and any(item[2] for item in entries[index:]))):
                        raise Phase05Error('outbox_diverged')
                    break
                if actual!=expected: raise Phase05Error('outbox_diverged')
                complete+=len(actual)
                complete_count+=1
            else:
                if existing.read(1): raise Phase05Error('outbox_diverged')
        if os.fstat(fd).st_size!=complete:
            os.ftruncate(fd,complete)
            os.fsync(fd)
        offset=0
        for index,(entry,expected,delivered) in enumerate(entries):
            if index>=complete_count:
                failure_point(fail_at,'before_write')
                os.lseek(fd,offset,os.SEEK_SET)
                if fail_at=='partial_write':
                    os.write(fd,expected[:max(1,len(expected)//2)])
                    os.fsync(fd)
                    raise Phase05Error('repository_invalid')
                remaining=memoryview(expected)
                while remaining:
                    count=os.write(fd,remaining[:max(1,len(remaining)//2)] if fail_at is not None else remaining)
                    if count<=0: raise Phase05Error('repository_invalid')
                    remaining=remaining[count:]
                    failure_point(fail_at,'during_append')
                failure_point(fail_at,'after_append')
            failure_point(fail_at,'before_file_fsync')
            os.fsync(fd)
            failure_point(fail_at,'after_file_fsync')
            failure_point(fail_at,'after_line')
            if not delivered:
                # The filename must be durable before SQLite acknowledges these bytes.
                failure_point(fail_at,'before_directory_fsync')
                fsync_directory(paths.root)
                failure_point(fail_at,'after_directory_fsync')
                failure_point(fail_at,'before_acknowledgement')
                store.connection.exec_driver_sql('BEGIN IMMEDIATE')
                try:
                    result=store.connection.execute(relation.update().where(
                        (relation.c.outbox_id==entry.outbox_id) & (relation.c.delivery_state=='pending')
                    ).values(delivery_state='delivered',attempt_count=relation.c.attempt_count+1,
                        materialized_offset=offset,materialized_length=len(expected)))
                    if result.rowcount!=1: raise Phase05Error('outbox_diverged')
                    failure_point(fail_at,'before_acknowledgement_commit')
                    store.connection.commit()
                    failure_point(fail_at,'after_acknowledgement')
                except BaseException:
                    store.connection.rollback()
                    raise
            offset+=len(expected)
        fsync_directory(paths.root)
        return {'line_count':len(entries),'size_bytes':offset,'export_terminal':previous}
    finally:
        fcntl.flock(fd,fcntl.LOCK_UN)
        os.close(fd)


@safe_boundary('outbox_diverged')
def verify_materialization(paths: RepositoryPaths, entries):
    """Read-only exact equality; unlike recovery this never truncates a partial tail."""
    private_file(paths.jsonl)
    with paths.jsonl.open('rb') as stream:
        for entry in sorted(entries,key=lambda row:row.event_sequence):
            expected=line_bytes(entry)
            if stream.read(len(expected))!=expected: raise Phase05Error('outbox_diverged')
        if stream.read(1): raise Phase05Error('outbox_diverged')


@safe_boundary('outbox_diverged')
def rebuild_materialization(writer):
    """Explicit trusted recovery: preserve the corrupt derived file, then rebuild."""
    from .database import read_private, fsync_file
    from .repository import audit_repository
    writer._ready()
    if writer._queue or writer._connection.in_transaction():
        raise Phase05Error('repository_invalid')
    audit_repository(writer.store,run=writer.run,live=writer.live,
        trusted_terminal=writer.checkpoint.head.repository_terminal_sha256)
    writer._connection.rollback()
    raw=read_private(writer.paths.jsonl,maximum=512*1024*1024)
    preserved=writer.paths.root/('events-v1.preserved-'+sha256(raw)[7:]+'.jsonl')
    if preserved.exists() or preserved.is_symlink():
        if read_private(preserved,maximum=512*1024*1024)!=raw:
            raise Phase05Error('outbox_diverged')
        writer.paths.jsonl.unlink()
    else:
        os.rename(writer.paths.jsonl,preserved)
    fsync_file(preserved)
    fsync_directory(writer.paths.root)
    result=materialize(writer.paths,writer.store)
    return {'preserved_sha256':sha256(raw),**result}
