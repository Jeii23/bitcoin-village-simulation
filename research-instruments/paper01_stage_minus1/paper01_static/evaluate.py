from .rejection import pointer, Paper01Rejection
"""Offline evaluator orchestration. Inputs contain no fixture expectations."""
from itertools import combinations
from .public import export_blocks
from .truth import validate_truth
from .observers import OBSERVERS, h_std, cioh_only, oracle_own_output
from .metrics import (b3, checkpoint_view, cohort_metrics, common_cohort, complete,
                      eligible_pairs, lookup, null_reasons, pair_counts, ratio)

COMMON_DEFINITION = ("Final linkage evaluated on H_std baseline eligible pairs; includes pairs already linked "
                     "by a compared observer at baseline. Separate observer-incremental count is also retained.")


def compute(blocks=None, truth=None, cohort=None, reporting=None, **extra):
    """Compute from independent graph/labels/cohort and explicit reporting policy only."""
    if extra or any(type(v) is not dict for v in (truth, cohort, reporting)) or type(blocks) is not list:
        raise Paper01Rejection('case_contract', 'ENTRY_ENVELOPE', '', 'compute requires blocks, truth, cohort and reporting')
    public = export_blocks(blocks, location="/blocks")
    truth = validate_truth(public, truth, cohort)
    validate_reporting(reporting, {tx.id for tx in public.transactions}, cohort.get("alternate_cohorts", {}))
    compute_b3 = reporting["b3"]
    results = {"H_std": h_std(public), "CIOH_only": cioh_only(public),
               "ORACLE_OWN_OUTPUT": oracle_own_output(public, truth.own_outputs)}
    actors = truth.cohort["actors"]
    declared = set(cohort["enrollment_slots"])
    owners = dict(truth.owners)
    final_tx = public.transactions[-1].id
    universe = sorted({o.address for tx in public.transactions for o in tx.outputs})
    baseline = cohort["baseline_after_transaction"]
    annotations = {}
    for tx in public.transactions:
        common = dict(results["H_std"].annotations[tx.id])
        for name in OBSERVERS[1:]:
            common[name] = results[name].annotations[tx.id][name]
        annotations[tx.id] = common
    views = {tx.id: {name: checkpoint_view(results[name].at(tx.id), declared, universe) for name in OBSERVERS}
             for tx in public.transactions}
    e = {"baseline_partitions": views[baseline], "final_partitions": {n: results[n].at(final_tx) for n in OBSERVERS},
         "final_observed_universe": universe,
         "final_evaluator_completion": {n: complete(results[n].at(final_tx), declared) for n in OBSERVERS},
         "baseline_metrics": {}, "metrics": {}, "full_history_B3": {}, "baseline_full_history_B3": {},
         "eligible_pair_sets": {}, "H_std_common_cohort_comparison": {"definition": COMMON_DEFINITION},
         "closure_pairs": {}, "suppressed_identity_edges": {"ORACLE_OWN_OUTPUT": results["ORACLE_OWN_OUTPUT"].suppressed_identity_edges},
         "deduplicated_own_output_edges": results["ORACLE_OWN_OUTPUT"].deduplicated_own_output_edges}
    ordinary = [tx for tx in public.transactions if not tx.coinbase]
    diagnostics = {}
    for name in OBSERVERS:
        count = sum(results[name].annotations[tx.id][name]["applicable"] for tx in ordinary)
        diagnostics[name] = {"ordinary_transactions": len(ordinary), "applicable_transactions": count,
                             "applicability_coverage": ratio(count, len(ordinary)),
                             "change_prediction_count": count if name == "H_std" else None,
                             "change_prediction_coverage": ratio(count, len(ordinary)) if name == "H_std" else None}
        null_reasons(diagnostics[name])
        if name != "H_std":
            diagnostics[name]["null_reasons"].update({"change_prediction_count": "not_applicable",
                                                       "change_prediction_coverage": "not_applicable"})
    e["observer_diagnostics"] = diagnostics
    # Structural confirmed graphs do not contain obligations, deadlines or mempool completion evidence.
    e["operational_completion"] = {"C_run": None, "null_reasons": {"C_run": "not_applicable"}}
    for label, transaction in reporting["named_checkpoints"].items():
        e[label] = views[transaction]
    e["validation"] = {"level": truth.validation_level}
    full_counts = {"universe": universe}
    all_full = []
    for name in OBSERVERS:
        p0, pt = results[name].at(baseline), results[name].at(final_tx)
        e["baseline_metrics"][name] = cohort_metrics(public, truth, actors, p0, p0, compute_b3)
        e["metrics"][name] = cohort_metrics(public, truth, actors, p0, pt, compute_b3)
        e["eligible_pair_sets"][name] = eligible_pairs(actors, complete(p0, declared))
        e["full_history_B3"][name] = b3(pt, universe, owners) if compute_b3 else None
        e["baseline_full_history_B3"][name] = b3(p0, list(lookup(p0)), owners) if compute_b3 else None
        if name != "H_std":
            e["H_std_common_cohort_comparison"][name] = common_cohort(
                actors, views[baseline]["H_std"]["evaluator_completion"], complete(p0, declared), complete(pt, declared))
        full = pair_counts(pt, universe, owners)
        full_counts[name] = full
        all_full.append(full)
        full_counts.update({k: full[k] for k in ("total_pairs", "true_pairs", "cross_owner_pairs")})
        g = lookup(complete(pt, declared))
        cohort_nodes = sorted(a for aa in actors.values() for a in aa)
        predicted = [list(pair) for pair in combinations(cohort_nodes, 2) if pair[1] in g[pair[0]]]
        e["closure_pairs"][name] = {"true": [p for p in predicted if owners[p[0]] == owners[p[1]]],
                                     "false": [p for p in predicted if owners[p[0]] != owners[p[1]]]}
    if all(m == all_full[0] for m in all_full):
        full = dict(all_full[0])
        full.update({"addresses": len(universe), "pairs": full["total_pairs"],
                     "recall": full["pair_recall"], "coverage": full["link_coverage"]})
        null_reasons(full)
        full_counts["all_observers"] = full
    e["full_history_pair_counts"] = full_counts
    if not compute_b3:
        for key in ("full_history_B3", "baseline_full_history_B3"):
            e[key]["null_reasons"] = {name: "not_computed" for name in OBSERVERS}
    e["alternate_cohorts"] = {}
    for label, alternate in sorted(cohort.get("alternate_cohorts", {}).items()):
        metrics = {n: cohort_metrics(public, truth, alternate, results[n].at(baseline), results[n].at(final_tx), compute_b3)
                   for n in OBSERVERS}
        e["alternate_cohorts"][label] = {"cohort": alternate, "metrics": metrics,
                    "opportunity_status": "unreachable; development only; D10 eligibility unresolved"}
        if all(m == metrics["H_std"] for m in metrics.values()):
            e["alternate_cohorts"][label]["all_observers_metrics"] = metrics["H_std"]
    if cohort["kind"] == "protocol_enrollment":
        purposes = dict(truth.address_purposes)
        bootstrap, receipts = {}, {}
        for owner, aa in sorted(actors.items()):
            for destination, purpose in ((bootstrap, "bootstrap"), (receipts, "receipt")):
                subset = sorted(a for a in aa if purpose in purposes[a])
                if subset:
                    destination[owner] = subset
        receipt_nodes = sorted(a for aa in receipts.values() for a in aa)
        manifest = cohort["enrollment_manifest"]
        base_nodes = set(lookup(results["H_std"].at(baseline)))
        e["cohort_membership"] = {"bootstrap": bootstrap, "receipts": receipts,
                                   "change_namespace": sorted(a for a, ps in purposes.items() if "change" in ps),
                                   "invoice_namespace": sorted(a for a, ps in purposes.items() if set(ps) & {"payment", "recipient", "invoice"}),
                                   "enrollment_cutoff": manifest["t_E"],
                                   "measurement_end_height": manifest["T"]["height"],
                                   "t_E": manifest["t_E"], "T": manifest["T"],
                                   "receipt_completed_before_t0": sorted(set(receipt_nodes) & base_nodes),
                                   "precommitted_future_receipts_at_t0": sorted(set(receipt_nodes) - base_nodes)}
        subsets, shared = {}, {}
        for label, subset in (("bootstrap_only", bootstrap), ("receipt_only", receipts)):
            values = {}
            for name in OBSERVERS:
                m = cohort_metrics(public, truth, subset, results[name].at(baseline), results[name].at(final_tx), compute_b3)
                selected = {k: m[k] for k in ("total_pairs", "true_pairs", "TP", "FP", "eligible_pairs_by_actor",
                                             "newly_linked_eligible_pairs_by_actor", "R_run", "R_micro")}
                selected["addresses"] = sorted(a for aa in subset.values() for a in aa)
                null_reasons(selected)
                if not subset:
                    selected["null_reasons"] = {k: "not_applicable" for k, v in selected.items() if v is None}
                values[name] = selected
            subsets[label] = values
            if all(m == values["H_std"] for m in values.values()):
                shared[label] = values["H_std"]
        e["cohort_subsets"] = subsets
        e["cohort_subsets_all_observers"] = shared
    return {"annotations": annotations, "expectations": e, "checkpoint_views": views}


