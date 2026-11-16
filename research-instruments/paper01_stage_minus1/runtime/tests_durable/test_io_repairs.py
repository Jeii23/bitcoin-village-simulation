"""F8--F11: injected local failures, repeated checks and persistence order."""
import errno
import os
import tempfile
import unittest
from pathlib import Path
from paper01_durable import Refused, recover
from paper01_durable.journal import SIZES, read_frames
from tests_durable.helpers import tree_bytes
from tests_durable.test_store import fresh, RecordingFS, Info


class FaultFS(RecordingFS):
    def __init__(self):
        super().__init__()
        self.creation = None
        self.target = None
        self.fault = None
        self.triggered = False
        self.durable = set()

    def open(self, name, flags, mode=0o777, *, dir_fd=None):
        if self.creation == 'open' and str(name) == 'dispatch.log':
            raise OSError(errno.EIO, 'injected creation')
        return super().open(name, flags, mode, dir_fd=dir_fd)

    def mkdir(self, name, mode=0o777, *, dir_fd=None):
        if self.creation == 'mkdir':
            raise OSError(errno.EIO, 'injected mkdir')
        return os.mkdir(name, mode, dir_fd=dir_fd)

    def posix_fallocate(self, fd, offset, size):
        self.events.append(('allocate', self.names[fd], size))
        if self.creation == 'allocate':
            raise OSError(errno.ENOSPC, 'injected allocation')
        return os.posix_fallocate(fd, offset, size)

    def fstat(self, fd):
        info = super().fstat(fd)
        name = self.names[fd]
        if self.creation == 'attestation' and name.endswith('dispatch.log'):
            return Info(info, st_blocks=0)
        if name == self.target:
            if self.fault == 'allocation' and name in self.durable:
                return Info(info, st_size=65536, st_blocks=0)
            if self.fault == 'identity' or (self.fault == 'short_identity' and self.triggered):
                return Info(info, st_mode=0o100640)
        return info

    def write(self, fd, data):
        if self.names[fd] == self.target:
            if self.fault in ('short_identity', 'partial') and not self.triggered:
                self.triggered = True
                self.events.append(('write', self.names[fd], 1))
                return os.write(fd, data[:1])
            if self.fault in ('write', 'partial'):
                raise OSError(errno.EIO, 'injected write')
        return super().write(fd, data)

    def fsync(self, fd):
        name = self.names[fd]
        if self.creation == 'fsync' or (name == self.target and self.fault == 'fsync'):
            raise OSError(errno.EIO, 'injected fsync')
        super().fsync(fd)
        self.durable.add(name)


