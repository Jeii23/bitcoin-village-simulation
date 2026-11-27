from unittest.mock import patch

from paper01_durable import Refused
from paper01_quote import QuoteRefusal, TransportError
from paper01_quote.adapter import READERS
from paper01_runtime import rpc_contract
from tests_quote import CANARY, FIRST_D, QuoteCase, response


class AdapterTests(QuoteCase):
    def test_validate_call_invoked_for_all_twelve_reads_and_both_funding_modes(self):
        actual = rpc_contract.validate_call
        with patch.object(rpc_contract, 'validate_call', wraps=actual) as validation:
            self.runner._run_context('S1-c10', 1)
        validated = {call.args[3] for call in validation.call_args_list}
        self.assertEqual(validated, set(READERS) | {'walletcreatefundedpsbt'})
        funding = [c for c in validation.call_args_list if c.args[3] == 'walletcreatefundedpsbt']
        self.assertEqual([c.kwargs['mode'] for c in funding], ['automatic', 'exact'])
        self.assertTrue(all(c.args[1] == 'QUOTE' for c in validation.call_args_list))
        self.assertEqual(len(validation.call_args_list), len(self.transport.calls))
        self.assertEqual(len(READERS), 12)

    def test_hash_mismatch_completes_funding_without_send(self):
        self.to_seq(50)
        original = self.ledger.attempt_of

        def corrupt(seq):
            attempt = original(seq)
            if seq == 50:
                attempt['body']['input_hash'] = '0' * 64
            return attempt

        with patch.object(self.ledger, 'attempt_of', side_effect=corrupt):
            with self.assertRaisesRegex(QuoteRefusal, '^INTERNAL$'):
                self.runner.fund(FIRST_D)
        self.assertNotIn(50, self.transport.calls)
        self.assertEqual(self.ledger.outcome_of(50)['state'], 'UNRESOLVED')
        self.assertEqual(self.runner._adapter.telemetry()[0][3:], ['not_sent', None, None])
        self.assertEqual(self.ledger.unreferenced_reads(), [])

    def test_validation_refusal_observation_keeps_prefix(self):
        self.to_seq(50)
        with patch.object(rpc_contract, 'validate_call', side_effect=ValueError(CANARY)):
            with self.assertRaisesRegex(QuoteRefusal, '^INTERNAL$'):
                self.runner._observe('S1-c10')
        self.assertEqual(self.transport.calls, {})
        self.assertEqual(self.ledger.observation_of(52)['reads'], [50])
        self.assertEqual(self.ledger.read_status_of(50),
                         dict(state='UNRESOLVED', projection_ok=False, error='read_not_ok'))

    def test_transport_error_and_response_taxonomy(self):
        self.to_seq(50)
        cases = [(TransportError(kind), 'transport_error', kind)
                 for kind in ('timeout', 'connection', 'size_limit', 'other')]
        cases.extend([(RuntimeError(CANARY), 'transport_error', 'other'),
                      ('string', 'non_bytes', None), (b'x' * 262145, 'oversize', None),
                      (response({}, -1), 'sent', None)])
        # Full eligibility-style groups consume all reads even when transport fails.
        context = 'S1-c10'
        coin = self.ledger.registry_of(context)['registry']['outpoints'][0]
        for payload, status, kind in cases:
            with self.subTest(status=status, kind=kind):
                def transform(request):
                    if isinstance(payload, Exception):
                        raise payload
                    return payload

                self.transport.override = transform
                seq, failure = self.runner._adapter.gettxout(context, coin['txid'], coin['vout'])
                self.assertIsNone(failure)
                self.assertEqual(self.runner._adapter.telemetry()[-1][3:], [status, kind, False])
                outcome = self.ledger.outcome_of(seq)
                self.assertEqual(outcome['state'], 'UNRESOLVED')
                if status == 'oversize':
                    self.assertEqual(outcome['size'], 262145)
                    self.assertIsNone(outcome['name'])
        self.assertNotIn(CANARY, str(self.runner._adapter.telemetry()))

    def test_successful_response_with_wrong_projection_ends_observation_prefix(self):
        self.to_seq(50)
        self.transport.override = lambda request: response({'unexpected': 'listunspent'}, request['id'])
        with self.assertRaises(Refused) as caught:
            self.runner._observe('S1-c10')
        self.assertEqual(caught.exception.code, 'QUOTE_SIDE_EFFECT')
        self.assertEqual(self.ledger.read_status_of(50),
                         dict(state='OK', projection_ok=False, error='read_projection'))
        self.assertEqual(self.ledger.observation_of(52)['reads'], [50])
        self.assertEqual(self.ledger.unreferenced_reads(), [])

    def test_admitted_send_samples_stop_at_dispatch_start(self):
        self.to_seq(50)
        self.transport.override = lambda request: response(None, request['id'])
        begin = self.ledger.begin_funding

        def stop_after_begin(key, d_outcome_seq=None):
            seq = begin(key, d_outcome_seq)
            self.ledger._stop('CLOCK_FAILURE')
            return seq

        with patch.object(self.ledger, 'begin_funding', side_effect=stop_after_begin):
            self.assertEqual(self.runner.fund(FIRST_D)['state'], 'UNRESOLVED')
        self.assertEqual(self.runner._adapter.telemetry()[0][3:], ['sent', None, True])
        self.assertEqual(self.ledger.live_snapshot()['after_stop_dispatch'], [50])

    def test_readiness_submits_all_read_sequences_after_an_early_rpc_error(self):
        def early_error(request):
            return b'{}' if request['id'] == 10 else self.transport.fixture_payload(request['id'])

        self.transport.override = early_error
        with patch.object(self.ledger, 'gate_ready', wraps=self.ledger.gate_ready) as ready:
            with self.assertRaisesRegex(Refused, '^READINESS_FAILURE$'):
                self.runner._run_context('S1-c10', 1)
        _, reads, baseline = ready.call_args.args
        self.assertEqual(reads[0], 10)
        self.assertGreater(len(reads), 7)
        self.assertTrue(set(reads) <= self.transport.calls.keys())
        self.assertEqual(self.ledger.observation_of(baseline)['status'], 'match')
