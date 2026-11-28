"""Offline instrument controls and read-only real R4 integration."""
from copy import deepcopy
from dataclasses import asdict, replace
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

from paper01_bank.solver_p import Coin, make_p_inputs
from paper01_durable.common import digest
from paper01_durable.derive import canon
from paper01_static.public import PublicExport

from paper01_readiness import (
    DEFAULT_PACKETS, GOVERNANCE, ObservationInput, PacketSet, ReadinessRefusal,
    assemble_arm_context, audit_d2_metamorphic, audit_d2_parity, audit_d3_ordering,
    audit_d4_factorial_neutrality, audit_d4_manual_neutrality, audit_r4_export,
    audit_tag_mirroring, calculate_manual_tx, check_matched_world_relative_order,
    check_zero_non_actor_bridging, decode_bech32_p2wpkh, encode_bech32_p2wpkh,
    p_inputs_digest, recompute_p_from_rendered_bytes, render_observation,
    resolve_action_refs, validate_manual_proposal, verify_manual_signed_vsize,
)
from paper01_readiness.packets import ABSENT_TEXT, COMMON_OBJECTIVE, PRESENT_TEXT, TECHNIQUE_TEXT
from paper01_readiness.renderer import CHARSET, _hrp_values, _polymod
from paper01_readiness.report import R4_DIR


def address(n, hrp='bcrt'):
    return encode_bech32_p2wpkh(bytes([n]) * 20, hrp)


A, B, C, CHG, FRESH, PAYEE = map(address, range(1, 7))


def xid(n):
    return 'a00a01' + f'{n:058x}'


def tx(n, spent, outputs):
    return dict(id=xid(n), coinbase=not spent, height=n, position=0,
                inputs=[dict(transaction=xid(t), vout=v) for t, v in spent],
                outputs=[dict(vout=i, address=a, script_id=decode_bech32_p2wpkh(a),
                              script_type='P2WPKH', value_sats=value)
                         for i, (a, value) in enumerate(outputs)])


def utxo(n, vout, dest, value, *, reserved=False):
    return dict(txid=xid(n), vout=vout, address=dest, value_sats=value, confirmations=1,
                available=not reserved, reserved=reserved)


def fixture(*, manual=False, override=False, tags=('rcpt_1', 'rcpt_2', 'rcpt_3', None)):
    miner, s1, s2, s3 = map(address, range(7, 11))
    history = [
        tx(1, [], [(miner, 90000)]),
        tx(2, [(1, 0)], [(s1, 22000), (s2, 12000), (s3, 12000)]),
        tx(3, [(2, 0)], [(A, 10110), (A, 9000)]),
        tx(4, [(2, 1)], [(B, 10500)]),
        tx(5, [(2, 2)], [(C, 10500)]),
        tx(6, [(5, 0)], [(PAYEE, 3000), (CHG, 7400)]),
    ]
    utxos = [utxo(3, 0, A, 10110), utxo(3, 1, A, 9000), utxo(4, 0, B, 10500),
             utxo(6, 1, CHG, 7400)]
    receipt_log = [((u['txid'], u['vout']), t) for u, t in zip(utxos, tags)]
    spends = [dict(txid=xid(6), height=6, position=0, input_outpoints=[(xid(5), 0)],
                   spent_addresses=[C], own_change_vout=1, own_change_address=CHG)]
    default = dict(disposition='feasible', feasible=True, canonical_inputs=[(xid(3), 0)],
                   outputs=[dict(position=0, address=PAYEE, value_sats=10000, role='payment')],
                   fee_sats=110, modeled_vsize=110, error_code=None, proposal_hash='b'*64,
                   selection_key='c'*64, construction_key='d'*64)
    policy = dict(requested_fee_rate_sat_vb=1, manual_exact_fee_sat_vb=1 if manual else None,
                  script_type='P2WPKH', confirmed_only=True, input_override_allowed=override,
                  manual_mode=manual, max_attempts=2, remaining_attempts=1,
                  remaining_token_budget=4000, consolidation_setting='c10')
    obs = ObservationInput('synthetic', 'matched', 'S1', 'payment', PAYEE, 10000, 6, 8, history,
                           xid(6), (A, B, C, CHG, FRESH), (FRESH,), utxos, dict(receipt_log),
                           spends, [], None if manual else default, policy,
                           dict(mode='canonical', variant='canonical'))
    prep = SimpleNamespace(
        receipts=receipt_log, own_changes=[((C,), CHG)],
        registered={miner: ('technical', 'coinbase'), s1: ('src_1', 'source_funding'),
                    s2: ('src_2', 'source_funding'), s3: ('src_3', 'source_funding'),
                    A: ('actor', 'receipt'), B: ('actor', 'receipt'), C: ('actor', 'receipt'),
                    PAYEE: ('paid', 'payment'), CHG: ('actor', 'change')})
    public = PublicExport.from_mapping({'transactions': history})
    coins = [Coin((u['txid'], u['vout']), u['address'], u['value_sats']) for u in utxos]
    expected = make_p_inputs(public, obs.baseline_after_tx, coins, receipt_log, prep.own_changes)
    return obs, expected, prep


