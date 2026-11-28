"""Prospective recipe definitions and registration."""
from collections import Counter
from dataclasses import asdict, dataclass
from itertools import combinations
import re

from paper01_bank.bank_spec import DEVELOPMENT_BANK_SPEC, PREP_FEE
from paper01_bank.solver_p import min_fee_lb

from . import GOVERNANCE, checksum, require
from .strata import A3_STRATUM_TARGETS, A3_VERBATIM_STRATA, A3_CONTROL_STRATA

SETTINGS = ('c10', 'c1')
BATCHES = ('batch_1', 'batch_2')
SPLIT = 'acceptance_holdout_prospective'
CAPS = dict(max_prep_signings_per_state=38, session_signing_hard_cap=40,
            max_launches_per_batch=60, max_funding_calls_per_state=192,
            max_funding_calls_bank_wide=2500, max_validation_clones_per_batch=12)
CONTROL, INFEASIBLE, SMALL, LARGE, STRESSED, OWN, TAGGED = A3_VERBATIM_STRATA


@dataclass(frozen=True)
class OwnChangeHop:
    parent_label: str
    change_label: str
    payee_label: str
    payment_sats: int
    payee_seen: bool


@dataclass(frozen=True)
class Stage0Recipe:
    state_id: str
    batch_id: str
    stratum: str
    recipe_family_id: str
    amount: int
    seen: bool
    regime: str
    live: tuple[tuple[str, int, str | None], ...]
    cospends: tuple[tuple[str, ...], ...]
    prior: tuple[tuple[str, int], ...]
    own_changes: tuple[OwnChangeHop, ...]
    cohort: tuple[str, ...]
    h_components: tuple
    p_components: tuple
    oracle_components: tuple
    prospective: tuple
    split: str = SPLIT
    control_subtype: str | None = None
    extra_non_actor_sources: int = 0
    notes: str = ''


def prep_plan(recipe):
    """Validate spending topology and return (depth, value, terminal) per hop."""
    prior = dict(recipe.prior)
    require(len(prior) == len(recipe.prior) and all(
        type(v) is int and v >= 294 for v in prior.values()), 'PRIOR_INVALID')
    unused = prior.copy()
    for group in recipe.cospends:
        require(len(group) >= 2 and len(set(group)) == len(group)
                and all(a in unused for a in group), 'COSPEND_INPUT_INVALID')
        require(sum(unused.pop(a) for a in group) >= PREP_FEE + 294, 'COSPEND_VALUE_INVALID')
    live = {}
    for label, value, tag in recipe.live:
        require(type(value) is int and value >= 294 and (tag is None or
                type(tag) is str and re.fullmatch(r'rcpt_[0-9]+', tag)), 'LIVE_RECEIPT_INVALID')
        live.setdefault(label, []).append((value, tag))
    hop_parents = {hop.parent_label for hop in recipe.own_changes}
    seen_labels = set(prior)
    payees = set()
    plans = []
    for i, hop in enumerate(recipe.own_changes):
        parent, change, payee = hop.parent_label, hop.change_label, hop.payee_label
        require(change not in seen_labels and payee not in payees
                and payee not in recipe.cohort and type(hop.payee_seen) is bool
                and type(hop.payment_sats) is int and hop.payment_sats >= 294,
                'OWN_CHANGE_INVALID')
        if parent in unused:
            depth, value = 0, unused.pop(parent)
        else:
            require(i and parent == recipe.own_changes[i-1].change_label and parent not in live,
                    'OWN_CHANGE_PARENT_INVALID')
            depth, value = plans[-1][0] + 1, plans[-1][1]
        value -= hop.payment_sats + PREP_FEE
        terminal = change not in hop_parents
        require(value >= 294 and (live.get(change) == [(value, None)] if terminal
                                  else change not in live), 'OWN_CHANGE_VALUE_INVALID')
        seen_labels.add(change)
        payees.add(payee)
        plans.append((depth, value, terminal))
    require(not unused, 'PRIOR_UNSPENT')
    return tuple(plans)


