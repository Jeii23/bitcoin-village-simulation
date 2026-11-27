from collections import Counter

from paper01_durable import recover
from paper01_durable.common import MANIFEST_TAG, decode, digest
from paper01_durable.derive import canon
from paper01_durable.ledger import CALL_METHODS
from paper01_durable.seals import SLOTS, SLOT_REFS
from paper01_runtime.inventory import QUOTE_CONTEXTS
from paper01_signing.report import TAG

from . import SigningCase


MEASUREMENTS = [(3165, 792, 1000), (437, 110, 110), (561, 141, 141), (4626, 1157, 1157)]


class EndToEnd(SigningCase):
    def test_success_persistence_and_closed_recovery(self):
        ledger, root, mock, runner = self.fixture()
        report = runner.run_all()
        self.assertTrue(report['persisted'])
        self.assertEqual(report['scientific_acceptance'], dict(accepted=True, blockers=[]))
        self.assertEqual(report['after_stop_dispatch'], [])
        self.assertEqual(report['gates'], [[gate, i, 'DONE'] for i, gate in
                                          enumerate(('preparation', *QUOTE_CONTEXTS, *SLOTS[1:]))])
        self.assertEqual(report['signing_counter'], 4)
        self.assertEqual([(s['slot'], s['status']) for s in report['slots']],
                         [(s, 'SIGNED') for s in SLOTS])
        self.assertEqual([(d['weight'], d['vsize'], d['fee_sats'])
                          for d in (s['derived'] for s in report['slots'])], MEASUREMENTS)
        for (weight, vsize, fee), slot in zip(MEASUREMENTS, report['slots']):
            derived = slot['derived']
            self.assertEqual((derived['realized_rate_num'], derived['realized_rate_den'],
                              derived['excess_over_1sat_vb'], derived['allowed'], slot['check_detail']),
                             (fee, vsize, fee - vsize, True, None))
        self.assertEqual(report['quote_coverage'], dict(dispositions=28, mechanical_accepts=13,
                         predictions=dict(match=24, not_predicted=4), persisted=True))
        self.assertEqual(report['ledger_unreferenced_reads'], report['accounted_preparation_reads'])
        self.assertEqual(len(report['accounted_preparation_reads']), 42)
        self.assertEqual(report['unexpected_unreferenced_reads'], [])
        self.assertEqual(set(mock.calls), {row[0] for row in report['telemetry']})
        self.assertEqual(len(mock.calls), len(report['telemetry']))

        valid = [m for _, role, _, m, _ in mock.calls.values() if role == 'VALID']
        self.assertEqual({m for m in valid if m in CALL_METHODS}, set(CALL_METHODS))
        self.assertEqual([m for m in valid if m in CALL_METHODS], list(CALL_METHODS) * 3)
        self.assertEqual({m for m in ('sendrawtransaction', 'generatetoaddress', 'createwallet',
                                      'getnewaddress', 'createpsbt') if m in valid}, set())
        broadcasts = [(context, role) for context, role, _, method, _ in mock.calls.values()
                      if method == 'sendrawtransaction']
        self.assertEqual(broadcasts, [('preparation', 'PREP')])
        self.assertEqual(len(mock.quotes), 8)
        self.assertEqual(len(mock.validations), 3)
        self.assertEqual(mock.prep.loaded, [])
        self.assertTrue(all(not clone.loaded for clone in mock.validations.values()))
        for i, slot in enumerate(SLOTS[1:], 1):
            src = ledger.registry_of(SLOT_REFS[i]['context'])
            self.assertEqual(ledger.validation_registry_of(slot),
                             dict(src, registry=dict(src['registry'], context='validation')))

        manifest = decode(MANIFEST_TAG, (root / 'manifest.json').read_bytes())
        entries = [row for row in manifest['payloads'] if row[0].startswith('sanitized/')]
        self.assertEqual(len(entries), 2)
        self.assertEqual({path.name for path in (root / 'sanitized').iterdir()},
                         {name.split('/')[1] for name, _, _ in entries})
        for name, size, hashed in entries:
            raw = (root / name).read_bytes()
            self.assertEqual((len(raw), digest(raw)), (size, hashed))
            self.assertLessEqual(size, 262144)
            for secret in mock.credentials.values():
                self.assertNotIn(secret.encode(), raw)
                self.assertNotIn(canon(secret)[1:-1], raw)
        self.assertEqual(decode(TAG, (root / entries[-1][0]).read_bytes()), report)

        ledger.release()
        recovered = recover(str(root))
        self.assertEqual(recovered['status'], 'CLOSED')
        self.assertEqual(recovered['result']['orphans'], [])
        self.assertEqual(recovered['result']['unreferenced_reads'], report['accounted_preparation_reads'])

    def test_preparation_order_and_registry_scope(self):
        ledger, _, mock, runner = self.fixture()
        report = runner.run_all(close=False)
        self.assertEqual(ledger.live_snapshot()['state'], 'OPEN')
        self.assertTrue(report['scientific_acceptance']['accepted'])
        prep = [(method, p) for _, role, _, method, p in mock.calls.values() if role == 'PREP']
        self.assertEqual([m for m, _ in prep[:6]], ['getnetworkinfo', 'getblockchaininfo',
                         'getblockhash', 'getindexinfo', 'getmempoolinfo', 'listwallets'])
        self.assertEqual([p['wallet_name'] for _, p in prep[6:11]], ['technical', 'S1', 'S2', 'S3', 'S4'])
        self.assertEqual([m for m, _ in prep[11:83]], ['getnewaddress', 'getaddressinfo'] * 36)
        self.assertEqual([m for m, _ in prep[83:]], [
            'generatetoaddress', 'getblockhash', 'getblock', 'gettxout', 'createpsbt',
            *CALL_METHODS, 'sendrawtransaction', 'generatetoaddress', 'getblockhash',
            'getblock', 'getrawtransaction', *['unloadwallet'] * 5])
        self.assertEqual(Counter(row.wallet for row in mock.issued.values()),
                         Counter(technical=8, S1=5, S2=2, S3=4, S4=17))
        for context in QUOTE_CONTEXTS:
            registry = ledger.registry_of(context)['registry']
            wallet = context.split('-')[0]
            self.assertEqual({a['owner'] for a in registry['addresses']}, {wallet, 'external'})
            self.assertTrue(all(a['owner'] == 'external' for a in registry['addresses']
                                if a['purpose'] == 'recipient'))
            self.assertEqual(registry['history'], [dict(txid=mock.broadcast.txid, position=1,
                             height=102, blockhash=mock.blocks[102])])
