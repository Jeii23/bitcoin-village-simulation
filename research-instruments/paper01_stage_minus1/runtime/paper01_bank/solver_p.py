"""Exact bounded selection from public history and actor-local observations."""
from collections import Counter
from dataclasses import dataclass
from time import monotonic

from paper01_static.observers import h_std

VALUE = 'PRUNE_VALUE_LB'
L1 = 'PRUNE_DOMINATED_L1'
L2 = 'PRUNE_DOMINATED_L2'
L3 = 'PRUNE_DOMINATED_L3'
RULES = (VALUE, L1, L2, L3)
DISPOSITIONS = ('feasible', 'conclusively_infeasible', 'soundly_pruned', 'unresolved')
ASSUMPTIONS = dict(core='30.3', wallet='software P2WPKH descriptor',
                   fee_rate_sat_vb=1, recipient='one fixed positive P2WPKH',
                   change='optional P2WPKH', subtractFeeFromOutputs=[],
                   add_inputs=False, input_weight_overrides=False)


@dataclass(frozen=True)
class Coin:
    outpoint: tuple
    address: str
    value_sats: int


def partitions(public, baseline, own_changes):
    base = h_std(public).at(baseline)
    parent = {a: group[0] for group in base for a in group}

    def root(a):
        while parent[a] != a:
            a = parent[a]
        return a

    for spent_addresses, change_address in own_changes:
        for address in spent_addresses:
            a, b = sorted((root(address), root(change_address)))
            parent[b] = a
    groups = {}
    for address in sorted(parent):
        groups.setdefault(root(address), []).append(address)
    return tuple(map(tuple, base)), tuple(sorted(map(tuple, groups.values())))


def make_p_inputs(public, baseline, eligible, receipt_log, own_change_log):
    """Project the same local records regardless of whether evaluator truth is built."""
    coins = tuple(sorted(eligible, key=lambda coin: coin.outpoint))
    receipts = {point: tag for point, tag in receipt_log}
    if len(receipts) != len(coins) or set(receipts) != {coin.outpoint for coin in coins}:
        raise ValueError('LOCAL_RECEIPT_COVERAGE')
    return public, baseline, coins, receipts, tuple(own_change_log)


def min_fee_lb(n):
    return (166 + 269 * n) // 4


def dominance(prefix, n, incumbent):
    if incumbent is None:
        return None
    c, s = prefix
    if c > incumbent[0]:
        return L1
    if c == incumbent[0] and s > incumbent[1]:
        return L2
    if (c, s) == incumbent[:2] and min_fee_lb(n) > incumbent[2]:
        return L3
    return None


