from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event, get_ident
from unittest.mock import patch

from paper01_durable import Refused
from paper01_durable.derive import canon
from paper01_quote import QuoteRefusal, TransportError
from tests_quote import FIRST_D, FIRST_X, S4_ALL, S4_D, S4_D_ALIAS, QuoteCase, response


class Concurrency(QuoteCase):
    def coalesce(self, unresolved):
        self.to_seq(50)
        entered, resume, all_joined = Event(), Event(), Event()
        joined = []

        def block_funding(request):
            seq = request['id']
            if seq == 50:
                entered.set()
                self.assertTrue(resume.wait(5))
                if unresolved:
                    raise TransportError('timeout')
            return self.transport.fixture_payload(seq)

        self.transport.override = block_funding
        token = canon(FIRST_D)
        with ThreadPoolExecutor(4) as pool:
            leader = pool.submit(self.runner.fund, FIRST_D)
            try:
                self.assertTrue(entered.wait(5))
                flight = self.runner._flights[token]
                set_joined = flight.joined.set

                def mark_joined():
                    set_joined()
                    joined.append(1)
                    if len(joined) == 3:
                        all_joined.set()

                with patch.object(flight.joined, 'set', side_effect=mark_joined):
                    followers = [pool.submit(self.runner.fund, FIRST_D) for _ in range(3)]
                    self.assertTrue(all_joined.wait(5))
                    resume.set()
                    views = [job.result(5) for job in (leader, *followers)]
            finally:
                resume.set()
        self.assertEqual(views, [views[0]] * 4)
        views[1]['key']['intent'] = 'modified'
        self.assertEqual(views[0]['key'], FIRST_D)
        self.assertEqual(views[0]['state'], 'UNRESOLVED' if unresolved else 'PROPOSAL')
        fund_calls = [row for row in self.runner._adapter.telemetry()
                      if row[2] == 'walletcreatefundedpsbt']
        self.assertEqual(len(fund_calls), 1)
        self.assertEqual(self.runner._trace[token]['coalesced_waiters'], 3)

    def test_four_callers_coalesce_and_copy_proposal(self):
        self.coalesce(False)

    def test_unresolved_leader_is_shared_and_never_retried(self):
        self.coalesce(True)
        self.assertEqual(self.runner.fund(FIRST_D)['state'], 'UNRESOLVED')
        self.assertEqual(len(self.ledger.live_snapshot()['fundings']), 1)
        self.assertEqual(self.runner.fund(FIRST_X)['state'], 'INCOMPLETE')

    def test_pre_intent_refusal_clears_flight(self):
        self.to_seq(50)
        with patch.object(self.ledger, 'begin_funding', side_effect=Refused('GATE')):
            with self.assertRaisesRegex(QuoteRefusal, '^STATE$'):
                self.runner.fund(FIRST_D)
        self.assertEqual(self.runner._flights, {})
        self.assertEqual(self.transport.calls, {})
        self.assertEqual(self.runner.fund(FIRST_D)['state'], 'PROPOSAL')

    def test_disposition_lookup_and_flight_registration_are_atomic(self):
        self.to_seq(50)
        read, release = Event(), Event()
        disposition = self.ledger.disposition_of
        checked = []

        def held(key):
            result = disposition(key)
            if key == FIRST_D and not checked:
                checked.append(1)
                read.set()
                self.assertTrue(release.wait(5))
            return result

        with patch.object(self.ledger, 'disposition_of', side_effect=held), ThreadPoolExecutor(2) as pool:
            a = pool.submit(self.runner.fund, FIRST_D)
            try:
                self.assertTrue(read.wait(5))
                self.assertFalse(self.runner._flight_lock.acquire(blocking=False))
                b = pool.submit(self.runner.fund, FIRST_D)
            finally:
                release.set()
            self.assertEqual(a.result(5), b.result(5))
        self.assertEqual(len(self.ledger.live_snapshot()['fundings']), 1)

    def test_exact_observation_waits_behind_automatic_post_observation(self):
        self.to_seq(50)
        reading, resume, exact_entered = Event(), Event(), Event()

        def observe(request):
            if request['id'] == 52:
                reading.set()
                self.assertTrue(resume.wait(5))
            return self.transport.fixture_payload(request['id'])

        bind = self.runner._reject_bound_in_flight

        def binding(key):
            bind(key)
            if key == FIRST_X:
                exact_entered.set()

        self.transport.override = observe
        with patch.object(self.runner, '_reject_bound_in_flight', side_effect=binding), \
             ThreadPoolExecutor(2) as pool:
            d = pool.submit(self.runner.fund, FIRST_D)
            try:
                self.assertTrue(reading.wait(5))
                x = pool.submit(self.runner.fund, FIRST_X)
                self.assertTrue(exact_entered.wait(5))
                self.assertFalse(x.done())
                self.assertEqual(set(self.transport.calls), {50, 52})
            finally:
                resume.set()
            self.assertEqual(d.result(5)['state'], 'PROPOSAL')
            self.assertEqual(x.result(5)['state'], 'PROPOSAL')
        self.assertEqual(self.ledger.unreferenced_reads(), [])

    def test_s4_both_intents_precede_two_concurrent_sends_and_ordered_completion(self):
        self.to_seq(766)
        both = Barrier(2, timeout=5)
        witnessed = {}

        def overlap(request):
            seq = request['id']
            if seq in (799, 800):
                witnessed[seq] = (get_ident(), self.ledger.attempt_of(799)['type'],
                                  self.ledger.attempt_of(800)['type'], self.ledger.outcome_of(799))
                both.wait()
            return self.transport.fixture_payload(seq)

        self.transport.override = overlap
        self.runner._overlap(S4_D, S4_ALL)
        self.assertNotEqual(witnessed[799][0], witnessed[800][0])
        self.assertEqual([r[1:] for r in witnessed.values()], [('INTENT', 'INTENT', None)] * 2)
        self.assertEqual([self.ledger.outcome_of(s)['seq'] for s in (799, 800)], [801, 802])
        self.assertEqual(self.ledger.live_snapshot()['fundings'][-2][4], [847, 'match'])
        self.assertEqual(self.ledger.live_snapshot()['fundings'][-1][4], [847, 'match'])
        for key in (S4_D, S4_ALL):
            self.assertEqual(self.runner._trace[canon(key)]['coalesced_waiters'], 1)

    def test_s4_second_admission_refusal_completes_first_without_send(self):
        self.to_seq(766)
        begin = self.ledger.begin_funding

        def refuse(key, *args):
            if key == S4_ALL:
                raise Refused('GATE')
            return begin(key, *args)

        with patch.object(self.ledger, 'begin_funding', side_effect=refuse):
            with self.assertRaisesRegex(QuoteRefusal, '^STATE$'):
                self.runner._overlap(S4_D, S4_ALL)
        self.assertEqual(self.runner._flights, {})
        self.assertEqual(self.ledger.in_flight(), [])
        self.assertNotIn(799, self.transport.calls)
        self.assertEqual(self.runner._adapter.telemetry()[-1][3:], ['not_sent', None, None])
        self.assertEqual(self.runner.retrieve(S4_D)['state'], 'UNRESOLVED')

    def test_s4_second_completion_attempted_even_when_first_raises(self):
        self.to_seq(766)
        complete = self.ledger.complete

        def broken(seq, **kwargs):
            result = complete(seq, **kwargs)
            if seq == 799:
                raise RuntimeError('injected completion failure')
            return result

        with patch.object(self.ledger, 'complete', side_effect=broken):
            with self.assertRaisesRegex(QuoteRefusal, '^INTERNAL$'):
                self.runner._overlap(S4_D, S4_ALL)
        self.assertEqual(self.runner._flights, {})
        self.assertIsNotNone(self.ledger.outcome_of(800))

    def test_s4_ineligible_exact_falls_back_to_solo_d(self):
        self.to_seq(766)
        # Ineligibility adds a TERMINAL in the pair's original D INTENT slot.
        # Move the retained solo result and shared post-read responses accordingly.
        def ineligible(request):
            seq = request['id']
            if seq == 766:
                return response(None, seq)
            if seq == 800:
                return self.transport.fixture_payload(799).replace(b'"id":799', b'"id":800')
            if seq >= 802:
                source = seq + 1
                return self.transport.fixture_payload(source).replace(
                    f'"id":{source}'.encode(), f'"id":{seq}'.encode(), 1)
            return self.transport.fixture_payload(seq)

        self.ledger.guard.clock = lambda: self.clock.fixed
        self.transport.override = ineligible
        self.runner._overlap(S4_D, S4_ALL)
        self.assertEqual(self.runner.retrieve(S4_ALL)['state'], 'INELIGIBLE')
        self.assertEqual(self.runner.retrieve(S4_D)['state'], 'PROPOSAL')
        funding_sends = [row[0] for row in self.runner._adapter.telemetry()
                         if row[2] == 'walletcreatefundedpsbt']
        self.assertEqual(funding_sends, [800])
        self.assertIn('s4_no_overlap', self.runner._coverage(self.ledger.live_snapshot(), True)
                      ['scientific_acceptance']['blockers'])

    def test_stopped_store_allows_retrieval_and_refuses_uncached_funding(self):
        self.to_seq(77)
        self.ledger._stop('CLOCK_FAILURE')
        self.assertEqual(self.runner.retrieve(FIRST_D)['state'], 'PROPOSAL')
        with self.assertRaisesRegex(QuoteRefusal, '^STOPPED$'):
            self.runner.fund(FIRST_X)
        self.assertEqual(self.transport.calls, {})

    def test_x_d_refuses_while_bound_exact_intent_is_still_in_flight(self):
        self.to_seq(766)
        self.runner._eligibility(S4_ALL, 'S4-c10', S4_ALL, None,
                                 self.runner._current_observation('S4-c10'))
        before = dict(self.transport.calls)
        d_seq = self.ledger.begin_funding(S4_D)
        x_seq = self.ledger.begin_funding(S4_ALL)
        self.ledger.complete(d_seq, payload=self.transport.fixture_payload(d_seq))
        with self.assertRaisesRegex(QuoteRefusal, '^STATE$'):
            self.runner.fund(S4_D_ALIAS)
        self.assertEqual(self.transport.calls, before)
        self.assertEqual(self.runner._flights, {})
        self.ledger.complete(x_seq, payload=self.transport.fixture_payload(x_seq))
        self.assertEqual(self.runner.fund(S4_D_ALIAS)['state'], 'ALIASED')
        self.assertEqual(self.transport.calls, before)
