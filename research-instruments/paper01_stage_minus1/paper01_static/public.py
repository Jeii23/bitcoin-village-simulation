from .rejection import Paper01Rejection
from .contracts import public_shapes, sequence, obj
"""Versioned, immutable public chain boundary. No truth or evaluator fields."""
from dataclasses import asdict, dataclass
import hashlib
import json

# Shared observer/runtime boundary identity; the existing exported shape is unchanged.
PUBLIC_EXPORT_CONTRACT_VERSION = "paper01_public_export_v1"


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n"


def _fields(value, allowed, location):
    if not isinstance(value, dict) or set(value) != set(allowed):
        raise Paper01Rejection('public_history', 'PUBLIC_FIELDS', '/public/_fields', f'{location}: invalid public fields')


def _identifier(value):
    if not isinstance(value, str) or not value or ":" in value:
        raise Paper01Rejection('public_history', 'INVALID_LOGICAL_IDENTIFIER', '/public/_identifier', 'invalid logical identifier')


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
            raise Paper01Rejection('public_history', 'TRANSACTIONS_MUST_BE_IMMUTABLE', '/public/__post_init__', 'transactions must be immutable')
        previous = (-1, -1)
        seen_ids, unspent, scripts, addresses = set(), {}, {}, {}
        for tx in self.transactions:
            if type(tx) is not Transaction:
                raise Paper01Rejection('public_history', 'INVALID_PUBLIC_TRANSACTION_TYPE', '/public/__post_init__', 'invalid public transaction type')
            _identifier(tx.id)
            if type(tx.height) is not int or tx.height < 0 or type(tx.position) is not int or tx.position < 0:
                raise Paper01Rejection('public_history', 'INVALID_CHAIN_SLOT', '/public/__post_init__', 'invalid chain slot')
            if (tx.height, tx.position) <= previous or tx.id in seen_ids:
                raise Paper01Rejection('public_history', 'CHAIN_ORDER_OR_DUPLICATE_TRANSACTION', '/public/__post_init__', 'chain order or duplicate transaction')
            previous = (tx.height, tx.position)
            seen_ids.add(tx.id)
            if type(tx.coinbase) is not bool or type(tx.inputs) is not tuple or type(tx.outputs) is not tuple:
                raise Paper01Rejection('public_history', 'INVALID_PUBLIC_TRANSACTION_STRUCTURE', '/public/__post_init__', 'invalid public transaction structure')
            if not tx.outputs or (tx.coinbase and tx.inputs) or (not tx.coinbase and not tx.inputs):
                raise Paper01Rejection('public_history', 'INVALID_COINBASE_INPUT_STRUCTURE', '/public/__post_init__', 'invalid coinbase/input structure')
            value_in = 0
            for inp in tx.inputs:
                if type(inp) is not Input or type(inp.vout) is not int or inp.vout < 0:
                    raise Paper01Rejection('public_history', 'INVALID_INPUT', '/public/__post_init__', 'invalid input')
                _identifier(inp.transaction)
                key = (inp.transaction, inp.vout)
                if key not in unspent:
                    raise Paper01Rejection('public_history', 'INPUT_NOT_STRICTLY_PRIOR_OR_ALREADY_SPENT', '/public/__post_init__', 'input not strictly prior or already spent')
                value_in += unspent.pop(key).value_sats
            for index, out in enumerate(tx.outputs):
                if type(out) is not Output or type(out.vout) is not int or out.vout != index:
                    raise Paper01Rejection('public_history', 'INVALID_ORDERED_VOUT', '/public/__post_init__', 'invalid ordered vout')
                for value in (out.address, out.script_id, out.script_type):
                    _identifier(value)
                if type(out.value_sats) is not int or out.value_sats <= 0:
                    raise Paper01Rejection('public_history', 'INVALID_OUTPUT_VALUE', '/public/__post_init__', 'invalid output value')
                identity = (out.script_id, out.script_type)
                if out.address in addresses and addresses[out.address] != identity:
                    raise Paper01Rejection('public_history', 'ADDRESS_SCRIPT_INCONSISTENCY', '/public/__post_init__', 'address/script inconsistency')
                if out.script_id in scripts and scripts[out.script_id] != out.address:
                    raise Paper01Rejection('public_history', 'SCRIPT_ADDRESS_INCONSISTENCY', '/public/__post_init__', 'script/address inconsistency')
                addresses[out.address], scripts[out.script_id] = identity, out.address
                unspent[(tx.id, out.vout)] = out
            if not tx.coinbase and value_in <= sum(out.value_sats for out in tx.outputs):
                raise Paper01Rejection('public_history', 'NONPOSITIVE_ILLUSTRATIVE_FEE', '/public/__post_init__', 'nonpositive illustrative fee')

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
            raise Paper01Rejection('public_history', 'INVALID_TRANSACTION_SEQUENCE', '/public/from_mapping', 'invalid transaction sequence')
        records = []
        for tx in value["transactions"]:
            _fields(tx, {"id", "coinbase", "height", "position", "inputs", "outputs"}, "transaction")
            if type(tx["inputs"]) not in (list, tuple) or type(tx["outputs"]) not in (list, tuple) or not tx["outputs"]:
                raise Paper01Rejection("public_history", "PUBLIC_SEQUENCES", "/export/transactions", "invalid public input/output sequence")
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
        raise Paper01Rejection('public_history', 'EXPECTED_BLOCK_LIST_NOT_A_FIXTURE_TRUTH_OBJECT', '/public/export_blocks', 'expected block list, not a fixture/truth object')
    public_shapes(blocks)
    records = []
    heights = set()
    for block in blocks:
        height = block["height"]
        if height in heights:
            raise Paper01Rejection('public_history', 'DUPLICATE_BLOCK_HEIGHT', '/public/export_blocks', 'duplicate block height')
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
        raise Paper01Rejection('public_history', 'OBSERVER_REQUIRES_PUBLICEXPORT_RAW_FIXTURE_TRUTH_INPUT_REFUSED', '/public/require_public', 'observer requires PublicExport; raw fixture/truth input refused')
    return public
