"""Explicit logical snapshots with private, atomically published recovery artifacts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import sqlite3

from bitcoin_village.domain import event_schemas as s
from .canonical import Phase05Error, standalone_json, content_identifier, parse_standalone_json, raw_digest, safe_boundary, sha256, failure_point
from .database import (
    DATABASE_NAME, JSONL_NAME, database_engine, directory, fsync_directory,
    fsync_file, private_file, read_private, require_no_sidecars, require_journal_mode, sqlite_connection, write_new, WriterLock,
)
from .outbox import verify_materialization
from .repository import AuditedRepository, RowStore, audit_repository, logical_snapshot, logical_state_hash

LOGICAL_NAME = 'logical-state-v1.json'
MANIFEST_NAME = 'snapshot-manifest-v1.json'
INVENTORY_NAME = 'snapshot-artifacts-v1.json'
MAX_SNAPSHOT_BYTES = 512*1024*1024
BUNDLE_NAMES = frozenset((DATABASE_NAME,JSONL_NAME,LOGICAL_NAME,MANIFEST_NAME,INVENTORY_NAME))


@dataclass(frozen=True)
class Snapshot:
    manifest: s.SnapshotManifestV1
    inventory: s.SnapshotArtifactInventoryV1
    path: Path
    audited: AuditedRepository
    logical: s.LogicalRepositorySnapshotV1


@safe_boundary('snapshot_invalid')
def backup_database(source: Path, destination: Path, *, source_immutable=False, fail_at=None):
    """SQLite's backup API, never a live main/WAL byte copy."""
    directory(source.parent)
    directory(destination.parent)
    if destination.exists() or destination.is_symlink():
        raise Phase05Error('snapshot_invalid')
    failure_point(fail_at,'before_backup','snapshot_invalid')
    private_file(destination, create=True)
    origin=sqlite_connection(source, readonly=True, wal=False, immutable=source_immutable)
    try:
        target=sqlite3.connect(destination, isolation_level=None)
        try:
            origin.backup(target,pages=64,
                progress=lambda *_: failure_point(fail_at,'backup_copy','snapshot_invalid'))
            failure_point(fail_at,'after_backup','snapshot_invalid')
            if target.execute('PRAGMA journal_mode=DELETE').fetchone()!=('delete',):
                raise Phase05Error('snapshot_invalid')
            if target.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]:
                raise Phase05Error('snapshot_invalid')
        finally:
            target.close()
    finally:
        origin.close()
    require_no_sidecars(destination)
    failure_point(fail_at,'before_file_fsync','snapshot_invalid')
    fsync_file(destination)
    failure_point(fail_at,'after_file_fsync','snapshot_invalid')
    failure_point(fail_at,'before_directory_fsync','snapshot_invalid')
    fsync_directory(destination.parent)
    failure_point(fail_at,'after_directory_fsync','snapshot_invalid')


def _put_exact(path, raw, *, fail_at=None):
    directory(path.parent)
    if path.exists() or path.is_symlink():
        if read_private(path,maximum=MAX_SNAPSHOT_BYTES)!=raw:
            raise Phase05Error('snapshot_invalid')
    else:
        write_new(path,raw,fail_at=fail_at)
    fsync_file(path)


def _register_snapshot(writer, manifest, fail_at):
    existing=writer.store.get('snapshot_manifests',manifest.snapshot_id)
    writer._connection.rollback()
    if existing is not None:
        if existing!=manifest: raise Phase05Error('snapshot_invalid')
        return
    writer._connection.exec_driver_sql('BEGIN IMMEDIATE')
    try:
        writer.store.insert('snapshot_manifests',manifest)
        failure_point(fail_at,'before_registration_commit','snapshot_invalid')
        writer._connection.commit()
        failure_point(fail_at,'after_registration_commit','snapshot_invalid')
    except BaseException:
        writer._connection.rollback()
        raise


def _hook(fail_at, prefix):
    return None if fail_at is None else lambda point: failure_point(fail_at,prefix+'.'+point,'snapshot_invalid')


