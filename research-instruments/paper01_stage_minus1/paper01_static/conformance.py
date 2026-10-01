from .rejection import Paper01Rejection, strict_load
from .contracts import case_shapes
"""Compare hand-authored literals only after independent computation."""
from copy import deepcopy
import json
from pathlib import Path
from .evaluate import compute, validate_reporting
from .observers import OBSERVERS
from .public import canonical_json

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "observer_cases"
SCHEMA_VERSION = "paper01_observer_development_v4"
METRIC_KEYS = frozenset("cohort_addresses total_pairs true_pairs cross_owner_pairs TP FP predicted_pairs pair_recall precision FDR cross_owner_false_links cross_owner_false_link_rate link_coverage non_singleton_address_fraction largest_cluster_owner_purity actor_components eligible_pairs_by_actor newly_linked_eligible_pairs_by_actor R_run R_micro B3 pair_recovery_by_actor one_pair_resolution_by_actor eligible_actors global_cohort_component_count".split())
VIEW_KEYS = frozenset({"public_partitions", "evaluator_completion", "conceptual_singletons", "final_observed_universe"})
TOP_KEYS = frozenset({"schema_version", "case_id", "status", "provenance", "blocks", "truth", "cohort", "reporting", "expectations", "derivation", "discriminates"})


def required(value, keys, location):
    if not isinstance(value, dict):
        raise Paper01Rejection('case_contract', 'CASE_OBJECT', '/conformance/required', f'{location}: expected object')
    missing = set(keys) - set(value)
    if missing:
        raise Paper01Rejection('case_contract', 'REQUIRED_KEYS', '/conformance/required', f'{location}: missing required keys {sorted(missing)}')


def metric_nulls(value, location):
    if isinstance(value, dict):
        reasons = value.get("null_reasons", {})
        if not isinstance(reasons, dict):
            raise Paper01Rejection('case_contract', 'NULL_REASON', '/conformance/metric_nulls', f'{location}: invalid null_reasons')
        for key, child in value.items():
            if key == "null_reasons":
                continue
            if child is None and (type(reasons.get(key)) is not str or reasons.get(key) not in {"undefined_denominator", "not_computed", "not_applicable"}):
                raise Paper01Rejection('case_contract', 'NULL_REASON', '/conformance/metric_nulls', f'{location}/{key}: missing or invalid null_reason')
            metric_nulls(child, f"{location}/{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            metric_nulls(child, f"{location}/{index}")


def b3_contract(value, enabled, location):
    if enabled:
        if type(value) is not dict or not {"precision", "recall", "F1"} <= set(value):
            raise Paper01Rejection("reporting", "B3_DECLARATION", location, "reporting b3=true requires complete B3 object")
    elif value is not None:
        raise Paper01Rejection('reporting', 'B3_DECLARATION', location, f'{location}: reporting b3=false requires null')


def validate_case(case, file_stem=None, *, allow_holdout=False):
    """Reject incomplete targets before any observer computation. Holdouts are disabled."""
    case_shapes(case)
    required(case, TOP_KEYS, "case")
    if case["schema_version"] != SCHEMA_VERSION:
        raise Paper01Rejection('case_contract', 'INVALID_SCHEMA_VERSION', '/conformance/validate_case', 'invalid schema_version')
    if not isinstance(case["case_id"], str) or not case["case_id"]:
        raise Paper01Rejection('case_contract', 'INVALID_CASE_ID', '/conformance/validate_case', 'invalid case_id')
    if file_stem is not None and case["case_id"] != file_stem:
        raise Paper01Rejection('case_contract', 'CASE_ID_DIFFERS_FROM_FILE_STEM', '/conformance/validate_case', 'case_id differs from file stem')
    if case["status"] != "development" and not (allow_holdout and case["status"] == "holdout"):
        raise Paper01Rejection('case_contract', 'STATUS_MUST_BE_DEVELOPMENT_HOLDOUT_EVALUATION_DISABLED', '/conformance/validate_case', 'status must be development; holdout evaluation disabled')
    from .public import export_blocks
    from .truth import validate_truth
    public = export_blocks(case["blocks"])
    validate_truth(public, case["truth"], case["cohort"])
    txids = {tx.id for tx in public.transactions}
    validate_reporting(case["reporting"], txids, case["cohort"].get("alternate_cohorts", {}))
    e, enabled = case["expectations"], case["reporting"]["b3"]
    declared_views = {k for k in e if k.endswith("_partitions") and k not in {"baseline_partitions", "final_partitions"}}
    if declared_views != set(case["reporting"]["named_checkpoints"]):
        raise Paper01Rejection('reporting', 'REPORTING_NAMED_CHECKPOINTS_INCONSISTENT_WITH_EXPECTATIONS', '/expectations', 'reporting named checkpoints inconsistent with expectations')
    if set(e.get("alternate_cohorts", {})) - set(case["cohort"].get("alternate_cohorts", {})):
        raise Paper01Rejection('reporting', 'ALTERNATE_DECLARATION', '/expectations/alternate_cohorts', 'unknown alternate cohort target')
    for section in ("baseline_metrics", "metrics"):
        for name in OBSERVERS:
            m = e[section][name]
            b3_contract(m["B3"], enabled, f"/expectations/{section}/{name}/B3")
            if not enabled and m.get("null_reasons", {}).get("B3") != "not_computed":
                raise Paper01Rejection('reporting', 'REPORTING_B3_REASON_INCONSISTENT_WITH_EXPECTATIONS', f'/expectations/{section}/{name}', 'reporting B3 reason inconsistent with expectations')
    for section in ("full_history_B3", "baseline_full_history_B3"):
        if section in e:
            for name in OBSERVERS:
                b3_contract(e[section][name], enabled, f"/expectations/{section}/{name}")
                if not enabled and e[section].get("null_reasons", {}).get(name) != "not_computed":
                    raise Paper01Rejection('reporting', 'REPORTING_FULL_HISTORY_B3_REASON_INCONSISTENT', f'/expectations/{section}/{name}', 'reporting full-history B3 reason inconsistent')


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
            case = strict_load(path)
            if isinstance(case, dict):
                identifier = case.get("case_id", path.stem)
            if not isinstance(identifier, str) or identifier in seen:
                raise Paper01Rejection('case_contract', 'INVALID_DUPLICATE_CASE_ID', '/conformance/report', 'invalid/duplicate case_id')
            seen.add(identifier)
            actual, mismatches = check_case(case, path.stem)
            import hashlib
            digest = hashlib.sha256(canonical_json(actual).encode()).hexdigest()
            cases.append({"case_id": identifier, "mismatches": mismatches, "computed_sha256": digest})
        except Paper01Rejection as error:
            cases.append({"case_id": identifier, "mismatches": [{"path": error.location, "stage": error.stage, "code": error.code, "error": str(error)}]})
        except Exception as error:
            cases.append({"case_id": identifier, "mismatches": [{"path": "/uncontrolled", "failure": "uncontrolled_exception", "type": type(error).__name__, "error": str(error)}]})
    return {"schema_version": "paper01_static_conformance_v2", "case_count": len(cases),
            "mismatch_count": sum(len(c["mismatches"]) for c in cases), "cases": cases,
            "scope": "development conformance only; no freeze, holdout or instrument acceptance",
            "comparison": "Required schema/expectation contract validated before computation; every supplied literal compared; partitions compared as sets of sets, ordered edge traces exact; declared supplemental diagnostics allowed."}
