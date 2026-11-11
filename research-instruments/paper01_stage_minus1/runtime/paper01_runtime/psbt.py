"""C5: strict v0 parsing and lossless canonicalization."""
import base64
from dataclasses import dataclass
from hashlib import sha256
from .records import Refusal


class Reader:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def take(self, count):
        if count < 0 or count > len(self.data) - self.pos:
            raise Refusal('truncated')
        result = self.data[self.pos:self.pos + count]
        self.pos += count
        return result

    def number(self, count):
        return int.from_bytes(self.take(count), 'little')

    def compact(self):
        value = self.number(1)
        if value < 253:
            return value
        count = {253: 2, 254: 4, 255: 8}[value]
        result = self.number(count)
        if result < {2: 253, 4: 65536, 8: 4294967296}[count]:
            raise Refusal('noncanonical_compact_size')
        return result


def compact(value):
    if value < 253:
        return bytes((value,))
    count, prefix = (2, 253) if value <= 65535 else ((4, 254) if value <= 4294967295 else (8, 255))
    return bytes((prefix,)) + value.to_bytes(count, 'little')


def blob(value):
    return compact(len(value)) + value


@dataclass(frozen=True)
class Input:
    txid: str
    vout: int
    sequence: int


@dataclass(frozen=True)
class Output:
    value_sats: int
    script_hex: str


@dataclass(frozen=True)
class Transaction:
    version: int
    inputs: tuple
    outputs: tuple
    locktime: int


def decode_tx(data):
    r = Reader(data)
    version = r.number(4)
    count = r.compact()
    if count == 0:
        raise Refusal('unsigned_tx_witness')
    inputs = []
    for _ in range(count):
        txid, vout = r.take(32)[::-1].hex(), r.number(4)
        if r.take(r.compact()):
            raise Refusal('unsigned_tx_scriptsig')
        inputs.append(Input(txid, vout, r.number(4)))
    if len({(i.txid, i.vout) for i in inputs}) != len(inputs):
        raise Refusal('duplicate_outpoint')
    outputs = tuple(Output(r.number(8), r.take(r.compact()).hex()) for _ in range(r.compact()))
    if not outputs:
        raise Refusal('unknown_tx_serialization')
    locktime = r.number(4)
    if r.pos != len(data):
        raise Refusal('unknown_tx_serialization')
    return Transaction(version, tuple(inputs), outputs, locktime)


def encode_tx(tx):
    return (tx.version.to_bytes(4, 'little') + compact(len(tx.inputs)) +
            b''.join(bytes.fromhex(i.txid)[::-1] + i.vout.to_bytes(4, 'little') + b'\x00' + i.sequence.to_bytes(4, 'little') for i in tx.inputs) +
            compact(len(tx.outputs)) + b''.join(o.value_sats.to_bytes(8, 'little') + blob(bytes.fromhex(o.script_hex)) for o in tx.outputs) + tx.locktime.to_bytes(4, 'little'))


def read_map(r, kind):
    pairs = []
    while True:
        size = r.compact()
        if size == 0:
            return tuple(pairs)
        key = r.take(size)
        kr = Reader(key)
        field = kr.compact()
        key_data = key[kr.pos:]
        value = r.take(r.compact())
        if any(k == key for k, _ in pairs):
            raise Refusal('duplicate_key')
        if (kind == 'global' and field in (2, 3, 4, 5, 6)) or (kind == 'input' and field in (14, 15, 16, 17, 18)) or (kind == 'output' and field in (3, 4)):
            raise Refusal('v2_only_field')
        if kind == 'input' and field in (2, 7, 8, 19, 20, 28):
            raise Refusal('signature_field')
        if kind == 'input' and field == 3:
            raise Refusal('sighash_field')
        singleton = (kind == 'global' and field in (0, 251)) or (kind == 'input' and field in (0, 1, 3, 4, 5, 7, 8)) or (kind == 'output' and field in (0, 1))
        if singleton and key_data:
            raise Refusal('invalid_key')
        if kind == 'global' and field == 251 and (len(value) != 4 or int.from_bytes(value, 'little') != 0):
            raise Refusal('unsupported_version')
        if kind == 'input' and field == 1:
            utxo = Reader(value)
            if utxo.number(8) > 2100000000000000:
                raise Refusal('invalid_value')
            utxo.take(utxo.compact())
            if utxo.pos != len(value):
                raise Refusal('invalid_value')
        if (kind == 'input' and field == 6) or (kind == 'output' and field == 2):
            if not ((len(key_data) == 33 and key_data[0] in (2, 3)) or (len(key_data) == 65 and key_data[0] == 4)):
                raise Refusal('invalid_key')
            if len(value) < 4 or len(value) % 4:
                raise Refusal('invalid_value')
        if kind == 'global' and field == 1:
            if len(key_data) != 78 or key_data[45] not in (2, 3) or len(value) < 4 or len(value) % 4:
                raise Refusal('invalid_key')
        if (kind == 'input' and field in tuple(range(9, 14)) + tuple(range(21, 28)) + (29, 30)) or (kind == 'output' and field in (5, 6, 7, 8)):
            raise Refusal('unsupported_field')
        if field == 252:
            proprietary = Reader(key_data)
            identifier = proprietary.take(proprietary.compact())
            if not identifier:
                raise Refusal('invalid_key')
            proprietary.compact()
        pairs.append((key, value))


