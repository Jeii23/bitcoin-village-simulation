import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from paper01_durable import recover
from paper01_durable.common import decode
from paper01_durable.derive_signing import decode_witness_tx
from paper01_durable.journal import read_frames
from paper01_durable.seals import SLOTS
from paper01_live import run_live_o9
from paper01_live.live_runner import BITCOIND, EVIDENCE_KIND, TAG, file_inventory
from paper01_quote.publish import COVERAGE_TAG
from paper01_runtime.envelope import amount_sats, parse_response
from paper01_signing.report import TAG as SIGNING_TAG


class LiveO9(unittest.TestCase):
    def test_authoritative_real_bitcoind_and_export(self):
        self.assertNotEqual(os.getuid(), 0)
        self.assertTrue(BITCOIND.is_file())
        with TemporaryDirectory(dir='/dev/shm') as evidence, TemporaryDirectory() as temp:
            source, work = Path(evidence), Path(temp) / 'work'
            export = Path(os.environ.get('PAPER01_R2_EXPORT', str(Path(temp) / 'export')))
            result = run_live_o9(source, work_root=work, export_evidence_dir=export)
            report, live, recovered = (result[k] for k in ('report', 'live_report', 'recovered'))
            self.assertEqual(report['evidence_kind'], EVIDENCE_KIND)
            self.assertTrue(report['persisted'])
            self.assertEqual(live['fs_model'], 'tmpfs')
            self.assertFalse(work.exists())
            self.assertTrue(live['launches'])
            self.assertTrue(all(row['clean_shutdown'] and row['returncode'] == 0
                                for row in live['launches']))
            self.assertFalse(live['disclosure_findings'])
            self.assertLessEqual(report['signing_counter'], 4)
            self.assertFalse(any(row[2:4] == ['VALID', 'sendrawtransaction']
                                 for row in report['telemetry']))
            self.assertFalse(any(row[1:3] == ['VALID', 'sendrawtransaction']
                                 for row in live['probe_raw_trace']))
            self.assertEqual(live['frozen_verified_unchanged'], bool(live['frozen_digests']))
            self.assertEqual(recovered['result']['orphans'], [])
            self.assertEqual(recovered['result']['stop'], report['stop'])
            self.assertEqual(recovered['status'], 'CLOSED' if live['accepted'] else 'RECOVERED')
            self.assertTrue(result['exported']['recover_parity'])
            self.assertEqual(file_inventory(source), file_inventory(export))
            self.assertEqual(recover(str(export)), recovered)
            for path in [export, *export.rglob('*')]:
                self.assertEqual(path.stat().st_mode & 0o777, 0o700 if path.is_dir() else 0o600)

            sanitized = {}
            for path in (export / 'sanitized').glob('*.json'):
                raw = path.read_bytes()
                tag = raw.split(b'\0', 1)[0].decode()
                sanitized[tag] = decode(tag, raw)
                for marker in (b'rpcauth=', b'Authorization:', b'ref-'):
                    self.assertNotIn(marker, raw)
            self.assertEqual(sanitized[TAG], json.loads(json.dumps(live)))
            self.assertEqual(sanitized[SIGNING_TAG], report)
            self.check_signed(export, report)
            if report['stop'] is None and live['first_refusal_code'] is None:
                self.assertEqual(len(live['launches']), 12)
                self.assertEqual(report['quote_coverage']['dispositions'], 28)
                self.assertEqual(len(sanitized[COVERAGE_TAG]['identities']), 28)
                self.assertEqual(len(live['clone_verifications']), 11)
                self.assertTrue(all(row['matched'] for row in live['clone_verifications']))
                for error in live['x_short_errors'].values():
                    self.assertIs(type(error['code']), int)
                    self.assertTrue(error['message'])

    def check_signed(self, export, report):
        rows, _, damage = read_frames((export / 'journal/dispatch.log').read_bytes())
        self.assertIsNone(damage)
        intents = {b['seq']: b for _, b, _ in rows if b['type'] == 'INTENT'}
        outcomes = {b['attempt']: b for _, b, _ in rows if b['type'] == 'OUTCOME'}
        bounds = ((3165, 792), (437, 110), (561, 141), (4626, 1157))
        shapes = ((1, 23), (1, 1), (1, 2), (16, 2))
        for slot, (max_weight, max_vsize), shape in zip(report['slots'], bounds, shapes):
            if slot['status'] != 'SIGNED':
                continue
            with self.subTest(slot=slot['slot']):
                self.assertIn(slot['slot'], SLOTS)
                calls = {b['method']: seq for seq, b in intents.items()
                         if b.get('parent') == slot['attempt']}

                def response(method):
                    seq = calls[method]
                    raw = (export / outcomes[seq]['name']).read_bytes()
                    return parse_response(raw, seq)['result']

                witness = decode_witness_tx(response('finalizepsbt')['hex'])
                decoded = response('decoderawtransaction')
                policy = response('testmempoolaccept')[0]
                derived = slot['derived']
                self.assertEqual((len(witness.tx.inputs), len(witness.tx.outputs)), shape)
                self.assertEqual((witness.weight, witness.vsize, witness.total_size),
                                 (decoded['weight'], decoded['vsize'], decoded['size']))
                self.assertEqual((derived['weight'], derived['vsize']), (witness.weight, witness.vsize))
                self.assertLessEqual(witness.weight, max_weight)
                self.assertLessEqual(witness.vsize, max_vsize)
                self.assertEqual(amount_sats(policy['fees']['base']), derived['fee_sats'])
                prevouts = {'preparation': 5_000_000_000, SLOTS[1]: 10110,
                            SLOTS[2]: 14000, SLOTS[3]: 32000}
                self.assertEqual(prevouts[slot['slot']] - sum(o.value_sats for o in witness.tx.outputs),
                                 derived['fee_sats'])
                self.assertTrue(policy['allowed'])
