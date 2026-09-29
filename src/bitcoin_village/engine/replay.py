"""Seedless recorded-transition replay into a separately published logical replica."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

from bitcoin_village.domain import event_schemas as s
from bitcoin_village.persistence.canonical import (
    Phase05Error, standalone_json, content_identifier, parse_standalone_json, safe_boundary, failure_point,
)
from bitcoin_village.persistence.database import (
    DATABASE_NAME, JSONL_NAME, atomic_private, database_engine, directory,
    fsync_directory, fsync_file, read_private, write_new, WriterLock, require_no_sidecars,
)
from bitcoin_village.persistence.migrations import apply_revision
from bitcoin_village.persistence.outbox import materialize, verify_materialization
from bitcoin_village.persistence.repository import (
    Checkpoint, RowStore, audit_repository, commit_records, initialize,
    logical_snapshot, logical_state_hash,
)
from bitcoin_village.persistence.snapshot import (
    LOGICAL_NAME, MAX_SNAPSHOT_BYTES, verify_snapshot, verify_restored_snapshot, recovery_paths, _put_exact,
)

CHECKPOINT_NAME='replay-checkpoint-v1.json'
MANIFEST_NAME='replay-manifest-v1.json'


@dataclass(frozen=True)
class ReplayResult:
    manifest: s.ReplayManifestV1
    path: Path
    source_audit_counts: object
    candidate_audit_counts: object
    applied_transitions: int


@dataclass(frozen=True)
class _CandidatePaths:
    root: Path

    @property
    def database(self): return self.root/DATABASE_NAME

    @property
    def jsonl(self): return self.root/JSONL_NAME


def _checkpoint(target, current):
    head=current.head
    meta=current.schema_meta
    identity=s.make(s.ReplayCheckpointIdentityInputV1,run_id=target.run.run_id,
        replay_policy_id='phase05-recorded-transition-replay-v1',
        target_transition_ordinal=target.sequence_head.last_transition_ordinal,
        target_repository_terminal=target.sequence_head.repository_terminal_sha256,
        target_event_sequence=target.sequence_head.last_sequence,target_event_hash=target.sequence_head.last_event_hash,
        applied_transition_ordinal=head.last_transition_ordinal,applied_repository_terminal=head.repository_terminal_sha256,
        applied_event_sequence=head.last_sequence,applied_event_hash=head.last_event_hash,
        state_sha256=current.state.state_sha256,database_generation_id=meta.database_generation_id,
        run_creation_schema_revision=meta.run_creation_schema_revision,
        run_creation_migration_manifest_sha256=meta.run_creation_migration_manifest_sha256,
        current_schema_revision=meta.current_schema_revision,current_schema_manifest_sha256=meta.current_schema_manifest_sha256)
    return s.ReplayCheckpointV1.model_validate({**identity.model_dump(),
        'replay_checkpoint_id':content_identifier('replay_sha256:','bvs-phase05-replay-checkpoint-v1',identity)})


def _after(record):
    delta=record.transition.delta
    if record.transition.transition_kind=='initialization':
        state,meta,head=delta.engine_state,delta.schema_meta,delta.sequence_head
    elif record.transition.transition_kind=='commit':
        state,meta,head=delta.engine_state_after,delta.schema_meta,delta.sequence_head_after
    else:
        raise Phase05Error('replay_mismatch')
    head=s.SequenceHeadV1.model_validate({**head.model_dump(),
        'repository_terminal_sha256':record.repository_terminal_after})
    return Checkpoint(state,head,meta)


def _store_checkpoint(store,target,current,path):
    checkpoint=_checkpoint(target,current)
    store.insert('replay_checkpoints',checkpoint)
    return checkpoint


@safe_boundary('replay_mismatch')
def replay_snapshot(paths,snapshot_id,*,trusted_terminal,checkpoint_every=1,stop_after=None,fail_at=None) -> ReplayResult:
    snapshot=verify_snapshot(paths,snapshot_id,trusted_terminal=trusted_terminal)
    operation=recovery_paths(paths,trusted_terminal)
    with WriterLock(operation):
        return _replay_verified(paths,snapshot,operation.root,checkpoint_every=checkpoint_every,stop_after=stop_after,fail_at=fail_at)


@safe_boundary('replay_mismatch')
def replay_restored_snapshot(paths,snapshot_id,*,trusted_terminal,checkpoint_every=1,stop_after=None,fail_at=None) -> ReplayResult:
    """Reconstruct from the restored backup's authoritative SQLite records."""
    snapshot=verify_restored_snapshot(paths,snapshot_id,trusted_terminal=trusted_terminal)
    operation=recovery_paths(paths,trusted_terminal)
    with WriterLock(operation):
        root=directory(operation.root/'restored-replay-v1',create=True)
        fsync_directory(operation.root)
        return _replay_verified(paths,snapshot,root,checkpoint_every=checkpoint_every,stop_after=stop_after,fail_at=fail_at)


