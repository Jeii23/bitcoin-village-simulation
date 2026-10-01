"""Independent truth validation and restricted own-output export (application boundary)."""
from dataclasses import dataclass, field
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


def validate_truth(public, truth, cohort):
    """Validate all labels and enrollment before releasing oracle facts or metrics."""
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
    if cohort["kind"] == "protocol_enrollment":
        if cohort.get("alternate_cohorts"):
            raise ValueError("protocol enrollment cannot be unreachable")
        for address in enrolled:
            ps = set(purposes[address])
            if not ps <= {"bootstrap", "receipt"} or len(ps) != 1:
                raise ValueError("protocol cohort includes change/invoice/payment or non-enrollment purpose")
            slot = first[address]
            if ps == {"bootstrap"} and next(i for i, tx in enumerate(public.transactions) if tx.id == slot["transaction"]) > baseline_index:
                raise ValueError("bootstrap after baseline")
    own_export = VerifiedOwnOutputs(public.digest, tuple(own), _TOKEN)
    return ValidatedTruth(public.digest, tuple(sorted(owners.items())), tuple(sorted(classes.items())),
                          tuple(sorted(purposes.items())), canonical_json(cohort), own_export, _TOKEN)
