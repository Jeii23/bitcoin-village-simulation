"""Deterministic solver controls and one retained live Core development-bank run."""
from dataclasses import asdict
from pathlib import Path
import os
import tempfile
import unittest

from paper01_durable.derive import canon
from paper01_live.attestation import port_has_listener
from paper01_live.live_runner import BITCOIND
from paper01_o9_cases.harness import Dispatch, response
from paper01_static.public import PublicExport
from tests_o9_cases.test_o9_14cases import nodes

from paper01_bank import BankRefusal, DEVELOPMENT_BANK_SPEC, run_dev_bank
from paper01_bank.materialize import INSUFFICIENT, Preparation, failed_disposition, prepare_bundle
from paper01_bank.metrics_report import (D10_ROWS, GOVERNANCE, MECHANICAL, code_inventory,
                                         unresolved_control, verify_export)
from paper01_bank.solver_p import (L1, L2, L3, VALUE, Coin, Search, Universe, dominance,
                                   min_fee_lb, opportunity, solve_p)


def output(vout, address, value):
    return dict(vout=vout, address=address, script_id='script_' + address,
                script_type='P2WPKH', value_sats=value)


def transaction(txid, height, spent, outs):
    return dict(id=txid, coinbase=not spent, height=height, position=0,
                inputs=[dict(transaction=t, vout=v) for t, v in spent],
                outputs=[output(i, a, v) for i, (a, v) in enumerate(outs)])


def fixture():
    txs = [
        transaction('cb', 1, (), [('miner', 200000)]),
        transaction('split', 2, [('cb', 0)], [('s1', 14200), ('s2', 7200), ('s3', 8200),
                                               ('remainder', 170200)]),
        transaction('first', 3, [('split', 0)], [('a1', 14000)]),
        transaction('second', 4, [('split', 1)], [('a2', 7000)]),
        transaction('third', 5, [('split', 2)], [('a3', 8000)]),
        transaction('prior', 6, [('third', 0)], [('payee', 3000), ('change', 4800)]),
    ]
    prep = Preparation(registered={
        'miner': ('technical', 'coinbase'), 'remainder': ('technical', 'change'),
        **{f's{i}': (f'src_{i}', 'source_funding') for i in (1, 2, 3)},
        **{f'a{i}': ('actor', 'receipt') for i in (1, 2, 3)},
        'payee': ('prior_payee', 'payment'), 'change': ('actor', 'change'),
        'unused_payee': ('unused', 'payment'), 'unused_change': ('actor', 'change'),
    }, receipts=[(('first', 0), 'rcpt_1'), (('second', 0), 'rcpt_2'), (('prior', 1), None)],
       own_changes=[(('a3',), 'change')])
    coins = [Coin(('first', 0), 'a1', 14000), Coin(('second', 0), 'a2', 7000),
             Coin(('prior', 1), 'change', 4800)]
    return PublicExport.from_mapping(dict(transactions=txs)), prep, ('a1', 'a2', 'a3', 'change'), 'prior', coins


class FakeFunder:
    amount = 10000

    def __init__(self, coins, unresolved=()):
        self.values = {coin.outpoint: coin.value_sats for coin in coins}
        self.unresolved = unresolved

    def __call__(self, points):
        total = sum(self.values[point] for point in points)
        fee = min_fee_lb(len(points)) + 33
        disposition = ('unresolved' if points in self.unresolved else 'feasible'
                       if total >= self.amount + fee else 'conclusively_infeasible')
        return dict(disposition=disposition, fee_sats=fee, change_sats=total - self.amount - fee,
                    construction_key=str(points), draw_id=str(points), raw_dispatch_sha256='mock',
                    proposal_hash='mock')


def snapshot_inputs(inputs):
    public, baseline, coins, receipts, own = inputs
    return canon(dict(public=public.to_mapping(), baseline=baseline, coins=[asdict(c) for c in coins],
                      receipts=sorted(receipts.items()), own_change=own))


