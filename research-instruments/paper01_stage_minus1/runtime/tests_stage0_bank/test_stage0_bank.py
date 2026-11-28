"""Contract, archive, and one-at-a-time adversarial verification for R7."""
import ast
import base64
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import ACTIVE, BANK, DENIED

from paper01_bank.bank_spec import DEVELOPMENT_BANK_SPEC
from paper01_bank.solver_p import RULES, min_fee_lb
from paper01_static.metrics import pair_counts
from paper01_static.observers import OBSERVERS
from paper01_stage0_bank import (
    A3_CONTROL_STRATA, A3_STRATUM_TARGETS, FRAME_R7, GOVERNANCE, R6_TO_A3_CROSSWALK,
    STAGE0_BANK_SPEC, AnalyticalP2WPKHFunder, Stage0BankRefusal, audit_r4_against_a3_d10,
    build_a3_manual_subset, build_passing_synthetic_holdout_report, canon, checksum,
    digest, evaluate_d10_acceptance, evaluate_hardened_mechanical_gates,
    materialize_recipe_offline, predict_prep_signings, register_prospective_bank,
    run_offline_preflight, scan_stage0_bundle, verify_funder_against_r4_catalogues,
)
from paper01_stage0_bank.audit_r4_d10 import ALLOWLIST, _StrictR4Reader
from paper01_stage0_bank.d10_evaluator import DEVELOPMENT, ROWS, SYNTHETIC
from paper01_stage0_bank.hardened_gates import CHAIN_ARMS, GATE_NAMES
from paper01_stage0_bank.preflight import H, C, O, check_fee_window, headroom
from paper01_stage0_bank.recipes import CAPS, OWN, SETTINGS, SMALL, STRESSED, TAGGED, r4_hops, structural_fingerprint

RUNTIME = Path(__file__).resolve().parents[1]
MANIFEST_PIN = 'a569eb67d44394105ac8b85e9a33743cbad7133b81935316024d10297e2494fc'
CONTRACT_PIN = '72347d19e52b7f52df2364f7f792d4c25c1b04d78093505493a2bd87e8d171c7'
REGISTRY_PIN = '47dad698b9e9d6bae46f909d84e091721276cc7b8010970b51e993c2f68becf9'


def _run_d10(bundle, report=None):
    return evaluate_d10_acceptance(bundle['report'] if report is None else report,
                                   registry=bundle['registry'], evaluation_mode=SYNTHETIC)


def _cell(report, name='S0-03', setting='c10'):
    return report['states'][name]['cells'][setting]


def _set(record, key, value):
    record[key] = value


def _set_opportunity(report, names, value, setting='c10'):
    for name in names:
        c = _cell(report,name,setting)
        c['opportunity']['opportunity_status'] = value
        c['retention']['deviations']['opportunity'] = (
            value != c['retention']['prospective'][2])
        if value in ('absent', 'unresolved'):
            keep_l1 = c['optimum'][0] if c['optimum'] is not None else None
            for e in c['catalogue']['exact'].values():
                if e['disposition'] == 'feasible' and e['L1_components'] != keep_l1:
                    e['disposition'] = 'conclusively_infeasible'
            c['catalogue_sha256'] = checksum(c['catalogue'])
            if value == 'unresolved':
                c['certificates']['complete_lexicographic_optimum'] = False


def _baseline(report, name, observer):
    return report['states'][name]['baseline_metrics'][observer]


def _set_headroom(report, name, observer, *, k=None, b=None):
    metric = _baseline(report,name,observer)
    if k is not None:
        metric['actor_components']['actor'].update(k0=k, headroom=k-1)
    if b is not None:
        metric['eligible_pairs_by_actor']['actor'] = b
        metric['TP'] = metric['true_pairs']-b


def _set_delta(cell, delta):
    obj = list(cell['joins']['D_objective'])
    obj[0] = cell['optimum'][0]+delta
    cell['joins'].update(D_objective=obj, avoidable_component_joins=delta)


def _lose_quote(report, name='S0-04', setting='c10'):
    c = _cell(report,name,setting)
    c['proposals']['D'] = dict(disposition='unresolved', draw_id=c['proposals']['D']['draw_id'],
                              error_detail={'fault':'transport_unknown'}, simulated_test_vector=True)
    c['proposals']['X_D'] = None
    c['metrics']['D'] = c['metrics']['X_D'] = None
    c['liquidity']['D'] = c['liquidity']['X_D'] = None
    c['retention']['deviations']['D_feasibility'] = True


def _make_settings_identical(report):
    for name,row in report['states'].items():
        target = deepcopy(row['cells']['c10'])
        target['setting'] = 'c1'
        target['proposals']['D']['draw_id'] = f'{name}/c1/automatic'
        row['cells']['c1'] = target
        if 'c10' in report['signing_validation'].get(name,{}):
            report['signing_validation'][name]['c1'] = deepcopy(report['signing_validation'][name]['c10'])


def _copy_allowlist(destination):
    reader = _StrictR4Reader(BANK)
    try:
        for name in sorted(ALLOWLIST):
            path = destination / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(reader.read(name))
    finally:
        reader.verify_unchanged()


class OfflineTest(unittest.TestCase):
    def tearDown(self):
        self.assertTrue(ACTIVE)
        self.assertEqual(DENIED, [])