class IORepairTests(unittest.TestCase):
    def test_open_creation_errors(self):
        for failure in ('open', 'mkdir', 'allocate', 'fsync', 'attestation'):
            for inject in (False, True):
                with self.subTest(failure=failure, inject=inject), tempfile.TemporaryDirectory(prefix='durable-') as d:
                    fs = FaultFS()
                    fs.creation = failure if inject else None
                    if inject:
                        with self.assertRaises(Refused) as caught:
                            fresh(Path(d), fs)
                        self.assertEqual(caught.exception.code, 'ALLOCATION_MODEL' if failure == 'attestation' else 'FS_ERROR')
                    else:
                        store, clock = fresh(Path(d), fs)
                        store.release()

    def test_short_write_identity(self):
        for target in ('/sanitized/s-1.json', '/journal/dispatch.log', '/journal/failure.reserve'):
            for inject in (False, True):
                with self.subTest(target=target, inject=inject), tempfile.TemporaryDirectory(prefix='durable-') as d:
                    fs = FaultFS()
                    store, clock = fresh(Path(d), fs)
                    try:
                        fs.events.clear()
                        fs.target = target
                        fs.fault = 'short_identity' if inject else None
                        if target.endswith('failure.reserve'):
                            store._stop('FS_ERROR')
                            self.assertEqual(store.stop_write_error is not None, inject)
                        elif inject:
                            with self.assertRaises(Refused) as caught:
                                store.write_sanitized(b'payload')
                            self.assertEqual(caught.exception.code, 'STORE_IDENTITY')
                        else:
                            store.write_sanitized(b'payload')
                        writes = [e for e in fs.events if e[:2] == ('write', target)]
                        self.assertEqual(len(writes), 1)
                        self.assertEqual(writes[0][2] == 1, inject)
                        if inject and target.endswith('dispatch.log'):
                            self.assertEqual(store.frames[-1]['type'], 'STOP')
                    finally:
                        store.release()

    def test_dispatch_and_reserve_failure(self):
        for target in ('dispatch.log', 'failure.reserve', 'full_reserve', 'healthy'):
            with self.subTest(target=target), tempfile.TemporaryDirectory(prefix='durable-') as d:
                fs = FaultFS()
                root = Path(d)
                store, clock = fresh(root, fs)
                try:
                    if target == 'full_reserve':
                        store.ends['failure.reserve'] = SIZES['failure.reserve']
                    else:
                        fs.target, fs.fault = '/journal/'+target, 'partial'
                    if target in ('failure.reserve', 'full_reserve'):
                        store._stop('FS_ERROR')
                        self.assertIsNotNone(store.stop_write_error)
                    elif target == 'dispatch.log':
                        with self.assertRaises(Refused) as caught:
                            store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                        self.assertEqual(caught.exception.code, 'JOURNAL_FAILURE')
                        self.assertEqual(store.frames[-1]['type'], 'STOP')
                        rows, end, bad = read_frames((root/'journal/failure.reserve').read_bytes())
                        self.assertIsNone(bad)
                        self.assertEqual(rows[-1][1]['reason'], 'JOURNAL_FAILURE')
                    else:
                        store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                finally:
                    store.release()
                if target in ('dispatch.log', 'failure.reserve'):
                    before = tree_bytes(root)
                    self.assertEqual(recover(d)['status'], 'INTEGRITY_FAILURE')
                    self.assertEqual(recover(d)['status'], 'INTEGRITY_FAILURE')
                    self.assertEqual(tree_bytes(root), before)

    def test_payload_stop_completion(self):
        for fault in ('allocation', 'partial', 'fsync', 'identity', None):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory(prefix='durable-') as d:
                root, fs = Path(d), FaultFS()
                store, clock = fresh(root, fs)
                try:
                    attempt = store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                    before = store.committed
                    fs.target, fs.fault = '/private/out-2.json', fault
                    seq = store.complete(attempt, 'OK', b'payload')
                    b = store.outcomes[attempt]
                    self.assertEqual((seq, b['state']), (2, 'OK'))
                    kept = fault in ('allocation', None)
                    self.assertEqual(b['name'], 'private/out-2.json' if kept else None)
                    if fault:
                        self.assertEqual(store.frames[-1]['type'], 'STOP')
                        expected = 'ALLOCATION_MODEL' if fault == 'allocation' else 'STORE_IDENTITY' if fault == 'identity' else 'FS_ERROR'
                        self.assertEqual(store.stop_reason, expected)
                    self.assertGreaterEqual(store.committed-before, 65536 if fault == 'allocation' else store.reservation(7) if not kept else 7)
                finally:
                    store.release()
                report = recover(d)
                self.assertEqual(report['status'], 'RECOVERED')
                self.assertEqual(report['result']['attempts'], [[1, 'read', 'OK']])
                self.assertEqual(report['result']['orphans'], [] if kept else ['private/out-2.json'])
        # Payload failure plus an identity-invalid journal cannot promise an OUTCOME.
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            fs = FaultFS()
            store, clock = fresh(Path(d), fs)
            try:
                attempt = store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                fs.target, fs.fault = '/private/out-2.json', 'partial'
                (Path(d)/'journal').chmod(0o750)
                with self.assertRaises(Refused) as caught:
                    store.complete(attempt, 'OK', b'payload')
                self.assertEqual(caught.exception.code, 'STORE_IDENTITY')
                self.assertNotIn(attempt, store.outcomes)
                self.assertEqual(store.state, 'STOPPED')
                self.assertIsNotNone(store.stop_write_error)
            finally:
                store.release()

    def test_persistence_order(self):
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            root, fs = Path(d), FaultFS()
            store, clock = fresh(root, fs)
            try:
                relevant = [e for e in fs.events if e[0] in ('write', 'fsync', 'allocate')]
                self.assertEqual([e[:2] for e in relevant], [
                    ('fsync', '/journal'), ('fsync', ''),
                    ('allocate', '/journal/dispatch.log'), ('fsync', '/journal/dispatch.log'), ('fsync', '/journal'),
                    ('allocate', '/journal/failure.reserve'), ('fsync', '/journal/failure.reserve'), ('fsync', '/journal'),
                    ('fsync', '/private'), ('fsync', ''), ('fsync', '/sanitized'), ('fsync', ''),
                    ('write', '/private/open.json'), ('fsync', '/private/open.json'), ('fsync', '/private'),
                    ('write', '/journal/dispatch.log'), ('fsync', '/journal/dispatch.log')])
                self.assertEqual([e[2] for e in relevant if e[0] == 'allocate'], [15728640, 1048576])
                attempt = store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                for operation, payload, parent, journal in (
                    (lambda: store.complete(attempt, 'OK', b'x'), '/private/out-2.json', '/private', '/journal/dispatch.log'),
                    (lambda: store.write_sanitized(b'x'), '/sanitized/s-3.json', '/sanitized', '/journal/dispatch.log'),
                    (lambda: store.close(), '/manifest.json', '', '/journal/dispatch.log')):
                    fs.events.clear()
                    operation()
                    expected = [('write', payload), ('fsync', payload), ('fsync', parent), ('write', journal), ('fsync', journal)]
                    if payload == '/manifest.json':
                        expected += [('write', '/journal/failure.reserve'), ('fsync', '/journal/failure.reserve')]
                    self.assertEqual([e[:2] for e in fs.events if e[0] in ('write', 'fsync')], expected)
            finally:
                store.release()
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            store, clock = fresh(Path(d))
            store.begin_read('preparation', None, 'decodepsbt', '1'*64)
            store.release()
            fs = FaultFS()
            report = recover(d, fs)
            self.assertIsNotNone(report['appended'])
            self.assertEqual([e[:2] for e in fs.events if e[0] in ('write', 'fsync')],
                [('write', '/journal/failure.reserve'), ('fsync', '/journal/failure.reserve')])

    def test_payload_collision_completion(self):
        # G4: a collision must not discard a supplied completion on a safe journal.
        for mode in ('success', 'collision', 'unsafe_journal'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory(prefix='durable-') as d:
                root = Path(d)
                store, clock = fresh(root)
                payload = b'supplied completion'
                existing = b'existing bytes'
                try:
                    attempt = store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                    p = root/'private/out-2.json'
                    if mode != 'success':
                        p.write_bytes(existing)
                        p.chmod(0o600)
                    before = store.committed
                    reservation = store.reservation(len(payload))
                    if mode == 'unsafe_journal':
                        (root/'journal').chmod(0o750)
                        with self.assertRaises(Refused) as caught:
                            store.complete(attempt, 'OK', payload)
                        self.assertEqual(caught.exception.code, 'STORE_IDENTITY')
                        self.assertNotIn(attempt, store.outcomes)
                        self.assertEqual(store.state, 'STOPPED')
                        self.assertIsNotNone(store.stop_write_error)
                    else:
                        seq = store.complete(attempt, 'OK', payload)
                        self.assertEqual(seq, 2)
                        b = store.outcomes[attempt]
                        self.assertEqual((b['attempt'], b['state'], b['size']), (attempt, 'OK', len(payload)))
                        from paper01_durable.common import digest
                        self.assertEqual(b['sha256'], digest(payload))
                        self.assertIsNone(b['reason'])
                        self.assertIsNone(b['output_hash'])
                        self.assertIsNone(b['selected_set'])
                        self.assertEqual((b['wall_ns'], b['mono_ns']), store.guard.previous)
                        self.assertEqual(store.counters, {'funding': 0, 'signing': 0})
                        self.assertEqual(store.holds, {})
                        if mode == 'collision':
                            self.assertIsNone(b['name'])
                            self.assertEqual(store.committed, before+reservation)
                            self.assertEqual([f['type'] for f in store.frames[-2:]], ['OUTCOME', 'STOP'])
                            self.assertEqual(store.stop_reason, 'OVERWRITE_ATTEMPT')
                            self.assertIsNone(store.stop_write_error)
                            self.assertEqual(store.state, 'STOPPED')
                        else:
                            self.assertEqual(b['name'], 'private/out-2.json')
                            self.assertEqual(store.state, 'OPEN')
                            self.assertGreaterEqual(store.committed-before, len(payload))
                            self.assertLessEqual(store.committed-before, reservation)
                    self.assertEqual(p.read_bytes(), payload if mode == 'success' else existing)
                finally:
                    store.release()
                if mode != 'unsafe_journal':
                    report = recover(d)
                    self.assertEqual(report['status'], 'RECOVERED')
                    self.assertEqual(report['result']['attempts'], [[1, 'read', 'OK']])
                    self.assertEqual(report['result']['counters'], {'funding': 0, 'signing': 0})
                    self.assertEqual(report['result']['orphans'], ['private/out-2.json'] if mode == 'collision' else [])