def _audit_file(path, run, terminal, *, run_id=None):
    require_no_sidecars(path)
    require_journal_mode(path,'delete')
    engine=database_engine(path,readonly=True,wal=False,immutable=True)
    try:
        with engine.connect() as connection:
            if run is None:
                run=RowStore(connection,run_id).get('simulation_runs',run_id)
                if run is None: raise Phase05Error('snapshot_invalid')
            return audit_repository(RowStore(connection,run.run_id),run=run,trusted_terminal=terminal)
    finally:
        engine.dispose()


@safe_boundary('snapshot_invalid')
def create_snapshot(writer, *, fail_at=None) -> Snapshot:
    writer._ready()
    writer.paths.validate()
    if writer._queue or writer._connection.in_transaction():
        raise Phase05Error('snapshot_invalid')
    writer.materialize()
    audited=audit_repository(writer.store,run=writer.run,live=writer.live,
        trusted_terminal=writer.checkpoint.head.repository_terminal_sha256)
    writer._connection.rollback()
    logical=logical_snapshot(audited)
    logical_bytes=standalone_json(logical)
    entries=logical.outbox_entries
    verify_materialization(writer.paths,entries)
    jsonl=b''.join(bytes.fromhex(row.line_bytes_lowerhex) for row in entries)
    head=audited.checkpoint.head
    meta=audited.checkpoint.schema_meta
    run=writer.run
    identity=s.make(s.SnapshotManifestIdentityInputV1,run_id=run.run_id,run_input_sha256=run.run_input_sha256,
        snapshot_policy_id='phase05-logical-snapshot-v1',
        run_creation_schema_revision=meta.run_creation_schema_revision,
        run_creation_migration_manifest_sha256=meta.run_creation_migration_manifest_sha256,
        database_generation_id=meta.database_generation_id,current_schema_revision=meta.current_schema_revision,
        current_schema_manifest_sha256=meta.current_schema_manifest_sha256,
        source_tree_sha256=run.run_input.source_tree_sha256,dependency_lock_sha256=run.run_input.dependency_lock_sha256,
        prehistory_source_ids=(run.run_input.phase3_prehistory_source_id,run.run_input.phase4_prehistory_source_id),
        target_transition_ordinal=head.last_transition_ordinal,target_event_sequence=head.last_sequence,
        event_terminal=head.last_event_hash,export_terminal=head.last_export_hash,export_count=len(entries),
        export_size=len(jsonl),engine_state_sha256=audited.checkpoint.state.state_sha256,
        repository_terminal=head.repository_terminal_sha256,logical_state_sha256=logical_state_hash(logical),
        replay_policy_id='phase05-recorded-transition-replay-v1')
    manifest=s.SnapshotManifestV1.model_validate({**identity.model_dump(),
        'snapshot_id':content_identifier('snapshot_sha256:','bvs-phase05-snapshot-id-v1',identity)})
    final=writer.paths.snapshots/manifest.snapshot_id
    if final.exists() or final.is_symlink():
        result=verify_snapshot(writer.paths,manifest.snapshot_id,trusted_terminal=head.repository_terminal_sha256)
        fsync_directory(writer.paths.snapshots)
        _register_snapshot(writer,result.manifest,fail_at)
        return result
    pending=directory(writer.paths.snapshots/'snapshot-v1.pending',create=True)
    if any(path.name not in BUNDLE_NAMES for path in pending.iterdir()):
        raise Phase05Error('snapshot_invalid')
    _put_exact(pending/LOGICAL_NAME,logical_bytes,fail_at=_hook(fail_at,'logical'))
    failure_point(fail_at,'after_logical','snapshot_invalid')
    database=pending/DATABASE_NAME
    if not database.exists(): backup_database(writer.paths.database,database,fail_at=_hook(fail_at,'database'))
    backed=_audit_file(database,run,head.repository_terminal_sha256)
    if logical_state_hash(logical_snapshot(backed))!=manifest.logical_state_sha256:
        raise Phase05Error('snapshot_invalid')
    _put_exact(pending/JSONL_NAME,jsonl,fail_at=_hook(fail_at,'jsonl'))
    _put_exact(pending/MANIFEST_NAME,standalone_json(manifest),fail_at=_hook(fail_at,'manifest'))
    artifacts=[]
    for name in (DATABASE_NAME,JSONL_NAME,LOGICAL_NAME,MANIFEST_NAME):
        raw=read_private(pending/name,maximum=MAX_SNAPSHOT_BYTES)
        artifacts.append(s.make(s.SnapshotArtifactV1,name=name,size_bytes=len(raw),sha256=sha256(raw)))
        fsync_file(pending/name)
    inventory=s.make(s.SnapshotArtifactInventoryV1,snapshot_id=manifest.snapshot_id,
        artifacts=tuple(sorted(artifacts,key=lambda a:a.name)))
    _put_exact(pending/INVENTORY_NAME,standalone_json(inventory),fail_at=_hook(fail_at,'inventory'))
    # Validate the complete bundle before its directory name becomes published.
    _verify_bundle(writer.paths,manifest.snapshot_id,pending,trusted_terminal=head.repository_terminal_sha256)
    failure_point(fail_at,'before_pending_fsync','snapshot_invalid')
    fsync_directory(pending)
    failure_point(fail_at,'before_publish','snapshot_invalid')
    os.rename(pending,final)
    failure_point(fail_at,'after_rename','snapshot_invalid')
    failure_point(fail_at,'before_parent_fsync','snapshot_invalid')
    fsync_directory(writer.paths.snapshots)
    failure_point(fail_at,'after_publish','snapshot_invalid')
    _register_snapshot(writer,manifest,fail_at)
    return Snapshot(manifest,inventory,final,backed,logical)