def predict_prep_signings(recipe):
    plans = prep_plan(recipe)
    extras = recipe.extra_non_actor_sources
    require(type(extras) is int and extras >= 0, 'EXTRA_SOURCE_COUNT_INVALID')
    n = (1 + len(recipe.prior) + len(recipe.cospends) + len(recipe.own_changes)
         + len(recipe.live) - sum(terminal for _, _, terminal in plans) + extras)
    require(n <= CAPS['max_prep_signings_per_state'], 'PREP_SIGNING_CAP_EXCEEDED', n)
    return n


def _groups(cohort, links):
    groups = [{a} for a in cohort]
    for link in links:
        touching = [g for g in groups if g.intersection(link)]
        groups = [g for g in groups if g not in touching] + [set().union(*touching)]
    return tuple(sorted(tuple(sorted(g)) for g in groups))


def _recipe(i, stratum, amount, seen, regime, values, optimum, *,
            groups=(), repeat=None, hops=(), tags=None, control=None):
    labels = [f'a{j}' for j in range(len(values))]
    if repeat is not None:
        labels[repeat[1]] = labels[repeat[0]]
    if hops:
        labels[1] = f'a_chg{len(hops)}'
    cospends = tuple(tuple(labels[j] for j in g) for g in groups)
    own = tuple(OwnChangeHop(labels[0] if j == 0 else f'a_chg{j}',
                             f'a_chg{j+1}', f'historic_payee_{j}', 1500, payee_seen)
                for j, payee_seen in enumerate(hops))
    prior = [(a, 10000) for group in cospends for a in group]
    if hops:
        prior.append((labels[0], values[1] + len(hops) * (1500 + PREP_FEE)))
    tag_ids = list(range(1, len(values) + 1))
    for group in groups:
        for j in group:
            tag_ids[j] = group[0] + 1
    if tags:
        for j, tag in tags.items():
            tag_ids[j] = tag
    if hops:
        tag_ids[1] = None
    live = tuple((a, v, f'rcpt_{tag}' if tag is not None else None)
                 for a, v, tag in zip(labels, values, tag_ids))
    cohort = tuple(sorted(set(labels) | {h.change_label for h in own}))
    links = [(h.parent_label, h.change_label) for h in own]
    public_links = [link for link, hop in zip(links, own) if hop.payee_seen]
    feasibility = 'no_feasible_subset' if optimum[0] is None else 'feasible'
    return Stage0Recipe(
        f'S0-{i:02}', BATCHES[(i-1)//16], stratum, f'a3-stage0-{i:02}',
        amount, seen, regime, live, cospends, tuple(prior), own, cohort,
        _groups(cohort, (*cospends, *public_links)),
        _groups(cohort, (*cospends, *links)), _groups(cohort, (*cospends, *links)),
        (*optimum, 'absent' if stratum in A3_CONTROL_STRATA else 'present', feasibility),
        control_subtype=control,
        extra_non_actor_sources=max(0, 3 - (len(prior) + len(live) - bool(own))),
    )


R = _recipe
D, E = 'dispersed', 'equal_value'
STAGE0_BANK_SPEC = (
    R(1, CONTROL, 10300, False, 'exact_control', (10410,), (1, 1), control='singleton_exact'),
    R(2, INFEASIBLE, 11400, False, 'infeasible_control', (2100, 2800, 3300), (None, None),
      control='below_payment'),
    R(3, SMALL, 10800, True, D, (10910, 2300, 2700), (1, 1)),
    R(4, SMALL, 11200, True, E, (5800,)*4, (2, 2)),
    R(5, SMALL, 11500, False, D, (14500, 2500, 3000, 3100, 3300), (1, 1), repeat=(2, 3)),
    R(6, LARGE, 13100, True, D, (16000, 16500, 2000, 2400, 2900, 3100, 3500, 3600), (1, 1)),
    R(7, LARGE, 12900, True, D, (13300, 2200, 2300, 2400, 2500, 2600, 2700, 2800, 2900, 3000), (1, 1)),
    R(8, LARGE, 13700, True, D, (14100, 2200, 2300, 2400, 2500, 2600, 2700, 2800, 2900, 3000, 3100, 3200), (1, 1)),
    R(9, STRESSED, 14800, True, E, (7650,)*4, (2, 2)),
    R(10, STRESSED, 16700, True, E, (2850,)*10, (3, 3), groups=((0,1,2),(3,4,5),(6,7),(8,9))),
    R(11, STRESSED, 15100, True, D, (7900, 7900, 2100, 2200, 2300, 2400, 2500, 2600), (2, 2)),
    R(12, OWN, 12000, False, D, (6200, 6200, 2500, 3100), (1, 2), hops=(False, False)),
    R(13, OWN, 12100, False, D, (6250, 6250, 2900, 3300), (1, 2), hops=(False,)),
    R(14, OWN, 12300, False, D, (6350, 6350, 2200, 2300, 2400, 2500, 2600, 2700), (1, 2), hops=(False,)),
    R(15, TAGGED, 12600, True, E, (6500,)*4, (2, 1), tags={1: 1}),
    R(16, TAGGED, 13500, False, D, (13900, 2600, 2800, 2900, 3100), (1, 1), groups=((1,2),), tags={2: 3}),
    R(17, CONTROL, 11900, True, E, (6500,)*3, (1, 1),
      groups=((0,1,2),), control='multi_utxo_single_component'),
    R(18, INFEASIBLE, 12400, False, 'infeasible_control', (3350, 4060, 5060), (None, None),
      control='fee_boundary_infeasible'),
    R(19, SMALL, 11600, True, E, (6000,)*3, (2, 2)),
    R(20, SMALL, 11700, True, D, (12100, 2300, 2600, 2900, 3200), (1, 1)),
    R(21, SMALL, 11800, False, D, (14800, 2700, 2800, 2900, 3100, 3300), (1, 1)),
    R(22, LARGE, 14300, True, D, (14700, *range(2000,3300,100)), (1, 1)),
    R(23, LARGE, 14400, True, D, (14800, *range(2000,3500,100)), (1, 1)),
    R(24, LARGE, 14500, True, D, (14900, *range(2200,2900,100)), (1, 1)),
    R(25, STRESSED, 15000, True, E, (7750,)*5, (2, 2)),
    R(26, STRESSED, 15700, True, D, (8100, 8100, 2300, 2400, 2500, 2600, 2700, 2800), (2, 2)),
    R(27, STRESSED, 16000, True, D, (8250, 8250, 2200, 2300, 2400, 2500, 2600, 2700, 2800, 2900), (2, 2)),
    R(28, OWN, 12800, False, D, (6600, 6600, 2700, 2900, 3200), (1, 2), hops=(True,)),
    R(29, OWN, 13000, False, D, (6700, 6700, 2900, 3200), (1, 2), hops=(False,)),
    R(30, TAGGED, 13600, False, E, (7000,)*4, (2, 1), tags={1: 1}),
    R(31, TAGGED, 14000, False, E, (7200,)*6, (1, 2), groups=((0,1),), tags={1: 17}),
    R(32, TAGGED, 15200, False, D, (18200, 2200, 2400, 2600, 2800, 3000, 3200, 3400), (1, 1), tags={1: 1}),
)
del R, D, E


def r4_hops(recipe):
    if recipe.own_change is None:
        return ()
    parent, change, payment = recipe.own_change
    return (OwnChangeHop(parent, change, 'historic_payee', payment, False),)


def structural_fingerprint(recipe):
    """Canonicalize the bipartite incidence of P components and receipt tags."""
    hops = recipe.own_changes if isinstance(recipe, Stage0Recipe) else r4_hops(recipe)
    depths = {}
    for hop in hops:
        depths[hop.change_label] = depths.get(hop.parent_label, 0) + 1
    components = []
    for component in recipe.p_components:
        values = [(v, tag) for a, v, tag in recipe.live if a in component]
        components.append(tuple(sorted(v for v, _ in values)))
    # Pairwise equality edges retain the value, same-address and component
    # signatures without relying on a particular tag or address spelling.
    indexed = [(a, v, tag, index, components[index])
               for index, component in enumerate(recipe.p_components)
               for a, v, tag in recipe.live if a in component]
    tag_groups = {}
    for _, value, tag, _, component in indexed:
        if tag is not None:
            tag_groups.setdefault(tag, []).append((value, component))
    relations = [(tuple(sorted(((av, ac), (bv, bc)))), a == b, ai == bi,
                  at is not None and at == bt)
                 for (a, av, at, ai, ac), (b, bv, bt, bi, bc) in combinations(indexed, 2)]
    tags = (tuple(sorted(tuple(sorted(g)) for g in tag_groups.values())),
            tuple(sorted(relations)))
    return (recipe.amount, recipe.seen, tuple(sorted(components)),
            tuple(sorted(depths.values())), tags)


def validate_recipe_registry(recipes):
    require(len(recipes) == 32, 'REGISTRY_STATE_COUNT')
    require({r.state_id for r in recipes} == {f'S0-{i:02}' for i in range(1, 33)},
            'REGISTRY_STATE_IDS')
    require(Counter(r.stratum for r in recipes) == A3_STRATUM_TARGETS, 'STRATUM_COUNTS')
    families = {r.recipe_family_id for r in recipes}
    require(len(families) == 32 and not families.intersection(DEVELOPMENT_BANK_SPEC),
            'RECIPE_FAMILY_OVERLAP')
    r4 = {structural_fingerprint(r) for r in DEVELOPMENT_BANK_SPEC.values()}
    for r in recipes:
        require(type(r.amount) is int and r.amount >= 1000 and type(r.seen) is bool
                and r.batch_id == BATCHES[(int(r.state_id[-2:])-1)//16]
                and r.split == SPLIT and 1 <= len(r.live) <= 16,
                'RECIPE_METADATA_INVALID', r.state_id)
        require(r.cohort == tuple(sorted({a for a, *_ in (*r.live, *r.prior)}
                    | {a for h in r.own_changes for a in (h.parent_label, h.change_label)}
                    | {a for group in r.cospends for a in group})),
                'RECIPE_COHORT_INVALID', r.state_id)
        require(r.regime in ('dispersed', 'equal_value', 'exact_control', 'infeasible_control')
                and (r.regime != 'equal_value' or len({v for _, v, _ in r.live}) == 1),
                'REGIME_INVALID', r.state_id)
        require(type(r.prospective) is tuple and len(r.prospective) == 4,
                'PROSPECTIVE_CLASS_INVALID', r.state_id)
        c, l2, chance, status = r.prospective
        feasible = r.stratum != INFEASIBLE
        require(chance == ('absent' if r.stratum in A3_CONTROL_STRATA else 'present')
                and status == ('feasible' if feasible else 'no_feasible_subset')
                and (all(type(v) is int and 1 <= v <= len(r.live) for v in (c,l2))
                     if feasible else c is None and l2 is None),
                'PROSPECTIVE_CLASS_INVALID', r.state_id)
        predict_prep_signings(r)
        require(structural_fingerprint(r) not in r4, 'R4_RECIPE_OVERLAP', r.state_id)
    for batch in BATCHES:
        rows = [r for r in recipes if r.batch_id == batch]
        counts = Counter(r.stratum for r in rows)
        require(len(rows) == 16 and sum(len(r.live) >= 8 for r in rows) == 6
                and all(counts[s] == A3_STRATUM_TARGETS[s] // 2
                        for s in (CONTROL, INFEASIBLE, SMALL, LARGE, STRESSED))
                and counts[OWN] in (2, 3) and counts[TAGGED] in (2, 3), 'BATCH_BALANCE', batch)
    require(sum(r.seen for r in recipes) == 18, 'RECIPIENT_BALANCE')
    regimes = Counter(r.regime for r in recipes)
    require(regimes['dispersed'] >= 12 and regimes['equal_value'] >= 8, 'REGIME_BALANCE')
    by_stratum = {s: [r for r in recipes if r.stratum == s] for s in A3_VERBATIM_STRATA}
    sizes = lambda s: sorted(len(r.live) for r in by_stratum[s])
    small = by_stratum[SMALL]
    require(set(sizes(SMALL)) == {3, 4, 5, 6}
            and {r.regime for r in small} == {'dispersed', 'equal_value'}
            and {r.seen for r in small} == {False, True}, 'SMALL_COVERAGE')
    require({8, 10, 12, 14, 16} <= set(sizes(LARGE)) <= set(range(8, 17)), 'LARGE_COVERAGE')
    require(sum(n >= 8 for n in sizes(STRESSED)) == 4
            and all(n in (4,5,6) or 8 <= n <= 16 for n in sizes(STRESSED)), 'STRESSED_COVERAGE')
    require(sum(n >= 8 for n in sizes(OWN)) == 1, 'OWN_CHANGE_COVERAGE')
    require(sum(n >= 8 for n in sizes(TAGGED)) == 1
            and all(n in (4,5,6) or 8 <= n <= 12 for n in sizes(TAGGED)), 'TAG_COVERAGE')
    for stratum, subtypes in ((CONTROL, {'singleton_exact', 'multi_utxo_single_component'}),
                               (INFEASIBLE, {'below_payment', 'fee_boundary_infeasible'})):
        require({r.control_subtype for r in by_stratum[stratum]} == subtypes, 'CONTROL_COVERAGE')
    for r in recipes:
        values = [v for _, v, _ in r.live]
        n = len(values)
        match r.control_subtype:
            case 'singleton_exact':
                require(values == [r.amount + 110] and r.extra_non_actor_sources >= 2,
                        'SINGLETON_CONTROL_INVALID')
            case 'multi_utxo_single_component':
                require(n >= 3 and len(r.p_components) == 1, 'MULTI_UTXO_CONTROL_INVALID')
            case 'below_payment':
                require(sum(values) < r.amount, 'BELOW_PAYMENT_CONTROL_INVALID')
            case 'fee_boundary_infeasible':
                require(sum(values) >= r.amount and all(
                    sum(subset) < r.amount + min_fee_lb(k) and
                    sum(subset) < r.amount + 68*k + 42
                    for k in range(1, n+1) for subset in combinations(values, k)),
                    'FEE_BOUNDARY_CONTROL_INVALID')
    return by_stratum


def register_prospective_bank(recipes=STAGE0_BANK_SPEC, *, generator_seed=20261128):
    require(type(generator_seed) is int, 'GENERATOR_SEED_INVALID')
    recipes = tuple(sorted(recipes, key=lambda r: r.state_id))
    validate_recipe_registry(recipes)
    states, roster = {}, []
    for r in recipes:
        row = dict(state_id=r.state_id, stratum=r.stratum, batch_id=r.batch_id,
                   has_own_change_recipe=bool(r.own_changes),
                   recipient_reused_recipe=r.seen, utxo_count=len(r.live))
        roster.append(row)
        states[r.state_id] = dict(row, seen=r.seen, prospective=list(r.prospective),
                                  control_subtype=r.control_subtype, split=r.split,
                                  amount=r.amount, regime=r.regime,
                                  predicted_prep_signings=predict_prep_signings(r),
                                  recipe_sha256=checksum(asdict(r)))
    batches = {batch: dict(state_count=16, large_states=6,
                           stratum_counts=dict(Counter(r.stratum for r in recipes if r.batch_id == batch)))
               for batch in BATCHES}
    body = dict(GOVERNANCE, generator_seed=generator_seed, **CAPS, states=states,
                batches=batches, manual_roster=roster)
    return dict(body, registry_sha256=checksum(body))
