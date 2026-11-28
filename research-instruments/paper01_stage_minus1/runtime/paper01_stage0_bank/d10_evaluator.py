"""Exact-rational D10 evaluation for synthetic fixtures and pinned development evidence."""
from collections import Counter
from collections.abc import Mapping
from fractions import Fraction as F

from paper01_stage0_sim.cache import R4_MANIFEST_SHA256
from paper01_static.observers import OBSERVERS

from . import GOVERNANCE, Stage0BankRefusal, checksum, require
from .preflight import C, H, O, INSUFFICIENT_MESSAGES
from .recipes import CAPS, INFEASIBLE, OWN, SETTINGS, STRESSED, TAGGED
from .strata import A3_CONTROL_STRATA, A3_NON_CONTROL_STRATA

SYNTHETIC = 'SYNTHETIC_FIXTURE_ONLY'
DEVELOPMENT = 'DEVELOPMENT_SANITY_CHECK'
LEGACY = 'NOT_EVALUABLE_R4_SCHEMA'
ARMS = ('D', 'X_D', 'P')
DEV_IDS = frozenset(f'DEV-{i:02}' for i in range(1, 11))
EPBA = 'eligible_pairs_by_actor'
DISP = 'disposition'
OPP = 'opportunity'
OST = 'opportunity_status'
PR = 'proposals'
CR = 'certificates'
MT = 'metrics'
OB = 'observers'
LQ = 'liquidity'
RT = 'retention'
CLO = 'complete_lexicographic_optimum'
NFC = 'no_feasible_subset_certified'
BFHC = 'baseline_full_history_cross_owner_diagnostic'
ROWS = {
    'decision_opportunities': tuple(f'1{x}' for x in 'abcde'),
    'cohort_headroom_resolution': tuple(f'2{x}' for x in 'abcdefg'),
    'acceptance_holdout_d_vs_p_range': tuple(f'3{x}' for x in 'abcdefgh'),
    'retention_service_levels': tuple(f'4{x}' for x in 'abcdefg'),
    'surplus_liquidity_dominance': tuple(f'5{x}' for x in 'abcde'),
}
FAULT_CODES = frozenset(('transport_unknown', 'timeout', 'connection'))
SCHEMA_ERRORS = (KeyError, IndexError, TypeError, ValueError, AttributeError, ZeroDivisionError)


def integer(v, minimum=0):
    return type(v) is int and v >= minimum


def sha256_field(v):
    return type(v) is str and len(v) == 64 and all(ch in '0123456789abcdef' for ch in v)


def read(rec, *path, default=None):
    try:
        for k in path:
            rec = rec[k]
        return rec
    except (KeyError, IndexError, TypeError):
        return default


def safe(fn, *args):
    try:
        return bool(fn(*args))
    except SCHEMA_ERRORS:
        return False


def share(num, den):
    return F(num, den) if den else None


def mean(samples):
    return share(sum(samples), len(samples))


def points(rows):
    require(isinstance(rows, (tuple, list)), 'OUTPOINTS_INVALID')
    require(all(isinstance(p, (tuple, list)) and len(p) == 2
        and sha256_field(p[0]) and integer(p[1]) for p in rows), 'OUTPOINTS_INVALID')
    res = tuple(sorted(map(tuple, rows)))
    require(len(res) == len(set(res)), 'DUPLICATE_OUTPOINT')
    return res


def _bound_registry(reg):
    require(isinstance(reg, Mapping) and isinstance(reg.get('states'), dict), 'REGISTRY_REQUIRED')
    body = {k: v for k, v in reg.items() if k != 'registry_sha256'}
    pin = reg.get('registry_sha256')
    require(sha256_field(pin) and checksum(body) == pin, 'REGISTRY_DIGEST_MISMATCH')
    return pin


def registry_states_match(states, meta, expected_size=32):
    return (type(states) is dict and len(states) == expected_size and states.keys() == meta.keys()
        and all(type(row) is dict and row.get('state_id') == n
            and type(row.get('cells')) is dict and set(row['cells']) == set(SETTINGS)
            and all(type(c) is dict and c.get('setting') == s for s, c in row['cells'].items())
            for n, row in states.items()))


def parity_clean(cell):
    par = cell['parity']
    ps = cell.get(PR, cell)
    d, x = ps['D'], ps['X_D']
    return (par['matched'] is True and par['diffs'] == [] and par['distinct_draws'] is True
        and d[DISP] == x[DISP] == 'feasible'
        and all(type(p['draw_id']) is str and p['draw_id'] for p in (d, x))
        and d['draw_id'] != x['draw_id'] and points(d['inputs']) == points(x['inputs'])
        and all(d[k] == x[k] for k in ('outputs', 'fee_sats', 'change_sats', 'modeled_vsize')))


def certified(cell, reg):
    cert = cell[CR]
    feas = reg['prospective'][3] == 'feasible'
    return (cert['feasibility_status'] == reg['prospective'][3]
        and cert[CLO] is feas and cert[NFC] is (not feas)
        and type(cell['counts']['unresolved']) is int and cell['counts']['unresolved'] == 0
        and (funded(cell, 'P') if feas else cell[PR]['P'] is None))


