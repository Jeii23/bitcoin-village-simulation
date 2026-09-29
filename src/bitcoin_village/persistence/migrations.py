"""Exactly the approved Phase 5 Alembic revisions and generation publication."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sqlite3

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from bitcoin_village.domain import event_schemas as s
from .canonical import Phase05Error, canonical_json, content_identifier, domain_bytes, sha256
from .database import PROJECT_ROOT, database_engine, private_file

HEAD = 'p05_0002_append_only_guards'
BASE_REVISION = 'p05_0001_event_store'
MIGRATION_ROOT = PROJECT_ROOT / 'migrations'

# Frozen verified PyPI wheel identities; runtime never reads the ignored cache.
DEPENDENCY_ARTIFACTS = (
    ('alembic', '1.18.5', 'alembic-1.18.5-py3-none-any.whl', 'sha256:06d8ba9d04558022f5395e9317de03d270f3dced49cee01f89fe7a13c26f14bc'),
    ('annotated-types', '0.7.0', 'annotated_types-0.7.0-py3-none-any.whl', 'sha256:1f02e8b43a8fbbc3f3e0d4f0f4bfc8131bcb4eebe8849b8e5c773f3a1c582a53'),
    ('cfgv', '3.5.0', 'cfgv-3.5.0-py2.py3-none-any.whl', 'sha256:a8dc6b26ad22ff227d2634a65cb388215ce6cc96bbcc5cfde7641ae87e8dacc0'),
    ('distlib', '0.4.3', 'distlib-0.4.3-py2.py3-none-any.whl', 'sha256:4b0ce306c966eb73bc3a7b6abad017c556dadd92c44701562cd528ac7fde4d5b'),
    ('filelock', '3.30.2', 'filelock-3.30.2-py3-none-any.whl', 'sha256:a64b58f75048ec39589983e97f5117163f822261dcb6ba843e098f05aac9663f'),
    ('greenlet', '3.2.4', 'greenlet-3.2.4-cp312-cp312-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl', 'sha256:3b3812d8d0c9579967815af437d96623f45c0f2ae5f04e366de62a12d83a8fb0'),
    ('identify', '2.6.19', 'identify-2.6.19-py2.py3-none-any.whl', 'sha256:20e6a87f786f768c092a721ad107fc9df0eb89347be9396cadf3f4abbd1fb78a'),
    ('iniconfig', '2.3.0', 'iniconfig-2.3.0-py3-none-any.whl', 'sha256:f631c04d2c48c52b84d0d0549c99ff3859c98df65b3101406327ecc7d53fbf12'),
    ('Mako', '1.3.10', 'mako-1.3.10-py3-none-any.whl', 'sha256:baef24a52fc4fc514a0887ac600f9f1cff3d82c61d4d700a1fa84d597b88db59'),
    ('MarkupSafe', '3.0.3', 'markupsafe-3.0.3-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl', 'sha256:d6dd0be5b5b189d31db7cda48b91d7e0a9795f31430b7f271219ab30f1d3ac9d'),
    ('nodeenv', '1.10.0', 'nodeenv-1.10.0-py2.py3-none-any.whl', 'sha256:5bb13e3eed2923615535339b3c620e76779af4cb4c6a90deccc9e36b274d3827'),
    ('packaging', '26.2', 'packaging-26.2-py3-none-any.whl', 'sha256:5fc45236b9446107ff2415ce77c807cee2862cb6fac22b8a73826d0693b0980e'),
    ('platformdirs', '4.10.0', 'platformdirs-4.10.0-py3-none-any.whl', 'sha256:fb516cdb12eb0d857d0cd85a7c57cea4d060bee4578d6cf5a14dfdf8cbf8784a'),
    ('pluggy', '1.6.0', 'pluggy-1.6.0-py3-none-any.whl', 'sha256:e920276dd6813095e9377c0bc5566d94c932c33b27a3e3945d8389c374dd4746'),
    ('pre_commit', '4.6.0', 'pre_commit-4.6.0-py2.py3-none-any.whl', 'sha256:e2cf246f7299edcabcf15f9b0571fdce06058527f0a06535068a86d38089f29b'),
    ('pydantic', '2.11.7', 'pydantic-2.11.7-py3-none-any.whl', 'sha256:dde5df002701f6de26248661f6835bbe296a47bf73990135c7d07ce741b9623b'),
    ('pydantic_core', '2.33.2', 'pydantic_core-2.33.2-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl', 'sha256:8f57a69461af2a5fa6e6bbd7a5f60d3b7e6cebb687f55106933188e79ad155c1'),
    ('Pygments', '2.20.0', 'pygments-2.20.0-py3-none-any.whl', 'sha256:81a9e26dd42fd28a23a2d169d86d7ac03b46e2f8b59ed4698fb4785f946d0176'),
    ('pytest', '8.4.1', 'pytest-8.4.1-py3-none-any.whl', 'sha256:539c70ba6fcead8e78eebbf1115e8b589e7565830d7d006a8723f19ac8a0afb7'),
    ('python-discovery', '1.4.4', 'python_discovery-1.4.4-py3-none-any.whl', 'sha256:abebe9120b43453b68c908acfb1e72a19d1a959ed2cb620ad38fc57d08056dbe'),
    ('PyYAML', '6.0.2', 'PyYAML-6.0.2-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl', 'sha256:80bab7bfc629882493af4aa31a4cfa43a4c57c83813253626916b8c7ada83476'),
    ('setuptools', '80.9.0', 'setuptools-80.9.0-py3-none-any.whl', 'sha256:062d34222ad13e0cc312a4c02d73f059e86a4acbfbdea8f8f76b28c99f306922'),
    ('SQLAlchemy', '2.0.51', 'sqlalchemy-2.0.51-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl', 'sha256:1d21ce524ab86c23046e992a5b81cb54c21079c6df6e78b8fc77d77cac70a6b9'),
    ('typing-inspection', '0.4.2', 'typing_inspection-0.4.2-py3-none-any.whl', 'sha256:4ed1cacbdc298c220f1bd249ed5287caa16f34d44ef4e9c3d0cbad5b521545e7'),
    ('typing_extensions', '4.16.0', 'typing_extensions-4.16.0-py3-none-any.whl', 'sha256:481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8'),
    ('virtualenv', '21.6.1', 'virtualenv-21.6.1-py3-none-any.whl', 'sha256:afe991df855715a2b2f60edfcc0107ef95a79fdfd8cb4cdaa71603d1c12e463b'),
)


def revision_module(revision: str):
    if revision not in (BASE_REVISION,HEAD):
        raise Phase05Error('schema_revision_mismatch')
    path=MIGRATION_ROOT/'versions'/(revision+'.py')
    spec=importlib.util.spec_from_file_location('phase05_revision_'+revision,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def migration_manifest(revision: str = HEAD) -> s.MigrationManifestV1:
    if revision not in (BASE_REVISION,HEAD):
        raise Phase05Error('schema_revision_mismatch')
    revisions=[]
    for current in ((BASE_REVISION,) if revision==BASE_REVISION else (BASE_REVISION,HEAD)):
        module=revision_module(current)
        if module.revision!=current or module.down_revision!=(None if current==BASE_REVISION else BASE_REVISION):
            raise Phase05Error('schema_revision_mismatch')
        revisions.append(s.make(s.MigrationRevisionV1, revision=current,down_revision=module.down_revision,
            script_sha256=sha256((MIGRATION_ROOT/'versions'/(current+'.py')).read_bytes()),
            upgrade_sql_sha256=sha256(('\n'.join(module.UPGRADE_SQL)+'\n').encode('ascii')),
            downgrade_sql_sha256=sha256(('\n'.join(module.DOWNGRADE_SQL)+'\n').encode('ascii'))))
    dependencies=tuple(s.make(s.DependencyArtifactV1,name=name,version=version,filename=filename,sha256=digest) for name,version,filename,digest in DEPENDENCY_ARTIFACTS)
    return s.make(s.MigrationManifestV1,revisions=tuple(revisions),python_version='3.12.13',sqlite_version=sqlite3.sqlite_version,sqlalchemy_version='2.0.51',alembic_version='1.18.5',dependencies=dependencies,manifest_head=revision)


def manifest_hash(manifest: s.MigrationManifestV1) -> str:
    return sha256(domain_bytes('bvs-phase05-current-schema-manifest-v1')+canonical_json(manifest))


def generation_id(value: s.DatabaseGenerationIdentityInputV1) -> str:
    return content_identifier('db_generation_sha256:','bvs-phase05-database-generation-id-v1',value)


def operation_id(value: s.MigrationOperationIdentityInputV1) -> str:
    return content_identifier('migration_operation_sha256:','bvs-phase05-migration-operation-id-v1',value)


def apply_revision(path: Path, revision: str) -> None:
    """Private connection-only runner. Data-bearing calls target a journaled candidate."""
    if revision not in ('base',BASE_REVISION,HEAD):
        raise Phase05Error('schema_revision_mismatch')
    private_file(path,create=True)
    engine=database_engine(path,readonly=False)
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql('BEGIN IMMEDIATE')
            connection.exec_driver_sql('CREATE TABLE IF NOT EXISTS alembic_version (version_num TEXT PRIMARY KEY NOT NULL) STRICT')
            present=connection.exec_driver_sql('SELECT version_num FROM alembic_version').scalar_one_or_none()
            if present not in (None,BASE_REVISION,HEAD):
                raise Phase05Error('schema_revision_mismatch')
            if revision=='base' and present:
                if connection.exec_driver_sql('SELECT count(*) FROM simulation_runs').scalar_one():
                    raise Phase05Error('migration_downgrade_would_lose_data')
            config=Config(str(MIGRATION_ROOT/'alembic.ini'))
            config.attributes['connection']=connection
            if present==revision:
                connection.rollback()
                return
            if revision=='base' or (present==HEAD and revision==BASE_REVISION):
                command.downgrade(config,revision)
            else:
                command.upgrade(config,revision)
            connection.commit()
    except Phase05Error:
        raise
    except Exception:
        raise Phase05Error('schema_revision_mismatch') from None
    finally:
        engine.dispose()


def validate_schema(connection, expected_revision: str) -> None:
    import re
    from .models import TABLES, REGISTRY_TABLES, closed_registries, PRIMARY_KEYS
    if connection.exec_driver_sql('SELECT version_num FROM alembic_version').scalar_one()!=expected_revision:
        raise Phase05Error('schema_revision_mismatch')
    if connection.exec_driver_sql('PRAGMA integrity_check').all()!=[('ok',)] or connection.exec_driver_sql('PRAGMA foreign_key_check').all():
        raise Phase05Error('repository_invalid')
    table_rows=connection.exec_driver_sql('PRAGMA table_list').all()
    actual={row[1]:row for row in table_rows if row[1] not in ('sqlite_schema','sqlite_temp_schema')}
    if set(actual)!=set(TABLES)|{'alembic_version'} or any(row[5]!=1 for row in actual.values()):
        raise Phase05Error('schema_revision_mismatch')
    expected_objects={}
    for statement in revision_module(BASE_REVISION).UPGRADE_SQL:
        match=re.match(r'CREATE (?:UNIQUE )?(?:TABLE|INDEX) ([a-z0-9_]+) ',statement)
        if match: expected_objects[match.group(1)]=statement
    actual_objects={name:sql for name,sql in connection.exec_driver_sql(
        "SELECT name,sql FROM sqlite_schema WHERE type IN ('table','index') AND sql IS NOT NULL AND name<>'alembic_version'")}
    if actual_objects!=expected_objects:
        raise Phase05Error('schema_revision_mismatch')
    expected_triggers=set(revision_module(HEAD).TRIGGER_NAMES) if expected_revision==HEAD else set()
    triggers={row[0] for row in connection.exec_driver_sql("SELECT name FROM sqlite_schema WHERE type='trigger'")}
    if triggers!=expected_triggers:
        raise Phase05Error('schema_revision_mismatch')
    if expected_revision==HEAD:
        rows={row[0]:row[1] for row in connection.exec_driver_sql("SELECT name,sql FROM sqlite_schema WHERE type='trigger'")}
        for statement in revision_module(HEAD).UPGRADE_SQL:
            if rows[statement.split()[2]]!=statement:
                raise Phase05Error('schema_revision_mismatch')
    registries=closed_registries()
    for table in REGISTRY_TABLES:
        actual_bytes=tuple(row[0] for row in connection.execute(text('SELECT record_json FROM '+table+' ORDER BY '+','.join(PRIMARY_KEYS[table]))))
        expected_bytes=tuple(canonical_json(row).decode('ascii') for row in getattr(registries,table))
        if actual_bytes!=expected_bytes:
            raise Phase05Error('registry_closed')


def _active_identity(operation):
    from .canonical import content_hash
    identity=s.make(s.MigrationActiveIdentityV1,migration_operation_id=operation)
    return s.MigrationActiveOperationV1.model_validate({**identity.model_dump(),
        'operation_sha256':content_hash(identity)})


def execution_provenance():
    """Closed implementation inventory and exact lock bytes; no Git/process IDs."""
    from .canonical import content_hash
    root=Path(__file__).resolve().parents[3]
    names=(
        'src/bitcoin_village/__init__.py',
        'src/bitcoin_village/config.py',
        'src/bitcoin_village/domain/__init__.py','src/bitcoin_village/domain/event_schemas.py',
        'src/bitcoin_village/engine/__init__.py','src/bitcoin_village/engine/clock.py',
        'src/bitcoin_village/engine/randomness.py','src/bitcoin_village/engine/writer.py',
        'src/bitcoin_village/engine/replay.py','src/bitcoin_village/persistence/__init__.py',
        'src/bitcoin_village/persistence/canonical.py','src/bitcoin_village/persistence/database.py',
        'src/bitcoin_village/persistence/models.py','src/bitcoin_village/persistence/repository.py',
        'src/bitcoin_village/persistence/outbox.py','src/bitcoin_village/persistence/snapshot.py',
        'src/bitcoin_village/persistence/migrations.py','src/bitcoin_village/security/__init__.py',
        'src/bitcoin_village/security/secret_scan.py','src/bitcoin_village/security/redaction.py',
        'src/bitcoin_village/security/credentials.py',
        'migrations/alembic.ini','migrations/env.py','migrations/script.py.mako',
        'migrations/versions/p05_0001_event_store.py','migrations/versions/p05_0002_append_only_guards.py',
        'pyproject.toml','requirements.in',
    )
    artifacts=[]
    for name in sorted(names):
        path=root/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size>2*1024*1024:
            raise Phase05Error('run_creation_schema_mismatch')
        raw=path.read_bytes()
        artifacts.append(s.make(s.SourceArtifactV1,relative_path=name,size_bytes=len(raw),sha256=sha256(raw)))
    tree=s.make(s.ImplementationSourceTreeV1,artifacts=tuple(artifacts))
    lock=(root/'requirements.lock').read_bytes()
    if len(lock)>1024*1024: raise Phase05Error('run_creation_schema_mismatch')
    return content_hash(tree),sha256(lock),tree


def verify_execution_provenance(run):
    import importlib.metadata
    source,lock,_=execution_provenance()
    if (run.run_input.source_tree_sha256,run.run_input.dependency_lock_sha256)!=(source,lock):
        raise Phase05Error('run_creation_schema_mismatch')
    for name,version,_,_ in DEPENDENCY_ARTIFACTS:
        if importlib.metadata.version(name)!=version:
            raise Phase05Error('run_creation_schema_mismatch')


def _inspect_database(path, run_id, *, terminal=None, wal=False, readonly=True):
    import os
    from .database import database_engine
    from .repository import RowStore, audit_repository
    immutable=readonly and not any(os.path.lexists(str(path)+suffix) for suffix in ('-wal','-shm'))
    engine=database_engine(path,readonly=readonly,wal=wal,immutable=immutable)
    try:
        with engine.connect() as connection:
            store=RowStore(connection,run_id)
            run=store.get('simulation_runs',run_id)
            if run is None: raise Phase05Error('repository_invalid')
            return audit_repository(store,run=run,trusted_terminal=terminal)
    finally:
        engine.dispose()


def _journal_for(transition):
    delta=transition.transition.delta
    before,after=delta.schema_meta_before,delta.schema_meta_after
    return s.make(s.MigrationJournalV1,migration_operation_id=delta.migration_operation_id,
        state='prepared',source_generation_id=before.database_generation_id,
        candidate_generation_id=after.database_generation_id,
        run_creation_schema_revision=before.run_creation_schema_revision,
        run_creation_migration_manifest_sha256=before.run_creation_migration_manifest_sha256,
        current_schema_revision_before=before.current_schema_revision,
        current_schema_manifest_sha256_before=before.current_schema_manifest_sha256,
        current_schema_revision_after=after.current_schema_revision,
        current_schema_manifest_sha256_after=after.current_schema_manifest_sha256,
        transition_ordinal=transition.transition.transition_ordinal,transition_sha256=None,
        source_repository_terminal=transition.transition.repository_terminal_before,
        candidate_repository_terminal=None,candidate_main_sha256=None,backup_main_sha256=None,
        required_candidate_sidecars=(),publication_state='unpublished')


def migrate_repository(writer, target_revision, *, fail_at=None):
    """Trusted operator migration, retaining the writer's lifetime lock throughout."""
    from .canonical import safe_boundary
    return safe_boundary('migration_recovery_ambiguous')(_migrate_repository)(writer,target_revision,fail_at=fail_at)


