from .rejection import Paper01Rejection
"""Deterministic transaction-order observers; no evaluator labels in public workers."""
from dataclasses import dataclass
from .public import require_public
from .truth import VerifiedOwnOutputs

OBSERVERS = ("H_std", "CIOH_only", "ORACLE_OWN_OUTPUT")


class Closure:
    def __init__(self):
        self.parents = {}

    def add(self, address):
        self.parents.setdefault(address, address)

    def root(self, address):
        parent = self.parents[address]
        if parent != address:
            self.parents[address] = self.root(parent)
        return self.parents[address]

    def union(self, a, b):
        self.add(a)
        self.add(b)
        ra, rb = self.root(a), self.root(b)
        if ra != rb:
            self.parents[max(ra, rb)] = min(ra, rb)

    def partitions(self):
        groups = {}
        for address in sorted(self.parents):
            groups.setdefault(self.root(address), []).append(address)
        return sorted(groups.values())


@dataclass
class ObserverResult:
    name: str
    public_digest: str
    annotations: dict
    checkpoints: dict
    suppressed_identity_edges: list
    deduplicated_own_output_edges: list

    def at(self, transaction):
        """Any inclusive transaction checkpoint; future addresses are absent."""
        if transaction not in self.checkpoints:
            raise Paper01Rejection('public_history', 'UNKNOWN_CHECKPOINT', '/observers/at', 'unknown checkpoint')
        return [list(c) for c in self.checkpoints[transaction]]


def run_observer(public, name, own_outputs=None):
    require_public(public)
    if name not in OBSERVERS:
        raise Paper01Rejection('public_history', 'UNKNOWN_OBSERVER', '/observers/run_observer', 'unknown observer')
    if name == "ORACLE_OWN_OUTPUT":
        if type(own_outputs) is not VerifiedOwnOutputs or own_outputs.public_digest != public.digest:
            raise Paper01Rejection('public_history', 'ORACLE_REQUIRES_SEPARATE_TRUTH_VALIDATED_OWN_OUTPUT_EXPORT', '/observers/run_observer', 'oracle requires separate truth-validated own-output export')
        verified = set(own_outputs.outpoints)
    elif own_outputs is not None:
        raise Paper01Rejection('public_history', 'PUBLIC_OBSERVERS_REFUSE_ORACLE_INPUT', '/observers/run_observer', 'public observers refuse oracle input')
    else:
        verified = set()
    closure, history, resolved = Closure(), {}, {}
    annotations, checkpoints, suppressed, deduplicated = {}, {}, [], []
    for tx in public.transactions:
        outputs = tx.outputs
        input_addresses = list(dict.fromkeys(resolved[(i.transaction, i.vout)].address for i in tx.inputs))
        for out in outputs:
            closure.add(out.address)
        count, distinct = len(outputs), len({(o.address, o.script_id) for o in outputs})
        predicates = {"exactly_two_outputs": count == 2, "exactly_two_distinct_address_scripts": distinct == 2,
                      "both_scripts_P2WPKH": all(o.script_type == "P2WPKH" for o in outputs)}
        freshness = {o.address: "seen" if o.address in history else "fresh" for o in outputs}
        evidence = {o.address: list(history[o.address]) for o in outputs if o.address in history}
        output_freshness = [{"vout": o.vout, "address": o.address, "status": freshness[o.address],
                             "prior_outputs": list(history.get(o.address, []))} for o in outputs]
        cioh = [[input_addresses[0], a, "CIOH"] for a in input_addresses[1:]] if not tx.coinbase else []
        edges = list(cioh)
        if name == "H_std":
            reason, change = None, None
            if tx.coinbase:
                reason = "coinbase"
            elif not predicates["exactly_two_outputs"]:
                reason = "output_count_not_two"
            elif not predicates["exactly_two_distinct_address_scripts"]:
                reason = "distinct_address_script_count_not_two"
            elif not predicates["both_scripts_P2WPKH"]:
                reason = "script_type_predicate_fails"
            elif sum(freshness[o.address] == "fresh" for o in outputs) != 1:
                fresh_count = sum(freshness[o.address] == "fresh" for o in outputs)
                reason = "both_outputs_fresh" if fresh_count == 2 else "zero_fresh_outputs"
            elif any(o.address in input_addresses for o in outputs):
                reason = "output_equals_current_input_address_despite_exactly_one_fresh"
            else:
                change = next(o.address for o in outputs if freshness[o.address] == "fresh")
                edges.append([input_addresses[0], change, "change_prediction"])
            annotation = {"applicable": change is not None, "predicted_change": change,
                          "abstention_reason": reason, "union_edges": edges}
        elif name == "CIOH_only":
            annotation = {"applicable": bool(cioh), "predicted_change": None, "change_rule": "disabled",
                          "union_edges": edges}
        else:
            points = [f"{tx.id}:{o.vout}" for o in outputs if f"{tx.id}:{o.vout}" in verified]
            seen_owned = set()
            local_suppressed, local_deduplicated = [], []
            for out in outputs:
                point = f"{tx.id}:{out.vout}"
                if point not in verified:
                    continue
                first = input_addresses[0]
                if out.address == first:
                    local_suppressed.append([first, out.address, point])
                elif out.address in seen_owned:
                    local_deduplicated.append([first, out.address, point])
                else:
                    edges.append([first, out.address, "verified_own_output"])
                seen_owned.add(out.address)
            suppressed.extend(local_suppressed)
            deduplicated.extend(local_deduplicated)
            annotation = {"applicable": bool(cioh or points), "predicted_change": None, "change_rule": "not_used",
                          "union_edges": edges, "verified_payer_owned_outpoints": points}
            # Supplemental fields are computed even when a fixture has no literal.
            annotation["suppressed_identity_edges"] = local_suppressed
            annotation["deduplicated_own_output_edges"] = local_deduplicated
        for a, b, rule in edges:
            closure.union(a, b)
        annotations[tx.id] = {"output_count": count, "distinct_address_script_count": distinct,
                              "predicates": predicates, "freshness": freshness,
                              "strictly_preceding_output_evidence": evidence,
                              "output_freshness": output_freshness, name: annotation}
        checkpoints[tx.id] = closure.partitions()
        # Advance once, after every predicate and own-output operation for this tx.
        for out in outputs:
            resolved[(tx.id, out.vout)] = out
            history.setdefault(out.address, []).append(f"{tx.id}:{out.vout}")
    return ObserverResult(name, public.digest, annotations, checkpoints, suppressed, deduplicated)


def h_std(public):
    return run_observer(public, "H_std")


def cioh_only(public):
    return run_observer(public, "CIOH_only")


def oracle_own_output(public, own_outputs):
    return run_observer(public, "ORACLE_OWN_OUTPUT", own_outputs)
