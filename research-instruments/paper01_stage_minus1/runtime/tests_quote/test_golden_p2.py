import json
from collections import Counter
from unittest.mock import patch

from paper01_durable import recover
from paper01_durable.common import decode, digest
from paper01_durable.derive import canon
from paper01_quote.publish import COVERAGE_TAG
from tests_profile.helpers import expected_live
from tests_quote import CANARY, INTENTS, OUTCOMES, PAYLOADS, ROWS, QuoteCase, histories_hash


class GoldenP2(QuoteCase):
    def test_exact_frames_payloads_and_probe_traces(self):
        self.assertEqual(histories_hash(), '8892e8277dc8446eb4a027b7f1ece649fd0979fd70a3be8f39e182375d8c98b5')
        with patch.object(self.ledger, 'recheck', side_effect=AssertionError('recheck')):
            report = self.runner.run_all()
        self.assertTrue(report['persisted'])
        self.assertEqual(self.ledger.live_snapshot()['state'], 'CLOSED')
        self.assertEqual(report['unreferenced_reads'], [])
        self.assertEqual(report['scientific_acceptance'],
                         dict(accepted=False, blockers=['signing_checks_not_implemented']))
        self.assertEqual(len(report['mechanical_accepts']), 13)
        self.assertEqual(Counter(i['prediction_status'] for i in report['identities']),
                         Counter(match=24, not_predicted=4))
        matched = [i['view'] for i in report['identities'] if i['prediction_status'] == 'match']
        self.assertEqual(Counter('rpc_error' if v['state'] != 'PROPOSAL' else
                                 'no_change' if v['change_sats'] is None else 'change' for v in matched),
                         Counter(no_change=12, change=10, rpc_error=2))
        mapped, journals = expected_live(self.root, ROWS[:1175], self.ledger.frames[0])
        for name, expected in journals.items():
            with (self.root / 'journal' / name).open('rb') as stream:
                self.assertEqual(stream.read(len(expected)), expected, name)
        actual = self.ledger.frames[:1175]
        self.assertEqual(len(actual), len(mapped))
        for body, row in zip(actual, mapped):
            self.assertEqual(body, row['body'], body['seq'])
            if body.get('name'):
                self.assertEqual((self.root / body['name']).read_bytes(),
                                 PAYLOADS[body['name']].encode('ascii'))
        self.assertEqual(actual[-1]['seq'], 1174)
        stored, = (self.root / 'sanitized').iterdir()
        payload = stored.read_bytes()
        self.assertLessEqual(len(payload), 262144)
        self.assertEqual(decode(COVERAGE_TAG, payload), report)
        self.assertNotIn(CANARY.encode(), payload)
        self.assertEqual(set(self.transport.calls), set(OUTCOMES))
        for seq, (context, role, route, raw, credential) in self.transport.calls.items():
            self.assertEqual((context, role, credential), (INTENTS[seq]['context'], 'QUOTE', CANARY))
            request = json.loads(raw)
            self.assertEqual(set(request), {'id', 'jsonrpc', 'method', 'params'})
            self.assertEqual(raw, canon(request))
            self.assertEqual(request['method'], INTENTS[seq]['method'])
            self.assertEqual(digest(canon(request['params'])), INTENTS[seq]['input_hash'])
            self.assertIn(route, ('/', '/wallet/' + context.split('-')[0]))
        for i in report['identities']:
            view, key, trace = i['view'], i['key'], i['trace']
            self.assertEqual(trace['dispatches'], int(view['state'] != 'ALIASED'))
            self.assertEqual(trace['retrievals'], 3)
            self.assertEqual(trace['coalesced_waiters'], int(
                key['state'] == 'S4' and (key['mode'] == 'automatic' or
                                         isinstance(key['submitted_set'], list) and len(key['submitted_set']) == 16)))
            self.assertEqual(trace['view_sha256'], digest(canon(dict(view, mechanical_accepted=False))))
        self.ledger.release()
        self.assertEqual(recover(str(self.root))['status'], 'CLOSED')
