"""Trusted-local-host Phase 5 filesystem, advisory lock, and SQLite boundary."""

from __future__ import annotations

import fcntl
import os
from pathlib import Path
import sqlite3
import stat

from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from .canonical import Phase05Error, failure_point, raw_digest, require_runtime, safe_boundary

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATABASE_NAME = "event-engine-v1.sqlite3"
JSONL_NAME = "events-v1.jsonl"
LOCK_NAME = "writer-v1.lock"
PRAGMAS = ("foreign_keys=ON", "synchronous=FULL", "busy_timeout=0", "trusted_schema=OFF", "recursive_triggers=ON")


def directory(path: Path, *, create: bool = False) -> Path:
    try:
        if create:
            try:
                path.mkdir(mode=0o700)
            except FileExistsError:
                pass
        metadata = path.lstat()
        if not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) != 0o700:
            raise Phase05Error("repository_invalid")
    except OSError:
        raise Phase05Error("repository_invalid") from None
    return path


def private_file(path: Path, *, create: bool = False) -> Path:
    try:
        if create:
            try:
                descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            except FileExistsError:
                pass
            else:
                os.close(descriptor)
        metadata = path.lstat()
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) != 0o600:
            raise Phase05Error("repository_invalid")
    except OSError:
        raise Phase05Error("repository_invalid") from None
    return path