def members(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


class Universe:
    def __init__(self, public, baseline, eligible, receipts, own_changes):
        self.baseline, self.augmented = partitions(public, baseline, own_changes)
        lookup = {a: group for group in self.augmented for a in group}
        groups = {}
        for coin in eligible:
            groups.setdefault(lookup[coin.address], []).append(coin)

        def group_order(coins):
            tags = [receipts[coin.outpoint] for coin in coins]
            sources = len({tag for tag in tags if tag is not None}) + tags.count(None)
            return -sum(coin.value_sats for coin in coins), sources, min(coin.outpoint for coin in coins)

        ordered = sorted(groups.values(), key=group_order)
        self.coins = tuple(coin for group in ordered for coin in
                           sorted(group, key=lambda coin: (-coin.value_sats, coin.outpoint)))
        self.components = tuple(lookup[coin.address] for coin in self.coins)
        self.tags = tuple(receipts[coin.outpoint] for coin in self.coins)
        self.total_components = len(groups)
        self.size = (1 << len(self.coins)) - 1
        if not 1 <= len(self.coins) <= 16:
            raise ValueError('UNIVERSE_BOUND')

    def prefix(self, mask):
        indices = list(members(mask))
        c = len({self.components[i] for i in indices})
        k = len({self.tags[i] for i in indices if self.tags[i] is not None})
        u = sum(self.tags[i] is None for i in indices)
        return c, k, u

    def amount(self, mask):
        return sum(self.coins[i].value_sats for i in members(mask))

    def points(self, mask):
        return tuple(sorted(self.coins[i].outpoint for i in members(mask)))

    def mask(self, points):
        points = {tuple(point) for point in points}
        mask = sum(1 << i for i, coin in enumerate(self.coins) if coin.outpoint in points)
        if mask.bit_count() != len(points):
            raise ValueError('CANDIDATE_OUTSIDE_UNIVERSE')
        return mask

    def objective(self, mask, row):
        c, k, u = self.prefix(mask)
        return c, k + u, row['fee_sats'], row['change_sats'] or 0, self.points(mask)


def certificates(universe, coverage, exact, best):
    unresolved = [mask for mask, (status, _) in coverage.items() if status == 'unresolved']
    no_feasible = len(coverage) == universe.size and all(
        status == 'conclusively_infeasible' or reason == VALUE
        for status, reason in coverage.values()
    )
    exhaustive = (len(exact) == universe.size and
                  all(r['disposition'] in ('feasible', 'conclusively_infeasible')
                      for r in exact.values()))
    minimum, complete = False, False
    if best:
        minimum = len(coverage) == universe.size and not any(
            universe.prefix(mask)[0] < best[0] for mask in unresolved)
        complete = minimum and not any(
            (c, k + u, min_fee_lb(mask.bit_count()), 0, universe.points(mask)) <= best
            for mask in unresolved for c, k, u in [universe.prefix(mask)])
    return dict(feasibility_status='feasible' if best else (
        'no_feasible_subset' if no_feasible else 'unresolved'),
        no_feasible_subset_certified=no_feasible, exhaustive_enumeration=exhaustive,
        minimum_component=minimum, complete_lexicographic_optimum=complete)


def submasks(chosen, remaining):
    suffix = remaining
    while True:
        mask = chosen | suffix
        if mask:
            yield mask
        if not suffix:
            break
        suffix = (suffix - 1) & remaining


class Search:
    """Store disjoint proof regions and exact-set references, indexed by subset bitmask."""
    def __init__(self, universe, funder):
        self.universe, self.funder = universe, funder
        self.amount = funder.amount
        self.exact = {}
        self.coverage = {}
        self.proofs = []
        self.best = None
        self.winner = None
        self.exhaustive = False
        self.exhaustive_valid = None
        self.timings_ms = {}

    def evaluate(self, mask):
        if mask not in self.exact:
            row = self.funder(self.universe.points(mask))
            if row['disposition'] == 'feasible':
                obj = self.universe.objective(mask, row)
                row = dict(row, objective=obj)
            c, k, u = self.universe.prefix(mask)
            row = dict(row, L1_components=c, L2_sources=k + u,
                       known_source_count=k, unknown_singleton_count=u)
            self.exact[mask] = row
        return self.exact[mask]

    def prune(self, chosen, remaining, rule, **bounds):
        count = (1 << remaining.bit_count()) - int(chosen == 0)
        proof = dict(chosen_mask=chosen, remaining_mask=remaining, covered=count,
                     rule=rule, incumbent=self.best, bounds=bounds)
        self.proofs.append(proof)
        for mask in submasks(chosen, remaining):
            self.coverage[mask] = ('soundly_pruned', rule)

    def visit(self, chosen, remaining):
        u = self.universe
        if not (chosen or remaining):
            return
        effective_ub = u.amount(chosen) - 67 * chosen.bit_count() + sum(
            max(0, u.coins[i].value_sats - 67) for i in members(remaining))
        if effective_ub < self.amount + 41:
            self.prune(chosen, remaining, VALUE, effective_ub=effective_ub,
                       required=self.amount + 41)
            return
        if chosen:
            c, k, unknown = u.prefix(chosen)
            n = chosen.bit_count()
            fee_lb = min_fee_lb(n)
            rule = dominance((c, k + unknown), n, self.best)
            if rule:
                self.prune(chosen, remaining, rule, prefix=(c, k + unknown), min_fee_lb=fee_lb)
                return
            if u.amount(chosen) < self.amount + fee_lb:
                self.prune(chosen, 0, VALUE, value_sats=u.amount(chosen),
                           required=self.amount + fee_lb, min_fee_lb=fee_lb)
            else:
                row = self.evaluate(chosen)
                self.coverage[chosen] = (row['disposition'], None)
                if row['disposition'] == 'feasible':
                    if self.best is None or row['objective'] < self.best:
                        self.best, self.winner = row['objective'], chosen
        # Combination tree: each sibling owns a disjoint suffix of the mask universe.
        while remaining:
            bit = remaining & -remaining
            remaining ^= bit
            self.visit(chosen | bit, remaining)

    def solve(self, exhaustive):
        start = monotonic()
        self.exhaustive = exhaustive
        if exhaustive:
            for mask in range(1, self.universe.size + 1):
                self.evaluate(mask)
            self.timings_ms['exhaustive'] = round((monotonic() - start) * 1000, 3)
        start = monotonic()
        self.visit(0, self.universe.size)
        if len(self.coverage) != self.universe.size:
            raise ValueError('INCOMPLETE_MASK_ACCOUNTING')
        self.timings_ms['bnb'] = round((monotonic() - start) * 1000, 3)
        if exhaustive:
            self.exhaustive_valid = self.validate_exhaustive()

    def validate_exhaustive(self):
        feasible = {mask: row['objective'] for mask, row in self.exact.items()
                    if row['disposition'] == 'feasible'}
        winner = min(feasible.values(), default=None)
        for mask, objective in feasible.items():
            rule = self.coverage[mask][1]
            if objective[2] < min_fee_lb(mask.bit_count()) or rule == VALUE:
                raise ValueError('UNSOUND_VALUE_BOUND')
            if rule in (L1, L2, L3):
                level = RULES.index(rule)
                if objective[:level] <= winner[:level]:
                    raise ValueError('UNSOUND_DOMINANCE_BOUND')
        if self.best != winner:
            raise ValueError('EXHAUSTIVE_OPTIMUM_MISMATCH')
        return not any(row['disposition'] == 'unresolved' for row in self.exact.values())

    def certificate(self):
        return certificates(self.universe, self.coverage, self.exact, self.best)

    def catalogue(self):
        # Exact observations (including exhaustive controls and probes) and search
        # proof regions coexist, so a pruned mask can still have a separate Core draw.
        exact = {str(mask): row for mask, row in sorted(self.exact.items())}
        counts = Counter(s for s, _ in self.coverage.values())
        rules = Counter(rule for _, rule in self.coverage.values() if rule)
        directly_evaluated = [mask for mask, (_, rule) in self.coverage.items() if rule is None]
        return dict(universe=self.universe.size,
                    bit_order=[dict(outpoint=coin.outpoint, address=coin.address,
                                    value_sats=coin.value_sats, provisional_tag=tag,
                                    component=component)
                               for coin, tag, component in zip(self.universe.coins,
                                                              self.universe.tags,
                                                              self.universe.components)],
                    exact=exact, bnb_evaluated_masks=sorted(directly_evaluated),
                    proof_assumptions=ASSUMPTIONS, proofs=self.proofs,
                    counts={s: counts[s] for s in DISPOSITIONS},
                    pruning_counts={rule: rules[rule] for rule in RULES},
                    certificates=self.certificate(), optimum=self.best, winner_mask=self.winner,
                    exhaustive_control=self.exhaustive,
                    exhaustive_vs_bnb=self.exhaustive_valid, timings_ms=self.timings_ms)


def solve_p(public_prehistory, baseline_after_tx, eligible_utxos, local_receipt_records,
            local_own_change_records, exact_funder):
    universe = Universe(public_prehistory, baseline_after_tx, eligible_utxos,
                        local_receipt_records, local_own_change_records)
    search = Search(universe, exact_funder)
    search.solve(exhaustive=len(eligible_utxos) <= 6)
    return search


def opportunity(search, x_d=None):
    u = search.universe
    start = monotonic()
    if x_d:
        search.evaluate(u.mask(x_d['submitted_set']))

    def known():
        witnesses = {}
        for mask, row in sorted(search.exact.items()):
            if row['disposition'] == 'feasible':
                witnesses.setdefault(u.prefix(mask)[0], (mask, row))
        return witnesses

    probes = []
    witnesses = known()
    if (len(witnesses) == 1 and search.winner and len(u.coins) >= 8
            and search.best[0] < u.total_components):
        used = {u.components[i] for i in members(search.winner)}
        remaining = sorted((component, coin.outpoint, i) for i, (component, coin) in
                           enumerate(zip(u.components, u.coins)) if component not in used)
        for component, _, i in remaining:
            if component in used:
                continue
            used.add(component)
            mask = search.winner | (1 << i)
            probes.append(mask)
            if search.evaluate(mask)['disposition'] == 'feasible':
                break
        witnesses = known()

    certified = search.certificate()
    reference = min(witnesses, default=None)
    unresolved = 0
    if len(witnesses) >= 2:
        status = 'present'
    elif certified['no_feasible_subset_certified']:
        status = 'absent'
    else:
        for mask, (disposition, rule) in search.coverage.items():
            c = u.prefix(mask)[0]
            if reference is not None and c == reference:
                continue
            observed = search.exact.get(mask, {}).get('disposition')
            if observed != 'conclusively_infeasible' and disposition != 'conclusively_infeasible' and rule != VALUE:
                unresolved += 1
        status = 'absent' if reference is not None and unresolved == 0 else 'unresolved'
    evidence = [dict(mask=mask, L1=c, outpoints=u.points(mask),
                     construction_key=row['construction_key'], draw_id=row['draw_id'],
                     raw_dispatch_sha256=row['raw_dispatch_sha256'], proposal_hash=row['proposal_hash'])
                for c, (mask, row) in sorted(witnesses.items())[:2]]
    search.timings_ms['opportunity'] = round((monotonic() - start) * 1000, 3)
    return dict(opportunity_status=status, opportunity_witnesses=evidence,
                opportunity_unresolved_count=unresolved, opportunity_probe_masks=probes,
                later_recovery_only_status='unclassified_deferred_to_stage_minus1b')