def exhaustive(cell, reg):
    n = reg['utxo_count']
    return (n > 6 or (cell['exhaustive_vs_bnb'] is True
        and cell[CR]['exhaustive_enumeration'] is True
        and cell['exact_control_draws'] == (1 << n) - 1 and integer(cell['exact_control_draws'])))


def funded(cell, arm):
    return read(cell, PR, arm, DISP) == 'feasible'


def _eligible(row, cell=None, dev=False):
    raw = row['materialized_manifest']['eligible_utxos']
    require(isinstance(raw, list), 'ELIGIBLE_INVALID')
    flags = ('gettxout_present', 'spendable', 'safe', 'solvable')
    elig = {}
    for v in raw:
        op = v['txid'], v['vout']
        ok = (sha256_field(op[0]) and integer(op[1]) and integer(v['value_sats'], 1)
            and integer(v['confirmations'], 1) and v['reserved'] is False)
        if dev:
            ok = ok and all(v[k] is True for k in flags) and v['locked'] is False
        else:
            ok = (ok and v['available'] is True and all(v[k] is True for k in flags if k in v)
                and (v['locked'] is False if 'locked' in v else True))
        require(ok and op not in elig, 'ELIGIBLE_INVALID')
        elig[op] = v['value_sats']
    if cell is not None:
        cat = cell['catalogue']
        require(checksum(cat) == cell['catalogue_sha256'], 'CATALOGUE_DIGEST_MISMATCH')
        bo = {tuple(b['outpoint']): b['value_sats'] for b in cat['bit_order']}
        require(len(bo) == len(cat['bit_order']) and elig == bo, 'ELIGIBLE_CATALOGUE_MISMATCH')
    return elig


def _witnesses(cell):
    op, cat, cert = cell[OPP], cell['catalogue'], cell[CR]
    st = op[OST]
    if (st not in ('present', 'absent', 'unresolved')
            or op['later_recovery_only_status'] != 'unclassified_deferred_to_stage_minus1b'
            or checksum(cat) != cell['catalogue_sha256']):
        return False
    cat_lv = set()
    for e in cat['exact'].values():
        if e[DISP] == 'feasible':
            if not integer(e['L1_components'], 1):
                return False
            cat_lv.add(e['L1_components'])
    done = cert[CLO] is True or cert[NFC] is True
    if st == 'absent':
        return len(cat_lv) < 2 and done
    if st == 'unresolved':
        return len(cat_lv) < 2 and not done
    wits = op['opportunity_witnesses']
    if len(cat_lv) < 2 or len(wits) < 2:
        return False
    lv = set()
    for w in wits:
        m = w['mask']
        e = cat['exact'][str(m)]
        refs = tuple(cat['bit_order'][i]['outpoint'] for i in range(len(cat['bit_order'])) if m & (1 << i))
        if not (integer(m, 1) and m < 1 << len(cat['bit_order']) and e[DISP] == 'feasible'
                and integer(w['L1'], 1) and integer(e['L1_components'], 1) and e['L1_components'] == w['L1']
                and sha256_field(w['proposal_hash']) and points(w['outpoints']) == points(e['inputs']) == points(refs)
                and all(w[k] == e[k] for k in ('proposal_hash', 'construction_key', 'draw_id', 'raw_dispatch_sha256'))):
            return False
        lv.add(w['L1'])
    return len(lv) >= 2


def _metrics(row, obs):
    rec = row['baseline_metrics'][obs]
    comp = rec['actor_components']['actor']
    b, j, k, t = rec[EPBA]['actor'], comp['headroom'], comp['k0'], rec['true_pairs']
    require(integer(b) and integer(j) and integer(k, 1) and integer(t)
        and integer(rec['cohort_addresses'], k) and integer(rec['TP'])
        and j == k - 1 and b == t - rec['TP'], 'HEADROOM_EVIDENCE_INVALID')
    return b, j, k, t


def _cohort_evidence(row, *, legacy):
    dims = set()
    for o in OBSERVERS:
        _metrics(row, o)
        n = row['baseline_metrics'][o]['cohort_addresses']
        dims.add(n)
        if not legacy:
            mem = row['cohort_addresses_by_observer'][o]
            if len(set(mem)) != n or tuple(sorted(mem)) != tuple(sorted(row['actor_cohort'])):
                return False
    return len(dims) == 1 and all(
        all(integer(v := cell[MT][arm][OB][o]['H_std_common_cohort'][EPBA]['actor'])
            and v == _metrics(row, H)[0] for o in (C, O))
        for cell in row['cells'].values() for arm in ARMS if funded(cell, arm))