def fsync_directory(path: Path) -> None:
    fd = os.open(directory(path), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def fsync_file(path: Path) -> None:
    fd = os.open(private_file(path), os.O_RDONLY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def read_private(path: Path, *, maximum: int) -> bytes:
    private_file(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        if os.fstat(fd).st_size > maximum:
            raise Phase05Error("repository_invalid")
        chunks = bytearray()
        while len(chunks) <= maximum:
            part = os.read(fd, min(65536, maximum+1-len(chunks)))
            if not part:
                return bytes(chunks)
            chunks.extend(part)
        raise Phase05Error("repository_invalid")
    finally:
        os.close(fd)


def write_new(path: Path, raw: bytes, *, fail_at=None) -> None:
    directory(path.parent)
    try:
        failure_point(fail_at, 'before_open')
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            failure_point(fail_at, 'after_open')
            view = memoryview(raw)
            while view:
                count = os.write(fd, view[:max(1, len(view)//2)] if fail_at is not None else view)
                if count <= 0:
                    raise Phase05Error("repository_invalid")
                view = view[count:]
                failure_point(fail_at, 'during_write')
            failure_point(fail_at, 'after_write')
            failure_point(fail_at, 'before_file_fsync')
            os.fsync(fd)
            failure_point(fail_at, 'after_file_fsync')
        finally:
            os.close(fd)
        failure_point(fail_at, 'before_directory_fsync')
        fsync_directory(path.parent)
        failure_point(fail_at, 'after_directory_fsync')
    except OSError:
        raise Phase05Error("repository_invalid") from None


@safe_boundary()
def atomic_private(path: Path, raw: bytes, *, fail_at=None) -> None:
    """Only internal fixed paths call this publisher; interrupted temp is preserved."""
    directory(path.parent)
    temporary = path.with_name(path.name + ".tmp")
    if path.exists() or path.is_symlink():
        private_file(path)
    if temporary.exists() or temporary.is_symlink():
        if read_private(temporary, maximum=len(raw)) != raw:
            raise Phase05Error("repository_invalid")
    else:
        write_new(temporary, raw, fail_at=lambda point: failure_point(fail_at, 'temporary.'+point))
    # A matching retained temporary may come from a failed fsync, not a durable write.
    failure_point(fail_at, 'before_file_fsync')
    fsync_file(temporary)
    failure_point(fail_at, 'after_file_fsync')
    failure_point(fail_at, 'before_replace')
    os.replace(temporary, path)
    failure_point(fail_at, 'after_replace')
    failure_point(fail_at, 'before_directory_fsync')
    fsync_directory(path.parent)
    failure_point(fail_at, 'after_directory_fsync')


class RepositoryPaths:
    __slots__ = ("run_id", "root", "database", "jsonl", "lock", "migration", "snapshots", "replay")

    def __init__(self, run_id: str, *, create: bool = False):
        require_runtime()
        raw_digest(run_id, "run_sha256:")
        os.umask(0o077)
        self.run_id = run_id
        runs = directory(PROJECT_ROOT / "runs", create=create)
        run = directory(runs / run_id, create=create)
        self.root = directory(run / "phase-05", create=create)
        self.database = self.root / DATABASE_NAME
        self.jsonl = self.root / JSONL_NAME
        self.lock = self.root / LOCK_NAME
        self.migration = directory(self.root / "migration", create=create)
        self.snapshots = directory(self.root / "snapshots", create=create)
        self.replay = directory(self.root / "replay", create=create)
        directory(run / "private-input", create=create)
        for path in (self.database, self.jsonl, self.lock):
            if path.exists() or path.is_symlink():
                private_file(path)
        for suffix in ("-wal", "-shm"):
            path = Path(str(self.database) + suffix)
            if path.exists() or path.is_symlink():
                private_file(path)

    def validate(self):
        """Recheck the fixed protected directories before an operational publication."""
        for path in (self.root.parent.parent, self.root.parent, self.root,
                     self.migration, self.snapshots, self.replay, self.root.parent/'private-input'):
            directory(path)


class WriterLock:
    def __init__(self, paths: RepositoryPaths):
        self._fd = None
        private_file(paths.lock, create=True)
        fd = os.open(paths.lock, os.O_RDWR | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            raise Phase05Error("writer_already_active") from None
        self._fd = fd

    def close(self):
        if self._fd is not None:
            fcntl.flock(self._fd, fcntl.LOCK_UN)
            os.close(self._fd)
            self._fd = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def require_journal_mode(path: Path, mode: str) -> None:
    """Check the persisted mode before an immutable open can conceal WAL mode."""
    private_file(path)
    with path.open('rb') as stream:
        header=stream.read(20)
    expected={'delete':b'\x01\x01','wal':b'\x02\x02'}.get(mode)
    if expected is None or header[:16]!=b'SQLite format 3\x00' or header[18:20]!=expected:
        raise Phase05Error('repository_invalid')


def sqlite_connection(path: Path, *, readonly: bool, wal: bool = True, immutable: bool = False) -> sqlite3.Connection:
    private_file(path)
    if immutable:
        if not readonly: raise Phase05Error('repository_invalid')
        require_no_sidecars(path)
    connection = None
    try:
        connection = sqlite3.connect(path.as_uri()+('?mode=ro' if readonly else '?mode=rw')+('&immutable=1' if immutable else ''), uri=True, isolation_level=None, timeout=0)
        for pragma in PRAGMAS:
            connection.execute("PRAGMA " + pragma)
        if readonly:
            connection.execute("PRAGMA query_only=ON")
        elif wal:
            if connection.execute("PRAGMA journal_mode=WAL").fetchone() != ('wal',):
                raise Phase05Error("repository_invalid")
        return connection
    except Phase05Error:
        if connection is not None:
            connection.close()
        raise
    except (sqlite3.Error, OSError):
        if connection is not None:
            connection.close()
        raise Phase05Error("repository_invalid") from None


def database_engine(path: Path, *, readonly: bool, wal: bool = True, immutable: bool = False):
    # The path is derived internally by RepositoryPaths or a fixed publication protocol.
    return create_engine("sqlite://", creator=lambda: sqlite_connection(path, readonly=readonly, wal=wal, immutable=immutable),
                         poolclass=NullPool, echo=False, hide_parameters=True)


def checkpoint(connection: sqlite3.Connection, path: Path, *, delete_mode: bool) -> None:
    for mode in ("FULL", "TRUNCATE"):
        busy, log, done = connection.execute("PRAGMA wal_checkpoint("+mode+")").fetchone()
        if busy != 0 or log != done:
            raise Phase05Error("migration_sidecar_conflict")
    if delete_mode and connection.execute("PRAGMA journal_mode=DELETE").fetchone() != ('delete',):
        raise Phase05Error("migration_sidecar_conflict")


def require_no_sidecars(path: Path) -> None:
    if any(os.path.lexists(str(path)+suffix) for suffix in ("-wal", "-shm")):
        raise Phase05Error("migration_sidecar_conflict")
