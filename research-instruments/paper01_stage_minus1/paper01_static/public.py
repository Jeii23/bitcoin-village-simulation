from .rejection import Paper01Rejection, pointer
from .contracts import public_shapes, sequence, obj
'Versioned, immutable public chain boundary. No truth or evaluator fields.'
from dataclasses import asdict, dataclass
import hashlib
import json
from contextvars import ContextVar
_PUBLIC_PATHS = ContextVar('public_payload_paths', default=None)
PUBLIC_EXPORT_CONTRACT_VERSION = 'paper01_public_export_v1'

def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False) + '\n'

def _fields(value, allowed, location):
    if not isinstance(value, dict) or set(value) != set(allowed):
        raise Paper01Rejection('public_history', 'PUBLIC_FIELDS', '/public/_fields', f'{location}: invalid public fields')

def _identifier(value, location='api:/public/identifier'):
    if not isinstance(value, str) or not value or ':' in value:
        raise Paper01Rejection('public_history', 'INVALID_LOGICAL_IDENTIFIER', location, 'invalid logical identifier')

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
            raise Paper01Rejection('public_history', 'TRANSACTIONS_MUST_BE_IMMUTABLE', 'api:/public/transactions', 'transactions must be immutable')
        previous = (-1, -1)
        seen_ids, unspent, scripts, addresses = (set(), {}, {}, {})
        for tx_index, tx in enumerate(self.transactions):
            paths = _PUBLIC_PATHS.get()
            path = paths[tx_index] if paths is not None else pointer('api:/public/transactions', tx_index)
            if type(tx) is not Transaction:
                raise Paper01Rejection('public_history', 'INVALID_PUBLIC_TRANSACTION_TYPE', path, 'invalid public transaction type')
            _identifier(tx.id, pointer(path, 'id'))
            if type(tx.height) is not int or tx.height < 0 or type(tx.position) is not int or (tx.position < 0):
                raise Paper01Rejection('public_history', 'INVALID_CHAIN_SLOT', path, 'invalid chain slot')
            if (tx.height, tx.position) <= previous or tx.id in seen_ids:
                raise Paper01Rejection('public_history', 'CHAIN_ORDER_OR_DUPLICATE_TRANSACTION', path, 'chain order or duplicate transaction')
            previous = (tx.height, tx.position)
            seen_ids.add(tx.id)
            if type(tx.coinbase) is not bool or type(tx.inputs) is not tuple or type(tx.outputs) is not tuple:
                raise Paper01Rejection('public_history', 'INVALID_PUBLIC_TRANSACTION_STRUCTURE', path, 'invalid public transaction structure')
            if not tx.outputs or (tx.coinbase and tx.inputs) or (not tx.coinbase and (not tx.inputs)):
                raise Paper01Rejection('public_history', 'INVALID_COINBASE_INPUT_STRUCTURE', path, 'invalid coinbase/input structure')
            value_in = 0
            for input_index, inp in enumerate(tx.inputs):
                input_path = pointer(pointer(path, 'inputs'), input_index)
                if type(inp) is not Input or type(inp.vout) is not int or inp.vout < 0:
                    raise Paper01Rejection('public_history', 'INVALID_INPUT', input_path, 'invalid input')
                _identifier(inp.transaction, pointer(input_path, 'transaction'))
                key = (inp.transaction, inp.vout)
                if key not in unspent:
                    raise Paper01Rejection('public_history', 'INPUT_NOT_STRICTLY_PRIOR_OR_ALREADY_SPENT', input_path, 'input not strictly prior or already spent')
                value_in += unspent.pop(key).value_sats
            for index, out in enumerate(tx.outputs):
                output_path = pointer(pointer(path, 'outputs'), index)
                if type(out) is not Output or type(out.vout) is not int or out.vout != index:
                    raise Paper01Rejection('public_history', 'INVALID_ORDERED_VOUT', pointer(output_path, 'vout'), 'invalid ordered vout')
                for field in ('address', 'script_id', 'script_type'):
                    _identifier(getattr(out, field), pointer(output_path, field))
                if type(out.value_sats) is not int or out.value_sats <= 0:
                    raise Paper01Rejection('public_history', 'INVALID_OUTPUT_VALUE', pointer(output_path, 'value_sats'), 'invalid output value')
                identity = (out.script_id, out.script_type)
                if out.address in addresses and addresses[out.address] != identity:
                    raise Paper01Rejection('public_history', 'ADDRESS_SCRIPT_INCONSISTENCY', pointer(output_path, 'address'), 'address/script inconsistency')
                if out.script_id in scripts and scripts[out.script_id] != out.address:
                    raise Paper01Rejection('public_history', 'SCRIPT_ADDRESS_INCONSISTENCY', pointer(output_path, 'script_id'), 'script/address inconsistency')
                addresses[out.address], scripts[out.script_id] = (identity, out.address)
                unspent[tx.id, out.vout] = out
            if not tx.coinbase and value_in <= sum((out.value_sats for out in tx.outputs)):
                raise Paper01Rejection('public_history', 'NONPOSITIVE_ILLUSTRATIVE_FEE', path, 'nonpositive illustrative fee')

    def to_mapping(self):
        return {'transactions': [asdict(tx) for tx in self.transactions]}

    @property
    def digest(self):
        return hashlib.sha256(canonical_json(self.to_mapping()).encode()).hexdigest()

    @classmethod
    def from_mapping(cls, value):
        """Reject every unknown field, including nested truth/expectation injection."""
        _fields(value, {'transactions'}, 'export')
        if not isinstance(value['transactions'], (list, tuple)):
            raise Paper01Rejection('public_history', 'INVALID_TRANSACTION_SEQUENCE', '/public/from_mapping', 'invalid transaction sequence')
        records = []
        for tx in value['transactions']:
            _fields(tx, {'id', 'coinbase', 'height', 'position', 'inputs', 'outputs'}, 'transaction')
            if type(tx['inputs']) not in (list, tuple) or type(tx['outputs']) not in (list, tuple) or (not tx['outputs']):
                raise Paper01Rejection('public_history', 'PUBLIC_SEQUENCES', '/export/transactions', 'invalid public input/output sequence')
            for inp in tx['inputs']:
                _fields(inp, {'transaction', 'vout'}, 'input')
            for out in tx['outputs']:
                _fields(out, {'vout', 'address', 'script_id', 'script_type', 'value_sats'}, 'output')
            records.append(Transaction(tx['id'], tx['coinbase'], tx['height'], tx['position'], tuple((Input(**i) for i in tx['inputs'])), tuple((Output(**o) for o in tx['outputs']))))
        return cls(tuple(records))