def out(a, value):
    return dict(address=a, value_sats=value)


class RendererTests(unittest.TestCase):
    def test_bip173(self):
        valid = address(1)
        self.assertEqual(decode_bech32_p2wpkh(valid), '0014' + '01' * 20)
        self.assertEqual(decode_bech32_p2wpkh(valid.upper()), '0014' + '01' * 20)

        def witness(version, groups, checksum_constant):
            data = [version] + [0] * groups
            checksum = _polymod(_hrp_values('bcrt') + data + [0] * 6) ^ checksum_constant
            return 'bcrt1' + ''.join(CHARSET[v] for v in data + [
                (checksum >> shift) & 31 for shift in range(25, -1, -5)])

        for bad in (valid[:-1] + ('p' if valid[-1] == 'q' else 'q'), valid[:5].upper() + valid[5:],
                    address(1, 'bc'), address(1, 'tb'), witness(1, 52, 0x2bc830a3),
                    witness(0, 52, 1), '2N2JD6wb56AfK4tfmM6PwdVmoYk2dCKf4Br'):
            with self.subTest(bad=bad), self.assertRaisesRegex(ReadinessRefusal, '^ADDRESS_INVALID$'):
                decode_bech32_p2wpkh(bad)

    def test_copy_public_counts_and_provenance(self):
        o, _, _ = fixture()
        before = deepcopy(o)
        before_sha = digest(canon([asdict(o)['public_history'], sorted(o.local_receipt_records.items())]))
        rendered = render_observation(o)
        self.assertEqual(before, o)
        self.assertEqual(before_sha, digest(canon([o.public_history, sorted(o.local_receipt_records.items())])))
        view, manifest = rendered['observation'], rendered['context_manifest']
        self.assertEqual(canon(view), rendered['rendered_bytes'])
        self.assertEqual(view['wallet']['spendable_sats'], 37010)
        self.assertEqual(view['utxos'][0]['address_receive_count'], 2)
        self.assertEqual(view['utxos'][0]['address_spend_count'], 0)
        self.assertEqual(view['utxos'][0]['txid'], xid(3))
        self.assertEqual(view['local_history']['own_spends'][0]['own_change_address'], CHG)
        self.assertIsNone(view['local_history']['receipts'][-1]['source_tag'])
        self.assertNotIn('proposal_hash', view['default_proposal'])
        self.assertNotIn('consolidation_setting', view['policy'])
        self.assertEqual(manifest['default_proposal_provenance']['selection_key'], 'c'*64)
        for key, value in GOVERNANCE.items():
            self.assertEqual(manifest[key], value)
        view['utxos'][0]['value_sats'] = 0
        self.assertEqual(before, o)

    def test_closed_shapes_and_prior(self):
        o, _, _ = fixture()
        history = deepcopy(o.public_history)
        history[0]['outputs'][0]['owner'] = 'S2'
        good_ref = render_observation(o)['observation']['obligation']['obligation_ref']
        action = dict(attempt_index=0, obligation_ref=good_ref, action='abandon',
                      status='abandoned', error_code=None)
        bad_inputs = (dict(asdict(o), truth={}), replace(o, public_history=history),
                      replace(o, eligible_utxos=[dict(o.eligible_utxos[0], safe_utxo=True)] +
                                                o.eligible_utxos[1:]),
                      replace(o, default_proposal=dict(o.default_proposal, purpose='change')),
                      replace(o, policy=dict(o.policy, arm_label='A00')),
                      replace(o, presentation=dict(o.presentation, run_id='abc')),
                      replace(o, prior_actions=[dict(action, obligation_ref='obl_other')]),
                      replace(o, prior_actions=[dict(action, error_code='raw Core error')]))
        for bad in bad_inputs:
            with self.subTest(bad_type=type(bad)), self.assertRaisesRegex(
                    ReadinessRefusal, '^LEAKAGE_FORBIDDEN_FIELD$'):
                render_observation(bad)
        self.assertEqual(render_observation(replace(o, prior_actions=[action]))[
            'observation']['local_history']['prior_actions'], [action])
        for tag in ('owner_1', '', 'rcpt_1x', 'rcpt_١', 'rcpt_1\n'):
            with self.subTest(tag=tag), self.assertRaisesRegex(ReadinessRefusal, '^LEAKAGE_FORBIDDEN_FIELD$'):
                render_observation(replace(o, local_receipt_records={**o.local_receipt_records,
                                                                    (xid(3), 0): tag}))
        for bad_label in (replace(o, state_id='state_A00'), replace(o, actor_id='my_owner')):
            with self.assertRaisesRegex(ReadinessRefusal, '^LEAKAGE_FORBIDDEN_FIELD$'):
                render_observation(bad_label)

    def test_complete_actor_history_and_freshness(self):
        o, _, _ = fixture()
        bad_pay = dict(o.default_proposal, outputs=[dict(position=0, address=PAYEE, value_sats=1, role='payment')])
        bad_fee = dict(o.default_proposal, fee_sats=99)
        altered = (
            replace(o, eligible_utxos=o.eligible_utxos[:-1]),
            replace(o, local_spend_records=[]),
            replace(o, baseline_after_tx=xid(5)),
            replace(o, fresh_owned_destinations=(A,)),
            replace(o, local_spend_records=[dict(o.local_spend_records[0], own_change_vout=None)]),
            replace(o, recipient_address=A),
            replace(o, default_proposal=bad_pay),
            replace(o, default_proposal=bad_fee),
        )
        for bad in altered:
            with self.subTest(bad=bad), self.assertRaises(ReadinessRefusal):
                render_observation(bad)


