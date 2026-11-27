"""Offline derivation of signing outcomes from retained Core responses."""
import base64
from dataclasses import dataclass
import hashlib

from paper01_runtime import psbt
from paper01_runtime.envelope import parse_response, amount_sats
from paper01_runtime.records import Refusal
from paper01_runtime.rpc_contract import method, shape
from .common import Refused, digest, is_hash
from . import derive
from .seals import PREP_OUTPUT_SATS, SLOTS, p2wpkh

BOUNDS = dict(zip(SLOTS, ((1, 23, 3165, 792), (1, 1, 437, 110),
                         (1, 2, 561, 141), (16, 2, 4626, 1157))))
PSBT_CHECKS = ('finalized_unexpected', 'sighash_type', 'sig_encoding',
               'missing_partial_sig', 'utxo_mismatch', 'unsigned_tx_mismatch', 'psbt_field')
HALF_ORDER = 0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF5D576E7357A4501DDFE92F46681B20A0


def parse_rpc(raw, expected_id):
    try:
        obj = parse_response(raw, expected_id)
        error = obj.get('error')
        if error is None and 'result' in obj:
            return 'OK', obj['result']
        if error is not None and obj.get('result') is None:
            derive.fields(error, {'code': int, 'message': str})
            return 'ERROR', 'rpc_error'
    except (Refusal, Refused, RecursionError):
        pass
    return 'UNRESOLVED', 'transport_unknown'


def compressed(key):
    return len(key) == 33 and key[0] in (2, 3)


def validate_low_r_sig(sig):
    if not (9 <= len(sig) <= 71 and sig[:1] == b'\x30' and
            sig[1] == len(sig) - 3 and sig[-1] == 1):
        return False
    r = psbt.Reader(sig[2:-1])
    values = []
    try:
        for _ in range(2):
            if r.number(1) != 2:
                return False
            n = r.number(1)
            part = r.take(n)
            if not 1 <= n <= 32 or part[0] >= 128:
                return False
            if part[0] == 0 and (n == 1 or part[1] < 128):
                return False
            values.append(int.from_bytes(part, 'big'))
    except Refusal:
        return False
    return r.pos == len(r.data) and values[1] <= HALF_ORDER


def read_map(reader):
    pairs = {}
    while (size := reader.compact()):
        key = reader.take(size)
        field = psbt.Reader(key).compact()
        value = reader.take(reader.compact())
        if key in pairs:
            raise Refused('psbt_field')
        pairs[key] = (field, value)
    return pairs


def witness_utxo(value):
    reader = psbt.Reader(value)
    sats = reader.number(8)
    script = reader.take(reader.compact()).hex()
    if reader.pos != len(value):
        raise Refusal('invalid_value')
    return sats, script


def matches_utxo(key, value, txin, bound_value, prevout):
    try:
        if key == b'\x00':
            return psbt.previous_txid(value) == txin.txid
        if prevout is None:
            return value == bound_value
        return witness_utxo(value) == (prevout['value_sats'], prevout['script_hex'])
    except Refusal:
        return False


