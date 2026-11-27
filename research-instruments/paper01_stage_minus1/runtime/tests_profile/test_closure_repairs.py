"""Regression tests for R1b-2a1 independent result review (Pair 321) closure repairs."""
import copy
import tempfile
import unittest
from pathlib import Path
from paper01_durable import Refused, recover, derive
from paper01_durable.common import enc, ATTESTATION_TAG
from .helpers import HISTORIES, fresh, steps_for, drive, arguments


class TestR1b2a1ClosureRepairs(unittest.TestCase):
    def test_gettxout_missing_result_fails_projection(self):
        raw = b'{"jsonrpc":"2.0","id":1,"error":null}'
        with self.assertRaises(Refused) as ctx:
            derive.projection('gettxout', raw, 1)
        self.assertEqual(ctx.exception.code, 'PROJECTION')
        # Control: explicit null result still returns None (spent/absent coin)
        self.assertIsNone(derive.projection('gettxout', b'{"jsonrpc":"2.0","id":1,"result":null,"error":null}', 1))

    def test_record_terminal_malformed_key_and_incomplete_d_outcome_seq(self):
        h = HISTORIES['V-XD-INCOMPLETE']
        steps = steps_for(h)
        term_idx = next(i for i, s in enumerate(steps) if s['op'] == 'record_terminal')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            root.chmod(0o700)
            store, clock, payloads = fresh(root, h)
            drive(self, store, clock, payloads, steps[:term_idx])
            for bad_key in ({}, {'state': 1, 'setting': 2}):
                with self.assertRaises(Refused) as ctx:
                    store.record_terminal(bad_key, 'INCOMPLETE', 'd_without_proposal')
                self.assertEqual(ctx.exception.code, 'CATALOGUE')
            term_step = steps[term_idx]
            xd_key = arguments(term_step['args'], payloads)['key']
            for bad_seq in (True, False, 1.5, -1, 10, 'bogus'):
                with self.assertRaises(Refused) as ctx:
                    store.record_terminal(xd_key, 'INCOMPLETE', 'd_without_proposal', d_outcome_seq=bad_seq)
                self.assertEqual(ctx.exception.code, 'BINDING')
            # Control: None d_outcome_seq succeeds and replays cleanly
            seq = store.record_terminal(xd_key, 'INCOMPLETE', 'd_without_proposal', d_outcome_seq=None)
            self.assertEqual(seq, term_step['expect']['returns'])
            for fd in reversed(list(store.fds.values())):
                store.fs.close(fd)
            self.assertEqual(recover(str(root))['status'], 'RECOVERED')

    def test_gate_restore_missing_tip_subfields_refuses(self):
        h = HISTORIES['P2']
        steps = steps_for(h)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            root.chmod(0o700)
            store, clock, payloads = fresh(root, h)
            seal_args = arguments(steps[0]['args'], payloads)
            bad_content = copy.deepcopy(seal_args['content'])
            bad_content['registry']['tip'] = {}
            store.seal(seal_args['kind'], seal_args['key'], bad_content)
            att = enc(ATTESTATION_TAG, {'context': seal_args['key']})
            with self.assertRaises(Refused) as ctx:
                store.gate_restore(seal_args['key'], att)
            self.assertEqual(ctx.exception.code, 'MISSING_ASSUMPTION')
            for fd in reversed(list(store.fds.values())):
                store.fs.close(fd)

    def test_reads_non_increasing_order_allowed_for_eligibility(self):
        h = HISTORIES['P2']
        steps = steps_for(h)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            root.chmod(0o700)
            store, clock, payloads = fresh(root, h)
            target_idx = next(i for i, s in enumerate(steps) if s['op'] == 'check_eligibility' and len(s['args']['reads']) >= 2)
            elig_step = steps[target_idx]
            read_seqs = set(elig_step['args']['reads'])
            first_read_idx = next(i for i, s in enumerate(steps) if s['op'] == 'begin_read' and s['expect'].get('returns') in read_seqs)
            drive(self, store, clock, payloads, steps[:first_read_idx])
            pairs = []
            for s in steps[first_read_idx:target_idx]:
                if s['op'] == 'begin_read' and s['expect'].get('returns') in read_seqs:
                    orig_seq = s['expect']['returns']
                    comp = next(c for c in steps[first_read_idx:target_idx] if c['op'] == 'complete' and c['args']['attempt'] == orig_seq)
                    pairs.append((orig_seq, s, comp))
            new_seqs = {}
            fwd_clocks = [(b['clock'], c['clock']) for _, b, c in pairs]
            for (orig_seq, b_step, c_step), (b_clk, c_clk) in zip(reversed(pairs), fwd_clocks):
                clock.fixed = b_clk
                seq = store.begin_read(**arguments(b_step['args'], payloads))
                clock.fixed = c_clk
                c_args = arguments(c_step['args'], payloads)
                c_args['attempt'] = seq
                if isinstance(c_args.get('payload'), bytes):
                    c_args['payload'] = c_args['payload'].replace(f'"id":{orig_seq}'.encode('ascii'), f'"id":{seq}'.encode('ascii'))
                store.complete(**c_args)
                new_seqs[orig_seq] = seq
            canonical_reads = [new_seqs[old] for old in elig_step['args']['reads']]
            self.assertNotEqual(canonical_reads, sorted(canonical_reads))
            clock.fixed = elig_step['clock']
            e_args = arguments(elig_step['args'], payloads)
            e_args['reads'] = canonical_reads
            elig_seq = store.check_eligibility(**e_args)
            self.assertIsInstance(elig_seq, int)
            for fd in reversed(list(store.fds.values())):
                store.fs.close(fd)
            self.assertEqual(recover(str(root))['status'], 'RECOVERED')

    def test_outcome_of_integer_only_and_locked_and_record_tuple_key(self):
        h = HISTORIES['P2']
        steps = steps_for(h)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            root.chmod(0o700)
            store, clock, payloads = fresh(root, h)
            drive(self, store, clock, payloads, steps)
            first_attempt = min(store.outcomes)
            self.assertIsNotNone(store.outcome_of(first_attempt))
            self.assertIsNone(store.outcome_of(float(first_attempt)))
            self.assertIsNone(store.outcome_of(True))
            self.assertIsNone(store.outcome_of({}))
            self.assertEqual(store.unreferenced_reads(), [])
            exact_key = next(k for k, ref, term in store.keys.values() if not term and k['mode'] == 'exact' and isinstance(k['submitted_set'], list))
            tuple_key = dict(exact_key, submitted_set=tuple(exact_key['submitted_set']))
            self.assertEqual(derive.record(store, exact_key), derive.record(store, tuple_key))
            for fd in reversed(list(store.fds.values())):
                store.fs.close(fd)


if __name__ == '__main__':
    unittest.main()
