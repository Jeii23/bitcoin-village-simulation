"""Signing gate transitions, mutation fences, recovery cuts and query purity."""
from unittest.mock import patch

from paper01_durable import derive
from paper01_durable.common import PROFILE, SEAL_TAG, digest, enc
from paper01_durable.ledger import CALL_METHODS
from paper01_durable.seals import SLOTS
from . import SigningCase, HASH, WALL, registry, rpc


class GatesAndMutations(SigningCase):
    def binding(self, witness):
        return digest(derive.canon(dict(hexstring=witness.raw.hex(), maxfeerate='0.00100000',
                                        maxburnamount='0.00000000')))

    def test_preparation_admission(self):
        store, root, _ = self.new_store()
        self.refuses('GATE', store.begin_read, 'preparation', None, 'listwallets', HASH)
        self.refuses('SEAL_MISSING', store.gate_restore, 'preparation', self.attestation('preparation', 0))
        reads = self.preparation(store, ready=False, seal=False)
        self.assertEqual(store.gate_state('preparation'), dict(state='RESTORED', generation=0))
        self.refuses('GATE', store.begin_mutation, 'preparation', None, 'createwallet', HASH)
        self.refuses('READS_FORM', store.gate_ready, 'preparation', reads[::-1], None)
        store.gate_ready('preparation', reads, None)
        self.refuses('CHAIN', store.begin_mutation, 'preparation', None, 'sendrawtransaction', HASH)
        self.refuses('SEAL_MISSING', store.begin_signing, 'preparation', HASH)
        self.mutation(store, 'createwallet', dict(name='technical'))
        self.mutation(store, 'getnewaddress', 'bcrt1qsynthetic')
        self.mutation(store, 'generatetoaddress', [f'{n:064x}' for n in range(101)])
        store.close()
        self.assertEqual(self.recovery(store, root)['status'], 'CLOSED')

    def test_single_bound_broadcast_and_confirmation(self):
        store, root, _ = self.new_store()
        self.preparation(store)
        _, w, _, _ = self.signing(store, 'preparation')
        self.refuses('CHAIN', store.begin_mutation, 'preparation', None, 'sendrawtransaction', HASH)
        self.refuses('GATE', store.gate_done, 'preparation', None)
        self.mutation(store, 'sendrawtransaction', w.txid, self.binding(w))
        self.refuses('CONSUMED', store.begin_mutation, 'preparation', None, 'sendrawtransaction', self.binding(w))
        self.refuses('GATE', store.gate_done, 'preparation', None)
        mining = store.begin_mutation('preparation', None, 'generatetoaddress', HASH)
        self.refuses('IN_FLIGHT', store.gate_done, 'preparation', None)
        self.complete(store, mining, [HASH])
        store.gate_done('preparation', None)
        self.assertEqual(store.gate_state('preparation'), dict(state='DONE', generation=0))
        self.refuses('GATE', store.begin_mutation, 'preparation', None, 'unloadwallet', HASH)
        store.close()
        self.assertEqual(self.recovery(store, root)['status'], 'CLOSED')

    def test_bad_broadcast_txid(self):
        store, root, _ = self.new_store()
        self.preparation(store)
        _, witness, _, _ = self.signing(store, 'preparation')
        seq = self.mutation(store, 'sendrawtransaction', HASH, self.binding(witness))
        out = store.outcome_of(seq)
        self.assertEqual(out['state'], 'INVALID')
        report = self.recovery(store, root)
        self.assertEqual(report['result']['stop'], ['PREPARATION_FAILURE', 'broadcast_txid_mismatch', out['seq']])

    def test_validation_readiness_and_method_fences(self):
        for value, detail in ((None, 'gettxout_present'), (dict(confirmations=0, value=0.0001011,
                                 scriptPubKey=dict(hex=registry('S1-c1')['outpoints'][0]['script_hex'])), 'confirmations'),
                              (dict(confirmations=10, value=0.0001012, scriptPubKey=dict(hex='0014'+'00'*20)), 'value_sats')):
            with self.subTest(detail=detail):
                store, root, _ = self.new_store()
                self.quote_slots(store, 'S1-c1')
                slot = SLOTS[1]
                att, reads = self.validation(store, slot, (8, value), ready=False)
                self.assertIsNone(store.recheck(slot, att))
                self.refuses('GATE', store.begin_signing, slot, HASH)
                for method in ('sendrawtransaction', 'createpsbt', 'generatetoaddress', 'createwallet', 'getnewaddress'):
                    self.refuses('METHOD_CLASS', store.begin_mutation, 'validation', slot, method, HASH)
                self.refuses('READINESS_FAILURE', store.gate_ready, slot, reads, None)
                report = self.recovery(store, root)
                self.assertEqual(report['status'], 'RECOVERED')
                self.assertEqual(report['result']['stop'], ['READINESS_FAILURE', detail, reads[-1]])

    def test_validation_tip_age(self):
        tip = WALL - 23*3600
        store, root, clock = self.new_store()
        self.quote_slots(store, 'S1-c1', tip_time=tip)
        _, reads = self.validation(store, SLOTS[1], tip_time=tip, ready=False)
        clock.fixed = tuple(v+1 for v in clock.fixed)
        self.refuses('TIP_AGE', store.gate_ready, SLOTS[1], reads, None)
        self.assertEqual(self.recovery(store, root)['status'], 'RECOVERED')

    def test_recheck_identity_failure(self):
        for validation in (False, True):
            store, root, _ = self.new_store()
            gate, name, gen = 'preparation', 'preparation', 0
            if validation:
                self.quote_slots(store, 'S1-c1')
                gate, name, gen = SLOTS[1], 'validation', 9
                self.validation(store, gate)
            else:
                self.preparation(store)
            self.refuses('IDENTITY_MISMATCH', store.recheck, gate, self.attestation(name, gen, pid=11))
            report = self.recovery(store, root)
            self.assertEqual(report['status'], 'RECOVERED')
            self.assertEqual(report['result']['stop'][:2], ['IDENTITY_MISMATCH', 'pid'])

    def test_validation_registry_forgery(self):
        store, root, _ = self.new_store()
        self.quote_slots(store, 'S1-c1')
        slot = SLOTS[1]
        value = dict(registry=dict(registry('S1-c1'), context='validation'), tip_time=WALL)
        forged = dict(value, tip_time=WALL + 1)
        self.refuses('SEAL_FORM', store.seal, 'validation_registry', slot, forged)
        store.seal('validation_registry', slot, value)
        rows = list(store.frames)
        data = enc(SEAL_TAG, forged)
        (root / rows[-1]['name']).write_bytes(data)
        rows[-1] = dict(rows[-1], sha256=digest(data), size=len(data))
        store.release()
        self.rewrite(root, rows)
        self.assertEqual(self.recovery(store, root)['status'], 'INTEGRITY_FAILURE')

    def test_interruptions_with_owed_stop(self):
        for cut in ('mutation_outcome', 'call_outcome', 'terminal'):
            store, root, _ = self.new_store()
            self.preparation(store)
            if cut == 'mutation_outcome':
                call = store.begin_mutation('preparation', None, 'getnewaddress', HASH)
                self.complete(store, call, '')
                stop = 'PREPARATION_FAILURE'
            else:
                attempt, _, hashes, _ = self.signing(store, 'preparation', 0)
                call = store.begin_signing_call(attempt, 1, CALL_METHODS[0], hashes[0])
                self.complete(store, call, dict(complete=True))
                stop = 'SIGNING_CHECK_FAILURE'
            rows = store.frames[:-2] if cut == 'call_outcome' else store.frames[:-1]
            store.release()
            self.rewrite(root, rows)
            report = self.recovery(store, root)
            self.assertEqual(report['status'], 'RECOVERED')
            self.assertEqual(report['result']['owed_stop'], ['ALLOCATION_MODEL', stop])
            self.assertEqual(report['appended']['body']['counts']['signing_incomplete'], int(cut == 'call_outcome'))

    def test_after_stop_dispatch_and_no_second_stop(self):
        store, root, _ = self.new_store()
        self.preparation(store)
        attempt, _, hashes, _ = self.signing(store, 'preparation', 0)
        call = store.begin_signing_call(attempt, 1, CALL_METHODS[0], hashes[0])
        mutation = store.begin_mutation('preparation', None, 'getnewaddress', HASH)
        store._stop('FS_ERROR')
        store.complete(call)
        store.complete(mutation)
        self.assertEqual(sum(b['type'] == 'STOP' for b in store.frames), 1)
        report = self.recovery(store, root)
        self.assertEqual(report['status'], 'RECOVERED')
        self.assertEqual(report['result']['after_stop_dispatch'], [call, mutation])

    def test_cuts_after_dispatch_before_outcome(self):
        for signing in (False, True):
            store, root, _ = self.new_store()
            self.preparation(store)
            if signing:
                attempt, _, hashes, _ = self.signing(store, 'preparation', 0)
                seq = store.begin_signing_call(attempt, 1, CALL_METHODS[0], hashes[0])
                self.assertIn(attempt, store.holds)
            else:
                seq = store.begin_mutation('preparation', None, 'createwallet', HASH)
                self.assertIn(seq, store.holds)
            report = self.recovery(store, root)
            self.assertEqual(report['status'], 'RECOVERED')
            self.assertIsNone(report['result']['owed_stop'])
            self.assertEqual(report['result']['attempts'][-1],
                             [seq, 'signing_call' if signing else 'mutation', 'DERIVED_UNRESOLVED'])
            self.assertEqual(report['appended']['body']['counts']['signing_incomplete'], int(signing))

    def test_strict_preparation_reads(self):
        store, root, _ = self.new_store()
        self.preparation(store, ready=False, seal=False)
        for error, state in (({}, 'UNRESOLVED'), (dict(code=-1, message='private'), 'ERROR')):
            seq = store.begin_read('preparation', None, 'getblock', HASH)
            self.refuses('OUTCOME_FORM', store.complete, seq, 'OK')
            store.complete(seq, payload=rpc(seq, error=error))
            self.assertEqual(store.outcome_of(seq)['state'], state)
            self.assertEqual(store.state, 'OPEN')
        self.assertEqual(self.recovery(store, root)['status'], 'RECOVERED')

    def test_new_seals_and_mutations_require_signing_profile(self):
        for profile in (None, PROFILE):
            store, _, _ = self.new_store(profile)
            for kind in ('preparation_config', 'preparation_manifest'):
                self.refuses('SEAL_FORM', store.seal, kind, 'preparation', {})
            self.refuses('PROFILE', store.begin_mutation, 'preparation', None, 'createwallet', HASH)

    def test_query_purity(self):
        store, _, clock = self.new_store()
        self.quote_slots(store, 'S1-c1')
        slot = SLOTS[1]
        self.validation(store, slot)
        self.signing(store, slot, 2)
        before = (clock.calls, len(store.frames), len(store.fs.events), store.seq)
        with patch.object(store, '_append', side_effect=AssertionError), patch.object(store.guard, 'read', side_effect=AssertionError):
            store.validation_registry_of(slot)['registry']['tip'].clear()
            store.signing_handoff(slot)['prevouts'][0].clear()
            state = store.slot_state(slot)
            seq = state['calls'][1]['intent_seq']
            store.signing_params_of(seq).clear()
            state['calls'][0].clear()
            store.signing_summary()['slots'].clear()
            self.assertTrue(store.validation_registry_of(slot)['registry']['tip'])
            self.assertTrue(store.signing_handoff(slot)['prevouts'][0])
            self.assertTrue(store.signing_params_of(seq))
            self.assertTrue(store.slot_state(slot)['calls'][0])
            self.assertEqual(set(store.signing_summary()['slots']), set(SLOTS))
        self.assertEqual((clock.calls, len(store.frames), len(store.fs.events), store.seq), before)
