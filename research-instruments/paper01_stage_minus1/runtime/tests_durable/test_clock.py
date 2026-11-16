"""C5: all pinned boundaries and completion/closure behavior through the API."""
import copy
import tempfile
import unittest
from pathlib import Path
from paper01_durable import Refused, recover
from paper01_durable.clock import ClockGuard
from tests_durable.helpers import fixture
from tests_durable.test_store import fresh


class ClockTests(unittest.TestCase):
    def test_clock_vectors(self):
        values = fixture('clock')
        count = 0
        for row in values['cases']:
            with self.subTest(id=row['id']):
                record = copy.deepcopy(fixture('e2e')['open_record'])
                for key in ('anchor', 'tolerance_ns', 'reserve_ns'):
                    record[key] = values['base'][key]
                guard = ClockGuard(record, lambda: tuple(row['reading'][k] for k in ('wall_ns', 'mono_ns')))
                guard.previous = tuple(values['base']['previous'][k] for k in ('wall_ns', 'mono_ns'))
                reading = guard.read()
                reason = guard.check(reading, row['op'], row['tip_time'])
                expected = row['expect']
                if expected.startswith('recorded'):
                    expected = expected.split(', then ')[1] if ', then ' in expected else None
                elif expected == 'admitted':
                    expected = None
                self.assertEqual(reason, expected)
                if row['op'] == 'complete':
                    with tempfile.TemporaryDirectory(prefix='durable-') as d:
                        store, clock = fresh(Path(d))
                        try:
                            if row['tip_time'] is not None:
                                content = {'registry': fixture('e2e')['registries']['S1-c10'], 'tip_time': row['tip_time']}
                                store.seal('context_registry', 'S1-c10', content)
                                attempt = store.begin_read('S1-c10', None, 'listunspent', '1'*64)
                            else:
                                attempt = store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                            store.guard = guard
                            seq = store.complete(attempt, 'OK', b'answer')
                            self.assertEqual(store.outcomes[attempt]['seq'], seq)
                            self.assertEqual(store.outcomes[attempt]['wall_ns'], reading[0])
                            self.assertEqual(store.outcomes[attempt]['mono_ns'], reading[1])
                            self.assertEqual(store.stop_reason, expected)
                            if expected:
                                self.assertEqual([b['type'] for b in store.frames[-2:]], ['OUTCOME', 'STOP'])
                        finally:
                            store.release()
                if row['op'] == 'close':
                    with tempfile.TemporaryDirectory(prefix='durable-') as d:
                        store, clock = fresh(Path(d))
                        try:
                            store.guard = guard
                            if expected:
                                with self.assertRaises(Refused) as caught:
                                    store.close()
                                self.assertEqual(caught.exception.code, expected)
                            else:
                                store.close()
                                self.assertEqual(store.state, 'CLOSED')
                        finally:
                            store.release()
            count += 1
        self.assertEqual(count, len(values['cases']))

    def test_stop_from_clock(self):
        for reason in ('CLOCK_FAILURE', 'TIP_AGE', 'DEADLINE_EXHAUSTED'):
            with self.subTest(reason=reason), tempfile.TemporaryDirectory(prefix='durable-') as d:
                store, clock = fresh(Path(d))
                try:
                    e = fixture('e2e')
                    context = 'preparation'
                    if reason == 'TIP_AGE':
                        context = 'S1-c10'
                        store.seal('context_registry', context, {'registry': e['registries'][context], 'tip_time': e['open_record']['anchor']['wall_ns']//1000000000-86400})
                    a = e['open_record']['anchor']
                    shift = 3600000000001 if reason == 'DEADLINE_EXHAUSTED' else 10000000000
                    clock.fixed = (a['wall_ns']+shift, a['mono_ns']+shift)
                    if reason == 'CLOCK_FAILURE':
                        clock.fixed = (a['wall_ns']-1, a['mono_ns'])
                    with self.assertRaises(Refused) as caught:
                        store.begin_read(context, None, 'decodepsbt', '1'*64)
                    self.assertEqual(caught.exception.code, reason)
                    self.assertEqual(store.frames[-1]['type'], 'STOP')
                    self.assertFalse(store.intents)
                finally:
                    store.release()
                self.assertEqual(recover(d)['status'], 'RECOVERED')
