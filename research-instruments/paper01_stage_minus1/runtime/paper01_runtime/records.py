"""Call-local records and exact elementary values."""
from dataclasses import dataclass
import json
import re


class Refusal(ValueError):
    def __init__(self, check):
        self.check = check
        super().__init__(check)


@dataclass(frozen=True)
class Registry:
    """Owned snapshot of a supplied registry; never mutated by any rule."""
    record: dict

    @classmethod
    def from_dict(cls, record):
        return cls(json.loads(json.dumps(record, allow_nan=False)))


def required(record, name):
    if type(record) is not dict or name not in record:
        raise Refusal('registry_' + name)
    return record[name]


def outpoint(record):
    txid, vout = required(record, 'txid'), required(record, 'vout')
    if type(txid) is not str or re.fullmatch(r'[0-9a-f]{64}', txid) is None:
        raise Refusal('outpoint_txid')
    if type(vout) is not int or not 0 <= vout <= 4294967295:
        raise Refusal('outpoint_vout')
    return txid, vout


def sats(text):
    if type(text) is not str or not re.fullmatch(r'(0|[1-9][0-9]*)\.[0-9]{8}', text):
        raise Refusal('amount')
    whole, fraction = text.split('.')
    if len(whole) > 8 or (len(whole) == 8 and whole > '21000000') or (whole == '21000000' and fraction != '00000000'):
        raise Refusal('amount')
    return int(whole) * 100000000 + int(fraction)


def btc(value):
    if type(value) is not int or not 0 <= value <= 2100000000000000:
        raise Refusal('amount')
    return f'{value // 100000000}.{value % 100000000:08d}'


def intent(registry, identity):
    found = [i for i in required(registry.record, 'intents') if required(i, 'intent_id') == identity]
    if len(found) != 1:
        raise Refusal('intent')
    return found[0]


def address(registry, value):
    found = [a for a in required(registry.record, 'addresses') if required(a, 'address') == value]
    if len(found) != 1:
        raise Refusal('address')
    return found[0]


def registry_schema(registry):
    """Reject excluded fields; individual rules require their needed fields."""
    r = registry.record
    schemas = (('tip', ('hash', 'height')),
               ('history', ('height', 'position', 'txid', 'blockhash')),
               ('addresses', ('address', 'script_hex', 'owner', 'purpose', 'issuance_id')),
               ('outpoints', ('logical', 'txid', 'vout', 'value_sats', 'script_hex', 'confirmations', 'coinbase', 'origin_height', 'locked', 'reserved', 'safe', 'solvable')),
               ('intents', ('intent_id', 'recipient_address', 'amount_sats', 'change_address', 'change_position')),
               ('wallet_flags', ('descriptors', 'private_keys_enabled', 'avoid_reuse', 'external_signer')),
               ('effective_settings', ('consolidation', 'long_term', 'discard', 'dust', 'mempool_minimum', 'relay', 'avoid_reuse', 'avoid_partial_spends', 'ancestor_count', 'ancestor_size', 'descendant_count', 'descendant_size')))
    if type(r) is not dict or set(r) - {'context', 'tip', 'history', 'addresses', 'outpoints', 'intents', 'wallet_flags', 'mempool_size', 'effective_settings', 'mining_counts'}:
        raise Refusal('registry_schema')
    for name, fields in schemas:
        if name in r:
            records = r[name] if name in ('history', 'addresses', 'outpoints', 'intents') else (r[name],)
            for record in records:
                if type(record) is not dict or set(record) - set(fields):
                    raise Refusal('registry_schema')
    for coin in r.get('outpoints', ()):
        outpoint(coin)
    for history in r.get('history', ()):
        outpoint({'txid': required(history, 'txid'), 'vout': 0})