class RegistryTests(OfflineTest):
    @classmethod
    def setUpClass(cls):
        cls.registry = register_prospective_bank()
        cls.preflight = run_offline_preflight()

    def test_registered_design_and_budgets(self):
        r = self.registry
        self.assertEqual(r, register_prospective_bank(reversed(STAGE0_BANK_SPEC)))
        self.assertEqual(r['registry_sha256'], REGISTRY_PIN)
        self.assertEqual(r['registry_sha256'], checksum({k:v for k,v in r.items() if k != 'registry_sha256'}))
        self.assertEqual({k:r[k] for k in CAPS}, CAPS)
        self.assertEqual(Counter(x.stratum for x in STAGE0_BANK_SPEC), A3_STRATUM_TARGETS)
        self.assertEqual([b['state_count'] for b in r['batches'].values()], [16,16])
        self.assertEqual([b['large_states'] for b in r['batches'].values()], [6,6])
        self.assertEqual(sum(x.seen for x in STAGE0_BANK_SPEC), 18)
        large = [len(x.live) for x in STAGE0_BANK_SPEC if len(x.live) >= 8]
        self.assertEqual(len(large), 12)
        self.assertTrue({8,10,12,14,16} <= set(large))
        self.assertTrue(all(x['predicted_prep_signings'] <= 38 for x in r['states'].values()))
        r4 = {structural_fingerprint(x) for x in DEVELOPMENT_BANK_SPEC.values()}
        self.assertFalse(r4.intersection(map(structural_fingerprint, STAGE0_BANK_SPEC)))
        sample = STAGE0_BANK_SPEC[0]
        with self.assertRaisesRegex(Stage0BankRefusal, 'PREP_SIGNING_CAP_EXCEEDED: 39'):
            predict_prep_signings(replace(sample,extra_non_actor_sources=37))
        with self.assertRaisesRegex(Stage0BankRefusal, 'FEE_BOUNDARY_CONTROL_INVALID'):
            last = STAGE0_BANK_SPEC[17]
            live = (*last.live[:-1], (last.live[-1][0], 6000, last.live[-1][2]))
            register_prospective_bank((*STAGE0_BANK_SPEC[:17],replace(last,live=live),*STAGE0_BANK_SPEC[18:]))
        for x in STAGE0_BANK_SPEC:
            if x.control_subtype == 'fee_boundary_infeasible':
                values = [v for _,v,_ in x.live]
                self.assertGreaterEqual(sum(values),x.amount)
                for n in range(1, len(values)+1):
                    self.assertTrue(all(sum(subset) < x.amount+min_fee_lb(n) and
                        sum(subset) < x.amount+68*n+42 for subset in combinations(values,n)))

    def test_sanity_controls_and_all_prospective_audits(self):
        pf = self.preflight
        rows = pf['states']
        self.assertTrue(pf['passed'])
        self.assertEqual(pf['opportunity_counts'], dict(present=28,absent=4,unresolved=0))
        self.assertEqual(sum(x['certificates']['complete_lexicographic_optimum'] for x in rows.values()),30)
        self.assertEqual(sum(x['certificates']['no_feasible_subset_certified'] for x in rows.values()),2)
        self.assertEqual(pf['projected_funding_calls'], sum(x['projected_funding_calls'] for x in rows.values()))
        self.assertLessEqual(pf['projected_funding_calls'], 2500)
        self.assertTrue(rows['S0-06']['l4_tie_break'])
        self.assertEqual(rows['S0-10']['optimum'][0],3)
        self.assertTrue(any(w['L1'] > 3 for w in rows['S0-10']['opportunity']['opportunity_witnesses']))
        self.assertGreaterEqual(headroom(rows['S0-12'],H)[2]-headroom(rows['S0-12'],O)[2],2)
        self.assertEqual(headroom(rows['S0-28'],H)[2],headroom(rows['S0-28'],O)[2])
        self.assertTrue(rows['S0-28']['public_redundant_own_change'])
        self.assertGreaterEqual(sum(x['own_change_ablation'] for x in rows.values()),2)
        small = [r for r in STAGE0_BANK_SPEC if r.stratum == SMALL]
        self.assertTrue(any(len({a for a,_,_ in r.live}) < len(r.live) for r in small))
        self.assertEqual(rows['S0-03']['winner']['modeled_excess_cause'],'exact_no_change')
        self.assertGreaterEqual(rows['S0-05']['winner']['change_sats'],980)
        self.assertGreaterEqual(rows['S0-17']['feasible_exact_count'],3)
        tags = [rows[r.state_id]['tag_mirroring'] for r in STAGE0_BANK_SPEC if r.stratum == TAGGED]
        self.assertEqual(sum(t['known_tag_only_mirrors'] is False for t in tags),5)
        self.assertGreaterEqual(sum(bool(t['same_tag_across_components_pairs']) for t in tags),3)
        self.assertGreaterEqual(sum(bool(t['distinct_tags_within_component_pairs']) for t in tags),2)
        for recipe in STAGE0_BANK_SPEC:
            with self.subTest(state=recipe.state_id):
                evidence = rows[recipe.state_id]
                self.assertEqual(tuple(evidence['prospective']), recipe.prospective)
                self.assertTrue(evidence['partitions_match'])
                self.assertEqual(evidence['projected_funding_calls'],2*(evidence['exact_funder_calls']+2))
                self.assertLessEqual(evidence['projected_funding_calls'],192)
                self.assertTrue(evidence['d2_parity']['checks']['catalogue_exact_l1_l2_matches'])
                self.assertTrue(evidence['d2_parity']['checks']['catalogue_bit_order_matches'])
                self.assertTrue(evidence['zero_non_actor_bridging']['zero_non_actor_bridging'])
                self.assertTrue(evidence['d2_metamorphic']['split_pairs'])
                self.assertTrue(evidence['d2_metamorphic']['merged_pairs'])
                for label in ('d2_parity','d2_metamorphic','d3','d4_factorial','d4_manual'):
                    self.assertTrue(evidence[label]['passed'])
                for o,metric in evidence['baseline_full_history_cross_owner_diagnostic'].items():
                    self.assertGreater(metric['cross_owner_pairs'],0)
                    self.assertEqual(metric['cross_owner_false_links'],0)
                    if len(recipe.live) >= 8:
                        b,j,_ = headroom(evidence,o)
                        self.assertGreaterEqual(b,20)
                        self.assertGreaterEqual(j,3)
                    if o in (H,O) and recipe.stratum not in A3_CONTROL_STRATA:
                        b,j,_ = headroom(evidence,o)
                        self.assertGreater(b,0)
                        self.assertGreaterEqual(j,1)
                        self.assertGreaterEqual(2*b,evidence['baseline'][o]['true_pairs'])

    def test_offline_history_is_maturity_correct(self):
        public, prep, cohort, _, coins, _, obs, _, _, _, _ = materialize_recipe_offline(STAGE0_BANK_SPEC[11])
        txs = {tx.id:tx for tx in public.transactions}
        for tx in txs.values():
            for inp in tx.inputs:
                if txs[inp.transaction].coinbase:
                    self.assertGreaterEqual(tx.height-txs[inp.transaction].height,100)
        self.assertEqual([r['height'] for r in obs.local_spend_records],[104,105])
        self.assertEqual(set(dict(prep.receipts)),{c.outpoint for c in coins})
        self.assertTrue(all(r['own_change_address'] in cohort for r in obs.local_spend_records))

    def test_funder_boundary_and_window(self):
        point = ('a'*64,0)
        amount = 10000
        for surplus, expected in ((1119,None),(1120,None),(1121,980),(1122,981)):
            row = AnalyticalP2WPKHFunder(amount,{point:amount+surplus})([point])
            self.assertEqual(row['change_sats'],expected)
        base = STAGE0_BANK_SPEC[0]
        bad = replace(base,live=((base.live[0][0],base.amount+min_fee_lb(1),None),))
        with self.assertRaisesRegex(Stage0BankRefusal,'UNVERIFIED_FEE_WINDOW_SUBSET'):
            check_fee_window(bad)

    def test_hamilton_manual_subset_and_strata(self):
        roster = self.registry['manual_roster']
        subset = build_a3_manual_subset(roster, 11)
        self.assertEqual(subset, build_a3_manual_subset(reversed(roster),11))
        self.assertEqual(subset['arms']['M0'],subset['arms']['M1'])
        self.assertEqual(subset['stratum_quotas'],dict(zip(A3_STRATUM_TARGETS,(0,0,2,3,2,2,2))))
        self.assertEqual(subset['d5_status'],'OPEN_PROVISIONAL_DEVELOPMENT')
        self.assertEqual(subset['d11_status'],'OPEN_PROVISIONAL_DEVELOPMENT')
        zero = build_a3_manual_subset(roster,0,exclude_controls=False)
        self.assertEqual(zero['stratum_quotas'],dict.fromkeys(A3_STRATUM_TARGETS,0))
        self.assertEqual(zero['subset_state_ids'],[])
        self.assertEqual(zero['arms'],dict(M0=[],M1=[]))
        self.assertNotIn('normal_single_source',R6_TO_A3_CROSSWALK)
        self.assertNotIn('multi_source_overlap',R6_TO_A3_CROSSWALK)
        for params in (dict(target_size=True),dict(target_size=1,seed=False),
                       dict(target_size=1,exclude_controls=0)):
            with self.subTest(params=params), self.assertRaises(Stage0BankRefusal):
                build_a3_manual_subset(roster,**params)
        for key,value in (('utxo_count',True),('has_own_change_recipe',0),('recipient_reused_recipe',1)):
            with self.subTest(key=key), self.assertRaisesRegex(Stage0BankRefusal,'MANUAL_ROSTER_INVALID'):
                build_a3_manual_subset([dict(roster[0],**{key:value})],0)
        with self.assertRaisesRegex(Stage0BankRefusal,'OUTCOME_SELECTION_FORBIDDEN'):
            build_a3_manual_subset([dict(roster[0],opportunity='present')], 0)
        with self.assertRaisesRegex(Stage0BankRefusal,'INSUFFICIENT_STRATUM_CAPACITY'):
            build_a3_manual_subset(roster,29)