def decode_signed_psbt(psbt_b64, bound_normalized, prevouts=None):
    bound = bound_normalized.parsed
    checks = set()
    try:
        raw = base64.b64decode(psbt_b64, validate=True)
        reader = psbt.Reader(raw)
        if reader.take(5) != b'psbt\xff':
            raise Refused('psbt_decode')
        globals_ = read_map(reader)
        if b'\x00' not in globals_:
            raise Refused('psbt_field')
        tx = psbt.decode_tx(globals_[b'\x00'][1])
        inherited = dict(bound.global_map)
        for key, (field, value) in globals_.items():
            core = key == b'\x00' or key == b'\xfb' and value == bytes(4)
            if not core and (field in (0, 2, 3, 4, 5, 6, 251) or inherited.get(key) != value):
                checks.add('psbt_field')
        if (psbt.encode_tx(tx) != psbt.encode_tx(bound.tx) or tx.version != 2 or
                tx.locktime != 0 or any(i.sequence != 4294967294 for i in tx.inputs) or
                tx.inputs != tuple(sorted(tx.inputs, key=lambda i: (i.txid, i.vout)))):
            checks.add('unsigned_tx_mismatch')
        signatures = []
        for i, txin in enumerate(tx.inputs):
            pairs = read_map(reader)
            inherited = dict(bound.input_maps[i]) if i < len(bound.input_maps) else {}
            prevout = prevouts[i] if prevouts is not None and i < len(prevouts) else None
            partial = [(v, k[1:]) for k, (f, v) in pairs.items() if f == 2]
            if len(partial) != 1:
                checks.add('missing_partial_sig')
            if any(not compressed(pk) or not validate_low_r_sig(sig) for sig, pk in partial):
                checks.add('sig_encoding')
            signatures.extend(partial)
            for key, (field, value) in pairs.items():
                if field in (7, 8):
                    checks.add('finalized_unexpected')
                elif field == 3:
                    if key != b'\x03' or value != b'\x01\x00\x00\x00':
                        checks.add('sighash_type')
                elif key in (b'\x00', b'\x01'):
                    if not matches_utxo(key, value, txin, inherited.get(key), prevout):
                        checks.add('utxo_mismatch')
                elif field != 2 and (field in (0, 1, 14, 15, 16, 17, 18, 19, 20, 28)
                                     or inherited.get(key) != value):
                    checks.add('psbt_field')
        for j in range(len(tx.outputs)):
            inherited = dict(bound.output_maps[j]) if j < len(bound.output_maps) else {}
            if any(f in (3, 4) or inherited.get(k) != v for k, (f, v) in read_map(reader).items()):
                checks.add('psbt_field')
        if reader.pos != len(raw):
            raise Refused('psbt_decode')
    except Refused:
        raise
    except (ValueError, TypeError) as error:
        raise Refused('psbt_decode') from error
    detail = next((check for check in PSBT_CHECKS if check in checks), None)
    if detail:
        raise Refused(detail)
    return signatures, raw


@dataclass(frozen=True)
class WitnessTx:
    raw: bytes
    tx: psbt.Transaction
    witnesses: tuple
    base_size: int
    total_size: int
    weight: int
    vsize: int
    txid: str
    wtxid: str


def tx_hash(raw):
    return hashlib.sha256(hashlib.sha256(raw).digest()).digest()[::-1].hex()


