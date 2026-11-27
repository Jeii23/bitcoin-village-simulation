"""Live signing chains, outcome obligations and journal forgery checks."""
from unittest.mock import patch

from paper01_durable.common import PROFILE
from paper01_durable.derive_signing import BOUNDS
from paper01_durable.ledger import CALL_METHODS
from paper01_durable.seals import SLOTS
from . import SigningCase, HASH, rpc


class SigningLifecycle(SigningCase):
    def test_four_slots_close_and_replay(self):
        store, root, _ = self.new_store()
        self.preparation(store)
        self.quote_slots(store)
        for slot in SLOTS:
            if slot != 'preparation':
                self.validation(store, slot)
            attempt, witness, hashes, results = self.signing(store, slot)
            state = store.slot_state(slot)
            self.assertEqual(state['status'], 'SIGNED')
            self.assertEqual(state['attempt'], attempt)
            h = store.signing_handoff(slot)
            expected = h['expected_fee_sats']
            self.assertEqual(state['derived'], dict(txid=witness.txid, wtxid=witness.wtxid,
                size=witness.total_size, weight=BOUNDS[slot][2], vsize=BOUNDS[slot][3],
                fee_sats=expected, realized_rate_num=expected, realized_rate_den=witness.vsize,
                excess_over_1sat_vb=expected-witness.vsize, allowed=True, check_detail=None))
            self.assertEqual([c['output_hash'] for c in state['calls']], hashes[1:3] + [None, None])
            params = [store.signing_params_of(c['intent_seq']) for c in state['calls']]
            self.assertEqual(params, [
                dict(psbt=h['normalized_psbt_b64'], sign=True, sighashtype='ALL', bip32derivs=False, finalize=False),
                dict(psbt=results[0]['psbt'], extract=True),
                dict(hexstring=results[1]['hex'], iswitness=True),
                dict(rawtxs=[results[1]['hex']], maxfeerate='0.00100000'),
            ])
            self.refuses('CONSUMED', store.begin_signing, slot, hashes[0])
            if slot != 'preparation':
                unload = store.begin_mutation('validation', slot, 'unloadwallet', HASH)
                self.complete(store, unload, None)
                store.gate_done(slot, None)
        summary = store.signing_summary()
        self.assertEqual(summary['signing_counter'], 4)
        self.assertEqual(set(summary['slots']), set(SLOTS))
        store.close()
        report = self.recovery(store, root)
        self.assertEqual(report['status'], 'CLOSED')
        self.assertEqual(report['result']['counters']['signing'], 4)

    def test_error_timeout_and_invalid(self):
        cases = [
            (lambda s: rpc(s, error=dict(code=-1, message='private')), 'ERROR', 'call_error', 'PREPARATION_FAILURE', 'rpc_error'),
            (lambda s: None, 'UNRESOLVED', 'call_unresolved', 'PREPARATION_FAILURE', 'transport_unknown'),
            (lambda s: rpc(s, dict(complete=True)), 'INVALID', 'check_failed', 'SIGNING_CHECK_FAILURE', 'result_shape'),
            (lambda s: b' ' * 262145, 'UNRESOLVED', 'call_unresolved', 'PREPARATION_FAILURE', 'transport_unknown'),
        ]
        for payload, state, terminal, reason, detail in cases:
            with self.subTest(state=state, terminal=terminal):
                store, root, _ = self.new_store()
                self.preparation(store)
                attempt, _, hashes, _ = self.signing(store, 'preparation', 0)
                call = store.begin_signing_call(attempt, 1, CALL_METHODS[0], hashes[0])
                self.refuses('OUTCOME_FORM', store.complete, call, 'OK')
                out = store.complete(call, payload=payload(call))
                self.assertEqual(store.outcome_of(call)['state'], state)
                self.assertEqual(store.slot_state('preparation')['terminal']['reason'], terminal)
                report = self.recovery(store, root)
                self.assertEqual(report['status'], 'RECOVERED')
                self.assertEqual(report['result']['stop'], [reason, detail, out])

    def test_validation_transport_failure_and_cap(self):
        store, root, _ = self.new_store()
        self.quote_slots(store, 'S1-c1')
        slot = SLOTS[1]
        self.validation(store, slot)
        hashed = store.signing_handoff(slot)['normalized_psbt_sha256']
        store.counters['signing'] = 4
        self.refuses('CAP_REACHED', store.begin_signing, slot, hashed)
        store.counters['signing'] = 0
        attempt, _, hashes, _ = self.signing(store, slot, 0)
        call = store.begin_signing_call(attempt, 1, CALL_METHODS[0], hashes[0])
        store.complete(call)
        self.assertEqual(store.slot_state(slot)['status'], 'SIGNING_FAILED')
        store.gate_done(slot, None)
        store.close()
        self.assertEqual(self.recovery(store, root)['status'], 'CLOSED')

    def test_incomplete_pre_attempt(self):
        store, _, _ = self.new_store()
        self.assertEqual(store.slot_state('preparation')['status'], 'UNSTARTED')
        store.record_terminal('preparation', 'INCOMPLETE', 'proposal_missing')
        state = store.slot_state('preparation')
        self.assertEqual((state['status'], state['attempt'], state['calls']), ('INCOMPLETE', None, []))
        self.refuses('CONSUMED', store.begin_signing, 'preparation', HASH)

    def test_decoded_metrics_survive_bound_failure(self):
        store, root, _ = self.new_store()
        self.preparation(store)
        attempt, w, hashes, values = self.signing(store, 'preparation', 1)
        call = store.begin_signing_call(attempt, 2, CALL_METHODS[1], hashes[1])
        with patch.dict(BOUNDS, preparation=(1, 23, 3164, 792)):
            self.complete(store, call, values[1])
            measured = store.slot_state('preparation')['derived']
            self.assertEqual((measured['weight'], measured['txid'], measured['check_detail']),
                             (3165, w.txid, 'weight_bound'))
            self.assertEqual(self.recovery(store, root)['status'], 'RECOVERED')

    def test_write_failure_beats_semantic_and_clock_stop(self):
        store, root, clock = self.new_store()
        self.preparation(store)
        attempt, _, hashes, _ = self.signing(store, 'preparation', 0)
        call = store.begin_signing_call(attempt, 1, CALL_METHODS[0], hashes[0])
        clock.fixed = (clock.fixed[0] + 1, clock.fixed[1])
        def fail(operation, name):
            if name.startswith('/private/out-'):
                raise OSError('injected write failure')
        store.fs.hook = fail
        self.complete(store, call, dict(complete=True))
        self.assertIsNone(store.outcome_of(call)['name'])
        self.assertEqual(store.outcome_of(call)['state'], 'UNRESOLVED')
        self.assertEqual(store.stop_reason, 'FS_ERROR')
        self.assertEqual(self.recovery(store, root)['status'], 'RECOVERED')

    def test_allocation_stop_beats_semantic_stop(self):
        store, root, _ = self.new_store()
        self.preparation(store)
        attempt, _, hashes, _ = self.signing(store, 'preparation', 0)
        call = store.begin_signing_call(attempt, 1, CALL_METHODS[0], hashes[0])
        original = store._payload

        def charged(*args, **kwargs):
            original(*args, **kwargs)
            return 'ALLOCATION_MODEL'

        with patch.object(store, '_payload', charged):
            self.complete(store, call, dict(complete=True))
        self.assertEqual(store.outcome_of(call)['state'], 'INVALID')
        self.assertEqual(store.stop_reason, 'ALLOCATION_MODEL')
        self.assertEqual(self.recovery(store, root)['status'], 'RECOVERED')

    def test_signing_outcome_and_stop_forgeries(self):
        for forged in ('ok', 'hash', 'no_terminal', 'no_stop', 'detail'):
            with self.subTest(forged=forged):
                store, root, _ = self.new_store()
                self.preparation(store)
                attempt, _, hashes, values = self.signing(store, 'preparation', 0)
                call = store.begin_signing_call(attempt, 1, CALL_METHODS[0], hashes[0])
                self.complete(store, call, values[0] if forged == 'hash' else dict(complete=True))
                if forged != 'hash':
                    store.write_sanitized(b'{}')
                store.release()
                rows = list(store.frames)
                if forged == 'ok':
                    rows[-4] = dict(rows[-4], state='OK', reason=None, output_hash=HASH)
                elif forged == 'hash':
                    rows[-1] = dict(rows[-1], output_hash=HASH)
                elif forged in ('no_terminal', 'no_stop'):
                    index = -3 if forged == 'no_terminal' else -2
                    self.assertEqual(rows[index]['type'], 'TERMINAL' if forged == 'no_terminal' else 'STOP')
                    rows.pop(index)
                    start = len(rows) + index + 1
                    rows[start:] = [dict(b, seq=b['seq'] - 1) for b in rows[start:]]
                else:
                    rows[-2] = dict(rows[-2], detail='private')
                self.rewrite(root, rows)
                self.assertEqual(self.recovery(store, root)['status'], 'INTEGRITY_FAILURE')

    def test_wrong_profile_rejects_new_stop(self):
        for profile in (None, PROFILE):
            store, root, _ = self.new_store(profile)
            self.refuses('REASON', store._stop, 'PREPARATION_FAILURE')
            store._stop('FS_ERROR')
            bodies = list(store.frames)
            bodies[-1] = dict(bodies[-1], reason='PREPARATION_FAILURE', detail='PREPARATION_FAILURE')
            store.release()
            self.rewrite(root, bodies)
            self.assertEqual(self.recovery(store, root)['status'], 'INTEGRITY_FAILURE')

    def test_forged_failed_append_stop_rejected_and_real_failed_terminal_accepted(self):
        for reason in ('JOURNAL_FAILURE', 'STORE_IDENTITY'):
            with self.subTest(forged_reason=reason):
                store, root, _ = self.new_store()
                self.preparation(store)
                attempt, _, hashes, _ = self.signing(store, 'preparation', 0)
                call = store.begin_signing_call(attempt, 1, CALL_METHODS[0], hashes[0])
                self.complete(store, call, dict(complete=True))
                rows = list(store.frames)
                store.release()
                self.assertEqual(rows[-1]['type'], 'STOP')
                rows[-1] = dict(rows[-1], reason=reason, detail=reason, evidence_ref=None)
                self.rewrite(root, rows)
                self.assertEqual(self.recovery(store, root)['status'], 'INTEGRITY_FAILURE')
        # Genuine failed-TERMINAL append (owed_frame=True: OUTCOME -> STOP('JOURNAL_FAILURE') omitting TERMINAL)
        store, root, _ = self.new_store()
        self.preparation(store)
        attempt, _, hashes, _ = self.signing(store, 'preparation', 0)
        call = store.begin_signing_call(attempt, 1, CALL_METHODS[0], hashes[0])
        self.complete(store, call, dict(complete=True))
        rows = list(store.frames)
        store.release()
        self.assertEqual(rows[-2]['type'], 'TERMINAL')
        self.assertEqual(rows[-1]['type'], 'STOP')
        stop = dict(rows[-1], seq=rows[-2]['seq'], reason='JOURNAL_FAILURE',
                    detail='JOURNAL_FAILURE', evidence_ref=None,
                    last_dispatch_seq=rows[-3]['seq'])
        rows = rows[:-2] + [stop]
        self.rewrite(root, rows)
        self.assertEqual(self.recovery(store, root)['status'], 'RECOVERED')