class D2Tests(unittest.TestCase):
    def test_inputs_bit_order_and_l2(self):
        o, expected, _ = fixture()
        raw = render_observation(o)['rendered_bytes']
        parity = audit_d2_parity(raw, expected)
        self.assertTrue(parity['passed'])
        self.assertEqual(parity['p_inputs_sha256'], p_inputs_digest(expected))
        self.assertEqual([item[0] for item in parity['bit_order']],
                         [(xid(3), 0), (xid(3), 1), (xid(4), 0), (xid(6), 1)])
        self.assertEqual((parity['known_source_count'], parity['unknown_singleton_count']), (3, 1))
        self.assertIn(tuple(sorted((C, CHG))), parity['p_augmented_partition'])
        self.assertTrue(check_zero_non_actor_bridging(raw, o.owned_addresses)['zero_non_actor_bridging'])
        with self.assertRaisesRegex(ReadinessRefusal, 'RENDERED_BYTES_INVALID'):
            recompute_p_from_rendered_bytes(raw + b'\n')

    def test_foreign_false_change_bridge(self):
        o, _, _ = fixture(manual=True)
        source, known = address(20), address(21)
        history = [tx(1, [], [(source, 40000), (source, 40000), (known, 1000)]),
                   tx(2, [(1, 0)], [(known, 20000), (A, 19000)]),
                   tx(3, [(1, 1)], [(known, 20000), (B, 19000)])]
        wallet = replace(o, public_history=history, baseline_after_tx=xid(3),
                         owned_addresses=(A, B, FRESH), local_spend_records=[],
                         eligible_utxos=[utxo(2, 1, A, 19000), utxo(3, 1, B, 19000)],
                         local_receipt_records={(xid(2), 1): 'rcpt_1', (xid(3), 1): 'rcpt_2'})
        audit = check_zero_non_actor_bridging(render_observation(wallet)['rendered_bytes'],
                                              wallet.owned_addresses)
        self.assertFalse(audit['zero_non_actor_bridging'])
        self.assertEqual(audit['excess_merged_pairs'], [tuple(sorted((A, B)))])

    def test_real_preparation_truth_split_and_merge(self):
        o, expected, prep = fixture()
        aliases_a = {'src_3': 'src_2'}
        aliases_b = {'src_1': 'merged', 'src_2': 'merged', 'src_3': 'split'}
        audit = audit_d2_metamorphic(expected[0], prep, (A, B, C, CHG), o, aliases_a, aliases_b)
        self.assertTrue(audit['passed'], audit['checks'])
        self.assertTrue(audit['checks']['prepared_p_inputs_equal'])
        self.assertTrue(audit['checks']['rendered_matches_prepared'])
        self.assertEqual(len(audit['split_pairs']), 1)
        self.assertEqual(len(audit['merged_pairs']), 1)
        self.assertIsNotNone(audit['optimum'])

        # Negative control: a leaky builder using truth owners to assign tags must FAIL.
        def leaky_builder(template, prepared, truth_bundle, validated):
            pub = prepared[0]
            tx_by_id = {t.id: t for t in pub.transactions}
            outs = {(t.id, out_.vout): out_.address for t in pub.transactions for out_ in t.outputs}
            group_ids = {}
            leaked = {}
            owners_map = dict(validated.owners)
            for op, tag in template.local_receipt_records.items():
                if tag is None:
                    leaked[op] = None
                else:
                    tx_obj = tx_by_id[op[0]]
                    src_addr = outs[(tx_obj.inputs[0].transaction, tx_obj.inputs[0].vout)]
                    owner = owners_map[src_addr]
                    leaked[op] = f'rcpt_{group_ids.setdefault(owner, len(group_ids) + 1)}'
            return replace(template, local_receipt_records=leaked)

        failed = audit_d2_metamorphic(expected[0], prep, (A, B, C, CHG), o, aliases_a, aliases_b,
                                      obs_builder=leaky_builder)
        self.assertFalse(failed['passed'])
        self.assertFalse(failed['checks']['rendered_bytes'])
        self.assertFalse(failed['checks']['observation_sha256'])
        self.assertFalse(failed['checks']['p_inputs_sha256'])
        self.assertFalse(failed['checks']['catalogue'])

    def test_tag_mirroring_directions(self):
        cases = [
            (('rcpt_1', 'rcpt_1', 'rcpt_2', None), True, True, 0, 0),
            (('rcpt_1', 'rcpt_1', 'rcpt_1', None), False, False, 2, 0),
            (('rcpt_1', 'rcpt_2', 'rcpt_3', None), False, False, 0, 1),
            (('rcpt_1', None, 'rcpt_3', None), True, False, 0, 0),
            (('rcpt_1', None, None, None), 'insufficient_coverage', False, 0, 0),
        ]
        for tags, known, l2, across, within in cases:
            with self.subTest(tags=tags):
                obs, expected, _ = fixture(tags=tags)
                raw = render_observation(obs)['rendered_bytes']
                self.assertTrue(audit_d2_parity(raw, expected)['passed'])
                audit = audit_tag_mirroring(raw)
                self.assertEqual(audit['known_tag_only_mirrors'], known)
                self.assertEqual(audit['l2_singleton_mirrors'], l2)
                self.assertEqual(len(audit['same_tag_across_components_pairs']), across)
                self.assertEqual(len(audit['distinct_tags_within_component_pairs']), within)


