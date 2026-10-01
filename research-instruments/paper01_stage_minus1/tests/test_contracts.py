"""O16 prospective evidence contracts, executed mutations and independent graph generation."""
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

from paper01_static import compute, export_blocks, canonical_json, validate_truth, validate_ownership
from paper01_static import evaluate, metrics, observers
from paper01_static.conformance import check_case, compare, remove_expectations, report, validate_case
from tests.test_instrument import load, clone_module
from tests import test_instrument as base_tests


def subset_case(label):
    inputs = remove_expectations(load(25))
    c = inputs['cohort']
    wanted = {'bootstrap': {'A': ['a', 'b'], 'B': ['g', 'h']}, 'receipt': {'A': ['e', 'f']}}[label]
    c['actors'] = wanted
    nodes = {a for aa in wanted.values() for a in aa}
    c['enrollment_slots'] = {a: s for a, s in c['enrollment_slots'].items() if a in nodes}
    c['conceptual_future_addresses'] = [a for a in c['conceptual_future_addresses'] if a in nodes]
    if label == 'bootstrap':
        c['enrollment_manifest']['receipts'] = []
    else:
        c['enrollment_manifest']['bootstrap'] = {}
    return inputs


class EnrollmentContracts(unittest.TestCase):
    def reject(self, change, error):
        inputs = remove_expectations(load(25))
        change(inputs)
        with self.assertRaisesRegex(ValueError, error):
            compute(**inputs)

    def test_receipt_false_precommit(self):
        self.reject(lambda i: i['truth']['addresses']['f'].update(precommitted=False), 'precommitted flag contradicts')

    def test_receipt_uncommitted_or_conditional(self):
        for field in ('committed', 'unconditional'):
            with self.subTest(field=field):
                self.reject(lambda i: i['cohort']['enrollment_manifest']['receipts'][1].update({field: False}), 'committed in advance and unconditional')

    def test_actor_funded_payment_labelled_receipt(self):
        def change(i):
            i['truth']['addresses']['s3']['owner'] = 'A'
            i['truth']['outputs']['cb:2']['owner'] = 'A'
            i['truth']['transactions']['receipt1']['payer'] = 'A'
        self.reject(change, 'source principal must have class source')

    def test_two_receipt_inputs(self):
        def change(i):
            cb = i['blocks'][0]['transactions'][0]
            cb['outputs'].append({'vout': 3, 'address': 's4', 'script_id': 'script_s4', 'script_type': 'P2WPKH', 'value_sats': 1000})
            i['truth']['addresses']['s4'] = {'owner': 'S', 'purpose': ['source']}
            i['truth']['outputs']['cb:3'] = {'owner': 'S', 'purpose': 'source'}
            i['blocks'][3]['transactions'][0]['inputs'].append({'transaction': 'cb', 'vout': 3})
        self.reject(change, 'exactly one input')

    def test_receipt_change_output(self):
        def change(i):
            i['blocks'][3]['transactions'][0]['outputs'].append({'vout': 1, 'address': 'sc', 'script_id': 'script_sc', 'script_type': 'P2WPKH', 'value_sats': 100})
            i['truth']['addresses']['sc'] = {'owner': 'S', 'purpose': ['change']}
            i['truth']['outputs']['receipt1:1'] = {'owner': 'S', 'purpose': 'change'}
        self.reject(change, 'exactly one fresh cohort output with no change')

    def test_non_source_class(self):
        self.reject(lambda i: i['truth']['owner_classes'].update(S='technical'), 'source principal must have class source')

    def test_source_created_after_t0(self):
        def change(i):
            i['blocks'].insert(3, {'height': 3, 'transactions': [{'id': 'late', 'coinbase': True, 'inputs': [], 'outputs': [{'vout': 0, 'address': 'late_s', 'script_id': 'script_late_s', 'script_type': 'P2WPKH', 'value_sats': 1200}]}]})
            i['blocks'][4]['height'] = 4
            i['blocks'][5]['height'] = 5
            i['blocks'][4]['transactions'][0]['inputs'] = [{'transaction': 'late', 'vout': 0}]
            i['truth']['addresses']['late_s'] = {'owner': 'S', 'purpose': ['source']}
            i['truth']['outputs']['late:0'] = {'owner': 'S', 'purpose': 'source'}
            i['truth']['transactions']['late'] = {'payer': None}
            c = i['cohort']; c['enrollment_slots']['f']['block_height'] = 4
            m = c['enrollment_manifest']; m['receipts'][1]['source_outpoint'] = {'transaction': 'late', 'vout': 0}
            m['receipts'][1]['scheduled_slot']['block_height'] = 4
            m['t_E']['height'] = 4; m['T']['height'] = 5
        self.reject(change, 'source outpoint created after t0')

    def test_reused_receipt_address(self):
        self.reject(lambda i: i['cohort']['enrollment_manifest']['receipts'].append(deepcopy(i['cohort']['enrollment_manifest']['receipts'][0])), 'reused enrollment/receipt address')

    def test_reused_receipt_address_in_history(self):
        def change(i):
            i['blocks'][0]['transactions'][0]['outputs'].append({'vout': 3, 'address': 'extra_source', 'script_id': 'script_extra_source', 'script_type': 'P2WPKH', 'value_sats': 500})
            i['truth']['addresses']['extra_source'] = {'owner': 'S', 'purpose': ['source']}
            i['truth']['outputs']['cb:3'] = {'owner': 'S', 'purpose': 'source'}
            i['blocks'].append({'height': 5, 'transactions': [{'id': 'extra_receipt', 'coinbase': False, 'inputs': [{'transaction': 'cb', 'vout': 3}], 'outputs': [{'vout': 0, 'address': 'e', 'script_id': 'script_e', 'script_type': 'P2WPKH', 'value_sats': 400}]}]})
            i['truth']['transactions']['extra_receipt'] = {'payer': 'S'}
            i['truth']['outputs']['extra_receipt:0'] = {'owner': 'A', 'purpose': 'receipt'}
            i['cohort']['enrollment_manifest']['T'] = {'after_transaction': 'extra_receipt', 'height': 5}
        self.reject(change, 'reused receipt address in confirmed history')

    def test_reused_source_address(self):
        def change(i):
            i['blocks'][0]['transactions'][0]['outputs'][2].update(address='s2', script_id='script_s2')
            del i['truth']['addresses']['s3']
        self.reject(change, 'reused receipt source address')

    def test_receipt_after_cutoff(self):
        self.reject(lambda i: i['cohort']['enrollment_manifest'].update(t_E={'after_transaction': 'receipt0', 'height': 2}), 'receipt after t_E')

    def test_cutoff_at_or_after_end(self):
        for endpoint in ({'after_transaction': 'receipt1', 'height': 3}, {'after_transaction': 'receipt0', 'height': 2}):
            self.reject(lambda i: i['cohort']['enrollment_manifest'].update(T=endpoint), 't_E < T')

    def test_history_beyond_end(self):
        def change(i):
            i['cohort']['enrollment_manifest'].update(t_E={'after_transaction': 'receipt0', 'height': 2}, T={'after_transaction': 'receipt1', 'height': 3})
        self.reject(change, 'history extends beyond T')

    def test_bootstrap_after_t0(self):
        self.reject(lambda i: i['cohort'].update(baseline_after_transaction='cb', conceptual_future_addresses=['a', 'b', 'e', 'f', 'g', 'h']), 'bootstrap address after t0')

    def test_manifest_actor_mismatch(self):
        self.reject(lambda i: i['cohort']['enrollment_manifest']['bootstrap']['B'].remove('h'), 'manifest/actor mismatch')

    def test_wrong_scheduled_slot(self):
        for value in (1, False):
            self.reject(lambda i: i['cohort']['enrollment_manifest']['receipts'][1]['scheduled_slot'].update(vout=value), 'scheduled first-appearance slot')

    def test_wrong_dedicated_outpoint(self):
        self.reject(lambda i: i['cohort']['enrollment_manifest']['receipts'][1]['source_outpoint'].update(vout=1), 'differs from dedicated source outpoint')

    def test_structural_validation_does_not_certify(self):
        i = remove_expectations(load(25)); public = export_blocks(i['blocks'])
        i['truth']['addresses']['f']['precommitted'] = False
        self.assertEqual(validate_ownership(public, i['truth'], i['cohort']).validation_level, 'structural_ownership')
        with self.assertRaisesRegex(ValueError, 'precommitted'):
            validate_truth(public, i['truth'], i['cohort'])

    def test_bootstrap_only_and_receipt_only(self):
        for shape, missing in [('bootstrap', 'receipt_only'), ('receipt', 'bootstrap_only')]:
            r = compute(**subset_case(shape))['expectations']
            self.assertEqual(r['validation']['level'], 'protocol_enrollment')
            self.assertEqual(r['cohort_membership']['t_E'], {'after_transaction': 'receipt1', 'height': 3})
            for m in r['cohort_subsets'][missing].values():
                self.assertEqual(m['total_pairs'], 0)
                self.assertEqual(m['addresses'], [])
                self.assertIsNone(m['R_run'])
                self.assertEqual(m['null_reasons']['R_run'], 'not_applicable')


