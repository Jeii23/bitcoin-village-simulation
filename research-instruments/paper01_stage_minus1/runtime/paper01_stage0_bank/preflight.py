"""Offline history, analytical exact funding, and A3 structural certification."""
from collections import Counter
from collections.abc import Mapping
from fractions import Fraction
from itertools import combinations
from statistics import median_low, median_high
from types import SimpleNamespace

from paper01_bank.bank_spec import PREP_FEE, change_position
from paper01_bank.materialize import Preparation, normalize_partition, prepare_bundle
from paper01_bank.metrics_report import baseline_metrics
from paper01_bank.solver_p import Coin, min_fee_lb, opportunity, solve_p
from paper01_readiness import (
    ObservationInput, audit_d2_metamorphic, audit_d2_parity, audit_d3_ordering,
    audit_d4_factorial_neutrality, audit_d4_manual_neutrality, audit_tag_mirroring,
    check_zero_non_actor_bridging, decode_bech32_p2wpkh, encode_bech32_p2wpkh,
    render_observation,
)
from paper01_static.metrics import pair_counts
from paper01_static.observers import OBSERVERS, cioh_only, h_std, oracle_own_output
from paper01_static.public import PublicExport

from . import GOVERNANCE, checksum, require
from .recipes import (
    CAPS, LARGE, OWN, SMALL, STRESSED, TAGGED, STAGE0_BANK_SPEC,
    _groups, prep_plan, register_prospective_bank,
)

H, C, O = OBSERVERS
INSUFFICIENT_MESSAGES = ('Insufficient funds',
                        'The preselected coins total amount does not cover the transaction target')


class AnalyticalP2WPKHFunder:
    """Exact-set model restricted to the verified Core v30.3 fee regime."""

    def __init__(self, amount, coins, *, recipient=None, change=None, position=1,
                 namespace='offline'):
        self.amount = amount
        self.values = dict(coins) if isinstance(coins, Mapping) else {
            c.outpoint: c.value_sats for c in coins}
        self.recipient = recipient or encode_bech32_p2wpkh(bytes.fromhex('01' * 20))
        self.change = change or encode_bech32_p2wpkh(bytes.fromhex('02' * 20))
        self.position = position
        self.namespace = namespace

    def __call__(self, points):
        points = tuple(sorted(tuple(p) for p in points))
        n = len(points)
        require(1 <= n <= 16 and len(set(points)) == n
                and all(p in self.values for p in points), 'FUNDER_INPUTS_INVALID')
        total = sum(self.values[p] for p in points)
        v1 = (166 + 271*n + 3) // 4
        v2 = v1 + 31
        excess = total - self.amount
        ok = excess >= 68*n + 42
        with_change = ok and excess - v2 >= 980
        fee = (v2 if with_change else excess) if ok else None
        change = excess - v2 if with_change else None
        outputs = []
        if ok:
            outputs.append(self._output(self.recipient, self.amount, 'recipient'))
        if with_change:
            outputs.insert(self.position, self._output(self.change, change, 'change'))
        for i, output in enumerate(outputs):
            output['position'] = i
        selection = checksum([self.namespace, self.amount, points])
        construction = checksum([selection, self.recipient, self.change, self.position])
        row = dict(disposition='feasible' if ok else 'conclusively_infeasible',
                   inputs=points if ok else (), submitted_set=points, outputs=outputs,
                   input_sum_sats=total if ok else None, fee_sats=fee, change_sats=change,
                   modeled_vsize=(v2 if with_change else v1) if ok else None,
                   modeled_weight=166 + 271*n + 124*with_change if ok else None,
                   bump_fee_sats=0, simulated_funder=True,
                   modeled_excess_cause=('exact_with_change' if with_change else
                       'exact_no_change' if fee == v1 else 'bnb_surplus_to_fee') if ok else None,
                   selection_key=selection, construction_key=construction,
                   draw_id=f'{self.namespace}/{selection}',
                   raw_dispatch_sha256=checksum(['simulated', construction]))
        row['proposal_hash'] = checksum(row) if ok else None
        if not ok:
            row['error_detail'] = dict(code=-4, message=INSUFFICIENT_MESSAGES[0])
        return row

    @staticmethod
    def _output(address, value, role):
        return dict(address=address, value_sats=value, role=role,
                    script_hex=decode_bech32_p2wpkh(address))