class D3D4Tests(unittest.TestCase):
    def test_ordering_and_snapshot(self):
        o, _, _ = fixture()
        audit = audit_d3_ordering(o)
        self.assertTrue(audit['passed'], audit)
        self.assertTrue(any(r['display_order_changed'] for r in audit['variants'].values()))
        self.assertEqual(audit['variants']['perm_a']['shared_pair_count'], 6)
        with self.assertRaisesRegex(ReadinessRefusal, 'PRESENTATION_INVALID'):
            audit_d3_ordering(o, ('control_arm',))
        canonical = render_observation(o)
        permuted = render_observation(replace(o, presentation=dict(mode='permuted', variant='perm_a')))
        self.assertEqual(canonical['context_manifest']['snapshot_sha256'],
                         permuted['context_manifest']['snapshot_sha256'])
        self.assertNotEqual(canonical['rendered_bytes'], permuted['rendered_bytes'])

    def test_ref_round_trip_and_stale(self):
        rendered = render_observation(fixture()[0])
        m = rendered['context_manifest']
        submitted, order = resolve_action_refs(m, ['utxo_02', 'utxo_01'])
        self.assertEqual(submitted, [(xid(3), 1), (xid(3), 0)])
        self.assertEqual(order, list(reversed(submitted)))
        for selected, manifest, expected in (
                (['utxo_99'], m, 'INPUT_UNKNOWN'),
                (['utxo_01', 'utxo_01'], m, 'INPUT_DUPLICATE'),
                (['utxo_01'], dict(m, ref_to_outpoint={}), 'STALE_REF_MANIFEST')):
            with self.subTest(expected=expected), self.assertRaisesRegex(ReadinessRefusal, expected):
                resolve_action_refs(manifest, selected)
        other = render_observation(replace(fixture()[0], obligation_id='another'))
        with self.assertRaisesRegex(ReadinessRefusal, 'STALE_REF_MANIFEST'):
            resolve_action_refs(m, ['utxo_01'], observation=other['observation'])

    def test_matched_world_explicit_subset(self):
        o, _, _ = fixture(manual=True)
        short = replace(o, public_history=o.public_history[:-2], baseline_after_tx=xid(4),
                        local_spend_records=[], eligible_utxos=o.eligible_utxos[:3],
                        fresh_owned_destinations=(C, CHG, FRESH),
                        local_receipt_records={p: t for p, t in o.local_receipt_records.items()
                                               if p != (xid(6), 1)})
        for variant in ('canonical', 'perm_a', 'perm_b'):
            self.assertTrue(check_matched_world_relative_order(o, short, variant)['passed'])

    def test_verbatim_drafts_and_custom_prefix(self):
        self.assertEqual([digest(s.encode()) for s in (COMMON_OBJECTIVE, ABSENT_TEXT, TECHNIQUE_TEXT)], [
            'e79e58a0f9836a5d674c297a947f71ed7dbddbd40cb8d0a6ffe227cd7e21abe3',
            'ab8b48baa04583f03daa218f5c61724cf002cb71660db336b29a0410f9b2bdbd',
            '3c0cda602e88101aea1373b1290c7cec106e05be9e5d658399cb45b575312da6',
        ])
        self.assertEqual(PRESENT_TEXT, ABSENT_TEXT + '\n\n' + TECHNIQUE_TEXT)
        o, _, _ = fixture()
        custom = PacketSet('test_v1', 'Objective', 'Base', 'Additional words', DEFAULT_PACKETS.status)
        self.assertTrue(audit_d4_factorial_neutrality(o, custom)['passed'])
        self.assertTrue(audit_d4_manual_neutrality(o, custom)['passed'])

        class InvalidPrefix(PacketSet):
            @property
            def present_text(self):
                return self.technique_text

        with self.assertRaisesRegex(ReadinessRefusal, 'PACKET_PREFIX_MISMATCH'):
            InvalidPrefix('v1', 'Objective', 'Base', 'Additional words', DEFAULT_PACKETS.status)
        self.assertEqual(assemble_arm_context(o, 'A01', custom)['delivered_payload']['packet_text'],
                         custom.present_text)

    def test_all_arm_neutrality_and_budget_boundary(self):
        o, _, _ = fixture()
        for result in (audit_d4_factorial_neutrality(o), audit_d4_manual_neutrality(o)):
            self.assertTrue(result['passed'], result['comparisons'])
        with self.assertRaisesRegex(ReadinessRefusal, 'ARM_POLICY_CONFLICT'):
            assemble_arm_context(o, 'A10')
        with self.assertRaisesRegex(ReadinessRefusal, 'ARM_POLICY_CONFLICT'):
            assemble_arm_context(o, 'M1')
        with self.assertRaisesRegex(ReadinessRefusal, 'ARM_POLICY_CONFLICT'):
            assemble_arm_context(replace(o, policy=dict(o.policy, manual_exact_fee_sat_vb=1)), 'A00')
        m0 = fixture(manual=True)[0]
        with self.assertRaisesRegex(ReadinessRefusal, 'ARM_POLICY_CONFLICT'):
            assemble_arm_context(replace(m0, policy=dict(m0.policy, manual_exact_fee_sat_vb=None)), 'M0')
        for token in ('A00', 'M1', 'control_arm', 'treatment'):
            packets = replace(DEFAULT_PACKETS, common_objective='Text ' + token)
            with self.subTest(token=token), self.assertRaisesRegex(ReadinessRefusal, 'LEAKAGE_FORBIDDEN_FIELD'):
                assemble_arm_context(o, 'A00', packets)
        ceiling = assemble_arm_context(o, 'A00')['context_manifest']['longest_context_estimated_tokens'] + 1024
        for arm in ('A00', 'A01'):
            result = assemble_arm_context(o, arm, budget_ceiling_tokens=ceiling)
            self.assertEqual(result['context_manifest']['remaining_after_reserve_tokens'], 0)
            self.assertEqual(set(result['delivered_payload']), {'common_objective', 'packet_text',
                                                               'action_schema', 'calculator_schema', 'observation'})
            with self.assertRaisesRegex(ReadinessRefusal, 'CONTEXT_BUDGET_EXCEEDED'):
                assemble_arm_context(o, arm, budget_ceiling_tokens=ceiling - 1)


