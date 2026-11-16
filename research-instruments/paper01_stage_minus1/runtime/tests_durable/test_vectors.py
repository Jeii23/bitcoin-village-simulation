"""Every pre-code frame, end-to-end operation, admission row and recovery cut."""
import copy
import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from paper01_durable import Refused, recover
from paper01_durable.common import enc, JOURNAL_TAG
from paper01_durable.journal import frame, read_frames
from paper01_runtime.keys import canonical, DOMAINS
from tests_durable.helpers import fixture, replay_to, stage, tree_bytes, ScriptedDispatcher


class VectorTests(unittest.TestCase):
    def test_frames(self):
        vectors = fixture('frames')
        n = 0
        for i, row in enumerate(vectors['frames']):
            with self.subTest(id=i):
                raw = frame(row['body'], bytes.fromhex(row.get('prev_hash', '0'*64)))
                self.assertEqual(raw.hex(), row['frame_hex'])
                self.assertEqual(enc(JOURNAL_TAG, row['body']), bytes.fromhex(row['frame_hex'])[8:-32])
                if 'body_hex' in row:
                    self.assertEqual(enc(JOURNAL_TAG, row['body']).hex(), row['body_hex'])
                if 'frame_hash' in row:
                    self.assertEqual(raw[-32:].hex(), row['frame_hash'])
            n += 1
        self.assertEqual(n, len(vectors['frames']))
        n = 0
        for i, row in enumerate(vectors['read_cases']):
            with self.subTest(id=i):
                data = bytes.fromhex(row['content_hex']) + bytes(row['zero_tail'])
                before = bytes(data)
                rows, end, damage = read_frames(data)
                self.assertEqual(len(rows), row['valid_frames'])
                self.assertEqual(damage, row['damage_offset'])
                self.assertEqual(data, before)
            n += 1
        self.assertEqual(n, len(vectors['read_cases']))
        for tag in DOMAINS:
            self.assertEqual(enc(tag, {'n': 7, 's': 'é'}), canonical(tag, {'n': 7, 's': 'é'}))

    def test_e2e(self):
        e = fixture('e2e')
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            root = Path(d)
            store, clock, dispatcher = replay_to(root, 'E000')
            try:
                info = os.stat(root)
                observed = dict(e_device=info.st_dev, e_inode=info.st_ino,
                    block_size=max(4096, info.st_blksize),
                    attestation={name: os.stat(root/'journal'/name).st_blocks * 512
                                 for name in ('dispatch.log', 'failure.reserve')})
                for field, value in observed.items():
                    self.assertEqual(store.frames[0][field], value)
                self.assertGreaterEqual(observed['attestation']['dispatch.log'], 15728640)
                self.assertGreaterEqual(observed['attestation']['failure.reserve'], 1048576)
                for step in e['steps'][1:]:
                    dispatcher.step(store, step)
                self.assertEqual(len(store.frames), len(e['frames']))
                expected = copy.deepcopy([f['body'] for f in e['frames']])
                for field in ('e_device', 'e_inode', 'block_size', 'attestation'):
                    expected[0][field] = observed[field]
                self.assertEqual(store.frames, expected)
                self.assertEqual(store.counters, e['counters'])
                self.assertEqual(len(dispatcher.events), sum(f['body']['type'] == 'INTENT' for f in e['frames']))
            finally:
                store.release()
            actual = recover(str(root))
            self.assertIsNone(actual.pop('appended'))
            self.assertEqual(actual, e['final_recovery'])
            for name, value in e['payloads'].items():
                raw = bytes.fromhex(value['hex'] if type(value) is dict else value)
                self.assertEqual((root / name).read_bytes(), raw)

    def test_admission(self):
        rows = fixture('admission')['rows']
        processed = 0
        for row in rows:
            with self.subTest(id=row['id']), tempfile.TemporaryDirectory(prefix='durable-') as d:
                root = Path(d)
                store, clock, dispatcher = replay_to(root, row['after'])
                try:
                    for setup in row['setup']:
                        seq, written = dispatcher.step(store, setup)
                        ex = setup['expect']
                        self.assertEqual([b['seq'] for b in written], ex.get('frames', [ex.get('admitted')]))
                    if row.get('label'):
                        kind = 'funding' if row['id'] == 'A88' else 'signing'
                        store.counters[kind] = 32 if kind == 'funding' else 4
                    before = tree_bytes(root)
                    charge, holds, seq_before = store.committed, copy.deepcopy(store.holds), store.seq
                    ex = row['expect']
                    if 'refused' in ex:
                        with self.assertRaises(Refused) as caught:
                            dispatcher.step(store, row['call'])
                        self.assertEqual(caught.exception.code, ex['refused'])
                        self.assertEqual(tree_bytes(root), before)
                        self.assertEqual((store.committed, store.holds, store.seq), (charge, holds, seq_before))
                    else:
                        seq, written = dispatcher.step(store, row['call'])
                        for k in ('admitted', 'aliased', 'terminal'):
                            if k in ex:
                                self.assertEqual(seq, ex[k])
                        if 'frames' in ex:
                            self.assertEqual([b['seq'] for b in written], ex['frames'])
                        if 'body' in ex:
                            self.assertEqual(written[0], ex['body'])
                        for name in ex.get('files_absent', []):
                            self.assertFalse((root / name).exists())
                finally:
                    store.release()
            processed += 1
        self.assertEqual(processed, len(rows))

    def test_cuts(self):
        rows = fixture('cuts')['rows']
        processed = 0
        for row in rows:
            with self.subTest(id=row['id']), tempfile.TemporaryDirectory(prefix='durable-') as d:
                root = Path(d)
                stage(root, row)
                before = tree_bytes(root)
                expected = copy.deepcopy(row['expect'])
                repeat = expected.pop('repeat', 1)
                actual = recover(str(root))
                if expected['status'] in ('OPEN_INCOMPLETE', 'INTEGRITY_FAILURE'):
                    self.assertEqual(actual['status'], expected['status'])
                    if 'damage' in expected:
                        self.assertEqual(actual['damage'], expected['damage'])
                    self.assertEqual(tree_bytes(root), before)
                else:
                    self.assertEqual(actual, expected)
                for i in range(1, repeat):
                    repeated = recover(str(root))
                    repeated_expected = dict(actual, appended=None) if 'appended' in actual else actual
                    self.assertEqual(repeated, repeated_expected)
                    if expected['status'] in ('OPEN_INCOMPLETE', 'INTEGRITY_FAILURE'):
                        self.assertEqual(tree_bytes(root), before)
            processed += 1
        self.assertEqual(processed, len(rows))
