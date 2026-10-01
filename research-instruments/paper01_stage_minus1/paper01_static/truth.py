"""Independent truth validation and restricted own-output export (application boundary)."""
from dataclasses import dataclass, field, replace
import json
from .public import canonical_json, require_public

_TOKEN = object()
PURPOSES = frozenset({"bootstrap", "bootstrap_receipt", "change", "coinbase", "extra_self_output",
                      "payment", "receipt", "recipient", "self_output", "source", "source_funding",
                      "precommitted_future_receipt", "invoice"})


@dataclass(frozen=True, slots=True)
class VerifiedOwnOutputs:
    public_digest: str
    outpoints: tuple[str, ...]
    _validation: object = field(repr=False, compare=False)

    def __post_init__(self):
        if self._validation is not _TOKEN:
            raise ValueError("own outputs require truth validation")


@dataclass(frozen=True, slots=True)
class ValidatedTruth:
    public_digest: str
    owners: tuple[tuple[str, str], ...]
    owner_classes: tuple[tuple[str, str], ...]
    address_purposes: tuple[tuple[str, tuple[str, ...]], ...]
    cohort_json: str
    own_outputs: VerifiedOwnOutputs
    _validation: object = field(repr=False, compare=False)

    validation_level: str = "structural_ownership"

    def __post_init__(self):
        if self._validation is not _TOKEN:
            raise ValueError("metrics require independently validated truth")

    @property
    def cohort(self):
        return json.loads(self.cohort_json)


def require_truth(public, truth):
    require_public(public)
    if type(truth) is not ValidatedTruth or truth.public_digest != public.digest:
        raise ValueError("missing/mismatched validated truth")
    return truth


def validate_ownership(public, truth, cohort):
    """Validate structural ownership and first appearances; no protocol certification."""
    require_public(public)
    if set(truth) != {"owner_classes", "addresses", "outputs", "transactions"}:
        raise ValueError("invalid truth fields")
    classes, labels = truth["owner_classes"], truth["addresses"]
    if not classes or any(v not in {"actor", "technical", "source"} for v in classes.values()):
        raise ValueError("invalid owner class")
    if any(not isinstance(o, str) or not o or o == "null_reasons" for o in classes):
        raise ValueError("invalid owner identifier")
    owners, purposes = {}, {}
    for address, label in labels.items():
        if set(label) - {"owner", "purpose", "precommitted"} or not {"owner", "purpose"} <= set(label):
            raise ValueError("invalid address truth fields")
        if label["owner"] not in classes:
            raise ValueError("missing address owner class")
        ps = label["purpose"]
        if not isinstance(ps, list) or not ps or len(set(ps)) != len(ps) or not set(ps) <= PURPOSES:
            raise ValueError("invalid address purposes")
        if "precommitted" in label and type(label["precommitted"]) is not bool:
            raise ValueError("invalid precommitted flag")
        owners[address], purposes[address] = label["owner"], tuple(sorted(ps))
    first, bypoint, own = {}, {}, []
    txids = {tx.id for tx in public.transactions}
    if set(truth["transactions"]) != txids:
        raise ValueError("missing/extra transaction payer")
    expected_points = {f"{tx.id}:{o.vout}" for tx in public.transactions for o in tx.outputs}
    if set(truth["outputs"]) != expected_points:
        raise ValueError("missing/extra output truth")
    for tx in public.transactions:
        payer_label = truth["transactions"][tx.id]
        if set(payer_label) != {"payer"}:
            raise ValueError("invalid payer fields")
        payer = payer_label["payer"]
        if (tx.coinbase and payer is not None) or (not tx.coinbase and payer not in classes):
            raise ValueError("missing/invalid payer")
        if not tx.coinbase and any(owners[bypoint[(i.transaction, i.vout)]] != payer for i in tx.inputs):
            raise ValueError("payer/input ownership inconsistency")
        for out in tx.outputs:
            point = f"{tx.id}:{out.vout}"
            label = truth["outputs"][point]
            if set(label) != {"owner", "purpose"} or out.address not in owners:
                raise ValueError("invalid output truth fields/address")
            if label["owner"] != owners[out.address] or label["purpose"] not in purposes[out.address]:
                raise ValueError("output owner/purpose inconsistent with address")
            bypoint[(tx.id, out.vout)] = out.address
            first.setdefault(out.address, {"block_height": tx.height, "in_block_position": tx.position,
                                           "transaction": tx.id, "vout": out.vout})
            if not tx.coinbase and label["owner"] == payer:
                own.append(point)
    if cohort.get("kind") not in {"arbitrary_set_arithmetic", "protocol_enrollment"}:
        raise ValueError("invalid cohort kind")
    if cohort.get("baseline_after_transaction") not in txids:
        raise ValueError("invalid baseline checkpoint")
    cohorts = [cohort["actors"], *cohort.get("alternate_cohorts", {}).values()]
    enrolled = set()
    for actors in cohorts:
        flat = [a for values in actors.values() for a in values]
        if len(flat) != len(set(flat)) or not actors:
            raise ValueError("duplicate/empty cohort")
        for owner, addresses in actors.items():
            if classes.get(owner) != "actor" or not addresses or len(addresses) != len(set(addresses)):
                raise ValueError("invalid actor cohort")
            if any(owners.get(a) != owner for a in addresses):
                raise ValueError("cohort/address ownership conflict")
        enrolled.update(flat)
    slots = cohort["enrollment_slots"]
    if set(slots) != enrolled:
        raise ValueError("missing/extra enrollment slot")
    if set(labels) != set(first) | enrolled:
        raise ValueError("unregistered or extra address truth")
    for address, slot in slots.items():
        if address in first:
            if slot != first[address]:
                raise ValueError("enrollment is not first output slot")
        elif slot != {"scheduled": False, "slot": "precommitted_unreachable"} or cohort["kind"] != "arbitrary_set_arithmetic":
            raise ValueError("invalid unreachable enrollment")
    baseline_index = next(i for i, tx in enumerate(public.transactions) if tx.id == cohort["baseline_after_transaction"])
    baseline_public = {o.address for tx in public.transactions[:baseline_index + 1] for o in tx.outputs}
    if set(cohort.get("conceptual_future_addresses", [])) != enrolled - baseline_public:
        raise ValueError("incorrect conceptual future addresses")
    own_export = VerifiedOwnOutputs(public.digest, tuple(own), _TOKEN)
    return ValidatedTruth(public.digest, tuple(sorted(owners.items())), tuple(sorted(classes.items())),
                          tuple(sorted(purposes.items())), canonical_json(cohort), own_export, _TOKEN)