def export_blocks(blocks, *, location=""):
    """Allowlist projection from blocks alone; fixture annotations are discarded."""
    if not isinstance(blocks, list):
        raise Paper01Rejection('case_contract', 'ENTRY_ENVELOPE', '', 'expected block list, not a fixture/truth object')
    public_shapes(blocks, location)
    records = []
    heights = set()
    paths = []
    for bi, block in enumerate(blocks):
        height = block['height']
        heights.add(height)
        for position, tx in enumerate(block['transactions']):
            paths.append(pointer(pointer(pointer(location, bi), 'transactions'), position))
            records.append({'id': tx['id'], 'coinbase': tx['coinbase'], 'height': height, 'position': position, 'inputs': [{k: i[k] for k in ('transaction', 'vout')} for i in tx['inputs']], 'outputs': [{k: o[k] for k in ('vout', 'address', 'script_id', 'script_type', 'value_sats')} for o in tx['outputs']]})
    context = _PUBLIC_PATHS.set(paths)
    try:
        return PublicExport.from_mapping({'transactions': records})
    finally:
        _PUBLIC_PATHS.reset(context)

def require_public(public):
    if type(public) is not PublicExport:
        raise Paper01Rejection('public_history', 'OBSERVER_REQUIRES_PUBLICEXPORT_RAW_FIXTURE_TRUTH_INPUT_REFUSED', '/public/require_public', 'observer requires PublicExport; raw fixture/truth input refused')
    return public