def _failure_point(fail_at, point):
    if callable(fail_at):
        fail_at(point)
    elif fail_at==point:
        raise Phase05Error('migration_recovery_ambiguous')


def _migrate_repository(writer,target_revision,*,fail_at):
    from .canonical import standalone_json
    from .database import directory, fsync_directory, write_new
    from .repository import audit_repository, migration_transition, RowStore
    writer._ready()
    if writer._queue or writer._connection.in_transaction():
        raise Phase05Error('repository_invalid')
    audited=audit_repository(writer.store,run=writer.run,live=writer.live,
        trusted_terminal=writer.checkpoint.head.repository_terminal_sha256)
    writer._connection.rollback()
    if target_revision=='base':
        raise Phase05Error('migration_downgrade_would_lose_data')
    transition,_=migration_transition(writer.run,audited.checkpoint,audited.generation,target_revision)
    journal=_journal_for(transition)
    paths=writer.paths
    operations=directory(paths.migration/'operations',create=True)
    operation=operations/journal.migration_operation_id.split(':')[1]
    active=paths.migration/'active-operation-v1.json'
    if active.exists() or active.is_symlink() or operation.exists() or operation.is_symlink():
        raise Phase05Error('migration_recovery_ambiguous')
    directory(operation,create=True)
    write_new(operation/'migration-journal-v1.json',standalone_json(journal))
    write_new(active,standalone_json(_active_identity(journal.migration_operation_id)))
    fsync_directory(operations)
    _failure_point(fail_at,'before_source_close')
    writer._connection.close()
    writer._connection=None
    writer._engine.dispose()
    try:
        result=recover_migration(paths,fail_at=fail_at)
        from .database import database_engine
        writer._engine=database_engine(paths.database,readonly=False)
        writer._connection=writer._engine.connect()
        writer.store=RowStore(writer._connection,writer.run.run_id)
        audited=audit_repository(writer.store,run=writer.run,live=writer.live,
            trusted_terminal=result.candidate_repository_terminal)
        writer._connection.rollback()
        writer.checkpoint=audited.checkpoint
        writer._membership=audited.membership
        return result
    except BaseException:
        writer._unusable=True
        raise


