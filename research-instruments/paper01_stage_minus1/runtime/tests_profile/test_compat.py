"""Unchanged R1b-1 fixture replay and the six M4/M5 repair histories."""
import tempfile
import unittest
from pathlib import Path
from paper01_durable import Refused, recover
from paper01_durable.journal import SIZES
from tests_profile.helpers import fixture, frame_bytes
from tests_durable.helpers import fixture as old_fixture, stage


class CompatibilityTests(unittest.TestCase):
    def test_v_compat(self):
        data = fixture('compat')
        old = old_fixture('cuts')['rows']
        pinned = {r['id']: r for r in data['cuts']}
        processed = 0
        for row in old:
            with self.subTest(id=row['id']), tempfile.TemporaryDirectory(prefix='profile-') as d:
                stage(Path(d), row)
                for repeat in range(row['expect'].get('repeat', 1)):
                    report = recover(d)
                    expected = {k: v for k, v in row['expect'].items() if k != 'repeat'}
                    self.assertTrue({k: report.get(k) for k in expected} == expected, 'committed report fields differ')
                self.assertEqual(row['expect']['status'], pinned[row['id']]['status'])
                self.assertTrue(pinned[row['id']]['identical'])
            processed += 1
        self.assertEqual(processed, len(data['cuts']))
        e = old_fixture('e2e')
        with self.subTest(id='e2e'), tempfile.TemporaryDirectory(prefix='profile-') as d:
            desc = dict(store=dict(frames={name: [r['seq'] for r in e['frames'] if r['file'] == name] for name in SIZES}, payloads=list(e['payloads'])))
            stage(Path(d), desc)
            report = recover(d)
            self.assertTrue({k: report[k] for k in e['final_recovery']} == e['final_recovery'], 'committed final report differs')
            self.assertEqual(e['final_recovery']['status'], data['e2e_final']['status'])
            self.assertTrue(data['e2e_final']['identical'])
        processed = 0
        for row in data['new']:
            with self.subTest(id=row['id']), tempfile.TemporaryDirectory(prefix='profile-') as d:
                root = Path(d)
                for name in ('journal', 'private', 'sanitized'):
                    (root / name).mkdir(mode=0o700)
                for name in row['payloads']:
                    value = e['payloads'][name]
                    raw = bytes.fromhex(value['hex'] if isinstance(value, dict) else value)
                    (root / name).write_bytes(raw)
                    (root / name).chmod(0o600)
                for name, size in SIZES.items():
                    raw, previous = bytearray(), bytes(32)
                    for b in row['bodies']:
                        target = 'failure.reserve' if b['type'] in ('STOP', 'RECOVERY', 'CLOSE') else 'dispatch.log'
                        if target == name:
                            f = frame_bytes(b, previous)
                            raw.extend(f)
                            previous = f[-32:]
                    with (root / 'journal' / name).open('wb') as handle:
                        handle.write(raw)
                        handle.truncate(size)
                    (root / 'journal' / name).chmod(0o600)
                self.assertTrue(recover(d) == row['amended'], 'amended report differs')
            processed += 1
        self.assertEqual(processed, len(data['new']))