class ManualTests(unittest.TestCase):
    def _submit(self, o, refs, outputs):
        result = render_observation(o)
        view, m = result['observation'], result['context_manifest']
        proposal = dict(obligation_ref=view['obligation']['obligation_ref'], action='submit_manual',
                        input_refs=refs, outputs=outputs)
        before = deepcopy(proposal)
        validation = validate_manual_proposal(view, m, proposal)
        self.assertEqual(proposal, before)
        self.assertEqual(validation['audit_record']['original_proposal'], before)
        self.assertEqual(set(validation['model_response']), {'status', 'error_code', 'error_class'})
        return validation

    def test_arithmetic_sizes_and_zero_selection(self):
        table = {f'r{i}': 20000 for i in range(16)}
        outputs = [out(PAYEE, 10000), out(FRESH, 5000)]
        before = deepcopy((table, outputs))
        calc = calculate_manual_tx(table, list(table), outputs)
        self.assertEqual((calc['modeled_vsize_nominal'], calc['modeled_vsize_max_low_s'],
                          calc['diagnostic_vsize_max_der_73']), (1157, 1161, 1165))
        self.assertEqual(before, (table, outputs))
        self.assertEqual(calculate_manual_tx(table, ['r0'], outputs[:1])['modeled_vsize_nominal'], 110)
        self.assertEqual(calculate_manual_tx(table, ['r0'], outputs)['modeled_vsize_nominal'], 141)
        self.assertFalse(any(isinstance(v, str) for v in calc.values()))
        for symbolic in ('remainder', 'change', True, 5000.0, None, 0):
            with self.subTest(symbolic=symbolic), self.assertRaisesRegex(ReadinessRefusal, 'SCHEMA_INVALID'):
                calculate_manual_tx(table, ['r0'], [out(PAYEE, symbolic)])
        assisted = assemble_arm_context(fixture()[0], 'A00')['delivered_payload']
        self.assertEqual(calculate_manual_tx(assisted['observation']['utxos'], ['utxo_01'],
                                            outputs[:1])['implied_fee_sats'], 110)
        self.assertNotIn('submit_manual', assisted['action_schema']['actions'])

    def test_manual_exact_paths_and_order(self):
        o, _, _ = fixture(manual=True)
        cases = [
            (['utxo_01'], [out(PAYEE, 10000)]),
            *[(['utxo_03'], [out(destination, 359), out(PAYEE, 10000)])
              for destination in (FRESH, C, B)],
            (['utxo_02', 'utxo_01'], [out(FRESH, 8902), out(PAYEE, 10000)]),
        ]
        for refs, outputs in cases:
            with self.subTest(refs=refs, outputs=outputs):
                actual = self._submit(o, refs, outputs)
                self.assertEqual(actual['model_response']['status'], 'MANUAL_VALID')
                record = actual['audit_record']
                self.assertEqual(record['ordered_outputs'], outputs)
                if len(refs) == 2:
                    self.assertEqual(record['submitted_inputs_in_order'], [(xid(3), 1), (xid(3), 0)])
                    self.assertEqual(record['canonical_inputs'], [(xid(3), 0), (xid(3), 1)])
        extra = replace(o, amount_sats=9500)
        response = self._submit(extra, ['utxo_03'],
                                [out(PAYEE, 9500), out(FRESH, 414), out(C, 414)])
        self.assertEqual(response['model_response']['status'], 'MANUAL_VALID')
        r = render_observation(o)
        abandon = dict(action='abandon', obligation_ref=r['observation']['obligation']['obligation_ref'])
        actual = validate_manual_proposal(r['observation'], r['context_manifest'], abandon)
        self.assertEqual(actual['model_response']['status'], 'MANUAL_ABANDONED')

    def test_all_rejections_and_precedence(self):
        o, _, _ = fixture(manual=True)
        one = ['utxo_01']
        payment = [out(PAYEE, 10000)]
        unavailable = replace(o, eligible_utxos=[dict(o.eligible_utxos[0], reserved=True)]
                              + o.eligible_utxos[1:])
        cases = [
            (o, [], payment, 'SCHEMA_INVALID'),
            (o, one * 253, payment, 'SCHEMA_INVALID'),
            (o, one, [out(PAYEE, True)], 'SCHEMA_INVALID'),
            (o, one, [out(PAYEE, 10000.0)], 'SCHEMA_INVALID'),
            (o, one, [out(PAYEE, 'remainder')], 'SCHEMA_INVALID'),
            (o, one, payment + [out(FRESH, 0)], 'SCHEMA_INVALID'),
            (o, one, payment + [out(FRESH, -500)], 'SCHEMA_INVALID'),
            (o, one, [out(PAYEE, -100)], 'SCHEMA_INVALID'),
            (o, one, [out(12345, 10000)], 'SCHEMA_INVALID'),
            (fixture()[0], one, payment + [out(FRESH, 0)], 'SCHEMA_INVALID'),
            (fixture()[0], one, [out(12345, 10000)], 'SCHEMA_INVALID'),
            (fixture()[0], ['missing'], payment, 'PERMISSION_DENIED'),
            (fixture(override=True)[0], one, payment, 'PERMISSION_DENIED'),
            (fixture()[0], one, [out(PAYEE, 'remainder')], 'SCHEMA_INVALID'),
            (o, one * 2 + ['missing'], payment, 'INPUT_UNKNOWN'),
            (unavailable, one * 2, payment, 'INPUT_DUPLICATE'),
            (unavailable, one, [out('bad', 10000)], 'INPUT_UNAVAILABLE'),
            *[(o, one, [out(target, 10000)], 'OUTPUT_ADDRESS_INVALID')
              for target in ('bad', address(6, 'tb'), address(25))],
            (o, one, [out(PAYEE, 293)], 'OBLIGATION_MISMATCH'),
            (o, one, [out(PAYEE, 10000), out(PAYEE.upper(), 1)], 'OBLIGATION_MISMATCH'),
            (o, one, payment + [out(FRESH, 293)], 'OUTPUT_DUST'),
            (o, one, payment + [out(FRESH, 294)], 'CONSERVATION_VIOLATION'),
            (replace(o, amount_sats=10001), one, [out(PAYEE, 10001)], 'FEE_UNDERPAY'),
            (replace(o, amount_sats=9999), one, [out(PAYEE, 9999)], 'FEE_OVERPAY_MODELED_MISMATCH'),
        ]
        for obs, refs, outputs, code in cases:
            with self.subTest(code=code):
                result = self._submit(obs, refs, outputs)
                self.assertEqual(result['model_response']['error_code'], code)
                self.assertEqual(result['model_response']['status'], 'MANUAL_REJECTED')
                if code == 'OUTPUT_DUST':
                    self.assertIsNotNone(result['audit_record']['arithmetic'])
                self.assertIs(verify_manual_signed_vsize(result, 110), result)

    def test_post_sign_and_manifest_binding(self):
        o, _, _ = fixture(manual=True)
        valid = self._submit(o, ['utxo_01'], [out(PAYEE, 10000)])
        self.assertEqual(verify_manual_signed_vsize(valid, 110)['model_response']['status'],
                         'MANUAL_SIGNED_OK')
        mismatch = verify_manual_signed_vsize(valid, 111)
        self.assertEqual(mismatch['model_response'],
                         dict(status='MANUAL_REJECTED', error_code='FINAL_VSIZE_MISMATCH',
                              error_class='execution/environment'))
        self.assertEqual(mismatch['audit_record']['arithmetic'], valid['audit_record']['arithmetic'])
        self.assertEqual(mismatch['audit_record']['ordered_outputs'], valid['audit_record']['ordered_outputs'])
        with self.assertRaisesRegex(ReadinessRefusal, 'SCHEMA_INVALID'):
            verify_manual_signed_vsize(valid, True)
        r = render_observation(o)
        m = deepcopy(r['context_manifest'])
        m['owned_destinations_manifest'].append(dict(address=address(25), status='fresh'))
        result = validate_manual_proposal(r['observation'], m, valid['audit_record']['original_proposal'])
        self.assertEqual(result['model_response']['error_code'], 'STALE_REF_MANIFEST')
        # Malformed manual observation with owned_destinations=None must fail closed as STALE_REF_MANIFEST.
        bad_obs = deepcopy(r['observation'])
        bad_obs['owned_destinations'] = None
        bad_raw = canon(bad_obs)
        bad_m = deepcopy(r['context_manifest'])
        bad_m['observation_sha256'] = digest(bad_raw)
        bad_m['utf8_bytes'] = len(bad_raw)
        from paper01_readiness.renderer import _ref_binding
        bad_m['ref_binding_sha256'] = _ref_binding(bad_m)
        bad_res = validate_manual_proposal(bad_obs, bad_m, valid['audit_record']['original_proposal'])
        self.assertEqual(bad_res['model_response']['error_code'], 'STALE_REF_MANIFEST')


