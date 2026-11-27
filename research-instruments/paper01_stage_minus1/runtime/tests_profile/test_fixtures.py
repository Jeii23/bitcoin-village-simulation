"""Every installed history, negative, cut and byte vector is exercised by row id."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from paper01_durable import Refused, recover
from paper01_durable.common import enc, digest, code_digest
from paper01_durable.journal import frame, read_frames, SIZES
from paper01_durable import derive
from tests_profile.helpers import (fixture, HISTORIES, store_data, materialize, steps_for, fresh, drive, expected_live)


class FixtureTests(unittest.TestCase):
    def test_histories_live(self):
        processed = 0
        for h in HISTORIES.values():
            with self.subTest(id=h['id']), tempfile.TemporaryDirectory(prefix='profile-') as d:
                root = Path(d)
                store, clock, payloads = fresh(root, h)
                try:
                    drive(self, store, clock, payloads, steps_for(h))
                    rows, _ = store_data(h['store'])
                    mapped, journals = expected_live(root, rows, store.frames[0])
                    self.assertTrue(store.frames == [r['body'] for r in mapped], 'live frames differ')
                    for name, raw in journals.items():
                        actual = (root / 'journal' / name).read_bytes()
                        self.assertEqual(actual, raw + bytes(SIZES[name] - len(raw)))
                    names = {'private/open.json'} | {b['name'] for b in store.frames if b.get('name') is not None} | set(h['store']['extra_files'])
                    for name in names:
                        self.assertEqual((root / name).read_bytes(), payloads.get(name, h['store']['extra_files'].get(name)).encode('ascii'), name)
                finally:
                    store.release()
                report = recover(d)
                self.assertEqual(report['status'], h['expect']['status'])
                self.assertTrue(report['result'] == h['expect']['result'], 'live recovery result differs')
                self.assertEqual(report['result_sha256'], h['expect']['result_sha256'])
            processed += 1
        self.assertEqual(processed, len(HISTORIES))

    def test_histories_replay(self):
        processed = 0
        for h in HISTORIES.values():
            with self.subTest(id=h['id']), tempfile.TemporaryDirectory(prefix='profile-') as d:
                materialize(Path(d), h['store'])
                self.assertTrue(recover(d) == h['expect'], 'history report differs')
            processed += 1
        self.assertEqual(processed, len(HISTORIES))

    def test_negatives(self):
        rows = fixture('negatives')['rows']
        processed = 0
        for row in rows:
            with self.subTest(id=row['id']), tempfile.TemporaryDirectory(prefix='profile-') as d:
                materialize(Path(d), row['store'])
                self.assertTrue(recover(d) == row['expect'], 'negative or cut report differs')
            control = row['control']
            with self.subTest(id=row['id'], control=True), tempfile.TemporaryDirectory(prefix='profile-') as d:
                desc = control['store']
                if 'prefix_of_store' in desc:
                    materialize(Path(d), row['store'], desc['prefix_of_store'])
                else:
                    materialize(Path(d), desc)
                self.assertTrue(recover(d) == control['expect'], 'control report differs')
            processed += 1
        self.assertEqual(processed, len(rows))

    def test_cuts(self):
        rows = fixture('cuts')['rows']
        processed = 0
        for row in rows:
            with self.subTest(id=row['id']), tempfile.TemporaryDirectory(prefix='profile-') as d:
                materialize(Path(d), row['store'])
                self.assertTrue(recover(d) == row['expect'], 'negative or cut report differs')
            processed += 1
        self.assertEqual(processed, len(rows))

    def test_records(self):
        rows = fixture('records')['records']
        groups = {}
        for index, row in enumerate(rows):
            groups.setdefault(row['history'], []).append((index, row))
        processed = 0
        for history, group in groups.items():
            with self.subTest(history=history), tempfile.TemporaryDirectory(prefix='profile-') as d:
                h = HISTORIES[history]
                store, clock, payloads = fresh(Path(d), h)
                try:
                    drive(self, store, clock, payloads, steps_for(h))
                    for index, row in group:
                        with self.subTest(id=index):
                            self.assertTrue(derive.record(store, row['key']) == row['record_text'].encode('ascii'), 'record bytes differ')
                        processed += 1
                finally:
                    store.release()
        self.assertEqual(processed, len(rows))

    def test_comparisons(self):
        rows = fixture('records')['comparisons']
        processed = 0
        for row in rows:
            with self.subTest(id=processed):
                status, differing = derive.comparison(row['d_response'].encode('ascii'), row['d_id'], row['exact_response'].encode('ascii'), row['exact_id'], row['exact_state'])
                self.assertEqual(status, row['expect_status'])
                self.assertEqual(differing, row['expect_differing'])
            processed += 1
        self.assertEqual(processed, len(rows))

    def test_frame_vectors(self):
        rows = fixture('frames')['vectors']
        processed = 0
        for row in rows:
            with self.subTest(id=processed):
                self.assertEqual(frame(row['body'], bytes.fromhex(row['previous_hash'])), bytes.fromhex(row['frame_hex']))
            processed += 1
        self.assertEqual(processed, len(rows))
