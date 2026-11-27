from unittest.mock import patch

from paper01_durable import Refused
from paper01_durable.derive import canon
from paper01_quote import QuoteRefusal, TransportError
from paper01_quote.boundary import BASE, PROPOSAL, VIEW_TAG
from paper01_quote.publish import controller_view
from paper01_runtime.inventory import QUOTE_CONTEXTS
from tests_quote import CANARY, FIRST_D, FIRST_X, S4_D_ALIAS, S4_SHORT, QuoteCase


def identity(report, key):
    return next(item for item in report['identities'] if item['key'] == key)


class ViewsAndVerdict(QuoteCase):
    def report(self, persisted=True):
        return self.runner._coverage(self.ledger.live_snapshot(), persisted)

    def assert_blocker(self, blocker, report=None):
        if report is None:
            report = self.report()
        verdict = report['scientific_acceptance']
        self.assertFalse(verdict['accepted'])
        self.assertIn(blocker, verdict['blockers'])
        self.assertEqual(verdict['blockers'], sorted(set(verdict['blockers'])))

    def test_config_rejects_empty_nonopaque_shared_or_missing_per_context_credentials(self):
        for bad in ('', None, 4, [], {'S1-c10': CANARY}, dict.fromkeys(QUOTE_CONTEXTS, CANARY)):
            with self.subTest(type=type(bad)), self.assertRaisesRegex(QuoteRefusal, '^CONFIG$'):
                self.make_runner(credential=bad)
        self.make_runner(credential={c: CANARY + c for c in QUOTE_CONTEXTS})
        with patch.object(self.ledger, 'is_profiled', return_value=False):
            with self.assertRaisesRegex(QuoteRefusal, '^CONFIG$'):
                self.make_runner()
        with patch.object(self.ledger, 'registry_of', return_value=None):
            with self.assertRaisesRegex(QuoteRefusal, '^CONFIG$'):
                self.make_runner()

    def test_proposal_and_alias_closed_schema_without_prediction(self):
        self.to_seq(901)
        d = self.runner.retrieve(FIRST_D)
        x = self.runner.retrieve(FIRST_X)
        alias = self.runner.retrieve(S4_D_ALIAS)
        self.assertEqual(set(d), BASE | PROPOSAL | {'tag'})
        self.assertEqual(d['tag'], VIEW_TAG)
        self.assertTrue(d['mechanical_accepted'])
        self.assertEqual(d['selected_set'], ['u2', 'u3', 'u4'])
        self.assertIsNone(x['selected_set'])
        self.assertEqual(set(alias), BASE | {'tag'})
        self.assertEqual((alias['alias_of'], alias['aliased_state']), (802, 'PROPOSAL'))
        self.assertNotIn('prediction_status', d)
        self.assertEqual(identity(self.report(), FIRST_D)['prediction_status'], 'match')
        self.assertNotIn(CANARY.encode(), canon(self.report()))

    def test_nonproposal_keys_and_confirmed_core_error_prediction(self):
        self.to_seq(901)
        view = self.runner.retrieve(S4_SHORT)
        self.assertEqual(set(view), BASE | {'tag'})
        self.assertEqual(view['state'], 'UNRESOLVED')
        self.assertNotIn('prediction_status', view)
        self.assertEqual(identity(self.report(), S4_SHORT)['prediction_status'], 'match')

    def test_x_short_transport_error_is_inconclusive_and_unexpected(self):
        self.to_seq(849)

        def timeout(request):
            if request['id'] == 852:
                raise TransportError('timeout')
            return self.transport.fixture_payload(request['id'])

        self.transport.override = timeout
        self.assertEqual(self.runner.fund(S4_SHORT)['state'], 'UNRESOLVED')
        self.assertIsNone(self.ledger.raw_error_of(852))
        report = self.report()
        self.assertEqual(identity(report, S4_SHORT)['prediction_status'], 'inconclusive')
        self.assert_blocker('prediction_inconclusive', report)
        self.assert_blocker('unexpected_non_proposal', report)

    def test_error_object_must_be_well_formed_and_id_matched(self):
        self.to_seq(852)
        seq = self.ledger.begin_funding(S4_SHORT)
        payload = canon(dict(jsonrpc='2.0', id=seq, error={'code': -4, 'message': []}))
        self.ledger.complete(seq, payload=payload)
        self.assertIsNone(self.ledger.raw_error_of(seq))
        self.assertEqual(identity(self.report(), S4_SHORT)['prediction_status'], 'inconclusive')

    def test_idempotent_accept_uses_last_post_observation(self):
        self.to_seq(104)
        with patch.object(self.ledger, 'record_accept', side_effect=AssertionError('extra accept')):
            self.assertTrue(self.runner.accept(FIRST_D)['mechanical_accepted'])
        self.assertEqual(self.ledger.seq, 104)
        self.assertEqual(self.transport.calls, {})

    def test_disclosure_rejects_unknown_fields_and_latches(self):
        self.to_seq(73)

        def unsafe(*args):
            return dict(controller_view(*args), prediction_status='match')

        with patch('paper01_quote.publish.controller_view', side_effect=unsafe):
            with self.assertRaisesRegex(QuoteRefusal, '^DISCLOSURE$'):
                self.runner.retrieve(FIRST_D)
            report = self.report()
            self.assertIsNone(identity(report, FIRST_D)['view'])
        with self.assertRaisesRegex(QuoteRefusal, '^DISCLOSURE$'):
            self.runner.fund(FIRST_X)
        self.assert_blocker('disclosure', report)
        self.assertEqual(self.transport.calls, {})

    def test_escaped_credential_canary_in_allowed_field_is_rejected(self):
        self.to_seq(73)
        handle = CANARY + '\n'
        self.runner = self.make_runner(credential=handle)

        def unsafe(*args):
            return dict(controller_view(*args), excess_cause=handle)

        with patch('paper01_quote.publish.controller_view', side_effect=unsafe):
            with self.assertRaisesRegex(QuoteRefusal, '^DISCLOSURE$') as caught:
                self.runner.retrieve(FIRST_D)
            report = self.report()
        self.assertNotIn(CANARY, str(caught.exception))
        self.assertNotIn(CANARY.encode(), canon(report))
        self.assert_blocker('disclosure', report)

    def test_signing_and_undisposed_are_independent_blockers(self):
        report = self.report()
        self.assertEqual(len(report['identities']), 28)
        self.assertTrue(all(row['view'] is None for row in report['identities']))
        self.assert_blocker('signing_checks_not_implemented', report)
        self.assert_blocker('undisposed_identities', report)

    def test_metadata_only_comparison_blocks_acceptance(self):
        self.to_seq(103)
        snap = self.ledger.live_snapshot()
        snap['comparisons'][0][2] = 'metadata_only'
        report = self.runner._coverage(snap, persisted=True)
        self.assert_blocker('comparison_not_parity', report)

    def test_proposal_with_missing_comparison_blocks_acceptance(self):
        self.to_seq(73)
        self.assertEqual(self.ledger.comparisons(), [])
        self.assert_blocker('comparison_not_parity')

    def test_predicted_fee_mismatch(self):
        self.to_seq(103)

        def fee_fault(*args):
            view = controller_view(*args)
            if view['key'] == FIRST_D:
                view['fee_sats'] += 1
            return view

        with patch('paper01_quote.publish.controller_view', side_effect=fee_fault):
            report = self.report()
        self.assertEqual(identity(report, FIRST_D)['prediction_status'], 'mismatch')
        self.assert_blocker('prediction_mismatch', report)

    def test_post_observation_unavailable(self):
        self.to_seq(52)
        self.assert_blocker('post_observation_unavailable')

    def test_unreferenced_completed_reads(self):
        self.to_seq(12)
        self.assertEqual(self.ledger.unreferenced_reads(), [10])
        self.assert_blocker('unreferenced_reads')

    def test_clock_stop_refreshes_snapshot_and_returns_unpersisted_partial_report(self):
        self.ledger.guard.clock = lambda: None
        report = self.runner.run_all()
        self.assertFalse(report['persisted'])
        self.assertEqual(report['stop'], ['CLOCK_FAILURE', 'CLOCK_FAILURE', None])
        self.assert_blocker('store_stopped', report)
        self.assert_blocker('report_not_persisted', report)
        self.assertEqual(len(report['identities']), 28)
        self.assertEqual(self.transport.calls, {})

    def test_stopped_run_preserves_partial_disposed_views(self):
        # A projected post-funding failure stops the run after the first D.
        self.transport.override = lambda request: (b'{}' if request['id'] == 52
                                                    else self.transport.fixture_payload(request['id']))
        report = self.runner.run_all()
        self.assertTrue(report['persisted'])
        self.assertEqual(report['stop'][0], 'QUOTE_SIDE_EFFECT')
        self.assertEqual(len(report['identities']), 28)
        self.assertEqual(sum(i['status'] == 'disposed' for i in report['identities']), 1)
        self.assertEqual(identity(report, FIRST_D)['view']['state'], 'PROPOSAL')
        self.assertEqual(report['unreferenced_reads'], [])
        self.assert_blocker('store_stopped', report)
        self.assert_blocker('undisposed_identities', report)

    def test_attestation_refusals_are_reported_without_dispatch_or_exception_text(self):
        def unavailable(*_):
            raise RuntimeError(CANARY)

        for attest in (unavailable, lambda *_: None, lambda *_: b'bad'):
            with self.subTest(attest=attest):
                runner = self.make_runner(attest=attest)
                report = runner.run_all()
                self.assert_blocker('config_or_attestation', report)
                self.assertNotIn(CANARY.encode(), canon(report))
                self.assertEqual(self.transport.calls, {})

    def test_sanitized_write_refusal_refreshes_even_when_stop_is_unwritten(self):
        def refuse(_):
            self.ledger._stop('JOURNAL_FAILURE')
            raise Refused('JOURNAL_FAILURE')

        self.runner = self.make_runner(attest=lambda *_: b'bad')
        with patch.object(self.ledger, 'write_sanitized', side_effect=refuse), \
             patch.object(self.ledger, '_append', side_effect=Refused('JOURNAL_FAILURE')):
            report = self.runner.run_all()
        self.assertTrue(report['stop_unwritten'])
        self.assertEqual(report['owed_stop'], ['JOURNAL_FAILURE'])
        self.assertEqual(report['after_stop_dispatch'], 'unknown')
        self.assert_blocker('store_stopped', report)
        self.assert_blocker('report_not_persisted', report)

    def test_accepting_alias_of_accepted_triple_is_idempotent(self):
        from tests_quote import S4_ALL

        self.to_seq(899)
        d = self.ledger.disposition_of(S4_ALL)
        observation = self.ledger.observation_of(898)
        self.ledger.record_accept(S4_ALL, d['triple'], d['ref'], d['output_hash'],
                                  observation['observed_digest'], 7, 898)
        with patch.object(self.ledger, 'record_accept', side_effect=AssertionError('extra accept')):
            view = self.runner.accept(S4_D_ALIAS)
        self.assertEqual(view['state'], 'ALIASED')
        self.assertTrue(view['mechanical_accepted'])

    def test_state_abort_on_open_store_records_run_incomplete_blocker(self):
        real_accept = self.ledger.record_accept

        def refuse_last(key, *args, **kwargs):
            if key['state'] == 'S4' and key['setting'] == 'c1' and key['mode'] == 'exact':
                raise Refused('ACCEPT')
            return real_accept(key, *args, **kwargs)

        with patch.object(self.ledger, 'record_accept', side_effect=refuse_last):
            report = self.runner.run_all()
        self.assertEqual(self.ledger.live_snapshot()['state'], 'OPEN')
        self.assert_blocker('run_incomplete', report)

    def test_run_all_close_false_keeps_store_open_with_persisted_coverage(self):
        report = self.runner.run_all(close=False)
        self.assertTrue(report['persisted'])
        self.assertEqual(self.ledger.live_snapshot()['state'], 'OPEN')
        self.assertEqual(len(report['mechanical_accepts']), 13)
        self.assertEqual(report['unreferenced_reads'], [])

    def test_pre_send_internal_refusal_does_not_fire_post_observation(self):
        self.to_seq(50)
        real_attempt = self.ledger.attempt_of

        def corrupt(seq):
            row = real_attempt(seq)
            if seq == 50:
                row['body']['input_hash'] = '0' * 64
            return row

        with patch.object(self.ledger, 'attempt_of', side_effect=corrupt):
            with self.assertRaisesRegex(QuoteRefusal, '^INTERNAL$'):
                self.runner.fund(FIRST_D)
        self.assertEqual(self.transport.calls, {})