class _History:
    def __init__(self, state_id):
        self.name = state_id
        self.prep = Preparation()
        self.txs = []
        self.heights = Counter()

    def issue(self, label, owner, purpose):
        program = bytes.fromhex(checksum([self.name, 'address', label])[:40])
        address = encode_bech32_p2wpkh(program)
        self.prep.issued[label] = dict(address=address, owner=owner)
        self.prep.registered[address] = owner, purpose
        return address

    def addr(self, label):
        return self.prep.issued[label]['address']

    def add(self, height, inputs, outputs):
        position = self.heights[height]
        txid = checksum([self.name, 'transaction', height, position])
        self.heights[height] += 1
        self.txs.append(dict(
            id=txid, height=height, position=position, coinbase=not inputs,
            inputs=[dict(transaction=t, vout=n) for t, n in inputs],
            outputs=[dict(vout=i, address=self.addr(label), value_sats=value,
                          script_type='P2WPKH', script_id=decode_bech32_p2wpkh(self.addr(label)))
                     for i, (label, value) in enumerate(outputs)]))
        return txid


def _default(row):
    ok = row['disposition'] == 'feasible'
    return dict(disposition=row['disposition'], feasible=ok,
                canonical_inputs=list(row['inputs']),
                outputs=[dict(position=o['position'], address=o['address'],
                              value_sats=o['value_sats'],
                              role='payment' if o['role'] == 'recipient' else 'change')
                         for o in row['outputs']],
                fee_sats=row['fee_sats'], modeled_vsize=row['modeled_vsize'],
                error_code=None if ok else 'D_QUOTE_UNAVAILABLE',
                selection_key=row['selection_key'], construction_key=row['construction_key'],
                proposal_hash=row['proposal_hash'])


