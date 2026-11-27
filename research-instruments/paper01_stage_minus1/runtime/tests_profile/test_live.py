"""Admission controls, capacity arithmetic, and explicitly labelled fault injection."""
import ast
import copy
import json
import tempfile
import unittest
from pathlib import Path
from paper01_durable import Ledger, Refused, recover
from paper01_durable import derive
from paper01_durable.common import decode, digest, code_digest
from paper01_durable.journal import SIZES, MAX_FRAME
from paper01_durable.store import LIMIT
from tests_profile.helpers import (fixture, HISTORIES, fresh, steps_for, drive, call, arguments,
    Clock, store_data, expected_live, frame_bytes)
from tests_durable.test_store import RecordingFS


def next_call(store, clock, spec, payloads):
    clock.fixed = tuple(v + 100000000 for v in clock.fixed)
    return call(store, clock, spec, payloads)


def prepare(test, root, row):
    h = HISTORIES.get(row.get('history'), HISTORIES['P2'])
    store, clock, payloads = fresh(root, h, profiled='unprofiled' not in row.get('history', ''))
    steps = steps_for(h)
    if row.get('after_step') is not None:
        index = next(n for n, step in enumerate(steps) if step['id'] == row['after_step'])
        drive(test, store, clock, payloads, steps[:index + 1])
    for step in row.get('setup', []):
        next_call(store, clock, dict(step, expect={}), payloads)
    return store, clock, payloads