class HarnessContracts(unittest.TestCase):
    def reject(self, change, error):
        case = load(25); change(case)
        with self.assertRaisesRegex(ValueError, error):
            check_case(case, '25_protocol_enrollment')

    def test_invalid_schema(self):
        self.reject(lambda c: c.update(schema_version='old'), 'schema_version')

    def test_wrong_case_id(self):
        self.reject(lambda c: c.update(case_id='renamed'), 'file stem')

    def test_empty_expectations(self):
        self.reject(lambda c: c.update(expectations={}), 'missing required keys')

    def test_missing_metric(self):
        self.reject(lambda c: c['expectations']['metrics']['CIOH_only'].pop('R_run'), 'R_run')

    def test_missing_null_reason(self):
        self.reject(lambda c: c['expectations']['baseline_metrics']['H_std']['null_reasons'].pop('precision'), 'null_reason')

    def test_inconsistent_b3_metadata(self):
        self.reject(lambda c: c['reporting'].update(b3=False), 'reporting b3=false')

    def test_inconsistent_named_metadata(self):
        case = load(10); case['reporting']['named_checkpoints'] = {}
        with self.assertRaisesRegex(ValueError, 'named checkpoints inconsistent'):
            check_case(case)

    def test_missing_annotation_observer_or_key(self):
        for field in ['H_std', 'output_freshness']:
            self.reject(lambda c: c['blocks'][0]['transactions'][0]['expectation'].pop(field), 'missing required keys')

    def test_incomplete_freshness_annotations(self):
        self.reject(lambda c: c['blocks'][0]['transactions'][0]['expectation'].update(freshness={}), 'freshness: missing')
        self.reject(lambda c: c['blocks'][0]['transactions'][0]['expectation'].update(output_freshness=[]), 'per-output freshness')
        self.reject(lambda c: c['expectations'].update(cohort_subsets_all_observers={}), 'bootstrap_only')

    def test_missing_checkpoint_observer(self):
        self.reject(lambda c: c['expectations']['baseline_partitions'].pop('CIOH_only'), 'CIOH_only')

    def test_empty_and_duplicate_directories(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            self.assertEqual(report(tmp)['mismatch_count'], 1)
            c = load(1)
            Path(tmp, c['case_id']+'.json').write_text(json.dumps(c))
            Path(tmp, 'second.json').write_text(json.dumps(c))
            r = report(tmp)
            self.assertTrue(any('duplicate case_id' in m.get('error', '') for row in r['cases'] for m in row['mismatches']))

    def test_holdout_default_disabled(self):
        self.reject(lambda c: c.update(status='holdout'), 'holdout evaluation disabled')

    def test_full_report_case_and_transaction_renaming(self):
        for n in range(1, 26):
            c = load(n)
            ids = [tx['id'] for block in c['blocks'] for tx in block['transactions']]
            mapping = {value: 'renamed_' + value for value in ids}
            mapping[c['case_id']] = 'renamed_case'
            def rename(value):
                if isinstance(value, dict):
                    return {(k if {'bootstrap', 'receipts'} <= set(value) else rename(k)): (deepcopy(v) if k == 'purpose' else rename(v)) for k, v in value.items()}
                if isinstance(value, list):
                    return [rename(v) for v in value]
                if isinstance(value, str):
                    if ':' in value and value.rsplit(':', 1)[0] in mapping:
                        tx, vout = value.rsplit(':', 1); return mapping[tx]+':'+vout
                    return mapping.get(value, value)
                return value
            a, failures = check_case(c)
            renamed = rename(c); b, failures2 = check_case(renamed, 'renamed_case')
            self.assertEqual(failures+failures2, [])
            self.assertEqual(rename(a), b)


class AdditionalMutations(unittest.TestCase):
    def observer_mutant(self, case, replacements):
        # Reuse the existing in-memory mutation runner, without inheriting its tests.
        return base_tests.MutationDetection.detect_observer_mutation(self, case, replacements)

    def test_within_transaction_freshness(self):
        self.observer_mutant(9, [('freshness = {o.address: "seen" if o.address in history else "fresh" for o in outputs}',
            'freshness = {o.address: "seen" if o.address in history or any(prev.address == o.address for prev in outputs[:o.vout]) else "fresh" for o in outputs}')])

    def test_input_address_exclusion_removed(self):
        self.observer_mutant(6, [('elif any(o.address in input_addresses for o in outputs):', 'elif False:')])

    def test_oracle_extra_self_output_omitted(self):
        self.observer_mutant(8, [('if point not in verified:', 'if point not in verified or out != outputs[-1]:')])

    def metric_mutant(self, case, replacements, function):
        mutant = clone_module(metrics, replacements)
        with patch.object(metrics, function, mutant[function]):
            actual = compute(**remove_expectations(load(case)))
        self.assertTrue(compare(load(case)['expectations'], actual['expectations']))

    def test_null_to_zero(self):
        self.metric_mutant(14, [('return str(Fraction(numerator, denominator)) if denominator else None', 'return str(Fraction(numerator, denominator)) if denominator else "0"')], 'ratio')

    def test_component_denominator_k0(self):
        mutant = clone_module(metrics, [('"component_merge_fraction": ratio(k0 - kt, k0 - 1),', '"component_merge_fraction": ratio(k0 - kt, k0),')])
        with patch.object(evaluate, 'cohort_metrics', mutant['cohort_metrics']):
            r = compute(**remove_expectations(load(18)))
        self.assertTrue(compare(load(18)['expectations'], r['expectations']))

    def test_b3_full_component_denominator(self):
        self.metric_mutant(24, [('precision += Fraction(intersection, len(predicted))', 'precision += Fraction(intersection, len(groups[address]))')], 'b3')


def generated_graph(seed):
    """Construct valid UTXO graphs and independent owner labels without observer calls."""
    rng = random.Random(seed)
    addresses = {f'node_{a}_{i}': {'owner': f'actor_{a}', 'purpose': ['self_output']} for a in range(rng.randint(2, 4)) for i in range(rng.randint(2, 4))}
    classes = {label['owner']: 'actor' for label in addresses.values()}
    outputs = [{'vout': i, 'address': a, 'script_id': 'script_'+a, 'script_type': rng.choice(['P2WPKH', 'P2TR']), 'value_sats': 100000} for i, a in enumerate(addresses)]
    scripts = {o['address']: o['script_type'] for o in outputs}
    cb = {'id': 'genesis', 'coinbase': True, 'inputs': [], 'outputs': outputs}
    blocks = [{'height': 0, 'transactions': [cb]}]
    truth = {'owner_classes': classes, 'addresses': addresses, 'transactions': {'genesis': {'payer': None}}, 'outputs': {f'genesis:{o["vout"]}': {'owner': addresses[o['address']]['owner'], 'purpose': 'self_output'} for o in outputs}}
    unspent = {('genesis', o['vout']): o for o in outputs}
    for step in range(rng.randint(3, 9)):
        owner = rng.choice(sorted(classes))
        available = [p for p, o in unspent.items() if addresses[o['address']]['owner'] == owner and o['value_sats'] > 10]
        if not available:
            continue
        chosen = rng.sample(available, rng.randint(1, min(3, len(available))))
        amount = sum(unspent[p]['value_sats'] for p in chosen)-1
        count = rng.randint(1, min(3, amount))
        destinations = rng.choices(sorted(addresses), k=count)
        for index in range(count):
            if rng.random() < .3:
                fresh = f'fresh_{step}_{index}'
                addresses[fresh] = {'owner': rng.choice(sorted(classes)), 'purpose': ['self_output']}
                scripts[fresh] = rng.choice(['P2WPKH', 'P2TR']); destinations[index] = fresh
        txid = f'transaction_{step}'
        values = [amount//count]*count; values[-1] += amount%count
        outs = [{'vout': j, 'address': a, 'script_id': 'script_'+a, 'script_type': scripts[a], 'value_sats': values[j]} for j, a in enumerate(destinations)]
        tx = {'id': txid, 'coinbase': False, 'inputs': [{'transaction': p[0], 'vout': p[1]} for p in chosen], 'outputs': outs}
        blocks.append({'height': step+1, 'transactions': [tx]})
        truth['transactions'][txid] = {'payer': owner}
        for point in chosen: del unspent[point]
        for out in outs:
            unspent[(txid, out['vout'])] = out
            truth['outputs'][f'{txid}:{out["vout"]}'] = {'owner': addresses[out['address']]['owner'], 'purpose': 'self_output'}
    slots = {}
    for block in blocks:
        for pos, tx in enumerate(block['transactions']):
            for o in tx['outputs']:
                slots.setdefault(o['address'], {'block_height': block['height'], 'in_block_position': pos, 'transaction': tx['id'], 'vout': o['vout']})
    actors = {owner: sorted(a for a in addresses if addresses[a]['owner'] == owner) for owner in classes}
    future = sorted(a for a in addresses if slots[a]['transaction'] != 'genesis')
    cohort = {'kind': 'arbitrary_set_arithmetic', 'actors': actors, 'baseline_after_transaction': 'genesis', 'enrollment_slots': slots, 'conceptual_future_addresses': future}
    return {'blocks': blocks, 'truth': truth, 'cohort': cohort, 'reporting': {'b3': True, 'named_checkpoints': {}}}


class GeneratedGraphProperties(unittest.TestCase):
    def test_240_independent_seeded_graphs(self):
        ratios = {'pair_recall', 'precision', 'recall', 'F1', 'FDR', 'cross_owner_false_link_rate', 'link_coverage', 'non_singleton_address_fraction', 'largest_cluster_owner_purity', 'component_merge_fraction', 'one_join_component_resolution', 'R_run', 'R_micro', 'incremental_R_run', 'incremental_R_micro', 'component_merge_run_mean', 'applicability_coverage', 'change_prediction_coverage'}
        def check_ratios(value):
            if not isinstance(value, dict): return
            for key, child in value.items():
                if key == 'null_reasons': continue
                if key in ratios:
                    if child is None: self.assertIn(key, value.get('null_reasons', {}))
                    else: self.assertTrue(0 <= Fraction(child) <= 1, (key, child))
                elif key in {'pair_recovery_by_actor', 'one_pair_resolution_by_actor', 'equal_actor_weights'}:
                    for actor, number in child.items():
                        if actor == 'null_reasons': continue
                        if number is None: self.assertIn(actor, child['null_reasons'])
                        else: self.assertTrue(0 <= Fraction(number) <= 1)
                else: check_ratios(child)
        for seed in range(240):
            with self.subTest(seed=seed):
                inputs = generated_graph(701000+seed)
                a = compute(**inputs); self.assertEqual(canonical_json(a), canonical_json(compute(**inputs)))
                for views in a['checkpoint_views'].values():
                    cioh = views['CIOH_only']['public_partitions']
                    for name in ['H_std', 'ORACLE_OWN_OUTPUT']:
                        groups = metrics.lookup(views[name]['public_partitions'])
                        self.assertTrue(all(set(c) <= groups[c[0]] for c in cioh))
                check_ratios(a['expectations'])
                for m in a['expectations']['metrics'].values():
                    per_actor = [Fraction(v) for k, v in m['pair_recovery_by_actor'].items() if k != 'null_reasons' and v is not None]
                    if per_actor: self.assertTrue(min(per_actor) <= Fraction(m['R_run']) <= max(per_actor))
                    else: self.assertIsNone(m['R_run'])
                # Prefix preserves canonical sorting, so the entire report must map exactly.
                public = export_blocks(inputs['blocks'])
                ids = {tx.id: 'renamed_'+tx.id for tx in public.transactions}
                ids.update({o.address: 'renamed_'+o.address for tx in public.transactions for o in tx.outputs})
                ids.update({o.script_id: 'renamed_'+o.script_id for tx in public.transactions for o in tx.outputs})
                ids.update({owner: 'renamed_'+owner for owner in inputs['truth']['owner_classes']})
                def rename(value):
                    if isinstance(value, dict): return {rename(k): rename(v) for k, v in value.items()}
                    if isinstance(value, list): return [rename(v) for v in value]
                    if isinstance(value, str):
                        if ':' in value and value.rsplit(':', 1)[0] in ids:
                            tx, vout = value.rsplit(':', 1); return ids[tx]+':'+vout
                        return ids.get(value, value)
                    return value
                self.assertEqual(rename(a), compute(**rename(inputs)))
