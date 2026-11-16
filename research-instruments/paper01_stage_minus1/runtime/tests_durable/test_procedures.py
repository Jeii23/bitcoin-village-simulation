"""Pinned lock/barrier procedures, with real framed journal capacity filling."""
import copy
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from paper01_durable import Refused, recover
from paper01_durable.journal import SIZES, MAX_FRAME, frame
from tests_durable.helpers import fixture, RUNTIME
from tests_durable.test_store import fresh, RecordingFS


def preparation(store):
    value = {'normalized_psbt_sha256': 'a'*64}
    store.seal('preparation_psbt', 'preparation', value)
    return value['normalized_psbt_sha256']


def fill_to(store, clock, free):
    """Legal read pairs and one caller-declared automatic selected_set fill exactly."""
    e = fixture('e2e')
    store.seal('context_registry', 'S1-c10', {'registry': e['registries']['S1-c10'], 'tip_time': e['tip_time']})
    clock.fixed = store.guard.previous
    template = next(s['args']['template'] for s in e['steps'] if s['op'] == 'begin_funding')
    funding = store.begin_funding(template)
    target = SIZES['dispatch.log'] - free
    # Bulk staging is setup only: valid, completed read pairs; one final fsync
    # makes the filler durable before the procedure's admissions begin.
    fd = store.fds['dispatch.log']
    os.lseek(fd, store.ends['dispatch.log'], os.SEEK_SET)
    pending = bytearray()
    def stage_body(body):
        body.update(seq=store.seq)
        raw = frame(body, store.hashes['dispatch.log'])
        pending.extend(raw)
        store.ends['dispatch.log'] += len(raw)
        store.hashes['dispatch.log'] = raw[-32:]
        store.last_seq['dispatch.log'] = store.seq
        store.seq += 1
        store.frames.append(body)
        store._apply(body)
    while target - store.ends['dispatch.log'] > 60000:
        seq = store.seq
        body = store._read('preparation', None, 'getnetworkinfo', '1'*64)
        body.update(wall_ns=clock.fixed[0], mono_ns=clock.fixed[1], remaining_ns=store.guard.remaining(clock.fixed))
        stage_body(body)
        body = store._outcome(seq, 'OK', None, None, None, None)
        body.update(wall_ns=clock.fixed[0], mono_ns=clock.fixed[1])
        stage_body(body)
    cursor = 0
    while cursor < len(pending):
        cursor += os.write(fd, pending[cursor:])
    os.fsync(fd)
    body = store._outcome(funding, 'PROPOSAL', b'x', 'b'*64, ['x'], None)
    body.update(seq=store.seq, name='private/out-%d.json' % store.seq,
                wall_ns=clock.fixed[0], mono_ns=clock.fixed[1])
    length = len(frame(body, store.hashes['dispatch.log']))
    pad = target - store.ends['dispatch.log'] - length + 1
    assert pad >= 1
    store.complete(funding, 'PROPOSAL', b'x', 'b'*64, ['x'*pad])
    assert store.ends['dispatch.log'] == target


