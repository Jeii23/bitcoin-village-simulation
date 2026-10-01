"""Compare hand-authored literals only after independent computation."""
from copy import deepcopy
import json
from pathlib import Path
from .evaluate import compute
from .public import canonical_json

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "observer_cases"
# Schema v2's predeclared reporting coverage; never read from expected metric values.
B3_CASES = frozenset({"11_transitive_false_merge", "24_noncohort_connector", "25_protocol_enrollment"})


def remove_expectations(case):
    inputs = deepcopy({key: case[key] for key in ("blocks", "truth", "cohort")})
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


def check_case(case):
    inputs = remove_expectations(case)
    # Only graph, independently supplied truth/cohort and a declared metric reporting policy enter compute.
    actual = compute(**inputs, compute_b3=case["case_id"] in B3_CASES)
    mismatches = compare(case["expectations"], actual["expectations"], "/expectations")
    for bi, block in enumerate(case["blocks"]):
        for ti, tx in enumerate(block["transactions"]):
            mismatches.extend(compare(tx["expectation"], actual["annotations"][tx["id"]],
                                      f"/blocks/{bi}/transactions/{ti}/expectation"))
    return actual, mismatches


def report(fixture_directory=FIXTURES):
    cases = []
    for path in sorted(Path(fixture_directory).glob("[0-9][0-9]_*.json")):
        case = json.loads(path.read_text())
        try:
            actual, mismatches = check_case(case)
            import hashlib
            digest = hashlib.sha256(canonical_json(actual).encode()).hexdigest()
            cases.append({"case_id": case["case_id"], "mismatches": mismatches, "computed_sha256": digest})
        except (ValueError, TypeError, KeyError) as error:
            cases.append({"case_id": case["case_id"], "mismatches": [{"path": "/computation", "error": str(error)}]})
    return {"schema_version": "paper01_static_conformance_v1", "case_count": len(cases),
            "mismatch_count": sum(len(c["mismatches"]) for c in cases), "cases": cases,
            "scope": "development conformance only; no freeze, holdout or instrument acceptance",
            "comparison": "Every supplied expectation field compared; partitions compared as sets of sets, ordered edge traces exact; supplemental computed fields have no fixture literal."}
