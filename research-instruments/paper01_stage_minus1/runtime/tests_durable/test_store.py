"""C1 allocation envelope, real writes, descriptor identity and ordered persistence."""
import errno
import os
import tempfile
import unittest
from pathlib import Path
from paper01_durable import Ledger, Refused
from paper01_durable.store import LIMIT, charge
from paper01_durable.journal import MAX_FRAME, SIZES
from tests_durable.helpers import fixture, ScriptedClock, tree_bytes


class Info:
    def __init__(self, original, **values):
        self.original, self.values = original, values

    def __getattr__(self, name):
        return self.values.get(name, getattr(self.original, name))


class RecordingFS:
    def __init__(self):
        self.names = {}
        self.events = []
        self.extra_charge = None
        self.fail = None
        self.hook = None

    def __getattr__(self, name):
        return getattr(os, name)

    def open(self, name, flags, mode=0o777, *, dir_fd=None):
        fd = os.open(name, flags, mode, dir_fd=dir_fd)
        parent = self.names.get(dir_fd, '')
        self.names[fd] = parent + '/' + str(name) if dir_fd is not None else ''
        self.events.append(('open', self.names[fd], flags))
        return fd

    def write(self, fd, data):
        name = self.names[fd]
        self.events.append(('write', name, len(data)))
        if self.fail is not None:
            operation, error = self.fail
            if operation == 'write' and name.endswith('s-1.json'):
                raise OSError(error, 'injected filesystem failure')
        if self.hook is not None:
            self.hook('write', name)
        return os.write(fd, data)

    def fsync(self, fd):
        name = self.names[fd]
        self.events.append(('fsync', name))
        if self.hook is not None:
            self.hook('fsync', name)
        if self.fail == ('fsync', errno.EIO) and name.endswith('dispatch.log'):
            raise OSError(errno.EIO, 'injected journal fsync failure')
        os.fsync(fd)

    def fstat(self, fd):
        info = os.fstat(fd)
        if self.extra_charge is not None and self.names[fd] == '/sanitized':
            return Info(info, st_size=0, st_blocks=0)
        if self.extra_charge is not None and self.names[fd].endswith('s-1.json'):
            return Info(info, st_size=self.extra_charge, st_blocks=0)
        return info


def fresh(root, fs=os):
    record = fixture('e2e')['open_record']
    clock = ScriptedClock(record)
    return Ledger(str(root), record, clock, fs), clock


