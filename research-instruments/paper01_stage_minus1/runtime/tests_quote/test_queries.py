from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch

from paper01_durable import Refused, derive
from paper01_durable.common import digest
from tests_quote import FIRST_D, FIRST_X, S4_D_ALIAS, QuoteCase


class Queries(QuoteCase):
    def test_queries_have_no_clock_reads_or_writes_and_return_copies(self):
        self.to_seq(901)
        queries = (
            ('registry_of', ('S1-c10',)),
            ('attempt_of', (50,)), ('attempt_of', (848,)),
            ('read_status_of', (10,)), ('raw_error_of', (852,)),
            ('observation_of', (72,)), ('eligibility_of', (79,)),
            ('gate_state', ('S4-c10',)), ('comparisons', ()),
            ('disposition_of', (FIRST_X,)), ('funding_params_of', (80,)),
            ('live_snapshot', ()),
        )
        with patch.object(self.ledger.guard, 'clock', side_effect=AssertionError('clock read')), \
             patch.object(self.ledger, '_append', side_effect=AssertionError('journal write')):
            self.assertTrue(self.ledger.is_profiled())
            for name, args in queries:
                with self.subTest(name=name, args=args):
                    query = getattr(self.ledger, name)
                    left, right = query(*args), query(*args)
                    self.assertIsNotNone(left)
                    self.assertEqual(left, right)
                    left.clear()
                    self.assertEqual(right, query(*args))
                    self.assertTrue(right)
            params = self.ledger.funding_params_of(80)
            params['options']['add_inputs'] = True
            self.assertEqual(self.ledger.attempt_of(80)['body']['input_hash'],
                             digest(derive.canon(self.ledger.funding_params_of(80))))
            alias = self.ledger.disposition_of(S4_D_ALIAS)
            self.assertEqual((alias['state'], alias['alias_of'], alias['ref']), ('ALIASED', 802, 848))
            self.assertEqual(self.ledger.raw_error_of(852)['code'], -4)
            self.assertEqual(self.ledger.record_of(FIRST_D), derive.record(self.ledger, FIRST_D))
            self.assertEqual(len(self.ledger.live_snapshot()['accepts']), 11)
            self.assertEqual(self.ledger.comparisons(), self.ledger.live_snapshot()['comparisons'])

    def test_unknown_wrong_kind_and_pending(self):
        self.to_seq(50)
        self.assertIsNone(self.ledger.registry_of('unknown'))
        self.assertEqual(self.ledger.gate_state('unknown'), dict(state='INACTIVE', generation=None))
        self.assertEqual(self.ledger.read_status_of(10),
                         dict(state='OK', projection_ok=True, error=None))
        for seq in (True, None, [], 5000):
            for query in (self.ledger.attempt_of, self.ledger.read_status_of, self.ledger.raw_error_of,
                          self.ledger.observation_of, self.ledger.eligibility_of, self.ledger.funding_params_of):
                self.assertIsNone(query(seq))
        seq = self.ledger.begin_funding(FIRST_D)
        self.assertEqual(self.ledger.attempt_of(seq)['type'], 'INTENT')
        self.assertIsNone(self.ledger.disposition_of(FIRST_D))
        with self.assertRaisesRegex(Refused, '^RECORD_MISSING$'):
            self.ledger.record_of(FIRST_D)
        self.assertIsNone(self.ledger.raw_error_of(seq))
        self.assertIsNone(self.ledger.read_status_of(seq))
        self.assertIsNone(self.ledger.funding_params_of(10))

    def test_gate_invalidation_even_when_stop_unwritten(self):
        self.to_seq(50)
        original = self.ledger._append

        def fail_stop(fields, **kwargs):
            if fields['type'] == 'STOP':
                raise Refused('JOURNAL_FAILURE')
            return original(fields, **kwargs)

        with patch.object(self.ledger, '_append', side_effect=fail_stop):
            self.ledger._stop('CLOCK_FAILURE')
        snap = self.ledger.live_snapshot()
        self.assertEqual(snap['state'], 'STOPPED')
        self.assertEqual(snap['stop_reason'], 'CLOCK_FAILURE')
        self.assertIsNone(snap['stop'])
        self.assertTrue(snap['stop_unwritten'])
        self.assertEqual(snap['owed_stop'], ['CLOCK_FAILURE'])
        self.assertEqual(snap['after_stop_dispatch'], 'unknown')
        self.assertEqual(snap['gates'], [['S1-c10', 1, 'INVALIDATED']])
        self.assertEqual(self.ledger.gate_state('S1-c10'), dict(state='INVALIDATED', generation=1))

    def test_queries_wait_for_writer_and_see_consistent_snapshot(self):
        self.to_seq(50)
        seq = self.ledger.begin_funding(FIRST_D)
        blocked, release, reading = Event(), Event(), Event()
        original = self.ledger._append

        def held(fields, *args, **kwargs):
            blocked.set()
            self.assertTrue(release.wait(5))
            return original(fields, *args, **kwargs)

        def query():
            reading.set()
            return self.ledger.live_snapshot(), self.ledger.disposition_of(FIRST_D)

        with patch.object(self.ledger, '_append', side_effect=held), ThreadPoolExecutor(2) as pool:
            writer = pool.submit(self.ledger.complete, seq, payload=self.transport.fixture_payload(seq))
            try:
                self.assertTrue(blocked.wait(5))
                reader = pool.submit(query)
                self.assertTrue(reading.wait(5))
                self.assertFalse(reader.done())
            finally:
                release.set()
            self.assertEqual(writer.result(5), 51)
            snap, disposition = reader.result(5)
        self.assertEqual(snap['fundings'][0][:3], [50, FIRST_D, 'PROPOSAL'])
        self.assertEqual(disposition['ref'], 51)