class LiveTests(unittest.TestCase):
    def test_live_refusals_and_controls(self):
        rows = fixture('live')['rows']
        processed = 0
        for row in rows:
            with self.subTest(id=row['id']), tempfile.TemporaryDirectory(prefix='profile-') as d:
                store, clock, payloads = prepare(self, Path(d), row)
                try:
                    before = (copy.deepcopy(store.frames), copy.deepcopy(store.holds), store.committed,
                        {str(p.relative_to(d)): p.read_bytes() for p in Path(d).rglob('*') if p.is_file()})
                    with self.assertRaises(Refused) as caught:
                        next_call(store, clock, row['call'], payloads)
                    self.assertEqual(caught.exception.code, row['expect']['refused'])
                    after = (store.frames, store.holds, store.committed,
                        {str(p.relative_to(d)): p.read_bytes() for p in Path(d).rglob('*') if p.is_file()})
                    self.assertTrue(before == after, 'refusal wrote or charged')
                finally:
                    store.release()
            with self.subTest(id=row['id'], control=True), tempfile.TemporaryDirectory(prefix='profile-') as d:
                control = row['control_call']
                if control is None:
                    target = next(step for step in steps_for(HISTORIES['P2']) if step['id'] == row['control_step'])
                    index = steps_for(HISTORIES['P2']).index(target)
                    spec = dict(history='P2', after_step=None if index == 0 else steps_for(HISTORIES['P2'])[index - 1]['id'], setup=[])
                else:
                    spec, target = control, control['call']
                store, clock, payloads = prepare(self, Path(d), spec)
                try:
                    before = len(store.frames)
                    result = next_call(store, clock, dict(target, expect={}), payloads)
                    if control is not None:
                        if 'returns' in control['expect']:
                            self.assertEqual(result, control['expect']['returns'])
                        types = control['expect'].get('frame_types', control['expect'].get('written'))
                        self.assertEqual([b['type'] for b in store.frames[before:]], types)
                    else:
                        expected_types = [r['body']['type'] for r in store_data(HISTORIES['P2']['store'])[0] if r['body']['seq'] in target['frames']]
                        self.assertEqual([b['type'] for b in store.frames[before:]], expected_types)
                finally:
                    store.release()
            processed += 1
        self.assertEqual(processed, len(rows))

    def test_capacity(self):
        data = fixture('capacity')
        h = HISTORIES['P2']
        with tempfile.TemporaryDirectory(prefix='profile-') as d:
            store, _, _ = fresh(Path(d), h)
            try:
                self.assertEqual(store.block_size, data['block_size'])
                self.assertEqual(store.bound(262144), data['bound_262144'])
                self.assertEqual(store.reservation(262144), data['funding_hold_budget'])
                self.assertEqual(2 * store.reservation(262144), data['two_funding_holds'])
                self.assertEqual(store.reservation(data['attestation_max']), data['attestation_reservation'])
                self.assertEqual(store.reservation(data['attestation_max']), data['evidence_reservation'])
                self.assertEqual(LIMIT, data['budget_limit'])
                self.assertEqual(MAX_FRAME, data['max_frame'])
                self.assertEqual(2 * MAX_FRAME, data['eligibility_room_two_frames'])
            finally:
                store.release()
        processed = 0
        for row in data['admission']:
            with self.subTest(section='admission', id=processed), tempfile.TemporaryDirectory(prefix='profile-') as d:
                store, _, _ = fresh(Path(d), h)
                try:
                    store.committed = row['committed']
                    store.holds[-1] = [row['held'], 0]
                    self.assertEqual(row['committed'] + row['held'] + row['reservation'], row['total'])
                    if row['expect'] == 'admitted':
                        store._budget(row['reservation'])
                    else:
                        with self.assertRaises(Refused) as caught:
                            store._budget(row['reservation'])
                        self.assertEqual(caught.exception.code, 'BUDGET_REFUSAL')
                finally:
                    store.release()
            processed += 1
        self.assertEqual(processed, len(data['admission']))
        processed = 0
        for row in data['room']:
            with self.subTest(section='room', id=processed), tempfile.TemporaryDirectory(prefix='profile-') as d:
                store, _, _ = fresh(Path(d), h)
                try:
                    store.ends['dispatch.log'] = SIZES['dispatch.log'] - row['free_room']
                    if row['expect'] == 'admitted':
                        store._room(row['need'])
                    else:
                        with self.assertRaises(Refused) as caught:
                            store._room(row['need'])
                        self.assertEqual(caught.exception.code, 'RESERVATION_EXHAUSTED')
                        self.assertEqual(store.frames[-1]['type'], 'STOP')
                finally:
                    store.release()
            processed += 1
        self.assertEqual(processed, len(data['room']))

    def test_fault_injection_fi1_fi2_fi3(self):
        rows = fixture('live')['injections']
        processed = 0
        for row in rows:
            with self.subTest(id=row['id']), tempfile.TemporaryDirectory(prefix='profile-') as d:
                seq = row['expect_frames'][0]['seq']
                all_steps = steps_for(HISTORIES['P2'])
                target = next(step for step in all_steps if seq in step['frames'])
                prefix = all_steps[:all_steps.index(target)]
                store, clock, payloads = fresh(Path(d), HISTORIES['P2'])
                comparison, validate_funded = derive.comparison, derive.validate_funded
                try:
                    drive(self, store, clock, payloads, prefix)
                    before = len(store.frames)
                    if row['id'] in ('FI1', 'FI2'):
                        def forced(*args):
                            return 'structural', [['outputs', 'structural']]
                        derive.comparison = forced
                    else:
                        def extra(request, registry, count, normalized, fee, change):
                            return validate_funded(request, registry, count + 1, normalized, fee, change)
                        derive.validate_funded = extra
                    value = call(store, clock, target, payloads)
                    actual = copy.deepcopy(store.frames[before:])
                    expected = copy.deepcopy(row['expect_frames'])
                    for b in expected:
                        if b['type'] == 'STOP':
                            b['last_dispatch_hash'] = actual[-1]['last_dispatch_hash']
                    self.assertTrue(actual == expected, 'injected frames differ')
                    # All other bytes, including the STOP chain, follow the fixed host mapping.
                    rows_before, _ = store_data(HISTORIES['P2']['store'])
                    mapped, journals = expected_live(Path(d), rows_before[:seq] + [dict(file='failure.reserve' if b['type'] == 'STOP' else 'dispatch.log', body=b) for b in row['expect_frames']], store.frames[0])
                    for name, raw in journals.items():
                        self.assertEqual((Path(d) / 'journal' / name).read_bytes(), raw + bytes(SIZES[name] - len(raw)))
                finally:
                    store.release()
                    derive.comparison, derive.validate_funded = comparison, validate_funded
            if row['cut'] is not None:
                with self.subTest(id=row['id'], cut=True), tempfile.TemporaryDirectory(prefix='profile-') as d:
                    from tests_profile.helpers import materialize
                    desc = copy.deepcopy(HISTORIES['P2']['store'])
                    desc['then'] = desc['then'][:row['cut']['keep_frames']]
                    materialize(Path(d), desc)
                    try:
                        derive.comparison = lambda *args: ('structural', [['outputs', 'structural']]) if args[1] == 799 else comparison(*args)
                        report = recover(d)
                        self.assertEqual(report['result']['owed_stop'], row['cut']['expect_owed_stop'])
                        self.assertEqual(report['result']['comparisons'][-1][:3], row['cut']['expect_comparison'])
                    finally:
                        derive.comparison = comparison
            processed += 1
        self.assertEqual(processed, len(rows))

    def test_da9_numeric_refusals(self):
        template = next(s['args']['template'] for s in steps_for(HISTORIES['P2']) if s['op'] == 'begin_funding' and s['args']['template']['submitted_set'] == 'X_D')
        for profiled in (False, True):
            with self.subTest(profiled=profiled), tempfile.TemporaryDirectory(prefix='profile-') as d:
                store, clock, payloads = fresh(Path(d), HISTORIES['P2'], profiled=profiled)
                try:
                    for malformed in (True, 1.0, -1):
                        calls = [('complete', dict(attempt=malformed), 'COMPLETED'),
                            ('record_accept', dict(key=template, triple=[], outcome=malformed, psbt_hash=None, observed_digest=None, generation=1), 'ACCEPT'),
                            ('begin_funding', dict(template=template, d_outcome_seq=malformed), 'BINDING'),
                            ('begin_signing_call', dict(attempt=malformed, index=1, method='walletprocesspsbt', input_hash=None), 'CONSUMED'),
                            ('begin_signing_call', dict(attempt=1, index=malformed, method='walletprocesspsbt', input_hash=None), 'CONSUMED')]
                        for op, args, code in calls:
                            with self.subTest(value=malformed, operation=op):
                                before = (copy.deepcopy(store.frames), copy.deepcopy(store.holds), store.committed)
                                with self.assertRaises(Refused) as caught:
                                    getattr(store, op)(**args)
                                self.assertEqual(caught.exception.code, code)
                                self.assertEqual((store.frames, store.holds, store.committed), before)
                finally:
                    store.release()

    def test_read_error_state(self):
        # Scripted premise: every non-null error value is ERROR, even false or zero.
        with tempfile.TemporaryDirectory(prefix='profile-') as d:
            store, clock, payloads = prepare(self, Path(d), dict(history='P2', after_step='S0009'))
            expected = []
            try:
                read = next(step for step in steps_for(HISTORIES['P2']) if step['id'] == 'S0010')
                for error in (0, False, {}, {'code': -4, 'message': 'scripted read error'}, None):
                    with self.subTest(error=error):
                        seq = next_call(store, clock, dict(op=read['op'], args=read['args']), payloads)
                        raw = json.dumps(dict(jsonrpc='2.0', id=seq, error=error, result=None)).encode('ascii')
                        next_call(store, clock, dict(op='complete', args=dict(attempt=seq, payload=raw)), payloads)
                        state = 'OK' if error is None else 'ERROR'
                        body = store.outcome_of(seq)
                        self.assertEqual(body['state'], state)
                        self.assertEqual(body['reason'], None if error is None else 'rpc_error')
                        body['state'] = 'UNRESOLVED'
                        self.assertEqual(store.outcome_of(seq)['state'], state)
                        expected.append([seq, 'read', state])
            finally:
                store.release()
            self.assertEqual(recover(d)['result']['attempts'], expected)