class ArchiveAndHygieneTests(OfflineTest):
    def test_read_only_r4_and_signing_regression(self):
        baseline = (Path(BANK)/'manifest.json').read_bytes()
        audit = audit_r4_against_a3_d10()
        self.assertEqual(audit['observed_sensitivity'],Fraction(4,9))
        self.assertEqual(audit['a3_section5_sensitivity_comparator'],Fraction(3,9))
        self.assertEqual(set(audit['failing_sub_clauses']),
                         {'1d','1e','2d','2e','2g','3b','3e','3f','4a','5d'})
        self.assertEqual(set(audit['not_evaluable']),{'2f','4f_baseline','4g','5d_signing'})
        self.assertEqual(audit['integrity']['snapshot_entries'],33)
        self.assertEqual(audit['integrity']['files_verified'],33)
        self.assertTrue(audit['integrity']['mtimes_unchanged'])
        self.assertTrue(audit['integrity']['sizes_unchanged'])
        self.assertEqual(digest(baseline),MANIFEST_PIN)
        self.assertEqual((Path(BANK)/'manifest.json').read_bytes(),baseline)
        template = STAGE0_BANK_SPEC[0]
        realized = audit['archived_prep_signings']
        for name,r in DEVELOPMENT_BANK_SPEC.items():
            with self.subTest(state=name):
                adapted = replace(template,live=r.live,prior=r.prior,cospends=r.cospends,
                                  own_changes=r4_hops(r),cohort=r.cohort,extra_non_actor_sources=0)
                self.assertEqual(predict_prep_signings(adapted),realized[name])

    def test_r4_exact_catalogue_funder_parity(self):
        reproduced = verify_funder_against_r4_catalogues()
        self.assertEqual(reproduced['matched'],reproduced['total'])
        self.assertEqual(sum(reproduced['cells'].values()),288)
        self.assertEqual(reproduced['integrity']['files_verified'],33)

    def test_r4_manifest_first_and_alias_refusal(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            (root/'manifest.json').write_bytes(b'wrong')
            with patch.object(_StrictR4Reader,'_snapshot',side_effect=AssertionError('early payload')):
                with self.assertRaisesRegex(Stage0BankRefusal,'R4_MANIFEST_DIGEST_MISMATCH'):
                    _StrictR4Reader(root)
            real = root/'local-manifest.json'
            real.write_bytes(b'local test data')
            (root/'manifest.json').unlink()
            (root/'manifest.json').symlink_to(real)
            with self.assertRaises(OSError):
                _StrictR4Reader(root)
        with TemporaryDirectory() as td:
            root = Path(td)
            _copy_allowlist(root)
            reader = _StrictR4Reader(root)
            with self.assertRaisesRegex(Stage0BankRefusal,'R4_PATH_NOT_ALLOWED'):
                reader.read('public/../sanitized/report.json')
            f = root/'public/DEV-01.json'
            content = f.read_bytes()
            f.write_bytes(content[:-1]+b'!')
            with self.assertRaisesRegex(Stage0BankRefusal,'R4_PAYLOAD_CHANGED'):
                reader.read('public/DEV-01.json')
            with self.assertRaisesRegex(Stage0BankRefusal,'R4_ALLOWLIST_CHANGED'):
                reader.verify_unchanged()

    def test_ast_size_and_no_bytecode(self):
        base = RUNTIME/'paper01_stage0_bank'
        modules = sorted(base.glob('*.py'))
        self.assertEqual({p.stem for p in modules},
                         {'__init__','strata','recipes','preflight','d10_evaluator','hardened_gates',
                          'audit_r4_d10','synthetic_bank'})
        self.assertLessEqual(sum(p.stat().st_size for p in modules),120000)
        banned = {'subprocess','socket','urllib','http','requests','ctypes','multiprocessing',
                  'bitcoind','paper01_live'}
        sensitive = {'paper01_bank.materialize.Bank','paper01_bank.materialize.BankSession',
                     'paper01_bank.metrics_report.run_dev_bank'}
        for p in (*modules,*Path(__file__).parent.glob('*.py')):
            for node in ast.walk(ast.parse(p.read_text())):
                if isinstance(node,ast.Import):
                    names = [x.name for x in node.names]
                elif isinstance(node,ast.ImportFrom):
                    names = [f'{node.module or ""}.{x.name}' for x in node.names]
                else:
                    continue
                self.assertTrue(all(n.split('.')[0] not in banned and n not in sensitive for n in names),p)
        self.assertEqual(digest((RUNTIME/'R7_CONTRACT.md').read_bytes()),CONTRACT_PIN)
        instruments = RUNTIME.parent.parent
        self.assertEqual(list(instruments.rglob('*.pyc')),[])
        self.assertEqual(list(instruments.rglob('__pycache__')),[])


class SyntheticTests(OfflineTest):
    @classmethod
    def setUpClass(cls):
        cls.bundle = build_passing_synthetic_holdout_report()

    def test_synthetic_clean_baseline_and_independent_metrics(self):
        b = self.bundle
        evaluation = _run_d10(b)
        self.assertEqual(evaluation['verdict'],'SYNTHETIC_PASS')
        self.assertEqual(set(evaluation['sub_clauses']),{k for codes in ROWS.values() for k in codes})
        self.assertEqual(len(evaluation['sub_clauses']),32)
        self.assertTrue(all(c['status'] == 'PASS' for c in evaluation['sub_clauses'].values()))
        self.assertTrue(all(s == 'PASS' for s in evaluation['rows'].values()))
        gates = evaluate_hardened_mechanical_gates(**b)
        self.assertTrue(gates['all_mechanical_passed'],gates['gates'])
        self.assertEqual(set(gates['gates']),set(GATE_NAMES))
        self.assertTrue(gates['disclosure_scan_clean'])
        self.assertEqual(gates['disclosure_scan']['files_scanned'],32)
        self.assertEqual(gates['disclosure_scan']['raw_objects_scanned'],1)
        for obj in (b['report'],b['registry'],evaluation,gates,gates['disclosure_scan']):
            self.assertEqual({k:obj[k] for k in GOVERNANCE},GOVERNANCE)
        for batch in b['report']['execution']['batches'].values():
            self.assertLessEqual(len(batch['validation_clones']),12)
            self.assertLessEqual(batch['daemon_launches'],60)
        for name,state in b['report']['states'].items():
            cohort = state['actor_cohort']
            owners = dict.fromkeys(cohort,'actor')
            all_pairs = set(combinations(sorted(cohort),2))
            coins = {(u['txid'],u['vout']):u['value_sats']
                     for u in state['materialized_manifest']['eligible_utxos']}
            for setting,cell in state['cells'].items():
                residuals = {}
                for arm in ('D','X_D','P'):
                    p = cell['proposals'][arm]
                    if p is None or p['disposition'] != 'feasible':
                        continue
                    with self.subTest(name=name,setting=setting,arm=arm):
                        liq = cell['liquidity'][arm]
                        fee = sum(coins[tuple(op)] for op in p['inputs']) - sum(o['value_sats'] for o in p['outputs'])
                        self.assertEqual(fee,p['fee_sats'])
                        self.assertEqual(liq['residual_wallet_sats'],sum(coins.values()) -
                                         b['registry']['states'][name]['amount'] - fee)
                        residuals[arm] = liq['residual_wallet_sats']
                        for obs in OBSERVERS:
                            scored = cell['metrics'][arm]['observers'][obs]
                            links = [{pair for group in scored[key]
                                      for pair in combinations(sorted(set(group).intersection(cohort)),2)}
                                     for key in ('baseline_partition','final_partition')]
                            bcount = len(all_pairs-links[0])
                            new = len(links[1]-links[0])
                            self.assertEqual(state['baseline_metrics'][obs]['eligible_pairs_by_actor']['actor'], bcount)
                            self.assertEqual(scored['cohort']['newly_linked_eligible_pairs_by_actor']['actor'],new)
                            final = pair_counts(scored['final_partition'],cohort,owners)
                            self.assertEqual(final['TP'],len(links[1]))
                if 'D' in residuals and 'P' in residuals:
                    self.assertEqual(residuals['P']-residuals['D'],
                                     cell['proposals']['D']['fee_sats']-cell['proposals']['P']['fee_sats'])

    def test_governance_lock_precedes_report_and_registry_access(self):
        class Sentinel:
            def __getattribute__(self,name):
                raise AssertionError(name)
        with self.assertRaisesRegex(Stage0BankRefusal,'^ACCEPTANCE_HOLDOUT_NOT_AUTHORIZED$'):
            evaluate_d10_acceptance(Sentinel(),registry=Sentinel(),evaluation_mode='ACCEPTANCE_HOLDOUT')
        with self.assertRaisesRegex(Stage0BankRefusal,'EVALUATION_MODE_INVALID'):
            evaluate_d10_acceptance(Sentinel(),registry=Sentinel(),evaluation_mode='other')
        with self.assertRaisesRegex(Stage0BankRefusal,'REGISTRY_REQUIRED'):
            evaluate_d10_acceptance(self.bundle['report'],evaluation_mode=SYNTHETIC)
        for report in ({},dict(self.bundle['report'],registry_sha256='0'*64)):
            with self.subTest(report_pin=report.get('registry_sha256')), self.assertRaisesRegex(
                    Stage0BankRefusal,'REGISTRY_DIGEST_MISMATCH'):
                _run_d10(self.bundle,report)
        with self.assertRaisesRegex(Stage0BankRefusal,'SYNTHETIC_SCOPE_INVALID'):
            _run_d10(self.bundle,dict(self.bundle['report'],live_core_executed=True))
        with self.assertRaisesRegex(Stage0BankRefusal,'REGISTRY_DIGEST_MISMATCH'):
            registry = deepcopy(self.bundle['registry'])
            registry['states']['S0-03']['seen'] = False
            evaluate_d10_acceptance(self.bundle['report'],registry=registry,evaluation_mode=SYNTHETIC)

    def test_lost_opp_quote_mixed_clean_cell_and_premiums(self):
        b = self.bundle
        report = deepcopy(b['report'])
        _lose_quote(report)
        changed = _run_d10(b,report)
        self.assertEqual(set(changed['failing_sub_clauses']),{'3c','3f'})
        self.assertEqual(changed['sub_clauses']['4c']['diagnostics']['funding_share']['c10'], Fraction(29,30))
        original = _run_d10(b)
        clean = original['sub_clauses']['5d']['diagnostics']
        mixed = _cell(b['report'])['proposals']
        self.assertIsNotNone(mixed['D']['change_sats'])
        self.assertIsNone(mixed['P']['change_sats'])
        self.assertIn(('S0-03','c10'),clean['clean_cells'])
        self.assertNotIn('S0-03',clean['separating_ids']['c10'])
        premiums = original['sub_clauses']['5c']['diagnostics']['P_fee_premiums']
        self.assertGreater(premiums['S0-11']['c10'],0)
        self.assertEqual(original['sub_clauses']['5b']['status'],'PASS')
        self.assertEqual(original['verdict'],'SYNTHETIC_PASS')

    def test_every_d10_clause_has_an_adversarial_mutation(self):
        b = self.bundle

        def op_coverage(r):
            _set_opportunity(r,('S0-12','S0-13','S0-14'),'absent')

        def low_resolution(r):
            _set_opportunity(r,('S0-04','S0-15','S0-19','S0-20','S0-22'),'absent')

        def low_strong_headroom(r):
            qualifying = [n for n,s in r['states'].items()
                          if all(s['baseline_metrics'][o]['eligible_pairs_by_actor']['actor'] >= 20
                                 and s['baseline_metrics'][o]['actor_components']['actor']['headroom'] >= 3
                                 for o in OBSERVERS)]
            for n in qualifying:
                _set_headroom(r,n,C,b=19)

        def reduce_pair_gaps(r):
            for n in ('S0-12','S0-13'):
                k = _baseline(r,n,H)['actor_components']['actor']['k0']
                _set_headroom(r,n,O,k=k)

        def narrow_positive_coverage(r):
            keep = {'S0-05','S0-06','S0-10','S0-14','S0-21','S0-22',
                    'S0-23','S0-25','S0-27','S0-31','S0-32'}
            for n, row in r['states'].items():
                if row['cells']['c1']['opportunity']['opportunity_status'] == 'present':
                    c = row['cells']['c1']
                    _set_delta(c,(3 if n in {'S0-14','S0-22','S0-23','S0-25','S0-27'}
                                  else 1) if n in keep else 0)

        def low_mean(r):
            keep = {'S0-03','S0-05','S0-06','S0-09','S0-10','S0-12','S0-13','S0-14',
                    'S0-15','S0-21','S0-22','S0-25','S0-29','S0-31','S0-32'}
            for n,row in r['states'].items():
                c = row['cells']['c10']
                if c['opportunity']['opportunity_status'] == 'present':
                    _set_delta(c,2 if n in {'S0-14','S0-22'} else int(n in keep))

        def collapse_positive_bands(r):
            for row in r['states'].values():
                c = row['cells']['c10']
                if c['opportunity']['opportunity_status'] == 'present':
                    _set_delta(c,min(1,c['joins']['avoidable_component_joins']))

        def reduce_stressed_separation(r):
            for recipe in STAGE0_BANK_SPEC:
                if recipe.stratum == STRESSED:
                    _set_delta(_cell(r,recipe.state_id),0)

        def corrupt_conservation(r):
            c = _cell(r,'S0-01')
            for arm in ('D','X_D'):
                c['proposals'][arm].update(fee_sats=111, modeled_excess_cause='bnb_surplus_to_fee')
            c['liquidity']['D']['fee_sats'] = 111

        mutations = {
            '1a': (lambda r: _set(_cell(r)['opportunity']['opportunity_witnesses'][0],
                                  'proposal_hash','0'*64), {'1a'}),
            '1b': (lambda r: _set_opportunity(r,('S0-04',),'unresolved'), {'1b','4b'}),
            '1c': (lambda r: _set(_cell(r,'S0-01')['certificates'],'feasibility_status','unresolved'),
                   {'1c','4b','4d'}),
            '1d': (op_coverage,{'1d'}),
            '1e': (lambda r: _set(_cell(r)['retention'],'dropped',1),{'1e','4a'}),
            '2a': (lambda r: _cell(r)['metrics']['D']['observers'][O].pop('H_std_common_cohort'),{'2a'}),
            '2b': (lambda r: _set_headroom(r,'S0-03',O,b=0),{'2b'}),
            '2c': (lambda r: _set_headroom(r,'S0-23',H,k=3),{'2c'}),
            '2d': (low_strong_headroom,{'2d'}),
            '2e': (reduce_pair_gaps,{'2e'}),
            '2f': (lambda r: r['states']['S0-01']['baseline_full_history_cross_owner_diagnostic'][H]
                   .pop('cross_owner_pairs'),{'2f'}),
            '2g': (low_resolution,{'1d','2g','4d'}),
            '3a': (lambda r: _set(_cell(r,'S0-01')['certificates'],'minimum_component',False),{'3a'}),
            '3b': (narrow_positive_coverage,{'3b'}),
            '3c': (low_mean,{'3c'}),
            '3d': (collapse_positive_bands,{'3d'}),
            '3e': (reduce_stressed_separation,{'3e'}),
            '3f': (lambda r: _cell(r)['metrics']['P']['observers'][C]['cohort']
                   ['newly_linked_eligible_pairs_by_actor'].pop('actor'),{'3f'}),
            '3g': (lambda r: [_set_delta(_cell(r,n),1) for n in ('S0-07','S0-08')],{'3g'}),
            '3h': (_make_settings_identical,{'3h'}),
            '4a': (lambda r: _set(_cell(r)['retention'],'redraws',1),{'4a'}),
            '4b': (lambda r: _set(_cell(r)['certificates'],'exhaustive_enumeration',False),{'4b'}),
            '4c': (lambda r: _set(_cell(r,'S0-02')['proposals']['D']['error_detail'],
                                 'fault','TRANSPORT_TIMEOUT'),{'4c'}),
            '4d': (lambda r: _set(_cell(r)['retention']['deviations'],'opportunity',True),{'4d'}),
            '4e': (lambda r: _set(_cell(r)['parity'],'matched',False),{'4e'}),
            '4f': (lambda r: _set(_cell(r),'post_quote_mutations',1),{'4f'}),
            '4g': (lambda r: _set(r,'rerun_record',dict(rerun_count=1,prior_run_digest='1'*64,
                        current_run_digest='2'*64,both_runs_retained=True,first_run_fault_code=-4)),{'4g'}),
            '5a': (corrupt_conservation,{'5a'}),
            '5b': (lambda r: _set(_cell(r)['proposals']['X_D'],'bump_fee_sats',1),{'5b'}),
            '5c': (lambda r: _cell(r,'S0-01')['proposals']['D'].pop('fee_sats'),
                   {'4e','5a','5b','5c','5e'}),
            '5d': (lambda r: r['signing_validation']['S0-05']['c10'].pop('P'),{'5d'}),
            '5e': (lambda r: _cell(r)['liquidity']['D'].pop('lockup'),{'5e'}),
        }
        self.assertEqual(set(mutations),{k for v in ROWS.values() for k in v})
        for target,(mutate,fails) in mutations.items():
            with self.subTest(clause=target):
                report = deepcopy(b['report'])
                mutate(report)
                result = _run_d10(b,report)
                self.assertEqual(result['verdict'],'SYNTHETIC_FAIL')
                self.assertIn(target,fails)
                self.assertEqual(set(result['failing_sub_clauses']),fails)
                self.assertTrue(result['sub_clauses'][target]['fail_reasons'])

    def test_malformed_required_evidence_is_fail_closed(self):
        paths = (
            ('1a',('opportunity','opportunity_witnesses'),None),
            ('3a',('joins','D_objective'),False),
            ('4b',('counts','unresolved'),False),
            ('4c',('proposals','D','error_detail','message'),'timeout'),
            ('4e',('parity','diffs'),None),
            ('4f',('cache_integrity'),1),
            ('5b',('proposals','P','modeled_vsize'),None),
            ('5e',('liquidity','P','fee_sats'),None),
        )
        for clause,path,value in paths:
            with self.subTest(clause=clause):
                r = deepcopy(self.bundle['report'])
                c = _cell(r,'S0-02' if clause == '4c' else 'S0-03')
                path = (path,) if isinstance(path,str) else path
                for k in path[:-1]:
                    c = c[k]
                c[path[-1]] = value
                self.assertEqual(_run_d10(self.bundle,r)['sub_clauses'][clause]['status'],'FAIL')
        r = deepcopy(self.bundle['report'])
        _cell(r)['proposals']['D']['draw_id'] = _cell(r,'S0-04')['proposals']['D']['draw_id']
        self.assertEqual(set(_run_d10(self.bundle,r)['failing_sub_clauses']),{'4a'})
        r = deepcopy(self.bundle['report'])
        r['signing_validation']['S0-05']['c10']['D']['proposal_hash'] = '0'*64
        self.assertEqual(set(_run_d10(self.bundle,r)['failing_sub_clauses']),{'5d'})


class GateTests(OfflineTest):
    @classmethod
    def setUpClass(cls):
        cls.bundle = build_passing_synthetic_holdout_report()

    def test_all_mechanical_gate_mutations(self):
        def chain(b,name='S0-03'):
            return b['report']['execution']['chains'][name]

        def cell(b,name='S0-03'):
            return _cell(b['report'],name)

        def corrupt_d2_digest(b):
            b['report']['states']['S0-01']['prehistory_sha256'] = '0'*64

        def incomplete_chain_arm(b):
            parity = dict(matched=True,diffs=[],distinct_draws=True)
            design = {k:dict(quotes={s:dict(parity=parity) for s in SETTINGS}) for k in CHAIN_ARMS}
            design['shared_target_first']['quotes'].pop('c1')
            b['report']['chain_independence'] = dict(provisional_check=True,arms=design)

        def duplicate_wallet(b):
            rows = b['report']['states']
            rows['S0-04']['materialized_manifest']['wallet_snapshot_sha256']['S1'] = (
                    rows['S0-03']['materialized_manifest']['wallet_snapshot_sha256']['S1'])

        def duplicate_address(b):
            rows = b['report']['states']
            rows['S0-04']['materialized_manifest']['issued']['mine']['address'] = (
                    rows['S0-03']['materialized_manifest']['issued']['mine']['address'])

        def raw_corruption(b):
            key = next(iter(b['raw_objects']))
            b['raw_objects'][key] += b' '

        def wrong_response_digest(b):
            response = b'offline archive response'
            raw = canon(dict(raw_response_b64=base64.b64encode(response).decode(),
                             response_sha256=digest(b'other')))
            b['raw_objects'] = {digest(raw):raw}

        mutations = (
            ('state_materialization', lambda b: _set(chain(b)['launches'][0],'pre_auth_attested',False),
             {'state_materialization','chain_design_check','matching_restoration'}),
            ('truth_ownership_isolation',corrupt_d2_digest,{'truth_ownership_isolation'}),
            ('chain_design_check',lambda b: _set(chain(b),'datadir',chain(b,'S0-04')['datadir']),
             {'chain_design_check'}),
            ('chain_design_check',duplicate_wallet,{'chain_design_check'}),
            ('chain_design_check',duplicate_address,{'chain_design_check'}),
            ('o9_confirmed_scope_o10',lambda b: _set(cell(b),'post_quote_mutations',1),
             {'o9_confirmed_scope_o10'}),
            ('matching_restoration',lambda b: _set(cell(b)['parity'],'matched',False),{'matching_restoration'}),
            ('matching_restoration',lambda b: _set(cell(b)['parity'],'diffs',['fee']),{'matching_restoration'}),
            ('matching_restoration',incomplete_chain_arm,{'matching_restoration','chain_design_check'}),
            ('retention_classification_integrity',lambda b: cell(b)['retention'].pop('deviations'),
             {'retention_classification_integrity'}),
            ('surplus_cache_invariant_integrity',lambda b: _set(cell(b),'cache_integrity',False),
             {'surplus_cache_invariant_integrity'}),
            ('p_search_certification',lambda b: _set(cell(b)['certificates'],'complete_lexicographic_optimum',False),
             {'p_search_certification'}),
            ('exhaustive_vs_bnb_validation',lambda b: _set(cell(b),'exact_control_draws',6),
             {'exhaustive_vs_bnb_validation'}),
            ('unresolved_blocking_control',lambda b: _set(b['report']['unresolved_controls']['same_component'],
                                                         'passed',False),{'unresolved_blocking_control'}),
            ('disclosure_hygiene',lambda b: _set(b['report'],'leak',b['passwords'][0]),{'disclosure_hygiene'}),
            ('disclosure_hygiene',raw_corruption,{'disclosure_hygiene'}),
            ('disclosure_hygiene',wrong_response_digest,{'disclosure_hygiene'}),
            ('registration_prep_budget',lambda b: _set(chain(b),'signing_dispatches',39),
             {'registration_prep_budget'}),
            ('registration_prep_budget',lambda b: b['report']['execution']['chains'].pop('S0-03'),
             {'registration_prep_budget','state_materialization','matching_restoration','chain_design_check'}),
            ('registration_prep_budget',lambda b: _set(b['report']['execution']['batches']['batch_1'],
                                                       'daemon_launches',61),{'registration_prep_budget'}),
            ('registration_prep_budget',lambda b: _set(chain(b),'funding_dispatches',193),
             {'registration_prep_budget'}),
        )
        self.assertEqual({target for target,_,_ in mutations},set(GATE_NAMES))
        clean = self.bundle
        # Real D2 runs are tested below and by the clean integrated fixture.
        # Reuse their result for mutations that do not alter D2 evidence.
        for index,(target,mutate,expected) in enumerate(mutations):
            with self.subTest(gate=target,index=index):
                b = dict(clean,report=deepcopy(clean['report']),raw_objects=dict(clean['raw_objects']))
                mutate(b)
                if target == 'truth_ownership_isolation':
                    gates = evaluate_hardened_mechanical_gates(**b)
                else:
                    with patch('paper01_stage0_bank.hardened_gates.run_d2_audits',return_value=(
                            b'',dict.fromkeys(SETTINGS,{'passed':True}),{'zero_non_actor_bridging':True},
                            dict(passed=True,split_pairs=[1],merged_pairs=[1]))):
                        gates = evaluate_hardened_mechanical_gates(**b)
                self.assertFalse(gates['all_mechanical_passed'])
                self.assertEqual({k for k,v in gates['gates'].items() if v == 'FAIL'},expected)
                self.assertIs(gates['disclosure_scan_clean'],target != 'disclosure_hygiene')

    def test_d2_audits_are_executed_in_run_and_reject_failures(self):
        b = self.bundle
        prefix = 'paper01_stage0_bank.preflight.'
        probes = (
            ('audit_d2_parity',dict(passed=False)),
            ('check_zero_non_actor_bridging',dict(zero_non_actor_bridging=False)),
            ('audit_d2_metamorphic',dict(passed=False)),
        )
        for name,result in probes:
            with self.subTest(audit=name), patch(prefix+name,return_value=result) as audit:
                gates = evaluate_hardened_mechanical_gates(**b)
                self.assertTrue(audit.called)
                self.assertEqual(gates['gates']['truth_ownership_isolation'],'FAIL')
        altered = deepcopy(b['d2_audit_inputs']['S0-01'])
        altered['aliases_b'] = altered['aliases_a']
        inputs = dict(b['d2_audit_inputs'],**{'S0-01':altered})
        gate = evaluate_hardened_mechanical_gates(**dict(b,d2_audit_inputs=inputs))
        self.assertEqual(gate['gates']['truth_ownership_isolation'],'FAIL')

    def test_two_pass_disclosure_scanner_and_invalid_frame(self):
        b = self.bundle
        with self.assertRaisesRegex(Stage0BankRefusal,'STAGE0_FRAME_MISMATCH'):
            scan_stage0_bundle(b['report'],b['files'],b['raw_objects'],b['passwords'],frame=b'invalid\x00')
        with patch('paper01_stage0_bank.hardened_gates.scan_stage0_bundle',
                   side_effect=lambda *args: scan_stage0_bundle(*args,frame=b'bad\x00')):
            invalid = evaluate_hardened_mechanical_gates(**b)
        self.assertEqual(invalid['disclosure_hygiene'],'FAIL')
        self.assertFalse(invalid['disclosure_scan_clean'])
        scan_flags = []
        def scan(report,*args):
            scan_flags.append((report['disclosure_scan_clean'],report['disclosure_hygiene']))
            if len(scan_flags) == 2:
                raise Stage0BankRefusal('SECOND_SCAN_FAILED')
            return scan_stage0_bundle(report,*args,frame=FRAME_R7)
        with patch('paper01_stage0_bank.hardened_gates.scan_stage0_bundle',side_effect=scan):
            gates = evaluate_hardened_mechanical_gates(**b)
        self.assertEqual(scan_flags,[(False,'FAIL'),(True,'PASS')])
        self.assertEqual(gates['disclosure_hygiene'],'FAIL')
        self.assertFalse(gates['disclosure_scan_clean'])

    def test_scan_detects_secret_in_decoded_archive_and_in_file(self):
        b = self.bundle
        leaked = canon(dict(label=b['passwords'][0]))
        escaped = leaked.replace(b'synthetic-',b'syn' + bytes([92]) + b'u0074hetic-')
        raw = canon(dict(raw_response_b64=base64.b64encode(escaped).decode(),response_sha256=digest(escaped)))
        for files,archive in (({'artifact.json':leaked},b['raw_objects']),
                              (b['files'],{digest(raw):raw})):
            with self.assertRaises(Stage0BankRefusal):
                scan_stage0_bundle(b['report'],files,archive,b['passwords'])

    def test_pair340_closure_regressions(self):
        b = self.bundle
        # 1. Opus #1: lost D quote + post-hoc absent relabel without collapsing catalogue fails 1a.
        r = deepcopy(b['report'])
        _lose_quote(r, 'S0-04', 'c10')
        c = _cell(r, 'S0-04', 'c10')
        c['opportunity']['opportunity_status'] = 'absent'
        c['retention']['deviations']['opportunity'] = True
        res = _run_d10(b, r)
        self.assertEqual(res['verdict'], 'SYNTHETIC_FAIL')
        self.assertIn('1a', res['failing_sub_clauses'])

        # 2. Opus #2: DEVELOPMENT_SANITY_CHECK refuses holdout scope and 32-state S0 reports.
        r_hold = deepcopy(b['report'])
        r_hold.update(verdict_scope='ACCEPTANCE_HOLDOUT', live_core_executed=True, r4_manifest_sha256=MANIFEST_PIN)
        with self.assertRaisesRegex(Stage0BankRefusal, 'ACCEPTANCE_HOLDOUT_NOT_AUTHORIZED'):
            evaluate_d10_acceptance(r_hold, registry=b['registry'], evaluation_mode=DEVELOPMENT)
        r_dev32 = deepcopy(b['report'])
        r_dev32.update(verdict_scope='OTHER', r4_manifest_sha256=MANIFEST_PIN)
        reg32 = deepcopy(b['registry'])
        reg32.pop('registry_sha256')
        reg32['r4_manifest_sha256'] = MANIFEST_PIN
        reg32['registry_sha256'] = checksum(reg32)
        with self.assertRaisesRegex(Stage0BankRefusal, 'DEVELOPMENT_SCOPE_INVALID'):
            evaluate_d10_acceptance(r_dev32, registry=reg32, evaluation_mode=DEVELOPMENT)
        dev_reg = dict(GOVERNANCE, r4_manifest_sha256=MANIFEST_PIN,
                       states={f'DEV-{i:02}': dict(split='development') for i in range(1, 11)})
        dev_reg['registry_sha256'] = checksum(dev_reg)
        with self.assertRaisesRegex(Stage0BankRefusal, 'DEVELOPMENT_SCOPE_INVALID'):
            evaluate_d10_acceptance(r_dev32, registry=dev_reg, evaluation_mode=DEVELOPMENT)

        # 3. Neon #1 + Opus #3: SYNTHETIC_FIXTURE_ONLY rejects promoted governance and missing simulated flags.
        for patch_fn in (
            lambda rep: rep.update(p_information_status='information_matched_under_D2'),
            lambda rep: rep.update(acceptance_holdout_evaluated=True),
            lambda rep: rep.update(stage0_frozen=True),
            lambda rep: rep.update(release_authorized=True),
            lambda rep: rep.update(simulated=False),
            lambda rep: rep['states']['S0-03'].update(simulated=False),
            lambda rep: _cell(rep, 'S0-03').update(simulated=False),
            lambda rep: _cell(rep, 'S0-03')['proposals']['D'].pop('simulated_test_vector'),
        ):
            r_bad = deepcopy(b['report'])
            patch_fn(r_bad)
            with self.assertRaisesRegex(Stage0BankRefusal, 'SYNTHETIC_SCOPE_INVALID'):
                _run_d10(b, r_bad)

        # 4. Neon #2: 4e fails closed when zero D cells are funded.
        r_empty = deepcopy(b['report'])
        r_empty['states'] = {}
        self.assertEqual(_run_d10(b, r_empty)['sub_clauses']['4e']['status'], 'FAIL')

        # 5. Neon #3: modeled_weight rejects booleans and vsize mismatch (5b/5d).
        r_wb = deepcopy(b['report'])
        _cell(r_wb, 'S0-05', 'c10')['proposals']['D']['modeled_weight'] = True
        r_wb['signing_validation']['S0-05']['c10']['D']['final_weight'] = 1
        res_wb = _run_d10(b, r_wb)
        self.assertTrue({'5b', '5d'} <= set(res_wb['failing_sub_clauses']))
        r_wi = deepcopy(b['report'])
        _cell(r_wi, 'S0-05', 'c10')['proposals']['D']['modeled_weight'] = 999999999
        r_wi['signing_validation']['S0-05']['c10']['D']['final_weight'] = 999999
        self.assertIn('5b', _run_d10(b, r_wi)['failing_sub_clauses'])

        # 6. Neon #4: bool-as-int rejected in 1a L1_components and 2a H_std_common_cohort.
        r_b1 = deepcopy(b['report'])
        c3 = _cell(r_b1, 'S0-03', 'c10')
        m1 = str(next(w['mask'] for w in c3['opportunity']['opportunity_witnesses'] if w['L1'] == 1))
        c3['catalogue']['exact'][m1]['L1_components'] = True
        c3['catalogue_sha256'] = checksum(c3['catalogue'])
        self.assertIn('1a', _run_d10(b, r_b1)['failing_sub_clauses'])
        r_b2 = deepcopy(b['report'])
        _cell(r_b2, 'S0-01', 'c10')['metrics']['D']['observers'][C]['H_std_common_cohort'][
            'eligible_pairs_by_actor']['actor'] = False
        self.assertIn('2a', _run_d10(b, r_b2)['failing_sub_clauses'])

        # 7. Opus #4: phantom UTXO and missing available flag fail 5b/5e.
        r_ph = deepcopy(b['report'])
        r_ph['states']['S0-03']['materialized_manifest']['eligible_utxos'].append(
            dict(txid='f'*64, vout=9, address=r_ph['states']['S0-03']['actor_cohort'][0],
                 value_sats=50000, confirmations=5, available=True, reserved=False))
        for cell in r_ph['states']['S0-03']['cells'].values():
            for arm in ('D', 'X_D', 'P'):
                cell['liquidity'][arm]['unspent_input_sats'] += 50000
                cell['liquidity'][arm]['residual_wallet_sats'] += 50000
        self.assertTrue({'5b', '5e'} <= set(_run_d10(b, r_ph)['failing_sub_clauses']))
        r_av = deepcopy(b['report'])
        r_av['states']['S0-03']['materialized_manifest']['eligible_utxos'][0].pop('available')
        self.assertTrue({'5b', '5e'} <= set(_run_d10(b, r_av)['failing_sub_clauses']))

        # 8. Neon #5: empty passwords rejected by scanner and mechanical gates.
        with self.assertRaisesRegex(Stage0BankRefusal, 'STAGE0_SCAN_PASSWORD_INVALID'):
            scan_stage0_bundle(b['report'], b['files'], b['raw_objects'], ())
        with patch('paper01_stage0_bank.hardened_gates.run_d2_audits', return_value=(
                b'', dict.fromkeys(SETTINGS, {'passed': True}), {'zero_non_actor_bridging': True},
                dict(passed=True, split_pairs=[1], merged_pairs=[1]))):
            g_pw = evaluate_hardened_mechanical_gates(**dict(b, passwords=()))
            self.assertEqual(g_pw['disclosure_hygiene'], 'FAIL')
            self.assertFalse(g_pw['disclosure_scan_clean'])
            # 9. Neon #6: duplicate validation-clone PID fails chain_design_check.
            r_pid = deepcopy(b['report'])
            clone = next(iter(r_pid['execution']['batches']['batch_1']['validation_clones'].values()))
            clone['identity'] = deepcopy(r_pid['execution']['chains']['S0-01']['launches'][0]['identity'])
            g_pid = evaluate_hardened_mechanical_gates(**dict(b, report=r_pid))
            self.assertEqual(g_pid['gates']['chain_design_check'], 'FAIL')


def tearDownModule():
    if DENIED:
        raise AssertionError(DENIED)
    print('R7 offline audit DENIED=[]')