class ProcedureTests(unittest.TestCase):
    def race(self, store, call):
        barrier = threading.Barrier(3)
        results = []
        def run():
            barrier.wait(timeout=20)
            try:
                results.append(('admitted', call()))
            except Refused as error:
                results.append(('refused', error.code))
        workers = [threading.Thread(target=run) for _ in range(2)]
        for worker in workers:
            worker.start()
        barrier.wait(timeout=20)
        for worker in workers:
            worker.join(timeout=20)
            self.assertFalse(worker.is_alive())
        self.assertEqual(sorted(r[0] for r in results), ['admitted', 'refused'])
        self.assertEqual([r[1] for r in results if r[0] == 'refused'], ['CONSUMED'])

    def test_procedures(self):
        rows = fixture('procedures')['rows']
        processed = 0
        for row in rows:
            with self.subTest(id=row['id']):
                if row['id'] == 'P1':
                    for repetition in range(50):
                        with tempfile.TemporaryDirectory(prefix='durable-') as d:
                            store, clock = fresh(Path(d))
                            try:
                                e = fixture('e2e')
                                store.seal('context_registry', 'S1-c10', {'registry': e['registries']['S1-c10'], 'tip_time': e['tip_time']})
                                t = next(s['args']['template'] for s in e['steps'] if s['op'] == 'begin_funding')
                                self.race(store, lambda: store.begin_funding(t))
                                self.assertEqual(store.counters['funding'], 1)
                                self.assertEqual(len(store.intents), 1)
                            finally:
                                store.release()
                elif row['id'] in ('P2', 'P6'):
                    with tempfile.TemporaryDirectory(prefix='durable-') as d:
                        store, clock = fresh(Path(d))
                        try:
                            start = preparation(store)
                            if row['id'] == 'P2':
                                self.race(store, lambda: store.begin_signing('preparation', start))
                            else:
                                parent = store.begin_signing('preparation', start)
                                self.race(store, lambda: store.begin_signing_call(parent, 1, 'walletprocesspsbt', start))
                        finally:
                            store.release()
                elif row['id'] == 'P3':
                    self.seal_race()
                elif row['id'] in ('P4', 'P5'):
                    self.capacity_procedure(row['id'])
                elif row['id'] == 'P7':
                    self.process_lock()
                else:
                    self.fail('unimplemented procedure ' + row['id'])
            processed += 1
        self.assertEqual(processed, len(rows))

    def seal_race(self):
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            fs = RecordingFS()
            store, clock = fresh(Path(d), fs)
            paused, release, called, returned = (threading.Event() for _ in range(4))
            results = []
            def hook(operation, name):
                if operation == 'fsync' and name == '/private':
                    paused.set()
                    if not release.wait(timeout=20):
                        raise AssertionError('seal barrier timed out')
            fs.hook = hook
            def seal():
                e = fixture('e2e')
                results.append(('seal', store.seal('context_registry', 'S1-c10', {'registry': e['registries']['S1-c10'], 'tip_time': e['tip_time']})))
            def begin():
                called.set()
                results.append(('read', store.begin_read('S1-c10', None, 'listunspent', '1'*64)))
                returned.set()
            a, b = threading.Thread(target=seal), threading.Thread(target=begin)
            try:
                a.start()
                self.assertTrue(paused.wait(timeout=20))
                self.assertNotIn(('context_registry', 'S1-c10'), store.seals)
                b.start()
                self.assertTrue(called.wait(timeout=20))
                self.assertFalse(returned.is_set())
                release.set()
                a.join(timeout=20)
                b.join(timeout=20)
                self.assertFalse(a.is_alive() or b.is_alive())
                self.assertEqual(sorted(results), [('read', 2), ('seal', 1)])
                store.begin_read('S1-c10', None, 'listunspent', '2'*64)
                self.assertEqual([r['type'] for r in store.frames], ['OPEN', 'SEAL', 'INTENT', 'INTENT'])
            finally:
                release.set()
                if a.ident is not None:
                    a.join(timeout=20)
                if b.ident is not None:
                    b.join(timeout=20)
                store.release()

    def capacity_procedure(self, name):
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            store, clock = fresh(Path(d))
            try:
                start = preparation(store)
                fill_to(store, clock, 10 * MAX_FRAME - (name == 'P5'))
                budget = store.committed
                if name == 'P5':
                    with self.assertRaises(Refused) as caught:
                        store.begin_signing('preparation', start)
                    self.assertEqual(caught.exception.code, 'RESERVATION_EXHAUSTED')
                    self.assertNotIn('preparation', store.slots)
                    self.assertEqual(store.counters['signing'], 0)
                    self.assertEqual(store.holds, {})
                    self.assertEqual(store.committed, budget)
                else:
                    parent = store.begin_signing('preparation', start)
                    call = store.begin_signing_call(parent, 1, 'walletprocesspsbt', start)
                    hold = copy.deepcopy(store.holds)
                    intents = len(store.intents)
                    with self.assertRaises(Refused) as caught:
                        store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                    self.assertEqual(caught.exception.code, 'RESERVATION_EXHAUSTED')
                    self.assertEqual(store.holds, hold)
                    self.assertEqual(len(store.intents), intents)
                    store.complete(call, 'OK', b'fake signed response', 'c'*64)
                    with self.assertRaises(Refused) as caught:
                        store.begin_signing_call(parent, 2, 'finalizepsbt', 'c'*64)
                    self.assertEqual(caught.exception.code, 'STORE_STATE')
                    self.assertNotIn(parent, store.signing_terminal)
                self.assertEqual(store.state, 'STOPPED')
            finally:
                store.release()
            report = recover(d)
            self.assertEqual(report['status'], 'RECOVERED')
            if name == 'P4':
                self.assertIn([call, 'signing_call', 'OK'], report['result']['attempts'])
                self.assertIn([parent, 'signing', 'INCOMPLETE'], report['result']['attempts'])
                self.assertEqual(report['result']['slots'], [['preparation', 'INCOMPLETE', parent]])
                self.assertEqual(report['result']['counters']['signing'], 1)

    def process_lock(self):
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            code = 'import sys; sys.path.insert(0, ' + repr(str(RUNTIME)) + '); from tests_durable.kill_worker import main; main()'
            child = subprocess.Popen([sys.executable, '-s', '-S', '-B', '-P', '-c', code, d, 'open_prefix'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                self.assertEqual(child.stdout.readline().strip(), 'CUT')
                for operation in (lambda: fresh(Path(d)), lambda: recover(d)):
                    with self.assertRaises(Refused) as caught:
                        operation()
                    self.assertEqual(caught.exception.code, 'LOCK_BUSY')
            finally:
                child.kill()
                out, error = child.communicate(timeout=20)
                self.assertEqual(error, '')