def _delta(cell):
    if not (funded(cell, 'D') and funded(cell, 'P')):
        return None
    d, p = cell['joins']['D_objective'], cell['optimum']
    rep = cell['joins']['avoidable_component_joins']
    require(cell[CR]['minimum_component'] is True
        and integer(d[0], 1) and integer(p[0], 1) and type(rep) is int and rep == d[0] - p[0]
        and points(d[-1]) == points(cell[PR]['D']['inputs'])
        and points(p[-1]) == points(cell[PR]['P']['inputs']), 'COMPONENT_DELTA_UNBOUND')
    return rep


def _pair_delta(cell, o):
    if not (funded(cell, 'D') and funded(cell, 'P')):
        return None
    vals = [cell[MT][a][OB][o]['cohort']['newly_linked_eligible_pairs_by_actor']['actor'] for a in ('D', 'P')]
    require(all(integer(v) for v in vals), 'OBSERVER_PAIR_DELTA_UNBOUND')
    return vals[0] - vals[1]


def _retained(row, cell, reg):
    rt = cell[RT]
    return (row['split'] == reg['split'] == rt['split']
        and tuple(rt['prospective']) == tuple(reg['prospective'])
        and rt['abandonment'] is False and rt['automatic_attempts'] == 1
        and type(rt['automatic_attempts']) is int
        and all(type(rt[k]) is int and rt[k] == 0 for k in ('dropped', 'redraws', 'reclassified'))
        and isinstance(rt['deviations'], dict)
        and set(rt['deviations']) == {'optimum_tiers', OPP, 'D_feasibility', 'P_feasibility'}
        and all(type(v) is bool for v in rt['deviations'].values())
        and isinstance(cell[PR]['D']['draw_id'], str) and bool(cell[PR]['D']['draw_id']))


def _infeasible_control(cell):
    d = cell[PR]['D']
    err = d['error_detail']
    return (type(d['draw_id']) is str and bool(d['draw_id'])
        and d[DISP] in ('conclusively_infeasible', 'unresolved')
        and err['code'] == -4 and type(err['code']) is int
        and err['message'] in INSUFFICIENT_MESSAGES and 'fault' not in err and 'fault' not in d
        and cell[CR][NFC] is True)


def _deviation(row, cell, reg):
    exp = reg['prospective']
    obj = cell['optimum']
    obs = (None, None) if obj is None else tuple(obj[:2])
    op = cell[OPP][OST]
    devs = cell[RT]['deviations']
    real = dict(optimum_tiers=obs != tuple(exp[:2]), opportunity=op != exp[2],
        P_feasibility=cell[CR]['feasibility_status'] != exp[3],
        D_feasibility=funded(cell, 'D') != (exp[3] == 'feasible'))
    require(devs == real and all(type(v) is bool for v in devs.values())
        and row['split'] == reg['split'] and tuple(cell[RT]['prospective']) == tuple(exp),
        'PROSPECTIVE_DEVIATION_UNBOUND')
    return obs[0] != exp[0] or op != exp[2]


def _scored_isolation(cell):
    if not (type(cell['post_quote_mutations']) is int and cell['post_quote_mutations'] == 0
            and cell['matched_frozen_state'] is True and cell['cache_integrity'] is True):
        return False
    return all(
        type(val := cell[MT][a][OB][o]['full_history_cross_owner_diagnostic']['cross_owner_false_links']) is int
        and val == 0 for a in ARMS if funded(cell, a) for o in OBSERVERS)


def _rerun(report):
    rec = report['rerun_record']
    n = rec['rerun_count']
    if type(n) is not int or n not in (0, 1):
        return False
    if n == 0:
        return True
    return (sha256_field(rec['prior_run_digest']) and sha256_field(rec['current_run_digest'])
        and rec['prior_run_digest'] != rec['current_run_digest']
        and rec['both_runs_retained'] is True and rec['first_run_fault_code'] in FAULT_CODES)


def _proposal_bounds(row, cell, prop, amount, dev):
    ins, elig = points(prop['inputs']), _eligible(row, cell, dev)
    v, w, fee, chg, outs = (
        prop['modeled_vsize'], prop['modeled_weight'], prop['fee_sats'], prop['change_sats'], prop['outputs'])
    return (1 <= len(ins) <= 16 and set(ins) <= elig.keys()
        and sum(elig[p] for p in ins) == prop['input_sum_sats'] and integer(prop['input_sum_sats'], 1)
        and type(prop['bump_fee_sats']) is int and prop['bump_fee_sats'] == 0
        and integer(v, 1) and v <= 1157 and integer(w, 1) and (w + 3) // 4 == v
        and integer(fee) and 0 <= fee - v <= 1100
        and (chg is None or integer(chg, 1) and fee == v)
        and (fee == v or prop['modeled_excess_cause'] in (
            'bnb_surplus_to_fee', 'below_min_viable_change_suppressed'))
        and all(o['role'] in ('recipient', 'change') and integer(o['value_sats'], 1) for o in outs)
        and [o['value_sats'] for o in outs if o['role'] == 'recipient'] == [amount]
        and [o['value_sats'] for o in outs if o['role'] == 'change'] == ([] if chg is None else [chg]))