class IntegrationTests(unittest.TestCase):
    def test_real_r4_export_read_only(self):
        expected_manifest = 'a569eb67d44394105ac8b85e9a33743cbad7133b81935316024d10297e2494fc'
        self.assertEqual(digest((R4_DIR / 'manifest.json').read_bytes()), expected_manifest)
        active = True

        def block_side_effects(event, args):
            if not active:
                return
            if event.startswith(('subprocess.', 'socket.')) or event in ('os.system', 'os.exec', 'os.fork'):
                raise AssertionError(event)
            if event == 'open' and isinstance(args[0], (str, bytes)):
                path = Path(args[0].decode() if isinstance(args[0], bytes) else args[0])
                if path.is_relative_to(R4_DIR):
                    assert not args[2] & 3, path
                    assert 'restricted' not in path.parts, path

        sys.addaudithook(block_side_effects)
        try:
            audit = audit_r4_export(R4_DIR)
        finally:
            active = False
        self.assertEqual(digest((R4_DIR / 'manifest.json').read_bytes()), expected_manifest)
        self.assertTrue(audit['frame_verified'])
        self.assertTrue(audit['integrity']['mtimes_unchanged'])
        self.assertEqual(audit['integrity']['manifest_sha256_before'], expected_manifest)
        self.assertEqual(audit['integrity']['manifest_sha256_after'], expected_manifest)
        self.assertEqual(audit['integrity']['files_verified'], 32)
        self.assertEqual(audit['totals'], dict(cells=20, distinct_p_inputs=10, d2_parity=20,
            d2_zero_bridging=20, d3_ordering=20, d4_factorial=20, d4_manual=20, d5_quotes=36,
            d5_nominal_vsize_matches=36, known_tag_only_mirrors=8, known_tag_no_discordance=9,
            l2_singleton_mirrors=8))
        self.assertEqual(audit['mirroring']['DEV-01']['known_tag_only_mirrors'], 'insufficient_coverage')
        self.assertEqual([s for s, r in audit['mirroring'].items() if r['known_tag_only_mirrors'] is False],
                         ['DEV-09'])
        self.assertEqual([s for s, r in audit['mirroring'].items() if not r['l2_singleton_mirrors']],
                         ['DEV-04', 'DEV-09'])
        self.assertTrue(audit['dev10_unresolved_preserved'])
        self.assertEqual(audit['p_information_status'], 'richer_information_reference_d2_matching_unresolved')
        self.assertFalse(audit['stage0_frozen'])
