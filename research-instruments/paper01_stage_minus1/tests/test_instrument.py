from copy import deepcopy
from dataclasses import asdict
import inspect
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from paper01_static import (PublicExport, canonical_json, cioh_only, compute, export_blocks,
                            h_std, oracle_own_output, validate_truth)
from paper01_static import evaluate, metrics, observers, truth as truth_module
from paper01_static.conformance import FIXTURES, check_case, compare, remove_expectations, report
from paper01_static.truth import VerifiedOwnOutputs


def load(number):
    return json.loads(next(FIXTURES.glob(f"{number:02}_*.json")).read_text())


def prepared(number):
    inputs = remove_expectations(load(number))
    public = export_blocks(inputs["blocks"])
    truth = validate_truth(public, inputs["truth"], inputs["cohort"])
    return inputs, public, truth


def serialized(result):
    return canonical_json(asdict(result))


def clone_module(module, replacements):
    """Execute small, explicit test-only source mutants in memory, never on disk."""
    source = inspect.getsource(module)
    for old, new in replacements:
        if source.count(old) != 1:
            raise AssertionError(f"mutation site must occur once: {old}")
        source = source.replace(old, new)
    namespace = {"__name__": module.__name__, "__package__": module.__package__}
    exec(compile(source, f"<test-mutant:{module.__name__}>", "exec"), namespace)
    return namespace


class DevelopmentConformance(unittest.TestCase):
    def test_all_25_cases_every_literal(self):
        paths = sorted(FIXTURES.glob("[0-9][0-9]_*.json"))
        self.assertEqual(len(paths), 25)
        mismatches = []
        for path in paths:
            case = json.loads(path.read_text())
            _, failures = check_case(case)
            mismatches.extend({"case_id": case["case_id"], **m} for m in failures)
        self.assertEqual(mismatches, [], canonical_json(mismatches))

    def test_expectations_never_enter_computation(self):
        case = load(25)
        inputs = remove_expectations(case)
        self.assertEqual(set(inputs), {"blocks", "truth", "cohort"})
        self.assertNotIn('"expectation', canonical_json(inputs))
        original = compute(**inputs)
        case["expectations"] = {"invented": "untrusted"}
        for block in case["blocks"]:
            for tx in block["transactions"]:
                tx["expectation"] = {"truth": {"owner": "poison"}}
        self.assertEqual(canonical_json(original), canonical_json(compute(**remove_expectations(case))))

    def test_all_checkpoint_views(self):
        inputs, public, truth = prepared(25)
        result = compute(**inputs)
        for tx in public.transactions:
            appeared = {o.address for earlier in public.transactions
                        if (earlier.height, earlier.position) <= (tx.height, tx.position) for o in earlier.outputs}
            for view in result["checkpoint_views"][tx.id].values():
                self.assertEqual(set(metrics.lookup(view["public_partitions"])), appeared)
                missing = set(inputs["cohort"]["enrollment_slots"]) - appeared
                self.assertEqual(set(view["conceptual_singletons"]), missing)
                completion = metrics.lookup(view["evaluator_completion"])
                for address in missing:
                    self.assertEqual(completion[address], {address})

    def test_every_mismatch_has_json_path(self):
        differences = compare({"a": [1, 2], "b": 3}, {"a": [4, 5], "b": 6})
        self.assertEqual([d["path"] for d in differences], ["/a/0", "/a/1", "/b"])
        self.assertEqual(compare({"a/b~c": 1}, {} )[0]["path"], "/a~1b~0c")

    def test_partition_order_is_not_edge_trace_order(self):
        self.assertEqual(compare([["b"], ["a"]], [["a"], ["b"]], "/final_partitions/H_std"), [])
        self.assertTrue(compare([["a", "b", "CIOH"], ["a", "c", "CIOH"]],
                                [["a", "c", "CIOH"], ["a", "b", "CIOH"]], "/union_edges"))

    def test_alternative_connected_edges_preserve_metrics(self):
        inputs, public, truth = prepared(23)
        star, chain = observers.Closure(), observers.Closure()
        for address in ["a", "b", "c", "d", "r"]:
            star.add(address)
            chain.add(address)
        for a, b in [("a", "b"), ("a", "c"), ("a", "d")]:
            star.union(a, b)
        for a, b in [("a", "b"), ("b", "c"), ("c", "d")]:
            chain.union(a, b)
        self.assertEqual(star.partitions(), chain.partitions())
        baseline = h_std(public).at(inputs["cohort"]["baseline_after_transaction"])
        self.assertEqual(metrics.cohort_metrics(public, truth, inputs["cohort"]["actors"], baseline, star.partitions()),
                         metrics.cohort_metrics(public, truth, inputs["cohort"]["actors"], baseline, chain.partitions()))