def materialize_recipe_offline(recipe):
    plans = prep_plan(recipe)
    r = recipe
    history = _History(r.state_id)
    prep = history.prep
    addr = history.addr
    height = 104 + max((d for d, _, _ in plans), default=0)
    own_labels = {h.change_label for h in r.own_changes}
    for label in r.cohort:
        history.issue(label, 'actor', 'change' if label in own_labels else 'receipt')
    history.issue('fresh_change', 'actor', 'change')
    history.issue('recipient', 'payee_target', 'payment')
    history.issue('mine', 'technical', 'coinbase')
    history.issue('technical_change', 'technical', 'change')
    history.issue('drain', 'technical', 'receipt')
    for h in r.own_changes:
        history.issue(h.payee_label, f'source_{h.payee_label}', 'payment')

    initial = None
    for block in range(1, height + 2):
        # All prehistory blocks include a coinbase, and only height 1 is spent.
        tx = history.add(block, (), [('mine', 5_000_000_000)])
        if initial is None:
            initial = (tx, 0)
    prior_labels = dict(r.prior)
    transfers = [(f'old_{a}', a, v, 103, None) for a, v in r.prior]
    transfers.extend((f'live_{i}', a, v, height+1 if a in prior_labels else 103, tag)
                     for i, (a, v, tag) in enumerate(r.live) if a not in own_labels)
    for i in range(r.extra_non_actor_sources):
        label = f'extra_{i}'
        history.issue(label, f'source_{label}', 'receipt')
        transfers.append((label, label, 5000, 103, None))
    split_outputs = []
    for key, _, value, _, _ in transfers:
        label = f'fund_{key}'
        history.issue(label, f'source_{key}', 'source_funding')
        split_outputs.append((label, value + PREP_FEE))
    if r.seen:
        split_outputs.append(('recipient', 2000))
    split_outputs.extend((h.payee_label, 2000) for h in r.own_changes if h.payee_seen)
    split_outputs.append(('technical_change', 5_000_000_000 - PREP_FEE -
                          sum(v for _, v in split_outputs)))
    split = history.add(102, [initial], split_outputs)
    spent_points = {}
    coins, spends, coin_heights = {}, [], {}
    live_points = {}

    def keep(index, point, label, value, tag, block):
        live_points[index] = point
        coins[point] = Coin(point, addr(label), value)
        coin_heights[point] = block
        prep.receipts.append((point, tag))

    sources = [f'source_{key}' for key, *_ in transfers]
    require(len(sources) >= 3, 'METAMORPHIC_SOURCE_COUNT')

    for i, (key, label, value, block, tag) in enumerate(transfers):
        point = history.add(block, [(split, i)], [(label, value)]), 0
        if key.startswith('old_'):
            spent_points[label] = point
        elif key.startswith('live_'):
            keep(int(key[5:]), point, label, value, tag, block)

    def record(tx, block, points, labels, change=None, vout=None):
        spends.append(dict(txid=tx, height=block, position=history.heights[block]-1,
                           input_outpoints=sorted(points), spent_addresses=sorted(map(addr, labels)),
                           own_change_address=None if change is None else addr(change),
                           own_change_vout=vout))

    for group in r.cospends:
        points = [spent_points[a] for a in group]
        tx = history.add(104, points, [('drain', sum(prior_labels[a] for a in group) - PREP_FEE)])
        record(tx, 104, points, group)
    for h, (depth, value, terminal) in zip(r.own_changes, plans):
        block = 104 + depth
        points = [spent_points[h.parent_label]]
        tx = history.add(block, points, [(h.payee_label, h.payment_sats), (h.change_label, value)])
        spent_points[h.change_label] = point = tx, 1
        prep.own_changes.append(((addr(h.parent_label),), addr(h.change_label)))
        record(tx, block, points, (h.parent_label,), h.change_label, 1)
        if terminal:
            index = next(i for i, (a, _, _) in enumerate(r.live) if a == h.change_label)
            keep(index, point, h.change_label, value, None, block)

    txs = sorted(history.txs, key=lambda tx: (tx['height'], tx['position']))
    public = PublicExport.from_mapping(dict(transactions=txs))
    baseline = txs[-1]['id']
    cohort_addresses = tuple(sorted(addr(a) for a in r.cohort))
    coins = tuple(coins[p] for p in sorted(coins))
    p_inputs, truth, cohort, validated = prepare_bundle(public, prep, cohort_addresses, baseline, coins)
    funder = AnalyticalP2WPKHFunder(r.amount, coins, recipient=addr('recipient'),
                                     change=addr('fresh_change'), position=change_position(r.state_id),
                                     namespace=r.state_id)
    proposal = funder(c.outpoint for c in coins)
    policy = dict(requested_fee_rate_sat_vb=1, manual_exact_fee_sat_vb=None,
                  script_type='P2WPKH', confirmed_only=True, input_override_allowed=False,
                  manual_mode=False, max_attempts=1, remaining_attempts=1,
                  remaining_token_budget=65536, consolidation_setting='c10')
    obs = ObservationInput(
        state_id=r.state_id, scenario_id=r.state_id, actor_id='S1', obligation_id='payment',
        recipient_address=addr('recipient'), amount_sats=r.amount, decision_slot=height+1,
        deadline_slot=height+1, public_history=public.to_mapping()['transactions'],
        baseline_after_tx=baseline, owned_addresses=tuple(sorted((*cohort_addresses, addr('fresh_change')))),
        fresh_owned_destinations=(addr('fresh_change'),),
        eligible_utxos=[dict(txid=c.outpoint[0], vout=c.outpoint[1], address=c.address,
                             value_sats=c.value_sats, confirmations=height+2-coin_heights[c.outpoint],
                             available=True, reserved=False) for c in coins],
        local_receipt_records=dict(prep.receipts), local_spend_records=spends, prior_actions=[],
        default_proposal=_default(proposal), policy=policy,
        presentation=dict(mode='canonical', variant='canonical'))
    aliases_a = {key: 'source_merged_a' for key in sources[:2]}
    aliases_b = {key: 'source_merged_b' for key in sources[1:3]}
    extra = dict(funder=funder, aliases_a=aliases_a, aliases_b=aliases_b, tip_height=height+1,
                 label_by_address={addr(a): a for a in r.cohort},
                 historical_spends=spends,
                 live_outpoints=tuple(live_points[i] for i in range(len(r.live))))
    return public, prep, cohort_addresses, baseline, coins, p_inputs, obs, truth, cohort, validated, extra


