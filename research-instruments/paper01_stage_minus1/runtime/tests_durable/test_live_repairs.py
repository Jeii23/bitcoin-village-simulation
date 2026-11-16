"""F1, F5--F7: mutable inputs, refusal observations and X_D completion."""
import copy
import tempfile
import unittest
from pathlib import Path
from paper01_durable import Refused, recover
from tests_durable.helpers import fixture, replay_to, tree_bytes, arguments
from tests_durable.test_store import fresh


class LiveRepairTests(unittest.TestCase):
    def refused(self, code, call):
        with self.assertRaises(Refused) as caught:
            call()
        self.assertEqual(caught.exception.code, code)

    def test_owned_inputs(self):
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            root = Path(d)
            store, clock, dispatcher = replay_to(root, 'E016')
            try:
                step = next(s for s in fixture('e2e')['steps'] if s['id'] == 'E017')
                args = arguments(step['args'])
                selected = args['selected_set']
                original = list(selected)
                outcome = store.complete(**args)
                selected[:] = ['not-in-registry']
                self.assertEqual(store.outcomes[17]['selected_set'], original)
                xd = dict(store.intents[17]['key'], mode='exact', submitted_set='X_D')
                seq = store.begin_funding(xd, outcome)
                self.assertEqual(store.intents[seq]['bound_set'], original)
                expected = copy.deepcopy(store.intents[seq])
            finally:
                store.release()
            report = recover(d)
            self.assertEqual(report['status'], 'RECOVERED')
            self.assertIn([expected['key'], 'DERIVED_UNRESOLVED', seq], report['result']['keys'])
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            store, clock, dispatcher = replay_to(Path(d), 'E024')
            try:
                e = fixture('e2e')
                step = next(s for s in e['steps'] if s['op'] == 'record_accept')
                args = arguments(step['args'])
                saved = copy.deepcopy(args)
                store.record_accept(**args)
                args['key']['state'] = 'S4'
                args['triple'][:] = ['changed']
                slot = 'S1-c1 D no-change'
                store.seal('validation_registry', slot,
                    {'registry': e['registries']['validation:'+slot], 'tip_time': e['tip_time']})
                seq = store.begin_signing(slot, saved['psbt_hash'])
                self.assertEqual(next(iter(store.accepts.values()))['key'], saved['key'])
            finally:
                store.release()
            report = recover(d)
            self.assertEqual(report['status'], 'RECOVERED')
            self.assertIn([slot, 'INCOMPLETE', seq], report['result']['slots'])

    def test_admission_preflight(self):
        for defect in ('preparation_slot', 'quote_slot', 'reference', 'frame'):
            with self.subTest(defect=defect), tempfile.TemporaryDirectory(prefix='durable-') as d:
                root = Path(d)
                store, clock, dispatcher = replay_to(root, 'E016')
                try:
                    key = copy.deepcopy(store.intents[17]['key'])
                    before = tree_bytes(root)
                    charged, holds, seq = store.committed, copy.deepcopy(store.holds), store.seq
                    if defect.endswith('slot'):
                        context = 'preparation' if defect.startswith('preparation') else 'S1-c10'
                        self.refused('SEAL_MISSING', lambda: store.begin_read(context, 'preparation', 'decodepsbt', '1'*64))
                    elif defect == 'reference':
                        # A different, unconsumed automatic key with its context seal.
                        key.update(setting='c1')
                        e = fixture('e2e')
                        store.seal('context_registry', 'S1-c1', {'registry': e['registries']['S1-c1'], 'tip_time': e['tip_time']})
                        before = tree_bytes(root)
                        charged, holds, seq = store.committed, copy.deepcopy(store.holds), store.seq
                        self.refused('BINDING', lambda: store.begin_funding(key, 18))
                    else:
                        self.refused('FRAME_SIZE', lambda: store.complete(17, 'PROPOSAL', b'x', 'a'*64, ['x'*65536]))
                    self.assertEqual(tree_bytes(root), before)
                    self.assertEqual((store.committed, store.holds, store.seq), (charged, holds, seq))
                    if defect.endswith('slot'):
                        store.begin_read(context, None, 'decodepsbt', '1'*64)
                    elif defect == 'reference':
                        store.begin_funding(key, None)
                    else:
                        store.complete(17, 'PROPOSAL', b'x', 'a'*64, ['u2'])
                finally:
                    store.release()

    def test_xd_without_proposal(self):
        e = fixture('e2e')
        key = dict(state='S1', setting='c10', intent='I1', mode='automatic', submitted_set=None)
        xd = dict(key, mode='exact', submitted_set='X_D')
        for ending in ('INELIGIBLE', 'UNRESOLVED_VALIDATION', 'INVALID', 'FAILURE', 'UNRESOLVED'):
            with self.subTest(ending=ending), tempfile.TemporaryDirectory(prefix='durable-') as d:
                store, clock = fresh(Path(d))
                try:
                    store.seal('context_registry', 'S1-c10', {'registry': e['registries']['S1-c10'], 'tip_time': e['tip_time']})
                    call = lambda k=xd: store.record_terminal(k, 'INCOMPLETE', 'd_without_proposal')
                    before = tree_bytes(Path(d))
                    self.refused('BINDING', call)  # absent D
                    self.assertEqual(tree_bytes(Path(d)), before)
                    if ending in ('INELIGIBLE', 'UNRESOLVED_VALIDATION'):
                        if ending == 'INELIGIBLE':
                            source = next(r['call']['args'] for r in fixture('admission')['rows']
                                if r['call']['op'] == 'record_terminal' and r['call']['args'].get('key') == key
                                and r['call']['args']['state'] == ending)
                            reason = source['reason']
                        else:
                            reason = 'observation'
                        store.record_terminal(key, ending, reason)
                    else:
                        attempt = store.begin_funding(key)
                        self.refused('BINDING', call)  # in-flight D
                        reason = {'INVALID': 'proposal_invalid', 'FAILURE': 'rpc_error', 'UNRESOLVED': 'transport_unknown'}[ending]
                        store.complete(attempt, ending, reason=reason)
                    # Wrong context / intent: no corresponding terminated D.
                    for wrong in (dict(xd, setting='c1'), dict(xd, state='S3', intent='I3-at')):
                        context = wrong['state']+'-'+wrong['setting']
                        store.seal('context_registry', context, {'registry': e['registries'][context], 'tip_time': e['tip_time']})
                        before = tree_bytes(Path(d))
                        self.refused('BINDING', lambda: call(wrong))
                        self.assertEqual(tree_bytes(Path(d)), before)
                    counter, charged = store.counters['funding'], store.committed
                    seq = call()
                    self.assertEqual(store.counters['funding'], counter)
                    self.assertEqual(store.committed, charged)
                    b = store.frames[-1]
                    self.assertEqual((b['triple'], b['bound_set'], b['state']), (None, None, 'INCOMPLETE'))
                    before = tree_bytes(Path(d))
                    self.refused('CONSUMED', call)
                    self.assertEqual(tree_bytes(Path(d)), before)
                finally:
                    store.release()
                report = recover(d)
                self.assertEqual(report['status'], 'RECOVERED')
                self.assertIn([xd, 'INCOMPLETE', None], report['result']['keys'])
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            store, clock, dispatcher = replay_to(Path(d), 'E017')  # D ended PROPOSAL
            try:
                self.refused('BINDING', lambda: store.record_terminal(xd, 'INCOMPLETE', 'd_without_proposal'))
                store.begin_funding(xd, 18)  # positive binding control
            finally:
                store.release()

    def test_final_state_and_refusal_clock(self):
        for final in ('CLOSED', 'RECOVERED'):
            with self.subTest(final=final), tempfile.TemporaryDirectory(prefix='durable-') as d:
                root = Path(d)
                store, clock = fresh(root)
                try:
                    if final == 'CLOSED': store.close()
                    else: store.state = final  # final-state API guard injection
                    before = tree_bytes(root)
                    previous = store.guard.previous
                    clock.fixed = ('malformed', None)
                    for call in (lambda: store.close(), lambda: store.seal('preparation_psbt', 'preparation', {}),
                                 lambda: store.begin_read('preparation', None, 'decodepsbt', '1'*64),
                                 lambda: store.complete(1, 'OK'), lambda: store.write_sanitized(b'x')):
                        self.refused('STORE_STATE', call)
                    self.assertEqual(store.state, final)
                    self.assertEqual(store.guard.previous, previous)
                    self.assertEqual(tree_bytes(root), before)
                finally:
                    store.release()
        for backwards in (False, True):
            with self.subTest(backwards=backwards), tempfile.TemporaryDirectory(prefix='durable-') as d:
                store, clock = fresh(Path(d))
                try:
                    a = fixture('e2e')['open_record']['anchor']
                    clock.fixed = (a['wall_ns']+20, a['mono_ns']+20)
                    self.refused('METHOD_CLASS', lambda: store.begin_read('preparation', None, 'walletprocesspsbt', '1'*64))
                    self.assertEqual(store.state, 'OPEN')
                    clock.fixed = (a['wall_ns']+(19 if backwards else 20), a['mono_ns']+20)
                    call = lambda: store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                    if backwards: self.refused('CLOCK_FAILURE', call)
                    else: call()
                finally:
                    store.release()

    def test_refused_lower_clock_baseline(self):
        # G1: a semantically refused regression cannot erase a retained high reading.
        for last in (60, 120):
            with self.subTest(last=last), tempfile.TemporaryDirectory(prefix='durable-') as d:
                root = Path(d)
                store, clock = fresh(root)
                anchor = fixture('e2e')['open_record']['anchor']
                def reading(offset):
                    clock.fixed = (anchor['wall_ns']+offset, anchor['mono_ns']+offset)
                try:
                    reading(100)
                    attempt = store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                    reading(110)
                    store.complete(attempt, 'OK', b'answer')
                    before = tree_bytes(root)
                    charged, holds, seq = store.committed, copy.deepcopy(store.holds), store.seq
                    reading(50)
                    self.refused('METHOD_CLASS', lambda: store.begin_read(
                        'preparation', None, 'walletprocesspsbt', '1'*64))
                    self.assertEqual(tree_bytes(root), before)
                    self.assertEqual((store.committed, store.holds, store.seq), (charged, holds, seq))
                    reading(last)
                    call = lambda: store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                    if last == 60:
                        self.refused('CLOCK_FAILURE', call)
                        self.assertEqual(store.state, 'STOPPED')
                        self.assertEqual(store.frames[-1]['type'], 'STOP')
                        self.assertEqual(store.frames[-1]['reason'], 'CLOCK_FAILURE')
                        self.assertEqual(len(store.intents), 1)
                        self.assertEqual(store.guard.previous,
                            (anchor['wall_ns']+110, anchor['mono_ns']+110))
                    else:
                        second = call()
                        self.assertEqual(store.state, 'OPEN')
                        reading(130)
                        store.complete(second, 'OK')
                    expected = [[s, 'read', 'OK'] for s in store.intents]
                finally:
                    store.release()
                report = recover(d)
                self.assertEqual(report['status'], 'RECOVERED')
                self.assertEqual(report['result']['attempts'], expected)

    def test_sanitized_payload_types(self):
        # G6: the reading is observed even when the payload form is refused.
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            root = Path(d)
            store, clock = fresh(root)
            try:
                for payload in ('text', None):
                    with self.subTest(payload=payload):
                        before = tree_bytes(root)
                        accounting = (store.committed, copy.deepcopy(store.holds), store.seq)
                        readings = clock.k
                        self.refused('PAYLOAD_FORM', lambda: store.write_sanitized(payload))
                        self.assertEqual(clock.k, readings+1)
                        a = fixture('e2e')['open_record']['anchor']
                        self.assertEqual(store.guard.previous,
                            (a['wall_ns']+clock.k*1000000000, a['mono_ns']+clock.k*1000000000))
                        self.assertEqual(tree_bytes(root), before)
                        self.assertEqual((store.committed, store.holds, store.seq), accounting)
                        self.assertEqual(store.state, 'OPEN')
                seq = store.write_sanitized(b'text')
                self.assertEqual(store.frames[-1]['type'], 'WRITE')
                self.assertEqual((root/('sanitized/s-%d.json' % seq)).read_bytes(), b'text')
            finally:
                store.release()
            self.assertEqual(recover(d)['status'], 'RECOVERED')