class ExportAndTruth(unittest.TestCase):
    def test_public_exports_allowlisted_for_all_cases(self):
        prohibited = {"truth", "owner", "payer", "purpose", "cohort", "expectation", "expectations"}
        def visit(value):
            if isinstance(value, dict):
                self.assertFalse(prohibited & set(value))
                for child in value.values():
                    visit(child)
            elif isinstance(value, (tuple, list)):
                for child in value:
                    visit(child)
        for number in range(1, 26):
            case = load(number)
            public = export_blocks(case["blocks"])
            visit(public.to_mapping())
            self.assertEqual(PublicExport.from_mapping(public.to_mapping()), public)
            for worker in (h_std, cioh_only):
                with self.assertRaises(TypeError):
                    worker(case)
                with self.assertRaises(TypeError):
                    worker(public.to_mapping())

    def test_nested_truth_and_expectation_injection_rejected(self):
        _, public, _ = prepared(23)
        for key in ["truth", "owner", "purpose", "cohort", "expectation", "expectations"]:
            for level in ["export", "transaction", "input", "output"]:
                with self.subTest(key=key, level=level):
                    data = public.to_mapping()
                    target = {"export": data, "transaction": data["transactions"][1],
                              "input": data["transactions"][1]["inputs"][0],
                              "output": data["transactions"][1]["outputs"][0]}[level]
                    target[key] = "injected"
                    with self.assertRaises(ValueError):
                        PublicExport.from_mapping(data)

    def test_oracle_requires_restricted_validated_export(self):
        inputs, public, truth = prepared(4)
        for invalid in [None, truth, inputs["truth"], ["t:1"]]:
            with self.assertRaises(ValueError):
                oracle_own_output(public, invalid)
        with self.assertRaises(ValueError):
            VerifiedOwnOutputs(public.digest, ("t:1",), object())
        with self.assertRaises(ValueError):
            observers.run_observer(public, "H_std", truth.own_outputs)
        _, other, _ = prepared(3)
        with self.assertRaises(ValueError):
            oracle_own_output(other, truth.own_outputs)
        # Oracle operates independently of any H_std prediction/function.
        with patch.object(observers, "h_std", side_effect=AssertionError("H_std used by oracle")):
            self.assertEqual(oracle_own_output(public, truth.own_outputs).annotations["t"]["ORACLE_OWN_OUTPUT"]
                             ["verified_payer_owned_outpoints"], ["t:1"])

    def test_truth_failures_block_oracle_and_metrics(self):
        inputs, public, good = prepared(4)
        def missing_output(t, c):
            del t["outputs"]["t:1"]
        def owner_conflict(t, c):
            t["outputs"]["t:1"]["owner"] = "B"
        def missing_payer(t, c):
            t["transactions"]["t"]["payer"] = None
        def wrong_payer(t, c):
            t["transactions"]["t"]["payer"] = "B"
        def bad_class(t, c):
            t["owner_classes"]["A"] = "unknown"
        def bad_purpose(t, c):
            t["outputs"]["t:1"]["purpose"] = "invented"
        def wrong_slot(t, c):
            c["enrollment_slots"]["c"]["vout"] = 0
        def nonfirst_slot(t, c):
            c["enrollment_slots"]["r"] = {"block_height": 1, "in_block_position": 0, "transaction": "t", "vout": 0}
        for mutation in [missing_output, owner_conflict, missing_payer, wrong_payer, bad_class, bad_purpose, wrong_slot, nonfirst_slot]:
            with self.subTest(mutation=mutation.__name__):
                t, c = deepcopy(inputs["truth"]), deepcopy(inputs["cohort"])
                mutation(t, c)
                with self.assertRaises(ValueError):
                    validate_truth(public, t, c)
                with self.assertRaises(ValueError):
                    compute(inputs["blocks"], t, c)
                with self.assertRaises(ValueError):
                    oracle_own_output(public, None)
                with self.assertRaises(ValueError):
                    metrics.cohort_metrics(public, None, c["actors"], [["a"], ["c"], ["r"]], [["a"], ["c"], ["r"]])

    def test_protocol_enrollment_rejects_change_and_invoice(self):
        inputs, public, truth = prepared(25)
        for address, owner, vout in [("c", "A", 1), ("p", "B", 0)]:
            cohort = deepcopy(inputs["cohort"])
            cohort["actors"][owner].append(address)
            cohort["enrollment_slots"][address] = {"block_height": 4, "in_block_position": 0, "transaction": "t", "vout": vout}
            cohort["conceptual_future_addresses"].append(address)
            with self.subTest(address=address), self.assertRaisesRegex(ValueError, "protocol cohort"):
                validate_truth(public, inputs["truth"], cohort)

    def test_invalid_public_history_is_rejected(self):
        case = load(17)
        mutations = []
        duplicate_spend = deepcopy(case["blocks"])
        duplicate_spend[1]["transactions"][1]["inputs"].append({"transaction": "u", "vout": 0})
        mutations.append(duplicate_spend)
        future_spend = deepcopy(case["blocks"])
        future_spend[1]["transactions"].reverse()
        mutations.append(future_spend)
        inconsistent = deepcopy(case["blocks"])
        inconsistent[0]["transactions"][0]["outputs"][1]["script_id"] = "script_a"
        mutations.append(inconsistent)
        bad_value = deepcopy(case["blocks"])
        bad_value[1]["transactions"][0]["outputs"][0]["value_sats"] = True
        mutations.append(bad_value)
        for blocks in mutations:
            with self.assertRaises(ValueError):
                export_blocks(blocks)