def encode_map(pairs):
    return b''.join(blob(k) + blob(v) for k, v in sorted(pairs, key=lambda p: p[0])) + b'\x00'


@dataclass(frozen=True)
class Parsed:
    tx: Transaction
    global_map: tuple
    input_maps: tuple
    output_maps: tuple


def decode(data):
    r = Reader(data)
    if r.take(5) != b'psbt\xff':
        raise Refusal('bad_magic')
    global_map = read_map(r, 'global')
    unsigned = [v for k, v in global_map if k == b'\x00']
    if len(unsigned) != 1:
        raise Refusal('missing_unsigned_tx')
    tx = decode_tx(unsigned[0])
    inputs = tuple(read_map(r, 'input') for _ in tx.inputs)
    for previous, pairs in zip(tx.inputs, inputs):
        for key, value in pairs:
            if key == b'\x00' and previous_txid(value) != previous.txid:
                raise Refusal('non_witness_utxo_txid')
    outputs = tuple(read_map(r, 'output') for _ in tx.outputs)
    if r.pos != len(data):
        raise Refusal('trailing_bytes')
    return Parsed(tx, global_map, inputs, outputs)


@dataclass(frozen=True)
class Normalized:
    original: bytes
    encoded: bytes
    parsed: Parsed
    old_to_new: tuple
    original_psbt_sha256: str
    normalized_psbt_sha256: str
    normalized_unsigned_tx_sha256: str

    @property
    def psbt_b64(self):
        return base64.b64encode(self.encoded).decode('ascii')


def normalize(psbt_b64):
    if type(psbt_b64) is not str:
        raise Refusal('base64')
    try:
        original = base64.b64decode(psbt_b64, validate=True)
    except ValueError as error:
        raise Refusal('base64') from error
    parsed = decode(original)
    order = sorted(range(len(parsed.tx.inputs)), key=lambda j: (parsed.tx.inputs[j].txid, parsed.tx.inputs[j].vout))
    tx = Transaction(parsed.tx.version, tuple(parsed.tx.inputs[j] for j in order), parsed.tx.outputs, parsed.tx.locktime)
    unsigned = encode_tx(tx)
    globals_ = tuple((k, unsigned if k == b'\x00' else v) for k, v in parsed.global_map)
    maps = tuple(parsed.input_maps[j] for j in order)
    encoded = b'psbt\xff' + encode_map(globals_) + b''.join(encode_map(p) for p in maps + parsed.output_maps)
    checked = decode(encoded)
    if checked.tx != tx or tuple(dict(p) for p in checked.input_maps) != tuple(dict(p) for p in maps) or tuple(dict(p) for p in checked.output_maps) != tuple(dict(p) for p in parsed.output_maps) or dict(checked.global_map) != dict(globals_):
        raise Refusal('roundtrip')
    return Normalized(original, encoded, checked, tuple(order.index(j) for j in range(len(order))), sha256(original).hexdigest(), sha256(encoded).hexdigest(), sha256(unsigned).hexdigest())


COMPARE_FIELDS = ('selected_set', 'outputs', 'change_position', 'fee', 'version', 'locktime', 'sequence', 'unsigned_bytes', 'metadata', 'modeled_size')


def comparison_record(normalized, fee, changepos):
    p, tx = normalized.parsed, normalized.parsed.tx
    n, m = len(tx.inputs), len(tx.outputs)
    return ((tuple((i.txid, i.vout) for i in tx.inputs)), tx.outputs, changepos, fee, tx.version, tx.locktime, tuple(i.sequence for i in tx.inputs), encode_tx(tx), (tuple((k, v) for k, v in p.global_map if k != b'\x00'), p.input_maps, p.output_maps), (4 * (10 + 41 * n + 31 * m) + 2 + 107 * n + 3) // 4)


def compare_d_exact(d, x_d, d_fee, x_fee, d_changepos, x_changepos):
    a, b = comparison_record(d, d_fee, d_changepos), comparison_record(x_d, x_fee, x_changepos)
    return tuple((name, 'metadata' if name == 'metadata' else 'structural') for name, left, right in zip(COMPARE_FIELDS, a, b) if left != right)


def previous_txid(data):
    """Strict complete transaction decoding, including signed/witness UTXOs."""
    r = Reader(data)
    version = r.take(4)
    count = r.compact()
    witness = count == 0
    if witness:
        if r.number(1) != 1:
            raise Refusal('invalid_value')
        count = r.compact()
    if not count:
        raise Refusal('invalid_value')
    stripped = version + compact(count)
    for _ in range(count):
        start = r.pos
        r.take(36)
        r.take(r.compact())
        r.take(4)
        stripped += data[start:r.pos]
    start = r.pos
    outputs = r.compact()
    if not outputs:
        raise Refusal('invalid_value')
    total = 0
    for _ in range(outputs):
        amount = r.number(8)
        total += amount
        if total > 2100000000000000:
            raise Refusal('invalid_value')
        r.take(r.compact())
    stripped += data[start:r.pos]
    if witness:
        stacks = []
        for _ in range(count):
            items = r.compact()
            stacks.append(items)
            for _ in range(items):
                r.take(r.compact())
        if not any(stacks):
            raise Refusal('invalid_value')
    stripped += r.take(4)
    if r.pos != len(data):
        raise Refusal('invalid_value')
    return sha256(sha256(stripped).digest()).digest()[::-1].hex()
