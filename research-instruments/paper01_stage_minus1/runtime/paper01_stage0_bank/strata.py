"""A3 strata and outcome-blind provisional manual allocation."""
from collections import Counter
from fractions import Fraction

from . import GOVERNANCE, checksum, require

A3_VERBATIM_STRATA = (
    'funded_no_opportunity_control', 'infeasible_control', 'small_discretionary',
    'large_discretionary', 'stressed_multi_component', 'own_change_lineage',
    'tag_discordant',
)
A3_CONTROL_STRATA = frozenset(A3_VERBATIM_STRATA[:2])
A3_NON_CONTROL_STRATA = frozenset(A3_VERBATIM_STRATA) - A3_CONTROL_STRATA
A3_STRATUM_TARGETS = dict(zip(A3_VERBATIM_STRATA, (2, 2, 6, 6, 6, 5, 5)))
R6_TO_A3_CROSSWALK = {
    'control_no_opportunity': 'funded_no_opportunity_control',
    'control_infeasible': 'infeasible_control',
    'own_change': 'own_change_lineage',
    'stressed_multi_component': 'stressed_multi_component',
    'tag_discordant': 'tag_discordant',
}
# normal_single_source and multi_source_overlap describe source overlap.
# Either label can occur at either A3 size: small (2–7) or large (8–16).

ROSTER_KEYS = frozenset(('state_id', 'stratum', 'batch_id', 'has_own_change_recipe',
                         'recipient_reused_recipe', 'utxo_count'))


def build_a3_manual_subset(universe_roster, target_size, *, seed=20261127,
                           exclude_controls=True):
    require(type(target_size) is int and target_size >= 0 and type(seed) is int
            and type(exclude_controls) is bool, 'ALLOCATION_PARAMETERS_INVALID')
    roster = {}
    for row in universe_roster:
        require(type(row) is dict and not row.keys() - ROSTER_KEYS,
                'OUTCOME_SELECTION_FORBIDDEN')
        require(row.keys() == ROSTER_KEYS, 'MANUAL_ROSTER_INVALID')
        name = row['state_id']
        require(type(name) is str and name and name not in roster
                and row['stratum'] in A3_VERBATIM_STRATA
                and row['batch_id'] in ('batch_1', 'batch_2')
                and type(row['has_own_change_recipe']) is bool
                and type(row['recipient_reused_recipe']) is bool
                and type(row['utxo_count']) is int and 1 <= row['utxo_count'] <= 16,
                'MANUAL_ROSTER_INVALID')
        roster[name] = row
    eligible = [row for row in roster.values()
                if not exclude_controls or row['stratum'] not in A3_CONTROL_STRATA]
    require(len(eligible) >= target_size, 'INSUFFICIENT_STRATUM_CAPACITY')
    quotas = dict.fromkeys(A3_VERBATIM_STRATA, 0)
    if target_size:
        counts = Counter(row['stratum'] for row in eligible)
        exact = {s: Fraction(target_size * n, len(eligible)) for s, n in counts.items()}
        quotas.update({s: int(q) for s, q in exact.items()})
        rank = sorted(exact, key=lambda s: (quotas[s] - exact[s], s))
        for s in rank[:target_size - sum(quotas.values())]:
            quotas[s] += 1
    chosen = []
    for s, n in quotas.items():
        ids = [r['state_id'] for r in eligible if r['stratum'] == s]
        chosen.extend(sorted(ids, key=lambda name: (checksum([seed, s, name]), name))[:n])
    chosen.sort()
    manifest = dict(GOVERNANCE, d5_status='OPEN_PROVISIONAL_DEVELOPMENT',
                    d11_status='OPEN_PROVISIONAL_DEVELOPMENT',
                    allocation_method='hamilton_largest_remainder_provisional',
                    target_size=target_size, seed=seed, exclude_controls=exclude_controls,
                    universe_digest=checksum([roster[k] for k in sorted(roster)]),
                    stratum_quotas=quotas, subset_state_ids=chosen,
                    arms={'M0': list(chosen), 'M1': list(chosen)})
    return dict(manifest, manifest_sha256=checksum(manifest))