class MetamorphicAndDeterministic(unittest.TestCase):
    def test_consistent_logical_id_renaming_is_isomorphic(self):
        for number in range(1, 26):
            inputs, public, truth = prepared(number)
            labels = sorted({o.address for tx in public.transactions for o in tx.outputs} | set(dict(truth.owners)))
            mapping = {a: f"node_{len(labels)-i:03}" for i, a in enumerate(labels)}
            mapping.update({tx.id: f"tx_{i:03}" for i, tx in enumerate(public.transactions)})
            mapping.update({owner: f"owner_{i:03}" for i, owner in enumerate(dict(truth.owner_classes))})
            mapping.update({o.script_id: "script_" + mapping[o.address] for tx in public.transactions for o in tx.outputs})
            def rename(value):
                if isinstance(value, dict):
                    return {rename(k): (deepcopy(v) if k == "purpose" else rename(v)) for k, v in value.items()}
                if isinstance(value, list):
                    return [rename(v) for v in value]
                if isinstance(value, str):
                    if ":" in value and value.rsplit(":", 1)[0] in mapping:
                        tx, vout = value.rsplit(":", 1)
                        return mapping[tx] + ":" + vout
                    return mapping.get(value, value)
                return value
            renamed = rename(inputs)
            p2 = export_blocks(renamed["blocks"])
            t2 = validate_truth(p2, renamed["truth"], renamed["cohort"])
            for worker, extra1, extra2 in [(h_std, (), ()), (cioh_only, (), ()),
                                          (oracle_own_output, (truth.own_outputs,), (t2.own_outputs,))]:
                r1, r2 = worker(public, *extra1), worker(p2, *extra2)
                self.assertEqual(rename(r1.annotations), r2.annotations)
                for tx in public.transactions:
                    self.assertEqual(sorted(sorted(c) for c in rename(r1.at(tx.id))), r2.at(mapping[tx.id]))
            result1, result2 = compute(**inputs), compute(**renamed)
            for observer in observers.OBSERVERS:
                for checkpoint in ("baseline_metrics", "metrics"):
                    m1, m2 = result1["expectations"][checkpoint][observer], result2["expectations"][checkpoint][observer]
                    self.assertEqual(rename(m1), m2)

    def test_owner_and_purpose_labels_leave_public_outputs_identical(self):
        inputs, public, truth = prepared(4)
        before = [serialized(h_std(public)), serialized(cioh_only(public))]
        changed = deepcopy(inputs)
        changed["truth"]["addresses"]["c"]["owner"] = "B"
        changed["truth"]["outputs"]["t:1"]["owner"] = "B"
        changed["truth"]["addresses"]["c"]["purpose"] = ["recipient"]
        changed["truth"]["outputs"]["t:1"]["purpose"] = "recipient"
        changed["cohort"]["actors"]["A"].remove("c")
        changed["cohort"]["actors"]["B"].append("c")
        p2 = export_blocks(changed["blocks"])
        t2 = validate_truth(p2, changed["truth"], changed["cohort"])
        self.assertEqual(public, p2)
        self.assertEqual(before, [serialized(h_std(p2)), serialized(cioh_only(p2))])
        self.assertEqual(truth.own_outputs.outpoints, ("t:1",))
        self.assertEqual(t2.own_outputs.outpoints, ())
        a1 = oracle_own_output(public, truth.own_outputs)
        a2 = oracle_own_output(public, t2.own_outputs)
        self.assertEqual(a1.annotations["t"]["ORACLE_OWN_OUTPUT"]["union_edges"], [["a", "c", "verified_own_output"]])
        self.assertEqual(a2.annotations["t"]["ORACLE_OWN_OUTPUT"]["union_edges"], [])
        purpose_only = deepcopy(inputs)
        purpose_only["truth"]["addresses"]["c"]["purpose"] = ["self_output"]
        purpose_only["truth"]["outputs"]["t:1"]["purpose"] = "self_output"
        t3 = validate_truth(public, purpose_only["truth"], purpose_only["cohort"])
        self.assertEqual(serialized(a1), serialized(oracle_own_output(public, t3.own_outputs)))
        self.assertEqual(before, [serialized(h_std(public)), serialized(cioh_only(public))])

    def test_two_runs_byte_identical(self):
        self.assertEqual(canonical_json(report()).encode(), canonical_json(report()).encode())
        for number in range(1, 26):
            inputs = remove_expectations(load(number))
            self.assertEqual(canonical_json(compute(**inputs)).encode(), canonical_json(compute(**inputs)).encode())

    def test_cli_external_report_and_repository_refusal(self):
        with tempfile.TemporaryDirectory(prefix="paper01-cli-", dir="/tmp") as tmp:
            outputs = []
            for number in range(2):
                destination = Path(tmp) / f"report-{number}.json"
                run = subprocess.run([sys.executable, "-B", "-m", "paper01_static", "--report", str(destination)],
                                     capture_output=True, text=True, cwd=FIXTURES.parents[1])
                self.assertEqual(run.returncode, 0, run.stderr)
                outputs.append(destination.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(json.loads(outputs[0])["mismatch_count"], 0)
            forbidden = FIXTURES.parent / "must-not-create.json"
            run = subprocess.run([sys.executable, "-B", "-m", "paper01_static", "--report", str(forbidden)],
                                 capture_output=True, text=True, cwd=FIXTURES.parents[1])
            self.assertEqual(run.returncode, 2)
            self.assertFalse(forbidden.exists())


class MutationDetection(unittest.TestCase):
    def detect_observer_mutation(self, number, replacements):
        mutant = clone_module(observers, replacements)
        case = load(number)
        inputs = remove_expectations(case)
        with patch.object(evaluate, "h_std", mutant["h_std"]), \
             patch.object(evaluate, "cioh_only", mutant["cioh_only"]), \
             patch.object(evaluate, "oracle_own_output", mutant["oracle_own_output"]):
            actual = compute(**inputs, compute_b3=False)
        differences = compare(case["expectations"], actual["expectations"], "/expectations")
        for block in case["blocks"]:
            for tx in block["transactions"]:
                differences.extend(compare(tx["expectation"], actual["annotations"][tx["id"]], "/annotation/" + tx["id"]))
        self.assertTrue(differences, "fixture failed to detect executed mutant")
        return differences

    def test_block_level_freshness_detected_by_case16(self):
        differences = self.detect_observer_mutation(16, [
            ('freshness = {o.address: "seen" if o.address in history else "fresh" for o in outputs}',
             'prior_block = {o.address for earlier in public.transactions if earlier.height < tx.height for o in earlier.outputs}\n'
             '        freshness = {o.address: "seen" if o.address in prior_block else "fresh" for o in outputs}')])
        self.assertTrue(any("freshness/r" in d["path"] for d in differences))

    def test_end_of_block_resolution_detected_by_case17(self):
        mutant = clone_module(observers, [
            ('input_addresses = list(dict.fromkeys(resolved[(i.transaction, i.vout)].address for i in tx.inputs))',
             'prior_block = {(earlier.id, o.vout): o for earlier in public.transactions if earlier.height < tx.height for o in earlier.outputs}\n'
             '        input_addresses = list(dict.fromkeys(prior_block[(i.transaction, i.vout)].address for i in tx.inputs))')])
        inputs, public, truth = prepared(17)
        with self.assertRaises(KeyError):
            mutant["h_std"](public)

    def test_pooled_run_recovery_detected_by_case18(self):
        mutant = clone_module(metrics, [('"R_run": str(macro / len(qualifying)) if qualifying else None,',
                                         '"R_run": ratio(sum(linked.values()), sum(eligible.values())),')])
        inputs = remove_expectations(load(18))
        with patch.object(metrics, "recovery", mutant["recovery"]):
            actual = compute(**inputs, compute_b3=False)
        self.assertEqual(actual["expectations"]["metrics"]["H_std"]["R_run"], "1/4")
        self.assertTrue(compare(load(18)["expectations"], actual["expectations"]))

    def test_shared_baseline_detected_by_case19(self):
        original = metrics.cohort_metrics
        def shared(public, truth, actors, baseline, current, compute_b3=True):
            h_baseline = h_std(public).at(truth.cohort["baseline_after_transaction"])
            return original(public, truth, actors, h_baseline, current, compute_b3)
        with patch.object(evaluate, "cohort_metrics", shared):
            actual = compute(**remove_expectations(load(19)), compute_b3=False)
        self.assertEqual(actual["expectations"]["metrics"]["ORACLE_OWN_OUTPUT"]["eligible_pairs_by_actor"]["A"], 1)
        self.assertTrue(compare(load(19)["expectations"], actual["expectations"]))

    def test_missing_script_gate_detected_by_case20(self):
        differences = self.detect_observer_mutation(20, [
            ('"both_scripts_P2WPKH": all(o.script_type == "P2WPKH" for o in outputs)',
             '"both_scripts_P2WPKH": True')])
        self.assertTrue(any("predicted_change" in d["path"] for d in differences))

    def test_duplicate_outputs_counted_as_distinct_detected_by_case21(self):
        differences = self.detect_observer_mutation(21, [
            ('len({(o.address, o.script_id) for o in outputs})', 'len(outputs)')])
        self.assertTrue(any("distinct_address_script_count" in d["path"] for d in differences))

    def test_zero_fresh_prediction_detected_by_case22(self):
        differences = self.detect_observer_mutation(22, [
            ('elif sum(freshness[o.address] == "fresh" for o in outputs) != 1:',
             'elif sum(freshness[o.address] == "fresh" for o in outputs) > 1:'),
            ('change = next(o.address for o in outputs if freshness[o.address] == "fresh")',
             'change = next((o.address for o in outputs if freshness[o.address] == "fresh"), outputs[0].address)')])
        self.assertTrue(any("predicted_change" in d["path"] for d in differences))

    def test_cohort_only_edges_detected_by_case24(self):
        inputs = remove_expectations(load(24))
        enrolled = {a for aa in inputs["cohort"]["actors"].values() for a in aa}
        original = observers.Closure.union
        def cohort_only(closure, a, b):
            if a in enrolled and b in enrolled:
                original(closure, a, b)
        with patch.object(observers.Closure, "union", cohort_only):
            actual = compute(**inputs)
        self.assertEqual(actual["expectations"]["metrics"]["H_std"]["TP"], 0)
        self.assertTrue(compare(load(24)["expectations"], actual["expectations"]))

    def test_enrolling_change_or_payment_detected_by_case25(self):
        mutant = clone_module(truth_module, [
            ('if not ps <= {"bootstrap", "receipt"} or len(ps) != 1:', 'if False:')])
        mutant["validate_truth"].__globals__.update({"VerifiedOwnOutputs": truth_module.VerifiedOwnOutputs,
                                                   "ValidatedTruth": truth_module.ValidatedTruth,
                                                   "_TOKEN": truth_module._TOKEN})
        for address, owner, vout in [("c", "A", 1), ("p", "B", 0)]:
            inputs = remove_expectations(load(25))
            cohort = inputs["cohort"]
            cohort["actors"][owner].append(address)
            cohort["conceptual_future_addresses"].append(address)
            cohort["enrollment_slots"][address] = {"block_height": 4, "in_block_position": 0,
                                                    "transaction": "t", "vout": vout}
            with patch.object(evaluate, "validate_truth", mutant["validate_truth"]):
                actual = compute(**inputs)
            self.assertEqual(actual["expectations"]["metrics"]["H_std"]["cohort_addresses"], 7)
            self.assertTrue(compare(load(25)["expectations"], actual["expectations"]))


if __name__ == "__main__":
    unittest.main()