def _liquidity(row, cell, arm, payment, dev):
    p, liq = cell[PR][arm], cell[LQ][arm]
    fee, tot, chg = p['fee_sats'], p['input_sum_sats'], p['change_sats'] or 0
    unsp = sum(_eligible(row, cell, dev).values()) - tot
    exp = dict(fee_sats=fee, unspent_input_sats=unsp, funded_change_sats=chg, residual_wallet_sats=unsp + chg)
    return (all(integer(liq[k]) and liq[k] == v for k, v in exp.items())
        and liq['change_emitted'] is (p['change_sats'] is not None) and liq['lockup'] is (unsp < payment))


def _conservation(cell, payment):
    d, p = cell[LQ]['D'], cell[LQ]['P']
    pr = cell[PR]
    return (all(integer(l[k]) for l in (d, p) for k in ('unspent_input_sats', 'funded_change_sats', 'residual_wallet_sats'))
        and p['residual_wallet_sats'] - d['residual_wallet_sats'] == pr['D']['fee_sats'] - pr['P']['fee_sats']
        and all(l['unspent_input_sats'] + l['funded_change_sats'] == l['residual_wallet_sats']
            and l['funded_change_sats'] == (pr[a]['change_sats'] or 0)
            and pr[a]['input_sum_sats'] - payment - l['funded_change_sats'] == pr[a]['fee_sats']
            for a, l in (('D', d), ('P', p))))


def _excess(prop):
    return prop['fee_sats'] - prop['modeled_vsize']


def _validation(rec, prop, synthetic):
    return (sha256_field(prop['proposal_hash']) and rec['proposal_hash'] == prop['proposal_hash']
        and type(rec['disposable_clone_id']) is str and bool(rec['disposable_clone_id'])
        and rec['signed'] is True and rec['policy_allowed'] is True
        and integer(prop['modeled_vsize'], 1) and integer(rec['final_vsize'], 1)
        and rec['final_vsize'] <= prop['modeled_vsize']
        and integer(prop['modeled_weight'], 1) and integer(rec['final_weight'], 1)
        and rec['final_weight'] <= prop['modeled_weight']
        and rec['structure_preserved'] is True and integer(rec['fee_sats'])
        and rec['fee_sats'] == prop['fee_sats'] and (not synthetic or rec['simulated'] is True))


