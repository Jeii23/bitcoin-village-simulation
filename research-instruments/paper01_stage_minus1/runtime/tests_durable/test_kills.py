"""Reaped SIGKILL children at real store write/fsync barriers."""
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from paper01_durable import recover
from tests_durable.helpers import RUNTIME, tree_bytes


class KillTests(unittest.TestCase):
    def test_kill_cuts(self):
        expected = {
            'open_prefix': 'OPEN_INCOMPLETE', 'intent': 'RECOVERED',
            'payload': 'RECOVERED', 'frame': 'INTEGRITY_FAILURE',
            'outcome': 'RECOVERED', 'signing': 'RECOVERED',
            'manifest': 'RECOVERED', 'manifest_frame': 'INTEGRITY_FAILURE',
            'write': 'RECOVERED', 'close_frame': 'INTEGRITY_FAILURE', 'closed': 'CLOSED',
        }
        processed = 0
        for cut, status in expected.items():
            with self.subTest(cut=cut), tempfile.TemporaryDirectory(prefix='durable-') as d:
                code = 'import sys; sys.path.insert(0, ' + repr(str(RUNTIME)) + '); from tests_durable.kill_worker import main; main()'
                child = subprocess.Popen([sys.executable, '-s', '-S', '-B', '-P', '-c', code, d, cut], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                try:
                    self.assertEqual(child.stdout.readline().strip(), 'CUT')
                finally:
                    child.kill()
                    out, error = child.communicate(timeout=20)
                self.assertEqual(child.returncode, -signal.SIGKILL)
                self.assertEqual(error, '')
                before = tree_bytes(Path(d))
                report = recover(d)
                self.assertEqual(report['status'], status)
                if status in ('OPEN_INCOMPLETE', 'INTEGRITY_FAILURE', 'CLOSED'):
                    self.assertEqual(tree_bytes(Path(d)), before)
                if cut in ('intent', 'payload'):
                    self.assertEqual(report['result']['attempts'], [[1, 'read', 'DERIVED_UNRESOLVED']])
                    self.assertEqual(report['result']['orphans'], ['private/out-2.json'] if cut == 'payload' else [])
                if cut == 'outcome':
                    self.assertEqual(report['result']['attempts'], [[1, 'read', 'OK']])
                if cut == 'signing':
                    self.assertEqual(report['result']['slots'], [['preparation', 'INCOMPLETE', 2]])
                    self.assertEqual(report['result']['counters']['signing'], 1)
                if cut in ('manifest', 'write'):
                    self.assertEqual(report['result']['orphans'], ['manifest.json'] if cut == 'manifest' else [])
                if report['status'] == 'RECOVERED':
                    now = tree_bytes(Path(d))
                    again = recover(d)
                    self.assertEqual(again, dict(report, appended=None))
                    self.assertEqual(tree_bytes(Path(d)), now)
            processed += 1
        self.assertEqual(processed, len(expected))