@safe_boundary('snapshot_invalid')
def verify_snapshot(paths, snapshot_id, *, trusted_terminal) -> Snapshot:
    paths.validate()
    raw_digest(snapshot_id,'snapshot_sha256:')
    path=directory(paths.snapshots/snapshot_id)
    return _verify_bundle(paths,snapshot_id,path,trusted_terminal=trusted_terminal)


def _verify_bundle(paths, snapshot_id, path, *, trusted_terminal):
    directory(path)
    names=BUNDLE_NAMES
    if {item.name for item in path.iterdir()}!=names:
        raise Phase05Error('snapshot_invalid')
    manifest=s.SnapshotManifestV1.model_validate(parse_standalone_json(read_private(path/MANIFEST_NAME,maximum=65536)))
    inventory=s.SnapshotArtifactInventoryV1.model_validate(parse_standalone_json(read_private(path/INVENTORY_NAME,maximum=65536)))
    if manifest.snapshot_id!=snapshot_id or inventory.snapshot_id!=snapshot_id or manifest.run_id!=paths.run_id or manifest.repository_terminal!=trusted_terminal:
        raise Phase05Error('snapshot_invalid')
    if tuple(a.name for a in inventory.artifacts)!=tuple(sorted(names-{INVENTORY_NAME})):
        raise Phase05Error('snapshot_invalid')
    for artifact in inventory.artifacts:
        raw=read_private(path/artifact.name,maximum=MAX_SNAPSHOT_BYTES)
        if len(raw)!=artifact.size_bytes or sha256(raw)!=artifact.sha256:
            raise Phase05Error('snapshot_invalid')
    audited=_audit_file(path/DATABASE_NAME,None,trusted_terminal,run_id=paths.run_id)
    logical=logical_snapshot(audited)
    # Typed rows from the one database audit produce the only permitted logical
    # artifact bytes. Equality also rejects noncanonical/unregistered file input.
    if read_private(path/LOGICAL_NAME,maximum=MAX_SNAPSHOT_BYTES)!=standalone_json(logical):
        raise Phase05Error('snapshot_invalid')
    if logical_state_hash(logical)!=manifest.logical_state_sha256:
        raise Phase05Error('snapshot_invalid')
    expected_jsonl=b''.join(bytes.fromhex(row.line_bytes_lowerhex) for row in logical.outbox_entries)
    if read_private(path/JSONL_NAME,maximum=MAX_SNAPSHOT_BYTES)!=expected_jsonl:
        raise Phase05Error('snapshot_invalid')
    head=logical.sequence_head
    meta=logical.schema_meta
    if (manifest.target_transition_ordinal!=head.last_transition_ordinal or manifest.target_event_sequence!=head.last_sequence
        or manifest.event_terminal!=head.last_event_hash or manifest.export_terminal!=head.last_export_hash
        or manifest.export_count!=len(logical.outbox_entries) or manifest.export_size!=len(expected_jsonl)
        or manifest.engine_state_sha256!=logical.engine_state.state_sha256 or manifest.run_input_sha256!=logical.run.run_input_sha256
        or manifest.source_tree_sha256!=logical.run.run_input.source_tree_sha256
        or manifest.dependency_lock_sha256!=logical.run.run_input.dependency_lock_sha256
        or manifest.prehistory_source_ids!=(logical.run.run_input.phase3_prehistory_source_id,logical.run.run_input.phase4_prehistory_source_id)
        or any(getattr(manifest,key)!=getattr(meta,key) for key in ('database_generation_id','current_schema_revision',
            'current_schema_manifest_sha256','run_creation_schema_revision','run_creation_migration_manifest_sha256'))):
        raise Phase05Error('snapshot_invalid')
    return Snapshot(manifest,inventory,path,audited,logical)


