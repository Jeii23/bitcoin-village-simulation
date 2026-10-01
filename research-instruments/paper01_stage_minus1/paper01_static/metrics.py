from .rejection import Paper01Rejection
"""Exact fixed-cohort and full-history metrics, preserving non-cohort closure."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from .truth import require_truth


def ratio(numerator, denominator):
    return str(Fraction(numerator, denominator)) if denominator else None


def null_reasons(result, reason="undefined_denominator"):
    reasons = {key: reason for key, value in result.items() if value is None}
    if reasons:
        result["null_reasons"] = reasons
    return result


def lookup(partitions):
    flat = [a for c in partitions for a in c]
    if len(flat) != len(set(flat)) or any(not c for c in partitions):
        raise Paper01Rejection('case_contract', 'INVALID_PARTITION', '/metrics/lookup', 'invalid partition')
    return {a: frozenset(c) for c in partitions for a in c}


def complete(partitions, addresses):
    present = set(lookup(partitions))
    return sorted([sorted(c) for c in partitions] + [[a] for a in sorted(set(addresses) - present)])


def checkpoint_view(partitions, declared, final_universe):
    missing = sorted(set(declared) - set(lookup(partitions)))
    return {"public_partitions": partitions, "evaluator_completion": complete(partitions, declared),
            "conceptual_singletons": missing, "final_observed_universe": sorted(final_universe)}


def b3(partitions, addresses, owners):
    universe = set(addresses)
    if not universe:
        return null_reasons({"precision": None, "recall": None, "F1": None})
    groups = lookup(partitions)
    precision, recall = Fraction(), Fraction()
    for address in sorted(universe):
        predicted = groups[address] & universe
        true = {a for a in universe if owners[a] == owners[address]}
        intersection = len(predicted & true)
        precision += Fraction(intersection, len(predicted))
        recall += Fraction(intersection, len(true))
    precision /= len(universe)
    recall /= len(universe)
    return null_reasons({"precision": str(precision), "recall": str(recall),
                         "F1": str(2 * precision * recall / (precision + recall)) if precision + recall else None})


def pair_counts(partitions, addresses, owners):
    addresses = sorted(addresses)
    groups = lookup(partitions)
    pairs = list(combinations(addresses, 2))
    true = [(a, b) for a, b in pairs if owners[a] == owners[b]]
    predicted = [(a, b) for a, b in pairs if b in groups[a]]
    tp = sum(owners[a] == owners[b] for a, b in predicted)
    fp = len(predicted) - tp
    clusters = [set(c) & set(addresses) for c in partitions]
    clusters = [c for c in clusters if c]
    largest = max(map(len, clusters), default=0)
    purity = min((Fraction(max(Counter(owners[a] for a in c).values()), len(c))
                  for c in clusters if len(c) == largest), default=None)
    return null_reasons({"cohort_addresses": len(addresses), "total_pairs": len(pairs), "true_pairs": len(true),
                         "cross_owner_pairs": len(pairs) - len(true), "TP": tp, "FP": fp,
                         "predicted_pairs": len(predicted), "pair_recall": ratio(tp, len(true)),
                         "precision": ratio(tp, len(predicted)), "FDR": ratio(fp, len(predicted)),
                         "cross_owner_false_links": fp,
                         "cross_owner_false_link_rate": ratio(fp, len(pairs) - len(true)),
                         "link_coverage": ratio(len(predicted), len(pairs)),
                         "non_singleton_address_fraction": ratio(sum(len(groups[a]) > 1 for a in addresses), len(addresses)),
                         "largest_cluster_owner_purity": str(purity) if purity is not None else None})


def eligible_pairs(actors, baseline):
    groups = lookup(baseline)
    return {owner: [list(pair) for pair in combinations(sorted(addresses), 2) if pair[1] not in groups[pair[0]]]
            for owner, addresses in sorted(actors.items())}


def recovery(eligible, linked):
    qualifying = [owner for owner in sorted(eligible) if eligible[owner]]
    macro = sum((Fraction(linked[o], eligible[o]) for o in qualifying), Fraction())
    return {"R_run": str(macro / len(qualifying)) if qualifying else None,
            "R_micro": ratio(sum(linked.values()), sum(eligible.values()))}


def cohort_metrics(public, truth, actors, baseline, current, compute_b3=True):
    require_truth(public, truth)
    owners = dict(truth.owners)
    addresses = [a for values in actors.values() for a in values]
    if len(addresses) != len(set(addresses)) or any(owners.get(a) != o for o, aa in actors.items() for a in aa):
        raise Paper01Rejection('case_contract', 'INVALID_METRIC_COHORT', '/metrics/cohort_metrics', 'invalid metric cohort')
    baseline, current = complete(baseline, addresses), complete(current, addresses)
    g0, gt = lookup(baseline), lookup(current)
    result = pair_counts(current, addresses, owners)
    result.pop("null_reasons", None)
    components, eligible, newly, recoveries, resolutions = {}, {}, {}, {}, {}
    pair_sets = eligible_pairs(actors, baseline)
    for owner, aa in sorted(actors.items()):
        k0, kt = len({g0[a] for a in aa}), len({gt[a] for a in aa})
        components[owner] = null_reasons({"k0": k0, "kT": kt, "headroom": k0 - 1,
                                          "component_merge_fraction": ratio(k0 - kt, k0 - 1),
                                          "one_join_component_resolution": ratio(1, k0 - 1)})
        eligible[owner] = len(pair_sets[owner])
        newly[owner] = sum(b in gt[a] for a, b in pair_sets[owner])
        recoveries[owner] = ratio(newly[owner], eligible[owner])
        resolutions[owner] = ratio(1, eligible[owner])
    result.update({"actor_components": components, "eligible_pairs_by_actor": eligible,
                   "newly_linked_eligible_pairs_by_actor": newly, **recovery(eligible, newly),
                   "B3": b3(current, addresses, owners) if compute_b3 else None,
                   "pair_recovery_by_actor": null_reasons(recoveries),
                   "one_pair_resolution_by_actor": null_reasons(resolutions),
                   "eligible_actors": [o for o in sorted(eligible) if eligible[o]],
                   "global_cohort_component_count": len({gt[a] for a in addresses})})
    qualifying_components = [v for v in components.values() if v["headroom"]]
    component_mean = sum((Fraction(v["k0"] - v["kT"], v["headroom"])
                          for v in qualifying_components), Fraction())
    result["component_merge_run_mean"] = str(component_mean / len(qualifying_components)) if qualifying_components else None
    result["component_eligible_actor_count"] = len(qualifying_components)
    result["equal_actor_weights"] = {o: ratio(1, len(result["eligible_actors"])) for o in result["eligible_actors"]}
    initial_counts = pair_counts(baseline, addresses, owners)
    result["incremental_TP"] = result["TP"] - initial_counts["TP"]
    result["incremental_FP"] = result["FP"] - initial_counts["FP"]
    null_reasons(result)
    if not compute_b3:
        result.setdefault("null_reasons", {})["B3"] = "not_computed"
    return result


def common_cohort(actors, h_baseline, observer_baseline, observer_final):
    pairs = eligible_pairs(actors, h_baseline)
    g0, gt = lookup(observer_baseline), lookup(observer_final)
    eligible = {o: len(ps) for o, ps in pairs.items()}
    initial = {o: sum(b in g0[a] for a, b in ps) for o, ps in pairs.items()}
    final = {o: sum(b in gt[a] for a, b in ps) for o, ps in pairs.items()}
    newly = {o: sum(b in gt[a] and b not in g0[a] for a, b in ps) for o, ps in pairs.items()}
    incremental = recovery(eligible, newly)
    return null_reasons({"eligible_pairs_by_actor": eligible, "baseline_linked_by_actor": initial,
                         "final_linked_by_actor": final, **recovery(eligible, final),
                         "newly_linked_since_own_baseline_by_actor": newly,
                         "incremental_R_run": incremental["R_run"], "incremental_R_micro": incremental["R_micro"]})