def certify_protocol_enrollment(public, validated, address_truth):
    """Certify separately declared prospective enrollment evidence, after ownership."""
    require_truth(public, validated)
    cohort = validated.cohort
    manifest = cohort.get("enrollment_manifest")
    if not isinstance(manifest, dict) or set(manifest) != {"bootstrap", "receipts", "t_E", "T"}:
        raise ValueError("protocol enrollment requires complete enrollment_manifest")
    if cohort.get("alternate_cohorts"):
        raise ValueError("protocol enrollment cannot be unreachable")
    transactions = {tx.id: tx for tx in public.transactions}
    order = {tx.id: i for i, tx in enumerate(public.transactions)}
    t0 = order[cohort["baseline_after_transaction"]]
    def endpoint(value, name):
        if (not isinstance(value, dict) or set(value) != {"after_transaction", "height"}
                or not isinstance(value["after_transaction"], str)
                or value["after_transaction"] not in transactions
                or type(value["height"]) is not int
                or transactions[value["after_transaction"]].height != value["height"]):
            raise ValueError(f"invalid declared {name} checkpoint")
        return order[value["after_transaction"]]
    cutoff, end = endpoint(manifest["t_E"], "t_E"), endpoint(manifest["T"], "T")
    if cutoff >= end:
        raise ValueError("enrollment requires t_E < T")
    if len(public.transactions) - 1 > end:
        raise ValueError("history extends beyond T")
    owners, purposes = dict(validated.owners), dict(validated.address_purposes)
    slots = cohort["enrollment_slots"]
    points = {(tx.id, out.vout): out for tx in public.transactions for out in tx.outputs}
    bootstrap, receipts = manifest["bootstrap"], manifest["receipts"]
    if not isinstance(bootstrap, dict) or not isinstance(receipts, list):
        raise ValueError("invalid enrollment manifest membership")
    declared, used_addresses, used_sources, used_points = {}, set(), set(), set()
    def member(actor, address, purpose):
        if not isinstance(address, str) or address in used_addresses:
            raise ValueError("reused enrollment/receipt address")
        if dict(validated.owner_classes).get(actor) != "actor" or owners.get(address) != actor:
            raise ValueError("manifest actor/address ownership mismatch")
        ps = set(purposes[address])
        if not ps <= {"bootstrap", "receipt"} or len(ps) != 1:
            raise ValueError("protocol cohort includes change/invoice/payment or non-enrollment purpose")
        if ps != {purpose}:
            raise ValueError("manifest enrollment purpose mismatch")
        used_addresses.add(address)
        declared.setdefault(actor, []).append(address)
    # Reject forbidden namespace purposes even if manifest membership is incomplete.
    for aa in cohort["actors"].values():
        for address in aa:
            ps = set(purposes[address])
            if not ps <= {"bootstrap", "receipt"} or len(ps) != 1:
                raise ValueError("protocol cohort includes change/invoice/payment or non-enrollment purpose")
    for actor, addresses in bootstrap.items():
        if not isinstance(addresses, list) or not addresses:
            raise ValueError("invalid prelisted bootstrap addresses")
        for address in addresses:
            member(actor, address, "bootstrap")
            if address not in slots or order[slots[address]["transaction"]] > t0:
                raise ValueError("bootstrap address after t0")
    for record in receipts:
        if not isinstance(record, dict) or set(record) != {"actor", "address", "scheduled_slot", "source_outpoint", "committed", "unconditional"}:
            raise ValueError("invalid receipt manifest record")
        actor, address = record["actor"], record["address"]
        member(actor, address, "receipt")
        if record["committed"] is not True or record["unconditional"] is not True:
            raise ValueError("receipt must be committed in advance and unconditional")
        if address_truth[address].get("precommitted", True) is not True:
            raise ValueError("receipt precommitted flag contradicts manifest")
        if sum(out.address == address for out in points.values()) != 1:
            raise ValueError("reused receipt address in confirmed history")
        slot = record["scheduled_slot"]
        if (not isinstance(slot, dict) or set(slot) != {"block_height", "in_block_position", "transaction", "vout"}
                or any(type(slot[k]) is not int for k in ("block_height", "in_block_position", "vout"))
                or not isinstance(slot["transaction"], str) or slot != slots.get(address)):
            raise ValueError("receipt does not occur at scheduled first-appearance slot")
        tx = transactions[slot["transaction"]]
        if order[tx.id] > cutoff:
            raise ValueError("receipt after t_E")
        source = record["source_outpoint"]
        if (not isinstance(source, dict) or set(source) != {"transaction", "vout"}
                or not isinstance(source["transaction"], str)
                or type(source["vout"]) is not int or (source["transaction"], source["vout"]) not in points):
            raise ValueError("invalid declared receipt source outpoint")
        point = (source["transaction"], source["vout"])
        if tx.coinbase or len(tx.inputs) != 1:
            raise ValueError("receipt must spend exactly one input")
        if (tx.inputs[0].transaction, tx.inputs[0].vout) != point:
            raise ValueError("receipt input differs from dedicated source outpoint")
        output = points[point]
        if dict(validated.owner_classes)[owners[output.address]] != "source":
            raise ValueError("receipt source principal must have class source")
        if order[source["transaction"]] > t0:
            raise ValueError("receipt source outpoint created after t0")
        if (point in used_points or output.address in used_sources
                or sum(out.address == output.address for out in points.values()) != 1):
            raise ValueError("reused receipt source address/outpoint")
        used_sources.add(output.address)
        used_points.add(point)
        if len(tx.outputs) != 1 or tx.outputs[0].address != address or slot["vout"] != 0:
            raise ValueError("receipt must pay exactly one fresh cohort output with no change")
    expected = {actor: sorted(aa) for actor, aa in cohort["actors"].items()}
    if {actor: sorted(aa) for actor, aa in declared.items()} != expected:
        raise ValueError("enrollment manifest/actor mismatch")
    return replace(validated, validation_level="protocol_enrollment")


def validate_truth(public, truth, cohort):
    validated = validate_ownership(public, truth, cohort)
    if cohort["kind"] == "protocol_enrollment":
        return certify_protocol_enrollment(public, validated, truth["addresses"])
    return validated