def _state_view(recipe, materialized):
    public, prep, _, _, _, p_inputs, _, truth, cohort, validated, extra = materialized
    return SimpleNamespace(
        name=recipe.state_id, public=public, prep=prep, p_inputs=p_inputs, truth=truth,
        cohort=cohort, validated=validated, tip={'height': extra['tip_height']},
        intent=SimpleNamespace(recipient=prep.issued['recipient'],
                               change=prep.issued['fresh_change']))


def check_fee_window(recipe):
    values = [value for _, value, _ in recipe.live]
    for n in range(1, len(values)+1):
        lower = recipe.amount + min_fee_lb(n)
        upper = recipe.amount + 68*n + 42
        require(not any(lower <= sum(s) < upper for s in combinations(values, n)),
                'UNVERIFIED_FEE_WINDOW_SUBSET', recipe.state_id)


def baseline_evidence(state):
    owners = dict(state.validated.owners)
    baseline = state.p_inputs[1]
    obs = (h_std(state.public), cioh_only(state.public),
           oracle_own_output(state.public, state.validated.own_outputs))
    full = {o.name: pair_counts(o.at(baseline), owners.keys(), owners) for o in obs}
    return baseline_metrics(state), full, obs


def audit_inputs(materialized, catalogues):
    public, prep, addresses, baseline, _, p_inputs, obs, truth, cohort, _, extra = materialized
    return dict(public=public, prep=prep, cohort_addresses=addresses,
                p_inputs=p_inputs, obs_input=obs, aliases_a=extra['aliases_a'],
                aliases_b=extra['aliases_b'], catalogues=catalogues,
                truth_bundle_sha256=checksum(dict(truth=truth, cohort=cohort)),
                local_information=local_information(prep))


def local_information(prep):
    return dict(receipts=[dict(outpoint=p, source_tag=t) for p, t in sorted(prep.receipts)],
                own_change_records=prep.own_changes)


def run_d2_audits(inputs):
    obs = inputs['obs_input']
    rendered = render_observation(obs)['rendered_bytes']
    parity = {s: audit_d2_parity(rendered, inputs['p_inputs'], cat)
              for s, cat in inputs['catalogues'].items()}
    bridging = check_zero_non_actor_bridging(rendered, inputs['cohort_addresses'])
    metamorphic = audit_d2_metamorphic(inputs['public'], inputs['prep'], inputs['cohort_addresses'],
                                       obs, inputs['aliases_a'], inputs['aliases_b'])
    return rendered, parity, bridging, metamorphic


