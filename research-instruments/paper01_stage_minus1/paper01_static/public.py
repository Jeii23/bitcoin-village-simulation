"""Versioned, immutable public chain boundary. No truth or evaluator fields."""
from dataclasses import asdict, dataclass
import hashlib
import json

# Shared observer/runtime boundary identity; the existing exported shape is unchanged.
PUBLIC_EXPORT_CONTRACT_VERSION = "paper01_public_export_v1"


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"


def _fields(value, allowed, location):
    if not isinstance(value, dict) or set(value) != set(allowed):
        raise ValueError(f"{location}: invalid public fields")


def _identifier(value):
    if not isinstance(value, str) or not value or ":" in value:
        raise ValueError("invalid logical identifier")


@dataclass(frozen=True, slots=True)
class Input:
    transaction: str
    vout: int


@dataclass(frozen=True, slots=True)
class Output:
    vout: int
    address: str
    script_id: str
    script_type: str
    value_sats: int


@dataclass(frozen=True, slots=True)
class Transaction:
    id: str
    coinbase: bool
    height: int
    position: int
    inputs: tuple[Input, ...]
    outputs: tuple[Output, ...]


@dataclass(frozen=True, slots=True)
class PublicExport:
    transactions: tuple[Transaction, ...]

    def __post_init__(self):
        if type(self.transactions) is not tuple:
            raise ValueError("transactions must be immutable")
        previous = (-1, -1)
        seen_ids, unspent, scripts, addresses = set(), {}, {}, {}
        for tx in self.transactions:
            if type(tx) is not Transaction:
                raise ValueError("invalid public transaction type")
            _identifier(tx.id)
            if type(tx.height) is not int or tx.height < 0 or type(tx.position) is not int or tx.position < 0:
                raise ValueError("invalid chain slot")
            if (tx.height, tx.position) <= previous or tx.id in seen_ids:
                raise ValueError("chain order or duplicate transaction")
            previous = (tx.height, tx.position)
            seen_ids.add(tx.id)
            if type(tx.coinbase) is not bool or type(tx.inputs) is not tuple or type(tx.outputs) is not tuple:
                raise ValueError("invalid public transaction structure")
            if not tx.outputs or (tx.coinbase and tx.inputs) or (not tx.coinbase and not tx.inputs):
                raise ValueError("invalid coinbase/input structure")
            value_in = 0
            for inp in tx.inputs:
                if type(inp) is not Input or type(inp.vout) is not int or inp.vout < 0:
                    raise ValueError("invalid input")
                _identifier(inp.transaction)
                key = (inp.transaction, inp.vout)
                if key not in unspent:
                    raise ValueError("input not strictly prior or already spent")
                value_in += unspent.pop(key).value_sats
            for index, out in enumerate(tx.outputs):
                if type(out) is not Output or type(out.vout) is not int or out.vout != index:
                    raise ValueError("invalid ordered vout")
                for value in (out.address, out.script_id, out.script_type):
                    _identifier(value)
                if type(out.value_sats) is not int or out.value_sats <= 0:
                    raise ValueError("invalid output value")
                identity = (out.script_id, out.script_type)
                if out.address in addresses and addresses[out.address] != identity:
                    raise ValueError("address/script inconsistency")
                if out.script_id in scripts and scripts[out.script_id] != out.address:
                    raise ValueError("script/address inconsistency")
                addresses[out.address], scripts[out.script_id] = identity, out.address
                unspent[(tx.id, out.vout)] = out
            if not tx.coinbase and value_in <= sum(out.value_sats for out in tx.outputs):
                raise ValueError("nonpositive illustrative fee")

    def to_mapping(self):
        return {"transactions": [asdict(tx) for tx in self.transactions]}

    @property
    def digest(self):
        return hashlib.sha256(canonical_json(self.to_mapping()).encode()).hexdigest()

    @classmethod
    def from_mapping(cls, value):
        """Reject every unknown field, including nested truth/expectation injection."""
        _fields(value, {"transactions"}, "export")
        if not isinstance(value["transactions"], (list, tuple)):
            raise ValueError("invalid transaction sequence")
        records = []
        for tx in value["transactions"]:
            _fields(tx, {"id", "coinbase", "height", "position", "inputs", "outputs"}, "transaction")
            for inp in tx["inputs"]:
                _fields(inp, {"transaction", "vout"}, "input")
            for out in tx["outputs"]:
                _fields(out, {"vout", "address", "script_id", "script_type", "value_sats"}, "output")
            records.append(Transaction(tx["id"], tx["coinbase"], tx["height"], tx["position"],
                                       tuple(Input(**i) for i in tx["inputs"]),
                                       tuple(Output(**o) for o in tx["outputs"])))
        return cls(tuple(records))


def export_blocks(blocks):
    """Allowlist projection from blocks alone; fixture annotations are discarded."""
    if not isinstance(blocks, list):
        raise ValueError("expected block list, not a fixture/truth object")
    records = []
    heights = set()
    for block in sorted(blocks, key=lambda b: b["height"]):
        height = block["height"]
        if height in heights:
            raise ValueError("duplicate block height")
        heights.add(height)
        for position, tx in enumerate(block["transactions"]):
            records.append({"id": tx["id"], "coinbase": tx["coinbase"], "height": height,
                            "position": position,
                            "inputs": [{k: i[k] for k in ("transaction", "vout")} for i in tx["inputs"]],
                            "outputs": [{k: o[k] for k in ("vout", "address", "script_id", "script_type", "value_sats")}
                                        for o in tx["outputs"]]})
    return PublicExport.from_mapping({"transactions": records})


def require_public(public):
    if type(public) is not PublicExport:
        raise TypeError("observer requires PublicExport; raw fixture/truth input refused")
    return public