class OfflineControls(unittest.TestCase):
    def test_truth_relabel_from_materialization(self):
        inputs, raw, cohort, truth = prepare_bundle(
            *fixture(), source_aliases={'src_3': 'src_2'})
        relabel = dict(src_1='merged', src_2='merged', src_3='split_from_merged')
        alternate, raw_alt, _, truth_alt = prepare_bundle(*fixture(), source_aliases=relabel)
        original_owners, alternate_owners = dict(truth.owners), dict(truth_alt.owners)
        self.assertEqual(original_owners['s2'], original_owners['s3'])
        self.assertNotEqual(alternate_owners['s2'], alternate_owners['s3'])
        self.assertEqual(alternate_owners['s1'], alternate_owners['s2'])
        self.assertNotEqual(truth.owners, truth_alt.owners)
        self.assertEqual(truth.own_outputs.outpoints, truth_alt.own_outputs.outpoints)
        self.assertEqual(set(raw['addresses']), set(raw_alt['addresses']))
        self.assertNotIn('unused_payee', raw['addresses'])
        self.assertNotIn('unused_change', raw['addresses'])
        self.assertEqual(cohort['actors']['actor'], ['a1', 'a2', 'a3', 'change'])
        self.assertEqual(snapshot_inputs(inputs), snapshot_inputs(alternate))
        solutions = [solve_p(*data, FakeFunder(data[2])) for data in (inputs, alternate)]
        first, second = solutions
        self.assertIn(('a3', 'change'), first.universe.augmented)
        self.assertEqual(first.universe.augmented, second.universe.augmented)
        for result in solutions:
            result.timings_ms.clear()
        self.assertEqual(canon(first.catalogue()), canon(second.catalogue()))
        self.assertEqual(first.best, second.best)

    def test_fee_and_prefix_bounds(self):
        self.assertEqual(min_fee_lb(1), 108)
        self.assertLess(min_fee_lb(16), 1126)
        for n in range(1, 17):
            self.assertGreaterEqual(min_fee_lb(n), 41 + 67 * n)
        best = (2, 3, min_fee_lb(2), 100, ())
        self.assertEqual(dominance((3, 1), 2, best), L1)
        self.assertEqual(dominance((2, 4), 2, best), L2)
        self.assertEqual(dominance((2, 3), 3, best), L3)
        self.assertIsNone(dominance((1, 5), 3, best))
        self.assertIsNone(dominance((2, 2), 3, best))
        self.assertIsNone(dominance((2, 3), 2, best))
        inputs, *_ = prepare_bundle(*fixture())
        result = solve_p(*inputs, FakeFunder(inputs[2]))
        self.assertGreater(result.catalogue()['pruning_counts'][VALUE], 0)
        self.assertTrue(result.exhaustive_valid)
        self.assertEqual(len(result.exact), 7)

    def test_unresolved_control(self):
        control = unresolved_control()
        for label, result in control.items():
            with self.subTest(label=label):
                self.assertTrue(result['passed'])
                self.assertEqual(result['unresolved_disposition'], 'unresolved')
                self.assertTrue(result['no_automatic_fallback'])
                self.assertEqual(result['partial_coverage'], 7)
                self.assertEqual(result['retained_catalogue']['counts']['unresolved'], 1)
                self.assertFalse(result['complete_lexicographic_optimum'])
        self.assertFalse(control['lower_component']['minimum_component'])
        self.assertTrue(control['same_component']['minimum_component'])

    def test_three_state_opportunity(self):
        inputs, *_ = prepare_bundle(*fixture())
        universe = Universe(*inputs)
        fake = FakeFunder(inputs[2])
        full = solve_p(*inputs, fake)
        witnessed = opportunity(full)
        self.assertEqual(witnessed['opportunity_status'], 'present')
        self.assertEqual([w['L1'] for w in witnessed['opportunity_witnesses']], [1, 2])
        limited = Search(universe, fake)
        limited.solve(exhaustive=False)
        self.assertEqual(opportunity(limited)['opportunity_status'], 'unresolved')
        only = inputs[2][:1]
        reduced = (*inputs[:2], only, {only[0].outpoint: 'rcpt_1'}, inputs[4])
        self.assertEqual(opportunity(solve_p(*reduced, FakeFunder(only)))['opportunity_status'], 'absent')
        fake.amount = 100000
        self.assertEqual(opportunity(solve_p(*inputs, fake))['opportunity_status'], 'absent')

    def test_closed_rpc_error_taxonomy(self):
        raw = canon(dict(jsonrpc='2.0', id=1, error=dict(code=-4, message=INSUFFICIENT + ' exactly')))
        for http, expected in ((200, 'conclusively_infeasible'), (500, 'unresolved')):
            state, result, error = response(raw, http, 1)
            reply = Dispatch(state, result, error, 'raw', 1, None)
            self.assertEqual(failed_disposition(reply), expected)
        for code, message in ((-4, 'Insufficient funds'), (-8, INSUFFICIENT)):
            reply = Dispatch('RPC_ERROR', None, dict(code=code, message=message), 'raw', 1, None)
            self.assertEqual(failed_disposition(reply), 'unresolved')


class LiveBank(unittest.TestCase):
    def test_development_bank(self):
        initial_nodes = nodes()
        initial_dirs = set(Path('/tmp').glob('bvs-paper01-*'))
        before = code_inventory()
        package = Path(__file__).resolve().parents[1] / 'paper01_bank'
        self.assertLessEqual(len(before), 6)
        self.assertLessEqual(sum(p.stat().st_size for p in package.glob('*.py')), 100000)
        with tempfile.TemporaryDirectory() as directory:
            export = os.environ.get('PAPER01_R4_EXPORT')
            root = Path(directory) / 'work'
            report = run_dev_bank(BITCOIND, export_dir=export, work_root=root)
            self.assertFalse(root.exists())
            self.assertFalse(port_has_listener())
            self.assertEqual(nodes(), initial_nodes)
            self.assertEqual(set(Path('/tmp').glob('bvs-paper01-*')), initial_dirs)
            self.assertEqual(report['code_files'], before)
            self.assertEqual(code_inventory(), before)
            self.assertTrue(report['integrity_passed'], report['gates'])
            self.assertTrue(all(report['gates'][gate] == 'PASS' for gate in MECHANICAL))
            self.assertTrue(all(report['gates'][gate] == 'REPORT-ONLY (D10 OPEN)' for gate in D10_ROWS))
            self.assertEqual({k: report[k] for k in GOVERNANCE}, GOVERNANCE)
            self.assertEqual(set(report['states']), set(DEVELOPMENT_BANK_SPEC))
            self.assertEqual(sum(report['opportunity_totals'].values()), 20)
            cells = [cell for s in report['states'].values() for cell in s['cells'].values()]
            self.assertEqual(sum(cell['exact_control_draws'] for cell in cells), 264)
            if export:
                dest = Path(export)
                before_export = verify_export(dest, report['code_digest'])
                with self.assertRaisesRegex(BankRefusal, '^EXPORT_EXISTS$'):
                    run_dev_bank(BITCOIND, export_dir=dest, work_root=root)
                self.assertEqual(verify_export(dest, report['code_digest']), before_export)
                self.assertFalse(root.exists())
            print('R4', report['code_digest'], report['opportunity_totals'],
                  report['execution']['funding_dispatches'], report['execution']['elapsed_ms'])