def recover_migration(paths, *, fail_at=None):
    """Resume only the fixed active operation; caller already holds the writer lock."""
    from .canonical import safe_boundary
    return safe_boundary('migration_recovery_ambiguous')(_recover_migration)(paths,fail_at=fail_at)


def _recover_migration(paths, *, fail_at):
    import os
    from .canonical import standalone_json, parse_standalone_json, sha256
    from .database import (
        atomic_private,database_engine,directory,fsync_directory,fsync_file,private_file,
        read_private,require_no_sidecars,require_journal_mode,checkpoint,write_new,
    )
    from .repository import RowStore,audit_repository,migration_transition,logical_snapshot,logical_state_hash
    from .snapshot import backup_database,MAX_SNAPSHOT_BYTES

    active=paths.migration/'active-operation-v1.json'
    pointer=s.MigrationActiveOperationV1.model_validate(parse_standalone_json(read_private(active,maximum=4096)))
    if pointer!=_active_identity(pointer.migration_operation_id):
        raise Phase05Error('migration_recovery_ambiguous')
    operations=directory(paths.migration/'operations')
    operation=directory(operations/pointer.migration_operation_id.split(':')[1])
    journal_path=operation/'migration-journal-v1.json'
    journal=s.MigrationJournalV1.model_validate(parse_standalone_json(read_private(journal_path,maximum=65536)))
    if journal.migration_operation_id!=pointer.migration_operation_id:
        raise Phase05Error('migration_recovery_ambiguous')
    candidate=operation/'event-engine-v1.candidate.sqlite3'
    backup=operation/'event-engine-v1.pre-migration.sqlite3'
    allowed={candidate.name,backup.name,journal_path.name,journal_path.name+'.tmp',candidate.name+'-wal',candidate.name+'-shm'}
    if any(p.name not in allowed for p in operation.iterdir()):
        raise Phase05Error('migration_recovery_ambiguous')
    identity=s.make(s.MigrationOperationIdentityInputV1,run_id=paths.run_id,
        source_generation_id=journal.source_generation_id,candidate_generation_id=journal.candidate_generation_id,
        current_schema_revision_before=journal.current_schema_revision_before,
        current_schema_manifest_sha256_before=journal.current_schema_manifest_sha256_before,
        current_schema_revision_after=journal.current_schema_revision_after,
        current_schema_manifest_sha256_after=journal.current_schema_manifest_sha256_after,
        source_repository_terminal=journal.source_repository_terminal)
    if operation_id(identity)!=journal.migration_operation_id:
        raise Phase05Error('migration_recovery_ambiguous')

    def save(state,**changes):
        nonlocal journal
        journal=s.MigrationJournalV1.model_validate({**journal.model_dump(),'state':state,**changes})
        atomic_private(journal_path,standalone_json(journal))

    def crash(point):
        _failure_point(fail_at,point)

    def digest(path): return sha256(read_private(path,maximum=MAX_SNAPSHOT_BYTES))

    def check_identity(audited, candidate_side):
        meta=audited.checkpoint.schema_meta
        revision=journal.current_schema_revision_after if candidate_side else journal.current_schema_revision_before
        manifest=journal.current_schema_manifest_sha256_after if candidate_side else journal.current_schema_manifest_sha256_before
        generation=journal.candidate_generation_id if candidate_side else journal.source_generation_id
        terminal=journal.candidate_repository_terminal if candidate_side else journal.source_repository_terminal
        if (meta.database_generation_id!=generation or meta.current_schema_revision!=revision
            or meta.current_schema_manifest_sha256!=manifest
            or meta.run_creation_schema_revision!=journal.run_creation_schema_revision
            or meta.run_creation_migration_manifest_sha256!=journal.run_creation_migration_manifest_sha256
            or (terminal is not None and audited.checkpoint.head.repository_terminal_sha256!=terminal)):
            raise Phase05Error('migration_recovery_ambiguous')

    crash('prepared')
    if journal.state=='prepared':
        if candidate.exists() or backup.exists(): raise Phase05Error('migration_recovery_ambiguous')
        engine=database_engine(paths.database,readonly=False)
        try:
            with engine.connect() as connection:
                connection.exec_driver_sql('PRAGMA locking_mode=EXCLUSIVE')
                store=RowStore(connection,paths.run_id)
                run=store.get('simulation_runs',paths.run_id)
                audited=audit_repository(store,run=run,trusted_terminal=journal.source_repository_terminal)
                check_identity(audited,False)
                connection.rollback()
                checkpoint(connection.connection.driver_connection,paths.database,delete_mode=False)
                audited=audit_repository(store,run=run,trusted_terminal=journal.source_repository_terminal)
                check_identity(audited,False)
                connection.rollback()
        finally:
            engine.dispose()
        require_no_sidecars(paths.database)
        save('source_checkpointed')
    crash('source_checkpointed')
    require_no_sidecars(paths.database)
    # Pending WAL belongs only to this journal's private candidate. Validate its
    # protected files and generation, then checkpoint that candidate in step 6.
    for suffix in ('-wal','-shm'):
        sidecar=Path(str(candidate)+suffix)
        if sidecar.exists() or sidecar.is_symlink():
            private_file(sidecar)
            if journal.state not in ('source_checkpointed','candidate_validated'):
                raise Phase05Error('migration_sidecar_conflict')
    final=_inspect_database(paths.database,paths.run_id,wal=False)
    published=final.checkpoint.schema_meta.database_generation_id==journal.candidate_generation_id
    if published:
        require_journal_mode(paths.database,'wal' if journal.state in ('wal_reenabled','complete') else 'delete')
        check_identity(final,True)
        if journal.state not in ('publication_ready','published_validated','wal_reenabled','complete') or candidate.exists():
            raise Phase05Error('migration_recovery_ambiguous')
        if journal.candidate_main_sha256!=digest(paths.database):
            raise Phase05Error('migration_recovery_ambiguous')
    else:
        check_identity(final,False)
        if journal.state not in ('source_checkpointed','candidate_validated','candidate_checkpointed','publication_ready'):
            raise Phase05Error('migration_recovery_ambiguous')
        run=final.inventory['simulation_runs'][0]
        expected,after=migration_transition(run,final.checkpoint,final.generation,journal.current_schema_revision_after)
        if expected.transition.delta.migration_operation_id!=journal.migration_operation_id:
            raise Phase05Error('migration_recovery_ambiguous')
        if journal.state=='source_checkpointed':
            if backup.exists(): raise Phase05Error('migration_recovery_ambiguous')
            if not candidate.exists():
                backup_database(paths.database,candidate,source_immutable=True,
                    fail_at=lambda point: crash('candidate_backup.'+point))
            # An incomplete or different candidate is preserved, never guessed/repaired.
            current=_inspect_database(candidate,paths.run_id,wal=False)
            if current.checkpoint==final.checkpoint:
                apply_revision(candidate,journal.current_schema_revision_after)
                crash('after_candidate_revision')
                engine=database_engine(candidate,readonly=False)
                try:
                    with engine.connect() as connection:
                        store=RowStore(connection,paths.run_id)
                        connection.exec_driver_sql('BEGIN IMMEDIATE')
                        store.update_control('schema_meta',after.schema_meta)
                        store.update_control('sequence_head',after.head)
                        store.insert('repository_transitions',expected)
                        crash('before_candidate_commit')
                        connection.commit()
                        crash('candidate_commit')
                        checked=audit_repository(store,run=run,trusted_terminal=expected.repository_terminal_after)
                        if checked.checkpoint!=after: raise Phase05Error('migration_recovery_ambiguous')
                        logical_state_hash(logical_snapshot(checked))
                        connection.rollback()
                finally:
                    engine.dispose()
            elif (current.checkpoint!=after or current.inventory['repository_transitions'][-1]!=expected):
                raise Phase05Error('migration_recovery_ambiguous')
            save('candidate_validated',transition_sha256=expected.transition_sha256,
                candidate_repository_terminal=expected.repository_terminal_after)
        crash('candidate_validated')
        if journal.state=='candidate_validated':
            engine=database_engine(candidate,readonly=False)
            try:
                with engine.connect() as connection:
                    connection.exec_driver_sql('PRAGMA locking_mode=EXCLUSIVE')
                    store=RowStore(connection,paths.run_id)
                    check_identity(audit_repository(store,run=run,trusted_terminal=journal.candidate_repository_terminal),True)
                    connection.rollback()
                    checkpoint(connection.connection.driver_connection,candidate,delete_mode=True)
                    check_identity(audit_repository(store,run=run,trusted_terminal=journal.candidate_repository_terminal),True)
                    connection.rollback()
            finally:
                engine.dispose()
            require_no_sidecars(candidate)
            save('candidate_checkpointed',candidate_main_sha256=digest(candidate))
        crash('candidate_checkpointed')
        if journal.state=='candidate_checkpointed':
            require_no_sidecars(paths.database)
            require_no_sidecars(candidate)
            if digest(candidate)!=journal.candidate_main_sha256:
                raise Phase05Error('migration_recovery_ambiguous')
            source_bytes=read_private(paths.database,maximum=MAX_SNAPSHOT_BYTES)
            if backup.exists() or backup.is_symlink():
                if read_private(backup,maximum=MAX_SNAPSHOT_BYTES)!=source_bytes:
                    raise Phase05Error('migration_recovery_ambiguous')
            else:
                write_new(backup,source_bytes,fail_at=lambda point: crash('backup.'+point))
            save('publication_ready',backup_main_sha256=sha256(source_bytes))
            for path in (candidate,backup,journal_path): fsync_file(path)
            fsync_directory(operation)
            fsync_directory(paths.root)
        crash('publication_ready')
        if journal.state=='publication_ready':
            require_no_sidecars(paths.database)
            require_no_sidecars(candidate)
            require_journal_mode(candidate,'delete')
            if digest(backup)!=journal.backup_main_sha256 or digest(paths.database)!=journal.backup_main_sha256 or digest(candidate)!=journal.candidate_main_sha256:
                raise Phase05Error('migration_recovery_ambiguous')
            check_identity(_inspect_database(candidate,paths.run_id,terminal=journal.candidate_repository_terminal),True)
            crash('before_replace')
            os.replace(candidate,paths.database)
            crash('after_replace_before_fsync')
            fsync_directory(paths.root)
            crash('after_replace')

    if journal.state=='publication_ready':
        require_no_sidecars(paths.database)
        require_journal_mode(paths.database,'delete')
        if digest(paths.database)!=journal.candidate_main_sha256:
            raise Phase05Error('migration_recovery_ambiguous')
        check_identity(_inspect_database(paths.database,paths.run_id,terminal=journal.candidate_repository_terminal),True)
        save('published_validated',publication_state='published')
    crash('published_validated')
    if journal.state=='published_validated':
        engine=database_engine(paths.database,readonly=False,wal=True)
        try:
            with engine.connect() as connection:
                crash('during_wal_reenable')
                connection.exec_driver_sql('PRAGMA locking_mode=EXCLUSIVE')
                store=RowStore(connection,paths.run_id)
                run=store.get('simulation_runs',paths.run_id)
                check_identity(audit_repository(store,run=run,trusted_terminal=journal.candidate_repository_terminal),True)
                connection.rollback()
                checkpoint(connection.connection.driver_connection,paths.database,delete_mode=False)
        finally:
            engine.dispose()
        require_no_sidecars(paths.database)
        fsync_file(paths.database)
        fsync_directory(paths.root)
        save('wal_reenabled',candidate_main_sha256=digest(paths.database))
    crash('wal_reenabled')
    if journal.state=='wal_reenabled':
        save('complete')
    crash('complete')
    if journal.state!='complete': raise Phase05Error('migration_recovery_ambiguous')
    if digest(backup)!=journal.backup_main_sha256:
        raise Phase05Error('migration_recovery_ambiguous')
    fsync_directory(operation)
    if read_private(active,maximum=4096)!=standalone_json(pointer):
        raise Phase05Error('migration_recovery_ambiguous')
    active.unlink()
    fsync_directory(paths.migration)
    return journal