# All possible report labels reserved prospectively, independent of conditional output.
BUILTIN_LABELS = frozenset("baseline_partitions final_partitions final_observed_universe final_evaluator_completion baseline_metrics metrics full_history_B3 baseline_full_history_B3 eligible_pair_sets H_std_common_cohort_comparison closure_pairs suppressed_identity_edges deduplicated_own_output_edges observer_diagnostics operational_completion validation full_history_pair_counts alternate_cohorts cohort_membership cohort_subsets cohort_subsets_all_observers".split())


def validate_reporting(reporting, transaction_ids, alternates=None):
    from .contracts import obj, scalar
    obj(reporting, {"b3", "named_checkpoints"}, "/reporting", "reporting")
    scalar(reporting["b3"], bool, "/reporting/b3", "reporting")
    obj(reporting["named_checkpoints"], None, "/reporting/named_checkpoints", "reporting")
    named = reporting["named_checkpoints"]
    labels = set(BUILTIN_LABELS)
    for namespace, entries in (("named_checkpoints", named), ("alternate_cohorts", alternates or {})):
        for label in sorted(entries):
            location = pointer("/reporting/named_checkpoints" if namespace == "named_checkpoints" else "/cohort/alternate_cohorts", label)
            if label in labels:
                raise Paper01Rejection("reporting", "REPORT_LABEL_COLLISION", location, "report label conflicts with built-in or declared report field")
            labels.add(label)
            scalar(label, str, location, "reporting")
            if namespace == "named_checkpoints":
                if not label.endswith("_partitions"):
                    raise Paper01Rejection("reporting", "CHECKPOINT_LABEL_SUFFIX", location, "invalid named checkpoint report label")
                transaction = entries[label]
                if type(transaction) is not str or transaction not in transaction_ids:
                    raise Paper01Rejection("reporting", "REPORT_CHECKPOINT", location, "unknown reporting checkpoint transaction")
