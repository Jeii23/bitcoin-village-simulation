"""Every cut between durable writes is also reached by SIGKILL of a worker."""
import copy
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from paper01_durable import recover
from paper01_durable.journal import read_frames
from tests_profile.helpers import fixture, frame_bytes


class KillTests(unittest.TestCase):
    def test_sigkill_cuts(self):
        rows = fixture('cuts')['rows']
        runtime = str(Path(__file__).parent.parent)
        processed = 0
        partial = 0
        for row in rows:
            if row['store']['partial'] is not None:
                # These damaged-byte rows are exercised by recover in test_cuts.
                partial += 1
                continue
            with self.subTest(id=row['id']), tempfile.TemporaryDirectory(prefix='profile-') as d:
                command = [sys.executable, '-s', '-S', '-B', '-P', '-c',
                    'import sys; sys.path.insert(0, sys.argv.pop(1)); from tests_profile.kill_worker import main; main()',
                    runtime, d, row['id']]
                proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                try:
                    ready = proc.stdout.readline()
                    if ready != 'CUT\n':
                        out, err = proc.communicate(timeout=30)
                        self.fail('worker did not reach ' + row['id'] + ': ' + ready + out + err)
                    proc.send_signal(signal.SIGKILL)
                    out, err = proc.communicate(timeout=30)
                    self.assertEqual(proc.returncode, -signal.SIGKILL)
                    self.assertEqual((out, err), ('', ''))
                finally:
                    if proc.poll() is None:
                        proc.kill()
                    proc.communicate(timeout=30)
                expected = copy.deepcopy(row['expect'])
                previous_rows, _, damage = read_frames((Path(d) / 'journal/failure.reserve').read_bytes())
                self.assertIsNone(damage)
                previous = previous_rows[-1][2] if previous_rows else bytes(32)
                if expected.get('appended') is not None:
                    expected['appended']['hex'] = frame_bytes(expected['appended']['body'], previous).hex()
                self.assertTrue(recover(d) == expected, 'kill report differs')
            processed += 1
        self.assertEqual(processed + partial, len(rows))
        self.assertEqual(partial, 4)