class _Evaluation:
    def __init__(self, report, meta, mode):
        self.report, self.reg, self.dev = report, meta, mode == DEVELOPMENT
        self.states = report.get('states') if isinstance(report.get('states'), dict) else {}
        self.grid = {(n, s): read(self.states, n, 'cells', s, default={}) for n in meta for s in SETTINGS}
        self.opp = {s: {n for n, r in meta.items() if r['stratum'] not in A3_CONTROL_STRATA
            and self.status(self.grid[n, s]) == 'present'} for s in SETTINGS}
        self.common = set.intersection(*self.opp.values())
        self.joint = {k for k, c in self.grid.items() if funded(c, 'D') and funded(c, 'P')}
        self.deltas = {}
        for k, c in self.grid.items():
            try:
                self.deltas[k] = _delta(c)
            except SCHEMA_ERRORS:
                self.deltas[k] = None
        self.results = {}

    @staticmethod
    def status(cell):
        return read(cell, OPP, OST)

    def record(self, clause, check, reason, **diag):
        ok = safe(check)
        self.results[clause] = dict(status='PASS' if ok else 'FAIL',
            fail_reasons=[] if ok else [reason], diagnostics=diag)

    def legacy(self, *clauses):
        for cl in clauses:
            self.results[cl] = dict(status=LEGACY, fail_reasons=['R4_LEGACY_EVIDENCE_ABSENT'], diagnostics={})

    def row1(self):
        reg, grid, opp = self.reg, self.grid, self.opp
        nc = sum(r['stratum'] not in A3_CONTROL_STRATA for r in reg.values())
        cnt = {s: Counter(reg[n]['stratum'] for n in opp[s]) for s in SETTINGS}
        sh = {s: share(len(opp[s]), nc) for s in SETTINGS}
        ctls = [((n, s), c) for (n, s), c in grid.items() if reg[n]['stratum'] in A3_CONTROL_STRATA]
        ok = sum(self.status(c) == 'absent' and ((read(c, CR, NFC) is True) if reg[n]['stratum'] == INFEASIBLE
            else read(c, CR, 'feasibility_status') == 'feasible') for (n, s), c in ctls)
        self.record('1a', lambda: all(_witnesses(c) for c in grid.values()), 'OPPORTUNITY_WITNESS_UNBOUND')
        self.record('1b', lambda: all(self.status(c) in ('present', 'absent') for c in grid.values()),
            'UNRESOLVED_OR_MISSING_OPPORTUNITY',
            unresolved=sum(self.status(c) == 'unresolved' for c in grid.values()))
        self.record('1c', lambda: ok == len(ctls) and bool(ctls), 'CONTROL_FIDELITY',
            controls_passed=ok, controls_expected=len(ctls))
        self.record('1d', lambda: len(self.common) >= 22 and all(len(opp[s]) >= 24 and sh[s] >= F(9, 10)
            and all(cnt[s][k] >= 3 for k in A3_NON_CONTROL_STRATA) for s in SETTINGS),
            'OPPORTUNITY_COVERAGE', shares=sh, stratum_counts=cnt,
            opportunity_counts={s: len(v) for s, v in opp.items()}, common_ids=sorted(self.common))
        self.record('1e', lambda: registry_states_match(self.states, reg) and all(
            read(c, RT, k) == 0 and type(read(c, RT, k)) is int
            for c in grid.values() for k in ('dropped', 'reclassified')),
            'DENOMINATOR_OR_CLASSIFICATION_UNBOUND', expected_states=32, retained_states=len(self.states))

    def row2(self):
        states, reg, opp = self.states, self.reg, self.opp

        def hr(n, o):
            return _metrics(states[n], o)

        def adeq(n, o):
            b, j, _, t = hr(n, o)
            return b > 0 and j >= 1 and t > 0 and F(b, t) >= F(1, 2)

        def strong(n):
            return all(b >= 20 and j >= 3 for o in OBSERVERS for b, j, _, _ in [hr(n, o)])

        self.record('2a', lambda: all(_cohort_evidence(states[n], legacy=self.dev) for n in reg),
            'BASELINE_OR_COMMON_COHORT_UNBOUND')
        self.record('2b', lambda: all(opp.values()) and all(
            adeq(n, o) for s in SETTINGS for n in opp[s] for o in (H, O)), 'OPPORTUNITY_HEADROOM')
        meds, fracs = {}, {}
        for s in SETTINGS:
            try:
                rows = [hr(n, H) for n in opp[s]]
                b = sorted(r[0] for r in rows)
                m = len(b)
                meds[s] = F(b[(m - 1) // 2] + b[m // 2], 2) if m else None
                fracs[s] = share(sum(r[1] >= 2 for r in rows), m)
            except SCHEMA_ERRORS:
                meds[s] = fracs[s] = None
        self.record('2c', lambda: all(meds[s] >= 8 and fracs[s] >= F(4, 5) for s in SETTINGS)
            and all(hr(n, H)[1] >= 3 for n, r in reg.items() if 8 <= r['utxo_count'] <= 16),
            'HEADROOM_DISTRIBUTION', median_B=meds, share_J_at_least_2=fracs)
        strong_ids = sorted(n for n in self.common if safe(strong, n))
        gap_ids = sorted(n for n in reg if safe(lambda: hr(n, O)[2] < hr(n, H)[2]))
        self.record('2d', lambda: len(strong_ids) >= 10, 'COMMON_OBSERVER_HEADROOM', state_ids=strong_ids)
        self.record('2e', lambda: len(gap_ids) >= 3, 'OWN_CHANGE_HEADROOM_GAP', state_ids=gap_ids)
        if self.dev:
            self.legacy('2f')
        else:
            self.record('2f', lambda: all(integer(states[n][BFHC][o]['cross_owner_pairs'], 1)
                for n in reg for o in OBSERVERS), 'FULL_HISTORY_BASELINE_MISSING')
        res = {s: share(1, len(opp[s])) for s in SETTINGS}
        per_cell = {}
        for (n, s), c in self.grid.items():
            val = {}
            for o in OBSERVERS:
                try:
                    b, j, _, _ = hr(n, o)
                    dm = read(c, MT, 'D', OB, o, 'cohort')
                    jump = read(dm, 'newly_linked_eligible_pairs_by_actor', 'actor')
                    kt = read(dm, 'actor_components', 'actor', 'kT')
                    val[o] = dict(one_pair=share(1, b), one_join=share(1, j), newly_linked_D=jump,
                        multi_pair_merge=jump > 1 if integer(jump) else None,
                        saturated_D=kt == 1 if integer(kt, 1) else None)
                except SCHEMA_ERRORS:
                    val[o] = None
            per_cell.setdefault(n, {})[s] = val
        self.record('2g', lambda: all(res[s] <= F(42, 1000) for s in SETTINGS),
            'OPPORTUNITY_RESOLUTION', one_state_resolution=res, cells=per_cell)

    def row3(self):
        opp, grid, d, reg = self.opp, self.grid, self.deltas, self.reg
        by_s = {s: [d[n, s] for n in sorted(opp[s]) if d[n, s] is not None] for s in SETTINGS}
        pos = {s: {n for n in opp[s] if d[n, s] is not None and d[n, s] >= 1} for s in SETTINGS}
        common = set.intersection(*pos.values())
        rate = {s: share(len(pos[s]), len(opp[s])) for s in SETTINGS}
        means = {s: mean(v) for s, v in by_s.items()}
        loo = {s: share(sum(v) - max(v), len(v) - 1) if len(v) > 1 else None for s, v in by_s.items()}
        self.record('3a', lambda: bool(self.joint) and all(d[k] is not None and d[k] >= 0 for k in self.joint),
            'MINIMUM_COMPONENT_OR_DELTA_INVALID', jointly_funded=len(self.joint),
            nonnegative=sum(d[k] is not None and d[k] >= 0 for k in self.joint))
        self.record('3b', lambda: len(common) >= 8 and rate['c10'] >= F(45, 100) and rate['c1'] >= F(40, 100),
            'POSITIVE_DELTA_COVERAGE', shares=rate, common_ids=sorted(common))
        self.record('3c', lambda: all(len(by_s[s]) == len(opp[s]) >= 2 for s in SETTINGS)
            and means['c10'] >= F(75, 100) and means['c1'] >= F(60, 100)
            and loo['c10'] >= F(65, 100) and loo['c1'] >= F(50, 100),
            'OPPORTUNITY_DELTA_MISSING_OR_MEAN_LOW', means=means, loo_min=loo,
            compared={s: len(by_s[s]) for s in SETTINGS})
        bands = {s: dict(exact_one=v.count(1), at_least_two=sum(x >= 2 for x in v), zero=v.count(0))
            for s, v in by_s.items()}
        self.record('3d', lambda: all(b['exact_one'] >= 3 and b['at_least_two'] >= 2 for b in bands.values()),
            'POSITIVE_DELTA_BANDS', bands=bands)

        def div(s):
            st = lambda ns: Counter(reg[n]['stratum'] for n in ns)
            tot, ps = st(opp[s]), st(pos[s])
            return (sum(tot[t] > 0 and F(ps[t], tot[t]) >= F(1, 3) for t in A3_NON_CONTROL_STRATA) >= 4
                and ps[OWN] >= 1 and ps[TAGGED] >= 1 and {reg[n]['seen'] for n in pos[s]} == {True, False}
                and sum(reg[n]['stratum'] == STRESSED and grid[n, s][CR]['minimum_component'] is True
                    and grid[n, s]['optimum'][0] >= 2 for n in pos[s]) >= 2)

        self.record('3e', lambda: all(div(s) for s in SETTINGS), 'DELTA_STRATUM_DIVERSITY')
        sep, pd, revs = {}, {}, {}
        for s in SETTINGS:
            cmp = {}
            for n in sorted(opp[s]):
                try:
                    cmp[n] = {o: _pair_delta(grid[n, s], o) for o in OBSERVERS}
                except SCHEMA_ERRORS:
                    cmp[n] = dict.fromkeys(OBSERVERS)
            pd[s] = cmp
            sep[s] = {n for n in pos[s] if all(v is not None and v > 0 for v in cmp[n].values())}
            revs[s] = {o: share(sum(r[o] is not None and r[o] < 0 for r in cmp.values()), len(opp[s]))
                for o in OBSERVERS}
        self.record('3f', lambda: len(set.intersection(*sep.values())) >= 6 and all(
            len(sep[s]) >= 8 and all(all(v is not None for v in rec.values()) for rec in pd[s].values())
            and all(rt <= F(1, 10) for rt in revs[s].values()) for s in SETTINGS),
            'OBSERVER_COMPARISON_MISSING_OR_RANGE_LOW',
            separating_ids={s: sorted(v) for s, v in sep.items()}, reversal_rates=revs,
            jointly_funded_deltas=pd)
        self.record('3g', lambda: all(v['zero'] >= 2 for v in bands.values()), 'ZERO_DELTA_BAND')
        cf = sorted(n for n in reg if all((n, s) in self.joint for s in SETTINGS))
        chg, ok = [], True
        for n in cf:
            try:
                if points(grid[n, 'c10'][PR]['D']['inputs']) != points(grid[n, 'c1'][PR]['D']['inputs']):
                    chg.append(n)
            except SCHEMA_ERRORS:
                ok = False
        sens = share(len(chg), len(cf))
        self.record('3h', lambda: ok and sens >= F(15, 100), 'D7_SENSITIVITY',
            sensitivity=sens, changed_ids=chg, both_jointly_funded=len(cf))

    def row4(self):
        reg, grid, states = self.reg, self.grid, self.states
        feas = {n for n, r in reg.items() if r['prospective'][3] == 'feasible'}

        def ret():
            draws = [c[PR]['D']['draw_id'] for c in grid.values()]
            return (registry_states_match(states, reg) and len(set(draws)) == 64
                and all(_retained(states[n], c, reg[n]) for (n, _), c in grid.items()))

        self.record('4a', ret, 'RETENTION_OR_AUTOMATIC_DRAW_UNBOUND')
        self.record('4b', lambda: all(certified(c, reg[n]) and exhaustive(c, reg[n])
            for (n, _), c in grid.items()), 'P_CERTIFICATE_OR_EXHAUSTIVE_CONTROL_INVALID')
        failed = {s: {n for n in feas if not funded(grid[n, s], 'D')} for s in SETTINGS}
        svc = {s: share(len(feas) - len(failed[s]), len(feas)) for s in SETTINGS}
        self.record('4c', lambda: all(v >= F(19, 20) for v in svc.values())
            and len(set.union(*failed.values())) <= 1
            and all(_infeasible_control(c) for (n, _), c in grid.items() if reg[n]['stratum'] == INFEASIBLE),
            'D_SERVICE_OR_INFEASIBLE_CONTROL_ERROR', funding_share=svc,
            failed_ids={s: sorted(v) for s, v in failed.items()})
        devd = {}
        for s in SETTINGS:
            try:
                devd[s] = sorted(n for n in reg if _deviation(states[n], grid[n, s], reg[n]))
            except SCHEMA_ERRORS:
                devd[s] = None
        self.record('4d', lambda: all(devd[s] is not None and F(len(devd[s]),
            len(reg) if self.dev else 32) <= F(1, 10) for s in SETTINGS),
            'REALIZED_DEVIATIONS_UNBOUND_OR_EXCESSIVE', deviated_ids=devd)
        fd = [c for c in grid.values() if funded(c, 'D')]
        self.record('4e', lambda: bool(fd) and all(parity_clean(c) for c in fd), 'INDEPENDENT_D_XD_PARITY',
            funded=len(fd), matched=sum(safe(parity_clean, c) for c in fd))

        def iso():
            ex = self.report['execution']
            caps = ex['funding_dispatches'], ex['daemon_launches']
            if not (ex['failure'] is None and all(integer(v) for v in caps)
                    and caps[0] <= CAPS['max_funding_calls_bank_wide']):
                return False
            if self.dev:
                return caps[1] <= ex['launch_limit']
            ch = ex['chains']
            return (caps[1] <= 2 * CAPS['max_launches_per_batch'] and ch.keys() == reg.keys()
                and caps[0] == sum(c['funding_dispatches'] for c in ch.values())
                and caps[1] == sum(b['daemon_launches'] for b in ex['batches'].values())
                and all(integer(ex['batches'][b]['daemon_launches'])
                    and ex['batches'][b]['daemon_launches'] <= CAPS['max_launches_per_batch']
                    for b in ('batch_1', 'batch_2'))
                and all(integer(c[k]) and c[k] <= lim for c in ch.values() for k, lim in (
                    ('funding_dispatches', CAPS['max_funding_calls_per_state']),
                    ('signing_dispatches', CAPS['max_prep_signings_per_state'])))
                and all(type(v := states[n][BFHC][o]['cross_owner_false_links']) is int and v == 0
                    for n in reg for o in OBSERVERS))

        self.record('4f', lambda: iso() and all(_scored_isolation(c) for c in grid.values()),
            'ISOLATION_CACHE_OR_CAP_INVALID')
        if self.dev:
            self.legacy('4f_baseline', '4g')
        else:
            self.record('4g', lambda: _rerun(self.report), 'RERUN_RECORD_INVALID')

    def row5(self):
        grid, states, reg = self.grid, self.states, self.reg
        self.record('5a', lambda: bool(self.joint) and all(_conservation(grid[n, s], reg[n]['amount'])
            for n, s in self.joint), 'SATOSHI_CONSERVATION', jointly_funded=len(self.joint),
            conserved=sum(safe(_conservation, grid[n, s], reg[n]['amount']) for n, s in self.joint))
        propd = [(n, s, a) for (n, s), c in grid.items() for a in ARMS if funded(c, a)]
        self.record('5b', lambda: bool(propd) and all(_proposal_bounds(
            states[n], grid[n, s], grid[n, s][PR][a], reg[n]['amount'], self.dev) for n, s, a in propd),
            'PROPOSAL_BOUND_OR_EXCESS_CAUSE_INVALID', max_excess=self.max_excess(propd))
        prem, f_ok = {}, True
        for n, s in sorted(self.joint):
            try:
                d, p = grid[n, s][PR]['D']['fee_sats'], grid[n, s][PR]['P']['fee_sats']
                if not (integer(d) and integer(p)):
                    f_ok = False
                elif p > d:
                    prem.setdefault(n, {})[s] = p - d
            except SCHEMA_ERRORS:
                f_ok = False
        self.record('5c', lambda: f_ok and bool(self.joint), 'FEE_PREMIUM_DIAGNOSTIC_UNAVAILABLE',
            P_fee_premiums=prem)
        clean, surp, sep, bad = [], [], {s: set() for s in SETTINGS}, False
        for n, s in sorted(self.joint):
            if n not in self.opp[s]:
                continue
            try:
                d, p = grid[n, s][PR]['D'], grid[n, s][PR]['P']
                delta = self.deltas[n, s]
                ed, ep = _excess(d), _excess(p)
                if ed == ep == 0:
                    clean.append((n, s, delta))
                    if delta >= 1 and d['change_sats'] is not None and p['change_sats'] is not None:
                        sep[s].add(n)
                if ed > 0:
                    surp.append(delta)
            except SCHEMA_ERRORS:
                bad = True
        cm = mean([dl for _, _, dl in clean if type(dl) is int])
        sm = mean([dl for dl in surp if type(dl) is int])
        common = set.intersection(*sep.values())
        sc = {s: len({reg[n]['stratum'] for n in sep[s]}) for s in SETTINGS}
        req = [(n, s, a) for n, s, _ in clean for a in ('D', 'P')]
        bad_s = [k for k in req if not safe(_validation, read(self.report, 'signing_validation', *k),
            grid[k[:2]][PR][k[2]], not self.dev)] if not self.dev else []
        self.record('5d', lambda: not bad and bool(clean) and cm >= F(1, 2)
            and (not surp or sm is not None and all(type(x) is int for x in surp) and cm >= sm / 2)
            and len(sep['c10']) >= 4 and len(sep['c1']) >= 2
            and all(v >= 2 for v in sc.values()) and len(common) >= 2
            and (self.dev or bool(req) and not bad_s),
            'CLEAN_RANGE_OR_BOUND_SIGNING_VALIDATION',
            clean_mean=cm, surplus_mean=sm,
            clean_to_surplus_ratio=cm / sm if cm is not None and sm else None,
            clean_cells=[(n, s) for n, s, _ in clean],
            separating_ids={s: sorted(v) for s, v in sep.items()}, common_ids=sorted(common),
            strata_count=sc, required_signings=req, invalid_signings=bad_s)
        if self.dev:
            self.legacy('5d_signing')
        self.record('5e', lambda: bool(self.joint) and all(
            _liquidity(states[n], grid[n, s], a, reg[n]['amount'], self.dev)
            for n, s in self.joint for a in ('D', 'P')), 'LIQUIDITY_BREAKDOWN_UNBOUND')

    def max_excess(self, propd):
        try:
            return max((_excess(self.grid[n, s][PR][a]) for n, s, a in propd), default=None)
        except SCHEMA_ERRORS:
            return None


def evaluate_d10_acceptance(report, *, registry=None, evaluation_mode):
    if evaluation_mode == 'ACCEPTANCE_HOLDOUT':
        raise Stage0BankRefusal('ACCEPTANCE_HOLDOUT_NOT_AUTHORIZED')
    require(evaluation_mode in (SYNTHETIC, DEVELOPMENT), 'EVALUATION_MODE_INVALID')
    pin = _bound_registry(registry)
    require(isinstance(report, Mapping), 'REPORT_INVALID')
    if evaluation_mode == SYNTHETIC:
        require(report.get('registry_sha256') == pin, 'REGISTRY_DIGEST_MISMATCH')
        require(report.get('verdict_scope') == SYNTHETIC and report.get('simulated') is True
            and all(report.get(k) == v for k, v in GOVERNANCE.items()), 'SYNTHETIC_SCOPE_INVALID')
        if isinstance(report.get('states'), Mapping):
            for row in report['states'].values():
                require(isinstance(row, Mapping) and row.get('simulated') is True, 'SYNTHETIC_SCOPE_INVALID')
                if isinstance(row.get('cells'), Mapping):
                    for cell in row['cells'].values():
                        require(isinstance(cell, Mapping) and cell.get('simulated') is True
                            and read(cell, PR, 'D', 'simulated_test_vector') is True,
                            'SYNTHETIC_SCOPE_INVALID')
    else:
        require(report.get('verdict_scope') != 'ACCEPTANCE_HOLDOUT', 'ACCEPTANCE_HOLDOUT_NOT_AUTHORIZED')
        require(report.get('r4_manifest_sha256') == R4_MANIFEST_SHA256
            and registry.get('r4_manifest_sha256') == R4_MANIFEST_SHA256, 'R4_MANIFEST_DIGEST_MISMATCH')
        smap = report.get('states')
        require(set(registry['states']) == DEV_IDS
            and all(isinstance(r, Mapping) and r.get('split') == 'development'
                for r in registry['states'].values())
            and isinstance(smap, Mapping) and set(smap) <= DEV_IDS, 'DEVELOPMENT_SCOPE_INVALID')
    ev = _Evaluation(report, registry['states'], evaluation_mode)
    for step in (ev.row1, ev.row2, ev.row3, ev.row4, ev.row5):
        step()
    clauses = ev.results
    fails = sorted(k for k, v in clauses.items() if v['status'] == 'FAIL')
    unav = sorted(k for k, v in clauses.items() if v['status'] == LEGACY)
    pre = 'SYNTHETIC' if evaluation_mode == SYNTHETIC else 'DEVELOPMENT_SANITY'
    rows = {k: ('FAIL' if any(clauses[c]['status'] == 'FAIL' for c in ns)
        else LEGACY if any(clauses[c]['status'] == LEGACY for c in ns) else 'PASS')
        for k, ns in ROWS.items()}
    return dict(GOVERNANCE, verdict_scope=evaluation_mode, registry_sha256=pin,
        verdict=pre + ('_FAIL' if fails or unav else '_PASS'), rows=rows,
        sub_clauses=clauses, failing_sub_clauses=fails, not_evaluable=unav)