@dataclass(frozen=True)
class RecoveryPaths:
    """Fixed operation paths, shared by restore and recorded replay only."""
    root: Path

    @property
    def lock(self): return self.root/'recovery-v1.lock'


def recovery_paths(paths, trusted_terminal):
    paths.validate()
    raw_digest(trusted_terminal,'sha256:')
    root=directory(paths.replay/trusted_terminal[7:],create=True)
    # Fsync the new root's directory entry as well as its eventual contents.
    # Repeat on recovery: an existing entry may follow an interrupted fsync.
    fsync_directory(paths.replay)
    return RecoveryPaths(root)


@safe_boundary('snapshot_invalid')
def restore_snapshot(paths, snapshot_id, *, trusted_terminal, fail_at=None) -> Snapshot:
    """Restore the verified recovery bundle into a separate, fixed same-run candidate.

    This does not replace the live repository, create a run, or authorize continuation.
    Only the five approved artifacts are read; there is no recursive collection.
    """
    source=verify_snapshot(paths,snapshot_id,trusted_terminal=trusted_terminal)
    operation=recovery_paths(paths,trusted_terminal)
    with WriterLock(operation):
        final=operation.root/'restore-v1'
        if final.exists() or final.is_symlink():
            result=_verify_bundle(paths,snapshot_id,final,trusted_terminal=trusted_terminal)
            fsync_directory(operation.root)
            return result
        pending=directory(operation.root/'restore-v1.pending',create=True)
        if any(path.name not in BUNDLE_NAMES for path in pending.iterdir()):
            raise Phase05Error('snapshot_invalid')
        for name in sorted(BUNDLE_NAMES):
            # Source is a closed, verified DELETE-mode SQLite backup. Its exact
            # bytes, unlike a live main-only copy, are covered by the inventory.
            _put_exact(pending/name,read_private(source.path/name,maximum=MAX_SNAPSHOT_BYTES),
                fail_at=_hook(fail_at,name))
        _verify_bundle(paths,snapshot_id,pending,trusted_terminal=trusted_terminal)
        failure_point(fail_at,'before_pending_fsync','snapshot_invalid')
        fsync_directory(pending)
        failure_point(fail_at,'before_publish','snapshot_invalid')
        os.rename(pending,final)
        failure_point(fail_at,'after_rename','snapshot_invalid')
        failure_point(fail_at,'before_parent_fsync','snapshot_invalid')
        fsync_directory(operation.root)
        failure_point(fail_at,'after_publish','snapshot_invalid')
        return _verify_bundle(paths,snapshot_id,final,trusted_terminal=trusted_terminal)


@safe_boundary('snapshot_invalid')
def verify_restored_snapshot(paths, snapshot_id, *, trusted_terminal):
    paths.validate()
    raw_digest(snapshot_id,'snapshot_sha256:')
    raw_digest(trusted_terminal,'sha256:')
    root=directory(paths.replay/trusted_terminal[7:])
    return _verify_bundle(paths,snapshot_id,directory(root/'restore-v1'),trusted_terminal=trusted_terminal)
