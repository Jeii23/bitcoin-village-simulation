"""C1: descriptor-relative, write-once store and declared allocation envelope."""
import errno
import fcntl
import os
import stat
import threading
from .common import Refused, STOP_REASONS, OPEN_TAG, enc, digest, snapshot
from .clock import ClockGuard
from .journal import SIZES, MAX_FRAME, frame, read_all, write_all

BUDGET = 268435456
MARGIN = 1048576
LIMIT = BUDGET - MARGIN
PAYLOAD_MAX = 262144


def charge(info):
    return max(info.st_size, info.st_blocks * 512)


def identity(info):
    return info.st_dev, info.st_ino, info.st_uid, stat.S_IMODE(info.st_mode)


def payload_name(name):
    if name in ('private/open.json', 'manifest.json'):
        return True
    for prefix in ('private/seal-', 'private/out-', 'sanitized/s-', 'private/gate-', 'private/ev-'):
        if name.startswith(prefix) and name.endswith('.json'):
            seq = name[len(prefix):-5]
            return seq.isascii() and seq.isdecimal() and str(int(seq)) == seq
    return False


class Store:
    def __init__(self, path, record, clock, fs=os):
        self.guard = ClockGuard(record, clock)  # validate before any write
        self.fs = fs
        self.lock = threading.RLock()
        self.fds = {}
        self.identities = {}
        self.frames = []
        self.ends = {name: 0 for name in SIZES}
        self.hashes = {name: bytes(32) for name in SIZES}
        self.last_seq = {name: None for name in SIZES}
        self.seq = 0
        self.committed = 0
        self.holds = {}
        self.state = 'CREATING'
        self.stop_reason = None
        self.stop_write_error = None
        self.journal_damaged = set()
        self._model_init()
        try:
            root = fs.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            self.fds[''] = root
            try:
                fcntl.flock(root, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise Refused('LOCK_BUSY') from error
            info = fs.fstat(root)
            if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700 or fs.listdir(root):
                raise Refused('STORE_IDENTITY')
            self.identities[''] = identity(info)
            self.block_size = max(4096, info.st_blksize)
            self._directory('journal')
            attestation = {}
            for name, size in SIZES.items():
                fd = self._new_file(self.fds['journal'], name)
                self.fds[name] = fd
                fs.posix_fallocate(fd, 0, size)
                attestation[name] = fs.fstat(fd).st_blocks * 512
                if attestation[name] < size:
                    raise Refused('ALLOCATION_MODEL')
                fs.fsync(fd)
                fs.fsync(self.fds['journal'])
            self._directory('private')
            self._directory('sanitized')
            self.committed = sum(charge(fs.fstat(fd)) for fd in self.fds.values())
            raw = enc(OPEN_TAG, self.guard.record)
            self._payload('private/open.json', raw)
            self._append({'type': 'OPEN', 'open_sha256': digest(raw),
                'e_device': info.st_dev, 'e_inode': info.st_ino,
                'block_size': self.block_size, 'attestation': attestation})
            self.state = 'OPEN'
        except OSError as error:
            self.release()
            raise Refused('FS_ERROR') from error
        except Refused:
            self.release()
            raise

    def _model_init(self):
        """The ledger subclass installs its state before OPEN."""

    def _apply(self, body, content=None):
        """The ledger subclass updates only after the frame fsync."""

    def _directory(self, name):
        self._identity_check('')
        self.fs.mkdir(name, 0o700, dir_fd=self.fds[''])
        fd = self.fs.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=self.fds[''])
        self.fds[name] = fd
        self.fs.fchmod(fd, 0o700)
        self.identities[name] = identity(self.fs.fstat(fd))
        self.fs.fsync(fd)
        self.fs.fsync(self.fds[''])

    def _new_file(self, parent, name):
        flags = os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        fd = self.fs.open(name, flags, 0o600, dir_fd=parent)
        try:
            self.fs.fchmod(fd, 0o600)
        except OSError:
            self.fs.close(fd)
            raise
        return fd

    def _identity_check(self, parent, fd=None):
        for name in ('', parent):
            info = self.fs.fstat(self.fds[name])
            if identity(info) != self.identities[name]:
                raise Refused('STORE_IDENTITY')
            if name:
                named = self.fs.stat(name, dir_fd=self.fds[''], follow_symlinks=False)
                if identity(named) != self.identities[name] or not stat.S_ISDIR(named.st_mode):
                    raise Refused('STORE_IDENTITY')
        if fd is not None:
            info = self.fs.fstat(fd)
            if info.st_nlink != 1 or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600:
                raise Refused('STORE_IDENTITY')

    def bound(self, n):
        b = self.block_size
        return ((n + b - 1) // b) * b + 2 * b

    def reservation(self, n):
        return self.bound(n) + self.block_size

    @property
    def held_budget(self):
        return sum(v[0] for v in self.holds.values())

    @property
    def held_room(self):
        return sum(v[1] for v in self.holds.values())

    def _budget(self, needed):
        if self.committed + self.held_budget + needed > LIMIT:
            self._stop('BUDGET_REFUSAL')
            raise Refused('BUDGET_REFUSAL')

    def _room(self, needed, owner=None):
        available_hold = self.holds.get(owner, (0, 0))[1]
        if SIZES['dispatch.log'] - self.ends['dispatch.log'] - self.held_room + available_hold < needed:
            self._stop('RESERVATION_EXHAUSTED')
            raise Refused('RESERVATION_EXHAUSTED')

    def _hold(self, owner, signing=False):
        budget = (4 if signing else 1) * self.reservation(PAYLOAD_MAX)
        room = (10 if signing else 2) * MAX_FRAME
        self._budget(budget)
        self._room(room)
        self.holds[owner] = [budget, room]

    def _payload(self, name, data, owner=None, defer_stop=False):
        if not payload_name(name) or type(data) is not bytes:
            raise Refused('PAYLOAD_FORM')
        if len(data) > PAYLOAD_MAX:
            return False
        parent, leaf = name.split('/') if '/' in name else ('', name)
        reserve = self.reservation(len(data))
        hold = self.holds.get(owner)
        covered = min(reserve, hold[0]) if hold is not None else 0
        self._budget(reserve - covered)
        if hold is not None:
            hold[0] -= covered
        self.committed += reserve  # retained on a failed or partial write
        fd = None
        try:
            self._identity_check(parent)
            before = charge(self.fs.fstat(self.fds[parent]))
            fd = self._new_file(self.fds[parent], leaf)
            self._identity_check(parent, fd)
            write_all(self.fs, fd, data, lambda: self._identity_check(parent, fd))
            self.fs.fsync(fd)
            self.fs.fsync(self.fds[parent])
            actual = charge(self.fs.fstat(fd)) + max(0, charge(self.fs.fstat(self.fds[parent])) - before)
            self.committed += actual - reserve
            if actual > reserve:
                if defer_stop:
                    return 'ALLOCATION_MODEL'
                self._stop('ALLOCATION_MODEL')
                raise Refused('ALLOCATION_MODEL')
            return True
        except FileExistsError as error:
            if not defer_stop:
                self._stop('OVERWRITE_ATTEMPT')
            raise Refused('OVERWRITE_ATTEMPT') from error
        except OSError as error:
            if not defer_stop:
                self._stop('FS_ERROR')
            raise Refused('FS_ERROR') from error
        except Refused as error:
            if error.code == 'STORE_IDENTITY' and not defer_stop:
                self._stop(error.code)
            raise
        finally:
            if fd is not None:
                self.fs.close(fd)

    def _write_reference(self, fields, data, content=None, owner=None):
        frame(dict(fields, seq=self.seq))  # preflight before creating the payload
        self._payload(fields['name'], data, owner); return self._append(fields, content, owner)

    def _append(self, fields, content=None, owner=None):
        body = snapshot(dict(fields, seq=self.seq))
        name = 'failure.reserve' if body['type'] in ('STOP', 'RECOVERY', 'CLOSE') else 'dispatch.log'
        data = frame(body, self.hashes[name])
        if name == 'dispatch.log':
            self._room(len(data), owner)
        if name in self.journal_damaged or self.ends[name] + len(data) > SIZES[name]:
            raise Refused('JOURNAL_FAILURE')
        try:
            fd = self.fds[name]
            self._identity_check('journal', fd)
            self.fs.lseek(fd, self.ends[name], os.SEEK_SET)
            free = self.fs.read(fd, len(data))
            if free != bytes(len(data)):
                self.journal_damaged.add(name)
                raise Refused('INTEGRITY_FAILURE')
            self.fs.lseek(fd, self.ends[name], os.SEEK_SET)
            write_all(self.fs, fd, data, lambda: self._identity_check('journal', fd))
            self.fs.fsync(fd)
        except OSError as error:
            self.journal_damaged.add(name)
            if body['type'] != 'STOP':
                self._stop('JOURNAL_FAILURE')
            raise Refused('JOURNAL_FAILURE') from error
        except Refused as error:
            if body['type'] != 'STOP':
                self._stop(error.code)
            raise
        self.ends[name] += len(data)
        self.hashes[name] = data[-32:]
        self.last_seq[name] = body['seq']
        self.seq += 1
        self.frames.append(body)
        if owner in self.holds:
            self.holds[owner][1] -= MAX_FRAME
        self._apply(body, content)
        return body['seq']

    def _stop(self, reason, detail=None, evidence_ref=None):
        if reason not in STOP_REASONS:
            raise Refused('REASON')
        if self.stop_reason is not None:
            return
        self.stop_reason, self.state = reason, 'STOPPED'
        try:
            fields = {'type': 'STOP', 'reason': reason, 'detail': detail if detail is not None else reason,
                'evidence_sha256': None, 'last_dispatch_seq': self.last_seq['dispatch.log'],
                'last_dispatch_hash': self.hashes['dispatch.log'].hex()}
            if 'profile' in self.guard.record:
                fields['evidence_ref'] = evidence_ref
            self._append(fields)
        except (OSError, Refused) as error:
            # The original stop is retained and explicitly reported if it cannot be journalled.
            self.stop_write_error = str(error)

    def release(self):
        """Release descriptors and flock; does not close the recorded run."""
        for fd in reversed(list(self.fds.values())):
            self.fs.close(fd)
        self.fds.clear()