def _replay_verified(paths,snapshot,root,*,checkpoint_every,stop_after,fail_at):
    if type(checkpoint_every) is not int or not 1<=checkpoint_every<=65536:
        raise Phase05Error('replay_mismatch')
    if stop_after is not None and (type(stop_after) is not int or stop_after<0):
        raise Phase05Error('replay_mismatch')
    # A snapshot's retained terminal is supplied by the operator, never learned
    # from the candidate. Its SQLite database remains the authoritative source.
    trusted_terminal=snapshot.manifest.repository_terminal
    source=snapshot.audited
    target=snapshot.logical
    run=target.run
    target_hash=snapshot.manifest.logical_state_sha256
    directory(root)
    active=root/'active-attempt-v1.json'
    def finish():
        # A crash after rename can retain this pointer. Remove only a matching
        # validated operation pointer, preserving any abandoned candidate files.
        if active.exists() or active.is_symlink():
            pointer=s.ReplayAttemptV1.model_validate(parse_standalone_json(read_private(active,maximum=4096)))
            if pointer.target_repository_terminal!=trusted_terminal:
                raise Phase05Error('replay_mismatch')
            active.unlink()
        fsync_directory(root)
    def crash(point): failure_point(fail_at,point,'replay_mismatch')
    published=root/'result-v1'
    if published.exists() or published.is_symlink():
        result=_verify_result(directory(published),source,target,target_hash,0)
        finish()
        return result
    if active.exists() or active.is_symlink():
        attempt=s.ReplayAttemptV1.model_validate(parse_standalone_json(read_private(active,maximum=4096)))
        if attempt.target_repository_terminal!=trusted_terminal:
            raise Phase05Error('replay_mismatch')
    else:
        attempt=s.make(s.ReplayAttemptV1,target_repository_terminal=trusted_terminal,attempt_ordinal=0)
        write_new(active,standalone_json(attempt))

    candidate=directory(root/f'attempt-{attempt.attempt_ordinal:010d}',create=True)
    candidate_paths=_CandidatePaths(candidate)
    current=None
    if candidate_paths.database.exists():
        # One forward validation of a resumable candidate, never prefix-per-receipt.
        try:
            checkpoint=s.ReplayCheckpointV1.model_validate(parse_standalone_json(read_private(candidate/CHECKPOINT_NAME,maximum=65536)))
            engine=database_engine(candidate_paths.database,readonly=True,wal=False)
            try:
                with engine.connect() as connection:
                    resumed=audit_repository(RowStore(connection,paths.run_id),run=run,
                        trusted_terminal=checkpoint.applied_repository_terminal)
            finally:
                engine.dispose()
            if checkpoint!=_checkpoint(target,resumed.checkpoint):
                raise Phase05Error('replay_mismatch')
            ordinal=checkpoint.applied_transition_ordinal
            if ordinal>target.sequence_head.last_transition_ordinal or resumed.inventory['repository_transitions']!=target.repository_transitions[:ordinal+1]:
                raise Phase05Error('replay_mismatch')
            current=resumed.checkpoint
        except Exception:
            # Preserve the complete failed attempt. The active counter, not file
            # ordering or timestamps, allocates the next isolated attempt.
            attempt=s.make(s.ReplayAttemptV1,target_repository_terminal=trusted_terminal,
                attempt_ordinal=attempt.attempt_ordinal+1)
            atomic_private(active,standalone_json(attempt))
            candidate=root/f'attempt-{attempt.attempt_ordinal:010d}'
            if candidate.exists() or candidate.is_symlink(): raise Phase05Error('replay_mismatch')
            directory(candidate,create=True)
            candidate_paths=_CandidatePaths(candidate)
    elif any(candidate.iterdir()):
        raise Phase05Error('replay_mismatch')

    applied=0
    if current is None:
        apply_revision(candidate_paths.database,run.run_input.run_creation_schema_revision)
        engine=database_engine(candidate_paths.database,readonly=False)
        try:
            with engine.connect() as connection:
                store=RowStore(connection,paths.run_id)
                connection.exec_driver_sql('BEGIN IMMEDIATE')
                current=initialize(store,run,target.principals)
                if store.get('repository_transitions',paths.run_id,0)!=target.repository_transitions[0]:
                    raise Phase05Error('replay_mismatch')
                checkpoint=_store_checkpoint(store,target,current,candidate)
                crash('before_initialization_commit')
                connection.commit()
                crash('after_initialization_commit')
                atomic_private(candidate/CHECKPOINT_NAME,standalone_json(checkpoint))
                crash('after_initialization_checkpoint')
                applied+=1
        finally:
            engine.dispose()
        if stop_after==0: raise Phase05Error('replay_mismatch')

    # Source validation already derived each exact transition and covered every
    # immutable row. Reproduction consumes those verified typed deltas only.
    for record in target.repository_transitions[current.head.last_transition_ordinal+1:]:
        delta=record.transition.delta
        if record.transition.repository_terminal_before!=current.head.repository_terminal_sha256:
            raise Phase05Error('replay_mismatch')
        if record.transition.transition_kind=='migration':
            apply_revision(candidate_paths.database,delta.schema_meta_after.current_schema_revision)
            head=s.SequenceHeadV1.model_validate({**delta.sequence_head_after.model_dump(),
                'repository_terminal_sha256':record.repository_terminal_after})
            after=Checkpoint(current.state,head,delta.schema_meta_after)
        else:
            after=_after(record)
        engine=database_engine(candidate_paths.database,readonly=False)
        try:
            with engine.connect() as connection:
                store=RowStore(connection,paths.run_id)
                connection.exec_driver_sql('BEGIN IMMEDIATE')
                if record.transition.transition_kind=='commit':
                    records=tuple(commit_records(delta,record))
                    for table,row in records:
                        if table=='immutable_sources': store.insert(table,row)
                    for table,row in records:
                        if table!='immutable_sources': store.insert(table,row)
                    store.update_control('engine_state',after.state)
                else:
                    store.update_control('schema_meta',after.schema_meta)
                store.insert('repository_transitions',record)
                store.update_control('sequence_head',after.head)
                ordinal=record.transition.transition_ordinal
                save=ordinal%checkpoint_every==0 or ordinal==target.sequence_head.last_transition_ordinal or ordinal==stop_after
                if save: checkpoint=_store_checkpoint(store,target,after,candidate)
                crash('before_transition_commit')
                connection.commit()
                crash('after_transition_commit')
                if save: atomic_private(candidate/CHECKPOINT_NAME,standalone_json(checkpoint))
                crash('after_transition_checkpoint')
                applied+=1
                current=after
        finally:
            engine.dispose()
        if stop_after==record.transition.transition_ordinal:
            raise Phase05Error('replay_mismatch')

    engine=database_engine(candidate_paths.database,readonly=False)
    try:
        with engine.connect() as connection:
            store=RowStore(connection,paths.run_id)
            materialize(candidate_paths,store)
    finally:
        engine.dispose()
    result=_verify_result(candidate,source,target,target_hash,applied,published=False)
    require_no_sidecars(candidate_paths.database)
    _put_exact(candidate/MANIFEST_NAME,standalone_json(result.manifest))
    for name in (DATABASE_NAME,JSONL_NAME,CHECKPOINT_NAME,MANIFEST_NAME): fsync_file(candidate/name)
    fsync_directory(candidate)
    crash('before_publish')
    os.rename(candidate,published)
    crash('after_rename')
    fsync_directory(root)
    crash('after_parent_fsync')
    manifest=s.ReplayManifestV1.model_validate({**result.manifest.model_dump(),'publication_status':'published'})
    atomic_private(published/MANIFEST_NAME,standalone_json(manifest))
    crash('after_manifest_publish')
    fsync_directory(published)
    finish()
    crash('after_pointer_removal')
    return ReplayResult(manifest,published,result.source_audit_counts,result.candidate_audit_counts,applied)