def _preflight_state(recipe):
    check_fee_window(recipe)
    materialized = materialize_recipe_offline(recipe)
    _, _, _, baseline, coins, inputs, obs, _, _, _, extra = materialized
    state = _state_view(recipe, materialized)
    base, full, observers = baseline_evidence(state)
    funder = extra['funder']
    search = solve_p(*inputs, funder)
    choice = opportunity(search, None)
    catalogue = dict(search.catalogue(), timings_ms={})
    certificate = search.certificate()
    summary = (*((search.best or (None, None))[:2]), choice['opportunity_status'],
               certificate['feasibility_status'])
    require(summary == recipe.prospective, 'PROSPECTIVE_CLASS_MISMATCH', (recipe.state_id, summary))
    feasible = summary[-1] == 'feasible'
    require(certificate['complete_lexicographic_optimum' if feasible else 'no_feasible_subset_certified'],
            'P_SEARCH_UNCERTIFIED', recipe.state_id)
    require(len(coins) == len(recipe.live) and summary[2] != 'unresolved',
            'LIVE_OR_OPPORTUNITY_INVALID', recipe.state_id)
    labels = extra['label_by_address']
    observed = tuple(normalize_partition(groups, labels) for groups in (
        observers[0].at(baseline), search.universe.augmented, observers[2].at(baseline)))
    cioh = normalize_partition(observers[1].at(baseline), labels)
    require(observed == (recipe.h_components, recipe.p_components, recipe.oracle_components)
            and cioh == _groups(recipe.cohort, recipe.cospends),
            'OBSERVER_PARTITION_MISMATCH', recipe.state_id)
    require(all(r['cross_owner_pairs'] > 0 and r['cross_owner_false_links'] == 0
                for r in full.values()), 'BASELINE_FULL_HISTORY_INVALID', recipe.state_id)
    calls = 2*(len(search.exact)+2)
    require(calls <= CAPS['max_funding_calls_per_state'], 'PROJECTED_FUNDING_CAP', (recipe.state_id, calls))
    rendered, parity, bridging, meta = run_d2_audits(audit_inputs(materialized, {'analytical': catalogue}))
    d3 = audit_d3_ordering(obs)
    d4f = audit_d4_factorial_neutrality(obs)
    d4m = audit_d4_manual_neutrality(obs)
    require(parity['analytical']['passed'] and bridging['zero_non_actor_bridging'] and meta['passed']
            and d3['passed'] and d4f['passed'] and d4m['passed'], 'OFFLINE_D2_D3_D4_AUDIT_FAILED', recipe.state_id)
    tag = audit_tag_mirroring(rendered) if recipe.stratum == TAGGED else {}
    winner = search.exact.get(search.winner)
    l4 = any(r.get('objective', ())[:3] == search.best[:3] and
             r['objective'][3] != search.best[3] and
             search.universe.components[int(m).bit_length()-1] !=
             search.universe.components[search.winner.bit_length()-1]
             for m, r in catalogue['exact'].items()) if recipe.stratum == LARGE else False
    ablation = False
    if recipe.own_changes:
        ablated = solve_p(*inputs[:4], (), funder)
        ablation = (ablated.best[:2], ablated.best[-1]) != (search.best[:2], search.best[-1])
    public_redundant = any(
        hop.payee_seen and any(edge[-1] == 'change_prediction' for edge in
            observers[0].annotations[spend['txid']][H]['union_edges'])
        for hop, spend in zip(recipe.own_changes, extra['historical_spends'][-len(recipe.own_changes):]))
    return dict(state_id=recipe.state_id, baseline=base,
                baseline_full_history_cross_owner_diagnostic=full, projected_funding_calls=calls,
                exact_funder_calls=len(search.exact), prospective=summary,
                certificates=certificate, optimum=search.best, opportunity=choice,
                exhaustive_vs_bnb=search.exhaustive_valid, exact_control_draws=len(search.exact)
                if search.exhaustive else 0, pruning_counts=catalogue['pruning_counts'],
                winner=winner, l4_tie_break=l4, own_change_ablation=ablation,
                public_redundant_own_change=public_redundant, tag_mirroring=tag,
                partitions_match=True, feasible_exact_count=sum(
                    e['disposition'] == 'feasible' for e in search.exact.values()),
                d2_parity=parity['analytical'], zero_non_actor_bridging=bridging,
                d2_metamorphic=meta, d3=d3, d4_factorial=d4f, d4_manual=d4m)


def headroom(row, observer):
    metric = row['baseline'][observer]
    component = metric['actor_components']['actor']
    return metric['eligible_pairs_by_actor']['actor'], component['headroom'], component['k0']