class StoreTests(unittest.TestCase):
    def test_capacity_vectors(self):
        values = fixture('capacity')
        processed = {k: 0 for k in values if k != 'constants'}
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            store, clock = fresh(Path(d))
            try:
                self.assertEqual(store.block_size, values['constants']['B'])
                self.assertEqual(sum(SIZES.values()), values['constants']['reservation'])
                self.assertGreaterEqual(store.committed, sum(SIZES.values()))
                self.assertEqual(store.committed, sum(charge(os.fstat(fd)) for fd in store.fds.values()) + charge((Path(d)/'private/open.json').stat()))
                for i, row in enumerate(values['bound']):
                    with self.subTest(section='bound', id=i):
                        self.assertEqual(store.bound(row['n']), row['bound'])
                        self.assertEqual(store.reservation(row['n']), row['reservation'])
                    processed['bound'] += 1
            finally:
                store.release()
        for i, row in enumerate(values['admission']):
            with self.subTest(section='admission', id=i), tempfile.TemporaryDirectory(prefix='durable-') as d:
                store, clock = fresh(Path(d))
                try:
                    # Labelled arithmetic injection: committed and outstanding obligations.
                    store.committed = row['committed']
                    store.holds[-1] = [row['held'], 0]
                    if row['expect'] == 'admitted':
                        store._budget(row['new_reservation'])
                    else:
                        with self.assertRaises(Refused) as caught:
                            store._budget(row['new_reservation'])
                        self.assertEqual(caught.exception.code, row['expect'])
                        self.assertEqual(store.state, 'STOPPED')
                finally:
                    store.release()
            processed['admission'] += 1
        for i, row in enumerate(values['payload_size']):
            with self.subTest(section='payload_size', id=i), tempfile.TemporaryDirectory(prefix='durable-') as d:
                store, clock = fresh(Path(d))
                try:
                    seq = store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                    out = store.complete(seq, 'OK', bytes(row['n']))
                    body = store.frames[-1]
                    self.assertEqual(body['seq'], out)
                    self.assertEqual(body['size'], row['n'])
                    self.assertEqual(body['name'] is not None, row['expect'] == 'admitted')
                    self.assertEqual((Path(d)/('private/out-%s.json' % out)).exists(), row['expect'] == 'admitted')
                finally:
                    store.release()
            processed['payload_size'] += 1
        for i, row in enumerate(values['allocation']):
            with self.subTest(section='allocation', id=i), tempfile.TemporaryDirectory(prefix='durable-') as d:
                fs = RecordingFS()
                store, clock = fresh(Path(d), fs)
                try:
                    before = store.committed
                    fs.extra_charge = row['actual_file_charge']
                    if row['expect'] == 'admitted':
                        store.write_sanitized(bytes(row['n']))
                    else:
                        with self.assertRaises(Refused) as caught:
                            store.write_sanitized(bytes(row['n']))
                        self.assertEqual(caught.exception.code, 'ALLOCATION_MODEL')
                        self.assertEqual(store.state, 'STOPPED')
                    self.assertEqual((Path(d)/'sanitized/s-1.json').stat().st_size, row['n'])
                    self.assertGreaterEqual(store.committed, before + row['actual_file_charge'])
                finally:
                    store.release()
            processed['allocation'] += 1
        for i, row in enumerate(values['room']):
            with self.subTest(section='room', id=i):
                if row['op'] == 'RECOVERY':
                    from paper01_durable.recovery import recovery_room
                    self.assertEqual(recovery_room(row['end'], row['frame']), row['expect'] == 'admitted')
                else:
                    with tempfile.TemporaryDirectory(prefix='durable-') as d:
                        store, clock = fresh(Path(d))
                        try:
                            store.ends['dispatch.log'] = row['end']
                            store.holds[-1] = [0, row['held']]
                            signing = row['op'] == 'begin_signing'
                            if row['expect'] == 'admitted':
                                store._hold(1, signing)
                                self.assertEqual(store.holds[1][1], row['need'])
                            else:
                                with self.assertRaises(Refused) as caught:
                                    store._hold(1, signing)
                                self.assertEqual(caught.exception.code, row['expect'])
                                self.assertNotIn(1, store.holds)
                        finally:
                            store.release()
            processed['room'] += 1
        self.assertEqual(processed, {k: len(v) for k, v in values.items() if k != 'constants'})

    def test_payload_order(self):
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            fs = RecordingFS()
            store, clock = fresh(Path(d), fs)
            try:
                created = [e[1] for e in fs.events if e[0] == 'open']
                self.assertEqual(created, ['', '/journal', '/journal/dispatch.log', '/journal/failure.reserve', '/private', '/sanitized', '/private/open.json'])
                for event in fs.events:
                    if event[0] == 'open':
                        self.assertTrue(event[2] & os.O_NOFOLLOW)
                fs.events.clear()
                store.seal('preparation_psbt', 'preparation', {'normalized_psbt_sha256': 'a'*64})
                relevant = [e[:2] for e in fs.events if e[0] in ('write', 'fsync')]
                self.assertEqual(relevant, [('write', '/private/seal-1.json'), ('fsync', '/private/seal-1.json'), ('fsync', '/private'), ('write', '/journal/dispatch.log'), ('fsync', '/journal/dispatch.log')])
            finally:
                store.release()

    def test_overwrite_and_identity(self):
        for cause in ('overwrite', 'root', 'parent', 'links'):
            with self.subTest(cause=cause), tempfile.TemporaryDirectory(prefix='durable-') as d:
                root = Path(d)
                store, clock = fresh(root)
                try:
                    name = root/'sanitized/s-1.json'
                    if cause == 'overwrite':
                        name.write_bytes(b'original')
                        name.chmod(0o600)
                    elif cause == 'root':
                        root.chmod(0o750)
                    elif cause == 'parent':
                        (root/'sanitized').chmod(0o750)
                    else:
                        # A recording layer reports an unexpected link count on a new file.
                        fs = RecordingFS()
                        fs.names = {fd: '/' + key for key, fd in store.fds.items()}
                        original = fs.fstat
                        def linked(fd):
                            info = original(fd)
                            return Info(info, st_nlink=2) if fs.names[fd].endswith('s-1.json') else info
                        fs.fstat = linked
                        store.fs = fs
                    with self.assertRaises(Refused) as caught:
                        store.write_sanitized(b'new')
                    self.assertEqual(caught.exception.code, 'OVERWRITE_ATTEMPT' if cause == 'overwrite' else 'STORE_IDENTITY')
                    self.assertEqual(store.state, 'STOPPED')
                    if cause == 'overwrite':
                        self.assertEqual(name.read_bytes(), b'original')
                finally:
                    store.release()

    def test_io_stops(self):
        for failure in [('write', errno.ENOSPC), ('write', errno.EDQUOT), ('write', errno.EIO), ('write', errno.EACCES), ('fsync', errno.EIO)]:
            with self.subTest(failure=failure), tempfile.TemporaryDirectory(prefix='durable-') as d:
                fs = RecordingFS()
                store, clock = fresh(Path(d), fs)
                try:
                    before = store.committed
                    fs.fail = failure
                    with self.assertRaises(Refused) as caught:
                        store.write_sanitized(b'x')
                    expected = 'JOURNAL_FAILURE' if failure[0] == 'fsync' else 'FS_ERROR'
                    self.assertEqual(caught.exception.code, expected)
                    self.assertEqual(store.stop_reason, expected)
                    self.assertEqual(store.state, 'STOPPED')
                    self.assertGreaterEqual(store.committed, before)
                finally:
                    store.release()

    def test_open_form_and_lock(self):
        for field in fixture('e2e')['open_record']:
            with self.subTest(field=field), tempfile.TemporaryDirectory(prefix='durable-') as d:
                record = fixture('e2e')['open_record']
                del record[field]
                with self.assertRaises(Refused):
                    Ledger(d, record, lambda: (0, 0))
                self.assertEqual(list(Path(d).iterdir()), [])
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            store, clock = fresh(Path(d))
            try:
                before = tree_bytes(Path(d))
                with self.assertRaises(Refused) as caught:
                    fresh(Path(d))
                self.assertEqual(caught.exception.code, 'LOCK_BUSY')
                from paper01_durable import recover
                with self.assertRaises(Refused) as caught:
                    recover(d)
                self.assertEqual(caught.exception.code, 'LOCK_BUSY')
                self.assertEqual(tree_bytes(Path(d)), before)
            finally:
                store.release()
