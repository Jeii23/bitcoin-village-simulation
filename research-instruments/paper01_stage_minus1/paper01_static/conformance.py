"""Compare hand-authored literals only after independent computation."""
from copy import deepcopy
import json
from pathlib import Path
from .evaluate import compute, validate_reporting
from .observers import OBSERVERS
from .public import canonical_json

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "observer_cases"
SCHEMA_VERSION = "paper01_observer_development_v3"
METRIC_KEYS = frozenset("cohort_addresses total_pairs true_pairs cross_owner_pairs TP FP predicted_pairs pair_recall precision FDR cross_owner_false_links cross_owner_false_link_rate link_coverage non_singleton_address_fraction largest_cluster_owner_purity actor_components eligible_pairs_by_actor newly_linked_eligible_pairs_by_actor R_run R_micro B3 pair_recovery_by_actor one_pair_resolution_by_actor eligible_actors global_cohort_component_count".split())
VIEW_KEYS = frozenset({"public_partitions", "evaluator_completion", "conceptual_singletons", "final_observed_universe"})
TOP_KEYS = frozenset({"schema_version", "case_id", "status", "provenance", "blocks", "truth", "cohort", "reporting", "expectations", "derivation", "discriminates"})


def required(value, keys, location):
    if not isinstance(value, dict):
        raise ValueError(f"{location}: expected object")
    missing = set(keys) - set(value)
    if missing:
        raise ValueError(f"{location}: missing required keys {sorted(missing)}")