def run_offline_preflight(recipes=STAGE0_BANK_SPEC):
    recipes = tuple(sorted(recipes, key=lambda r: r.state_id))
    registry = register_prospective_bank(recipes)
    rows = {r.state_id: _preflight_state(r) for r in recipes}
    pairs = [(r, rows[r.state_id]) for r in recipes]
    opp = [row for _, row in pairs if row['prospective'][2] == 'present']
    large = [row for r, row in pairs if len(r.live) >= 8]
    calls = sum(row['projected_funding_calls'] for row in rows.values())
    require(calls <= CAPS['max_funding_calls_bank_wide'], 'PROJECTED_BANK_FUNDING_CAP', calls)
    require(len(opp) == 28 and sum(row['prospective'][-1] == 'feasible'
                                   for row in rows.values()) == 30, 'BANK_FEASIBILITY_COUNTS')
    require(all(row['feasible_exact_count'] >= 3 and row['optimum'][0] == 1
                for r, row in pairs if r.control_subtype == 'multi_utxo_single_component'),
            'MULTI_CONTROL_EXACT_SUBSETS')
    small = [(r, row['winner']) for r, row in pairs if r.stratum == SMALL]
    require(any(len({a for a, _, _ in r.live}) < len(r.live) for r, _ in small)
            and any(w['change_sats'] is None and w['fee_sats'] == w['modeled_vsize'] for _, w in small)
            and any((w['change_sats'] or 0) >= 980 for _, w in small), 'SMALL_OPTIMUM_COVERAGE')
    require(all(row['optimum'][0] == 1 for r, row in pairs if r.stratum == LARGE)
            and any(row['l4_tie_break'] for row in large), 'LARGE_OPTIMUM_COVERAGE')
    stressed = [row for r, row in pairs if r.stratum == STRESSED]
    require(all(row['optimum'][0] >= 2 for row in stressed) and any(
        row['optimum'][0] >= 3 and any(w['L1'] > row['optimum'][0]
                                       for w in row['opportunity']['opportunity_witnesses'])
        for row in stressed), 'STRESSED_OPTIMUM_COVERAGE')
    own = [(r, row, headroom(row, H)[2] - headroom(row, O)[2])
           for r, row in pairs if r.stratum == OWN]
    require(sum(not r.seen and all(not h.payee_seen for h in r.own_changes) and gap > 0
                for r, _, gap in own) >= 3
            and any(len(r.own_changes) == 2 and gap >= 2 for r, _, gap in own)
            and any(row['public_redundant_own_change'] and gap == 0 for _, row, gap in own)
            and sum(row['own_change_ablation'] for _, row, _ in own) >= 2, 'OWN_CHANGE_EVIDENCE')
    tags = [row['tag_mirroring'] for r, row in pairs if r.stratum == TAGGED]
    require(all(t['known_tag_only_mirrors'] is False for t in tags)
            and sum(bool(t['same_tag_across_components_pairs']) for t in tags) >= 3
            and sum(bool(t['distinct_tags_within_component_pairs']) for t in tags) >= 2,
            'TAG_DISCORDANCE_EVIDENCE')
    require(all(headroom(row, o)[1] >= 3 and headroom(row, o)[0] >= 20
                for row in large for o in OBSERVERS), 'LARGE_HEADROOM')
    require(all(b > 0 and j >= 1 and 2*b >= row['baseline'][o]['true_pairs']
                for row in opp for o in (H,O) for b,j,_ in [headroom(row,o)]),
            'OPPORTUNITY_HEADROOM')
    b_h = [headroom(row,H)[0] for row in opp]
    require(Fraction(sum(headroom(row,H)[1] >= 2 for row in opp), len(opp)) >= Fraction(4,5)
            and Fraction(median_low(b_h)+median_high(b_h),2) >= 8
            and sum(all(headroom(row,o)[0] >= 20 and headroom(row,o)[1] >= 3
                        for o in OBSERVERS) for row in opp) >= 10
            and sum(headroom(row,O)[2] < headroom(row,H)[2] for row in rows.values()) >= 3,
            'BANK_HEADROOM')
    return dict(GOVERNANCE, verdict_scope='OFFLINE_PREFLIGHT_ONLY', passed=True, registry=registry,
                states=rows, projected_funding_calls=calls, opportunity_counts=dict(
                    present=len(opp), absent=len(rows)-len(opp), unresolved=0))