def _verify_result(path,source,target,target_hash,applied,*,published=True):
    candidate_paths=_CandidatePaths(path)
    require_no_sidecars(candidate_paths.database)
    engine=database_engine(candidate_paths.database,readonly=True,wal=False,immutable=True)
    try:
        with engine.connect() as connection:
            candidate=audit_repository(RowStore(connection,target.run.run_id),run=target.run,
                trusted_terminal=target.sequence_head.repository_terminal_sha256)
    finally:
        engine.dispose()
    logical=logical_snapshot(candidate)
    digest=logical_state_hash(logical)
    if digest!=target_hash or logical!=target:
        raise Phase05Error('replay_mismatch')
    verify_materialization(candidate_paths,logical.outbox_entries)
    jsonl=read_private(candidate_paths.jsonl,maximum=MAX_SNAPSHOT_BYTES)
    expected=b''.join(bytes.fromhex(entry.line_bytes_lowerhex) for entry in target.outbox_entries)
    if jsonl!=expected: raise Phase05Error('replay_mismatch')
    meta=logical.schema_meta
    head=logical.sequence_head
    manifest=s.make(s.ReplayManifestV1,source_run_id=target.run.run_id,
        target_transition_ordinal=head.last_transition_ordinal,target_repository_terminal=head.repository_terminal_sha256,
        target_event_sequence=head.last_sequence,target_event_hash=head.last_event_hash,
        replay_policy_id='phase05-recorded-transition-replay-v1',
        run_creation_schema_revision=meta.run_creation_schema_revision,
        run_creation_migration_manifest_sha256=meta.run_creation_migration_manifest_sha256,
        source_generation_id=target.schema_meta.database_generation_id,candidate_generation_id=meta.database_generation_id,
        source_current_schema_revision=target.schema_meta.current_schema_revision,
        source_current_schema_manifest_sha256=target.schema_meta.current_schema_manifest_sha256,
        candidate_current_schema_revision=meta.current_schema_revision,
        candidate_current_schema_manifest_sha256=meta.current_schema_manifest_sha256,
        candidate_repository_terminal=head.repository_terminal_sha256,candidate_logical_state_sha256=digest,
        candidate_jsonl_terminal=head.last_export_hash,candidate_jsonl_size=len(jsonl),
        equality_status='verified',publication_status='published' if published else 'ready')
    if published:
        saved=s.ReplayManifestV1.model_validate(parse_standalone_json(read_private(path/MANIFEST_NAME,maximum=65536)))
        if saved.publication_status=='ready':
            # Directory rename committed; finish the matching derived publication record.
            if saved!=s.ReplayManifestV1.model_validate({**manifest.model_dump(),'publication_status':'ready'}):
                raise Phase05Error('replay_mismatch')
            atomic_private(path/MANIFEST_NAME,standalone_json(manifest))
        elif saved!=manifest:
            raise Phase05Error('replay_mismatch')
    return ReplayResult(manifest,path,source.counts,candidate.counts,applied)