def decode_witness_tx(raw_hex):
    try:
        raw = bytes.fromhex(shape(raw_hex, 'RAW_TX'))
        reader = psbt.Reader(raw)
        reader.take(4)
        if reader.take(2) != b'\x00\x01':
            raise Refused('tx_decode')
        count = reader.compact()
        for _ in range(count):
            reader.take(36)
            reader.take(reader.compact() + 4)
        for _ in range(reader.compact()):
            reader.take(8)
            reader.take(reader.compact())
        end = reader.pos
        witnesses = []
        for _ in range(count):
            start = reader.pos
            if reader.compact() != 2:
                raise Refused('witness_encoding')
            sig, key = (reader.take(reader.compact()) for _ in range(2))
            if reader.pos - start > 107 or not validate_low_r_sig(sig) or not compressed(key):
                raise Refused('witness_encoding')
            witnesses.append((sig, key))
        stripped = raw[:4] + raw[6:end] + reader.take(4)
        if reader.pos != len(raw):
            raise Refused('tx_decode')
        tx = psbt.decode_tx(stripped)
    except Refusal as error:
        raise Refused('tx_decode') from error
    weight = 3 * len(stripped) + len(raw)
    return WitnessTx(raw, tx, tuple(witnesses), len(stripped), len(raw), weight,
                     (weight + 3) // 4, tx_hash(stripped), tx_hash(raw))


def format_check(result, complete, field):
    if (type(result) is not dict or result.get('complete') is not complete or
            type(result.get(field)) is not str):
        raise Refused('result_shape')
    return result[field]


def final_checks(witness, normalized, signatures, handoff):
    tx = witness.tx
    fee = sum(p['value_sats'] for p in handoff['prevouts']) - sum(o.value_sats for o in tx.outputs)
    measurements = dict(txid=witness.txid, wtxid=witness.wtxid, size=witness.total_size,
        weight=witness.weight, vsize=witness.vsize, fee_sats=fee, realized_rate_num=fee,
        realized_rate_den=witness.vsize, excess_over_1sat_vb=fee - witness.vsize,
        allowed=None, check_detail=None)
    checks = (
        ('tx_structure_mismatch', tx == normalized.parsed.tx),
        ('sig_continuity', witness.witnesses == tuple(signatures)),
        ('shape_mismatch', (len(tx.inputs), len(tx.outputs)) ==
         (handoff['expected_inputs'], handoff['expected_outputs'])),
        ('fee_mismatch', fee == handoff['expected_fee_sats']),
        ('prep_output_mismatch', handoff['slot'] != 'preparation' or
         tuple(o.value_sats for o in tx.outputs) == PREP_OUTPUT_SATS),
        ('weight_bound', witness.weight <= handoff['max_weight']),
        ('vsize_bound', witness.vsize <= handoff['max_vsize']),
    )
    return next((label for label, ok in checks if not ok), None), measurements


def decoded_check(result, witness):
    try:
        row = derive.fields(result, dict(txid=str, hash=str, version=int, size=int,
                                         vsize=int, weight=int, locktime=int, vin=list, vout=list))
        vin = [derive.fields(i, dict(txid=str, vout=int, sequence=int)) for i in row['vin']]
        stacks = [derive.scalar(i.get('txinwitness'), list) for i in row['vin']]
        vout = [(derive.fields(o, dict(n=int))['n'], amount_sats(o.get('value')),
                 derive.fields(o.get('scriptPubKey'), dict(hex=str))['hex']) for o in row['vout']]
    except (Refused, Refusal):
        return 'result_shape'
    tx = witness.tx
    checks = (
        ('txid_mismatch', row['txid'] == witness.txid),
        ('wtxid_mismatch', row['hash'] == witness.wtxid),
        ('size_mismatch', row['size'] == witness.total_size),
        ('weight_mismatch', row['weight'] == witness.weight),
        ('vsize_mismatch', row['vsize'] == witness.vsize),
        ('vin_mismatch', row['version'] == 2 and row['locktime'] == 0 and
         vin == [dict(txid=i.txid, vout=i.vout, sequence=i.sequence) for i in tx.inputs]),
        ('witness_mismatch', stacks == [[sig.hex(), pk.hex()] for sig, pk in witness.witnesses]),
        ('vout_mismatch', vout == [(j, o.value_sats, o.script_hex) for j, o in enumerate(tx.outputs)]),
    )
    return next((detail for detail, ok in checks if not ok), None)


def policy_check(result, witness, fee):
    if type(result) is not list or len(result) != 1:
        return 'result_shape', None
    result = result[0]
    try:
        row = derive.fields(result, dict(txid=str, wtxid=str, allowed=bool))
    except Refused:
        return 'result_shape', None
    allowed = row['allowed']
    for key in ('txid', 'wtxid'):
        if row[key] != getattr(witness, key):
            return key + '_mismatch', allowed
    if not allowed:
        return 'not_allowed', allowed
    try:
        vsize = derive.scalar(result.get('vsize'), int)
    except Refused:
        vsize = None
    if vsize != witness.vsize:
        return 'vsize_mismatch', allowed
    try:
        fees = derive.scalar(result.get('fees'), dict)
        if amount_sats(fees.get('base')) == fee:
            return None, allowed
    except (Refused, Refusal):
        pass
    return 'fee_mismatch', allowed


def ok_result(model, seq):
    if model.outcomes.get(seq, {}).get('state') == 'OK':
        return parse_rpc(model.raw_responses[seq], seq)[1]
    return None


def call_result(model, attempt, index):
    return ok_result(model, model.calls.get((attempt, index)))


def derive_signing_call(model, intent, raw):
    state, result = parse_rpc(raw, intent['seq'])
    if state != 'OK':
        return dict(state=state, reason=result, output_hash=None, check_detail=None)
    hashed = detail = measured = allowed = None
    index, parent = intent['index'], intent['parent']
    handoff = model._signing_handoff(intent['slot'])
    try:
        if index < 3:
            normal = psbt.normalize(handoff['normalized_psbt_b64'])
            prevouts = handoff['prevouts']
        if index == 1:
            _, signed = decode_signed_psbt(format_check(result, False, 'psbt'), normal, prevouts)
            hashed = digest(signed)
        elif index == 2:
            witness = decode_witness_tx(format_check(result, True, 'hex'))
            partial, _ = decode_signed_psbt(call_result(model, parent, 1)['psbt'], normal, prevouts)
            detail, measured = final_checks(witness, normal, partial, handoff)
            if detail is None:
                hashed = digest(witness.raw)
        else:
            witness = decode_witness_tx(call_result(model, parent, 2)['hex'])
            if index == 3:
                detail = decoded_check(result, witness)
            else:
                detail, allowed = policy_check(result, witness, handoff['expected_fee_sats'])
    except Refused as error:
        detail = error.code
    return dict(state='INVALID' if detail else 'OK', reason='check_failed' if detail else None,
                output_hash=hashed, check_detail=detail, measured=measured, allowed=allowed)


def mutation_result(method_name, result, model):
    if method_name == 'sendrawtransaction':
        call = call_result(model, model.slots['preparation'][1], 2)
        txid = decode_witness_tx(call['hex']).txid
        return None if result == txid else 'broadcast_txid_mismatch'
    if method_name == 'createpsbt':
        try:
            psbt.normalize(result)
        except Refusal:
            return 'result_shape'
        return None
    if method_name == 'generatetoaddress':
        valid = type(result) is list and bool(result) and all(is_hash(v) for v in result)
    elif method_name == 'getnewaddress':
        valid = type(result) is str and bool(result)
    elif method_name in ('createwallet', 'loadwallet'):
        valid = type(result) is dict and type(result.get('name')) is str
    else:
        valid = result is None or type(result) is dict
    return None if valid else 'result_shape'


def outpoint_digest(coin):
    return digest(derive.canon(dict(txid=coin['txid'], n=coin['vout'], include_mempool=True)))


def preparation_prevout(model, txid, value, before):
    expected = outpoint_digest(dict(txid=txid, vout=0))
    for seq, intent in model.intents.items():
        if (intent['context'], intent['method'], intent['input_hash']) != ('preparation', 'gettxout', expected):
            continue
        outcome = model.outcomes.get(seq)
        if outcome is None or before is not None and outcome['seq'] >= before:
            continue
        row, error = derive.projected(model, seq)
        if not error and row and row['confirmations'] >= 1 and row['value'] == value and p2wpkh(row['script_hex']):
            return row['script_hex']
    return None


def readiness_specs(model, gate):
    prep = gate == 'preparation'
    methods = derive.READY_METHODS[:6] if prep else (*derive.READY_METHODS, 'listlockunspent')
    specs = [(m, digest(derive.canon(method(m).template))) for m in methods]
    if not prep:
        specs.extend(('gettxout', outpoint_digest(p)) for p in model._signing_handoff(gate)['prevouts'])
    return specs


def readiness_one(model, gate, seq):
    intent = model.intents[seq]
    name = intent['method']
    value, error = derive.projected(model, seq)
    if error:
        return error
    record = model.guard.record
    if gate == 'preparation':
        r = {'tip': {'hash': record['expected_identity']['genesis_hash'], 'height': 0}}
        if name == 'getblockchaininfo':
            value['initialblockdownload'] = False
        if name == 'listwallets':
            return 'wallets' if value else None
    else:
        r = model.seals['validation_registry', gate][0]['registry']
        handoff = model._signing_handoff(gate)
        if name == 'listwallets':
            return None if value == [handoff['wallet']] else 'wallets'
        if name == 'getmempoolinfo' and value['loaded']:
            return None if value['size'] == r['mempool_size'] else 'mempool_size'
        if name == 'getwalletinfo':
            if value.pop('lastprocessedblock') != r['tip']:
                return 'wallet_tip'
            return None if value == r['wallet_flags'] else 'wallet_flags'
        if name == 'listlockunspent':
            return 'locks' if value else None
        if name == 'gettxout':
            prevout = next(p for p in handoff['prevouts'] if outpoint_digest(p) == intent['input_hash'])
            if value is None:
                return 'gettxout_present'
            checks = [('confirmations', value['confirmations'] >= 1),
                      ('value_sats', value['value'] == prevout['value_sats']),
                      ('script_hex', value['script_hex'] == prevout['script_hex'])]
            return next((k for k, ok in checks if not ok), None)
    return derive.readiness_one(name, value, r, record, gate, {})

def decision(model, intent, raw):
    if intent['kind'] == 'signing_call':
        return derive_signing_call(model, intent, raw)
    state, result = parse_rpc(raw, intent['seq'])
    detail = None
    if state == 'OK' and intent['kind'] == 'mutation':
        detail = mutation_result(intent['method'], result, model)
    if detail:
        state, result = 'INVALID', 'check_failed'
    return dict(state=state, reason=None if state == 'OK' else result, output_hash=None, check_detail=detail)


def signing_stop(intent, seq, decision):
    state = decision['state']
    if state == 'OK':
        return None
    kind = intent['kind']
    detail = decision['check_detail']
    if kind == 'signing_call' and state == 'INVALID':
        return 'SIGNING_CHECK_FAILURE', detail, seq
    if kind == 'mutation' or kind == 'signing_call' and intent['slot'] == 'preparation':
        return 'PREPARATION_FAILURE', detail or decision['reason'], seq
    return None