def metric_nulls(value, location):
    if isinstance(value, dict):
        reasons = value.get("null_reasons", {})
        if not isinstance(reasons, dict):
            raise ValueError(f"{location}: invalid null_reasons")
        for key, child in value.items():
            if key == "null_reasons":
                continue
            if child is None and reasons.get(key) not in {"undefined_denominator", "not_computed", "not_applicable"}:
                raise ValueError(f"{location}/{key}: missing or invalid null_reason")
            metric_nulls(child, f"{location}/{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            metric_nulls(child, f"{location}/{index}")


def b3_contract(value, enabled, location):
    if enabled:
        required(value, {"precision", "recall", "F1"}, location)
    elif value is not None:
        raise ValueError(f"{location}: reporting b3=false requires null")


def validate_case(case, file_stem=None, *, allow_holdout=False):
    """Reject incomplete targets before any observer computation. Holdouts are disabled."""
    required(case, TOP_KEYS, "case")
    required(case["truth"], {"owner_classes", "addresses", "outputs", "transactions"}, "truth")
    required(case["cohort"], {"kind", "actors", "baseline_after_transaction", "enrollment_slots", "conceptual_future_addresses"}, "cohort")
    if not isinstance(case["cohort"]["actors"], dict) or not case["cohort"]["actors"]:
        raise ValueError("empty/invalid actor cohort")
    if case["schema_version"] != SCHEMA_VERSION:
        raise ValueError("invalid schema_version")
    if not isinstance(case["case_id"], str) or not case["case_id"]:
        raise ValueError("invalid case_id")
    if file_stem is not None and case["case_id"] != file_stem:
        raise ValueError("case_id differs from file stem")
    if case["status"] != "development" and not (allow_holdout and case["status"] == "holdout"):
        raise ValueError("status must be development; holdout evaluation disabled")
    if not isinstance(case["blocks"], list) or not case["blocks"]:
        raise ValueError("empty confirmed history")
    transactions = []
    for bi, block in enumerate(case["blocks"]):
        required(block, {"height", "transactions"}, f"blocks/{bi}")
        if not isinstance(block["transactions"], list) or not block["transactions"]:
            raise ValueError("empty block")
        transactions.extend(block["transactions"])
    txids = set()
    for tx in transactions:
        required(tx, {"id", "coinbase", "inputs", "outputs", "expectation"}, "transaction")
        if not isinstance(tx["id"], str) or tx["id"] in txids:
            raise ValueError("invalid/duplicate transaction id")
        txids.add(tx["id"])
        annotation = tx["expectation"]
        required(annotation, {"output_count", "distinct_address_script_count", "predicates", "freshness", "strictly_preceding_output_evidence", "output_freshness", *OBSERVERS}, "transaction expectation")
        required(annotation["predicates"], {"exactly_two_outputs", "exactly_two_distinct_address_scripts", "both_scripts_P2WPKH"}, "transaction predicates")
        addresses = {out["address"] for out in tx["outputs"]}
        required(annotation["freshness"], addresses, "transaction freshness")
        seen = {a for a in addresses if annotation["freshness"][a] == "seen"}
        required(annotation["strictly_preceding_output_evidence"], seen, "preceding-output evidence")
        if (not isinstance(annotation["output_freshness"], list)
                or len(annotation["output_freshness"]) != len(tx["outputs"])):
            raise ValueError("incomplete per-output freshness annotations")
        for item in annotation["output_freshness"]:
            required(item, {"vout", "address", "status", "prior_outputs"}, "output freshness")
        for name in OBSERVERS:
            keys = {"applicable", "predicted_change", "union_edges"}
            keys |= {"abstention_reason"} if name == "H_std" else {"change_rule"}
            if name == "ORACLE_OWN_OUTPUT":
                keys.add("verified_payer_owned_outpoints")
            required(annotation[name], keys, f"transaction expectation/{name}")
    validate_reporting(case["reporting"], txids)
    e, enabled = case["expectations"], case["reporting"]["b3"]
    required(e, {"baseline_partitions", "final_partitions", "baseline_metrics", "metrics", "final_observed_universe", "full_history_B3"}, "expectations")
    view_sections = {"baseline_partitions", *case["reporting"]["named_checkpoints"]}
    declared_views = {k for k in e if k.endswith("_partitions") and k not in {"baseline_partitions", "final_partitions"}}
    if declared_views != set(case["reporting"]["named_checkpoints"]):
        raise ValueError("reporting named checkpoints inconsistent with expectations")
    for section in view_sections:
        required(e.get(section), OBSERVERS, f"expectations/{section}")
        for name in OBSERVERS:
            required(e[section][name], VIEW_KEYS, f"expectations/{section}/{name}")
    required(e["final_partitions"], OBSERVERS, "expectations/final_partitions")
    for section in ("baseline_metrics", "metrics"):
        required(e[section], OBSERVERS, f"expectations/{section}")
        for name in OBSERVERS:
            m = e[section][name]
            required(m, METRIC_KEYS, f"expectations/{section}/{name}")
            actors = case["cohort"]["actors"]
            for key in ("actor_components", "eligible_pairs_by_actor", "newly_linked_eligible_pairs_by_actor", "pair_recovery_by_actor", "one_pair_resolution_by_actor"):
                required(m[key], actors, f"{section}/{name}/{key}")
            for actor in actors:
                required(m["actor_components"][actor], {"k0", "kT", "headroom", "component_merge_fraction", "one_join_component_resolution"}, f"{section}/{name}/actor_components/{actor}")
            b3_contract(m["B3"], enabled, f"{section}/{name}/B3")
            if not enabled and m.get("null_reasons", {}).get("B3") != "not_computed":
                raise ValueError("reporting B3 reason inconsistent with expectations")
            metric_nulls(m, f"expectations/{section}/{name}")
    if enabled:
        required(e, {"baseline_full_history_B3"}, "expectations")
    for section in ("full_history_B3", "baseline_full_history_B3"):
        if section in e:
            required(e[section], OBSERVERS, f"expectations/{section}")
            for name in OBSERVERS:
                b3_contract(e[section][name], enabled, f"{section}/{name}")
                if not enabled and e[section].get("null_reasons", {}).get(name) != "not_computed":
                    raise ValueError("reporting full-history B3 reason inconsistent")
            metric_nulls(e[section], f"expectations/{section}")
    if case["cohort"]["kind"] == "protocol_enrollment":
        required(e, {"cohort_membership"}, "expectations")
        subsets = e.get("cohort_subsets_all_observers", {})
        subset_keys = {"total_pairs", "true_pairs", "TP", "FP", "eligible_pairs_by_actor", "newly_linked_eligible_pairs_by_actor", "R_run", "R_micro", "addresses"}
        for label in ("bootstrap_only", "receipt_only"):
            if label in subsets:
                required(subsets[label], subset_keys, f"cohort_subsets_all_observers/{label}")
            else:
                required(e.get("cohort_subsets"), {label}, f"cohort_subsets/{label}")
                required(e["cohort_subsets"][label], OBSERVERS, f"cohort_subsets/{label}")
                for name in OBSERVERS:
                    required(e["cohort_subsets"][label][name], subset_keys, f"cohort_subsets/{label}/{name}")
        required(e["cohort_membership"], {"bootstrap", "receipts", "change_namespace", "invoice_namespace", "enrollment_cutoff", "measurement_end_height", "receipt_completed_before_t0", "precommitted_future_receipts_at_t0"}, "cohort_membership")
    # Supplemental declared diagnostics are allowed, but their null metrics still need reasons.
    for section, value in e.items():
        if section not in view_sections | {"final_partitions", "final_evaluator_completion", "cohort_membership"}:
            metric_nulls(value, f"expectations/{section}")


def remove_expectations(case):
    inputs = deepcopy({key: case[key] for key in ("blocks", "truth", "cohort", "reporting")})
    for block in inputs["blocks"]:
        for tx in block["transactions"]:
            tx.pop("expectation", None)
    return inputs


def compare(expected, actual, path=""):
    """Report every mismatch, using escaped JSON pointers. Extra computed fields are allowed."""
    mismatches = []
    segments = path.split("/")
    is_partition = (segments[-1] in {"public_partitions", "evaluator_completion"}
                    or (len(segments) > 1 and segments[-2] in {"final_partitions", "final_evaluator_completion"}))
    if is_partition and isinstance(expected, list) and isinstance(actual, list):
        # Partitions are sets of sets. Preserve cardinality/duplicates; only normalize order.
        expected, actual = sorted(sorted(c) for c in expected), sorted(sorted(c) for c in actual)
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key, value in expected.items():
            pointer = path + "/" + key.replace("~", "~0").replace("/", "~1")
            if key not in actual:
                mismatches.append({"path": pointer, "expected": value, "actual": "<missing>"})
            else:
                mismatches.extend(compare(value, actual[key], pointer))
    elif isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            mismatches.append({"path": path + "/length", "expected": len(expected), "actual": len(actual)})
        for index, (value, other) in enumerate(zip(expected, actual)):
            mismatches.extend(compare(value, other, path + f"/{index}"))
    elif type(expected) is not type(actual) or expected != actual:
        mismatches.append({"path": path, "expected": expected, "actual": actual})
    return mismatches


def check_case(case, file_stem=None, *, allow_holdout=False):
    validate_case(case, file_stem, allow_holdout=allow_holdout)
    inputs = remove_expectations(case)
    # Only graph, independently supplied truth/cohort and a declared metric reporting policy enter compute.
    actual = compute(**inputs)
    mismatches = compare(case["expectations"], actual["expectations"], "/expectations")
    for bi, block in enumerate(case["blocks"]):
        for ti, tx in enumerate(block["transactions"]):
            mismatches.extend(compare(tx["expectation"], actual["annotations"][tx["id"]],
                                      f"/blocks/{bi}/transactions/{ti}/expectation"))
    return actual, mismatches


def report(fixture_directory=FIXTURES):
    cases, seen = [], set()
    paths = sorted(Path(fixture_directory).glob("*.json"))
    if not paths:
        return {"schema_version": "paper01_static_conformance_v2", "case_count": 0, "mismatch_count": 1,
                "cases": [], "errors": ["empty fixture directory"]}
    for path in paths:
        identifier = path.stem
        try:
            case = json.loads(path.read_text())
            if isinstance(case, dict):
                identifier = case.get("case_id", path.stem)
            if not isinstance(identifier, str) or identifier in seen:
                raise ValueError("invalid/duplicate case_id")
            seen.add(identifier)
            actual, mismatches = check_case(case, path.stem)
            import hashlib
            digest = hashlib.sha256(canonical_json(actual).encode()).hexdigest()
            cases.append({"case_id": identifier, "mismatches": mismatches, "computed_sha256": digest})
        except (ValueError, TypeError, KeyError, IndexError, AttributeError) as error:
            cases.append({"case_id": identifier, "mismatches": [{"path": "/validation", "error": str(error)}]})
    return {"schema_version": "paper01_static_conformance_v2", "case_count": len(cases),
            "mismatch_count": sum(len(c["mismatches"]) for c in cases), "cases": cases,
            "scope": "development conformance only; no freeze, holdout or instrument acceptance",
            "comparison": "Required schema/expectation contract validated before computation; every supplied literal compared; partitions compared as sets of sets, ordered edge traces exact; declared supplemental diagnostics allowed."}
