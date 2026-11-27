"""Run the pinned full suite once and independently verify the published artifacts."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from paper01_live.attestation import port_has_listener
from paper01_live.live_runner import BITCOIND
from paper01_o9_cases import O9CaseRefusal, PROSPECTIVE_CELL_INVENTORY, run_o9_14cases
from paper01_o9_cases.report import AXES, FRAME, verify_export
from paper01_signing.boundary import check_report


def nodes():
    processes = set()
    for path in Path('/proc').glob('[0-9]*/comm'):
        try:
            if path.read_text().strip() == 'bitcoind':
                processes.add(int(path.parent.name))
        except FileNotFoundError:
            continue
    return processes


class LiveR3(unittest.TestCase):
    def test_pinned_suite(self):
        package = Path(__file__).resolve().parents[1] / 'paper01_o9_cases'
        modules = list(package.glob('*.py'))
        self.assertEqual(len(modules), 6)
        self.assertLessEqual(sum(p.stat().st_size for p in modules), 72000)
        initial = nodes()
        with tempfile.TemporaryDirectory() as directory:
            export = os.environ.get('PAPER01_R3_EXPORT')
            work = Path(directory) / 'work'
            report = run_o9_14cases(BITCOIND, work_root=work, export_dir=export)
            self.assertTrue(report['integrity_passed'], {
                'inventory': report['inventory'],
                'unequal': [r['context'] for r in report['matrix_coverage']['quote_side_effects']['contexts']
                            if not r['equal']],
                'failed_cells': report['scientific_summary']['failed_cells'],
            })
            self.assertCountEqual([row['cell_id'] for row in report['records']], PROSPECTIVE_CELL_INVENTORY)
            self.assertEqual(set(report['inventory']['case_counts']),
                             {f'C{i:02}' for i in range(1, 15)} | {'X6'})
            self.assertEqual(set(report['matrix_coverage']), set(AXES))
            mechanical_failures = [
                row['cell_id'] for row in report['records']
                if not row['invariant_passed'] and (
                    row['case_id'] in ('C06', 'C07', 'C09', 'C11', 'C12', 'C13', 'X6')
                    or (row['case_id'] == 'C08' and row['cell_id'].endswith('-adapter'))
                    or (row['case_id'] == 'C14' and row['cell_id'] != 'C14-exact-110'))
            ]
            self.assertEqual(mechanical_failures, [])
            self.assertTrue(report['disclosure_scan_clean'])
            self.assertFalse(work.exists())
            self.assertFalse(port_has_listener())
            self.assertEqual(nodes(), initial)
            if export:
                dest = Path(export)
                verify_export(dest, report['code_digest'])
                framed = (dest / 'sanitized/report.framed').read_bytes()
                check_report(framed, ())
                self.assertEqual(json.loads(framed[len(FRAME):]), report)
                with self.assertRaisesRegex(O9CaseRefusal, '^EXPORT_EXISTS$'):
                    run_o9_14cases(BITCOIND, export_dir=dest, work_root=work)
                self.assertFalse(work.exists())
