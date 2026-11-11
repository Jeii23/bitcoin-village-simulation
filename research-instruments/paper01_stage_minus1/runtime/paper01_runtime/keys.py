"""C4: domain-separated keys derived only from closed registry/catalogue data."""
import json
from hashlib import sha256
from .records import Refusal, address, intent, outpoint, required, registry_schema
from .catalogue import check_identity

NAMESPACE = 'paper01_o9_prototype_v1'
DOMAINS = ('paper01_o9_state_v1', 'paper01_o9_selection_v1', 'paper01_o9_construction_v1')
CORE_IDENTITY = (300300, '49faec4f87f5cd19c88db01a82e5c68b087c8227', '30d4fa871a5447be1f57f195c3fd021c6fa44f920693aa4650e61769326edca8')
SETTING_FIELDS = ('consolidation', 'long_term', 'discard', 'dust', 'mempool_minimum', 'relay', 'avoid_reuse', 'avoid_partial_spends', 'ancestor_count', 'ancestor_size', 'descendant_count', 'descendant_size')


def canonical(tag, obj):
    if tag not in DOMAINS:
        raise Refusal('domain')
    return tag.encode('ascii') + b'\x00' + json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')


def digest(tag, obj):
    return sha256(canonical(tag, obj)).hexdigest()


def closed(record, fields, optional=()):
    if type(record) is not dict or (not set(fields) <= set(record) or set(record) - set(fields) - set(optional)):
        raise Refusal('key_schema')


def state_record(registry):
    registry_schema(registry)
    r = registry.record
    closed(r, ('context', 'tip', 'history', 'addresses', 'outpoints', 'intents', 'wallet_flags', 'mempool_size', 'effective_settings'), ('mining_counts',))
    if type(r['mempool_size']) is not int or r['mempool_size'] != 0:
        raise Refusal('mempool_size')
    closed(r['tip'], ('hash', 'height'))
    for h in r['history']:
        closed(h, ('height', 'position', 'txid'), ('blockhash',))
    for c in r['outpoints']:
        closed(c, ('logical', 'txid', 'vout', 'value_sats', 'script_hex', 'confirmations', 'coinbase', 'origin_height', 'locked', 'reserved', 'safe', 'solvable'))
    for a in r['addresses']:
        closed(a, ('address', 'script_hex', 'owner', 'purpose'), ('issuance_id',))
        if a['purpose'] not in ('technical', 'state_receipt', 'recipient', 'change') or a['owner'] not in ('technical', 'S1', 'S2', 'S3', 'S4', 'external'):
            raise Refusal('address_schema')
    for i in r['intents']:
        closed(i, ('intent_id', 'recipient_address', 'amount_sats', 'change_address', 'change_position'))
    closed(r['wallet_flags'], ('descriptors', 'private_keys_enabled', 'avoid_reuse', 'external_signer'))
    closed(r['effective_settings'], SETTING_FIELDS)
    for name, value in r['effective_settings'].items():
        if type(value) is not (bool if name in ('avoid_reuse', 'avoid_partial_spends') else int):
            raise Refusal('setting_type')
    coins = [{k: v for k, v in c.items() if k not in ('logical', 'origin_height')} for c in sorted(r['outpoints'], key=outpoint)]
    return {'tip': r['tip'], 'history': [{k: h[k] for k in ('height', 'position', 'txid')} for h in r['history']], 'outpoints': coins,
            'addresses': [{k: a[k] for k in ('address', 'script_hex', 'owner', 'purpose')} for a in sorted(r['addresses'], key=lambda a: a['script_hex'])], 'wallet_flags': r['wallet_flags']}


def selection_record(registry, template):
    check_identity(template)
    if required(registry.record, 'context') != template.context:
        raise Refusal('catalogue')
    state = state_record(registry)
    wanted = intent(registry, template.intent)
    return {'state_digest': digest(DOMAINS[0], state), 'intent_id': template.intent,
            'recipient_script': address(registry, wanted['recipient_address'])['script_hex'],
            'amount_sats': wanted['amount_sats'], 'change_script': address(registry, wanted['change_address'])['script_hex'],
            'change_position': wanted['change_position'], 'core_identity': CORE_IDENTITY,
            'effective_settings': registry.record['effective_settings'],
            'controls': {'requested_rate': 1, 'include_unsafe': False, 'minconf': 1, 'maxconf': 9999999,
                         'max_tx_weight': 400000, 'subtractFeeFromOutputs': [], 'lockUnspents': False,
                         'replaceable': False, 'locktime': 0, 'version': 2, 'sequence': 4294967294, 'bip32derivs': False}}


def selection_key(registry, template):
    return digest(DOMAINS[1], selection_record(registry, template))


def construction_record(registry, template, submitted_set=None):
    selection = selection_key(registry, template)
    if template.mode == 'automatic':
        derived = ()
    else:
        if template.submitted_set == 'X_D':
            raise Refusal('unbound_x_d')
        coins = {required(c, 'logical'): outpoint(c) for c in required(registry.record, 'outpoints')}
        if any(name not in coins for name in template.submitted_set):
            raise Refusal('catalogue')
        derived = tuple(sorted(coins[name] for name in template.submitted_set))
    if submitted_set is not None:
        submitted = tuple(sorted(outpoint(p) for p in submitted_set))
        if submitted != derived:
            raise Refusal('submitted_set')
    return {'selection_key': selection, 'mode': template.mode, 'submitted_set': derived}


def construction_key(registry, template, submitted_set=None):
    return digest(DOMAINS[2], construction_record(registry, template, submitted_set))


def lookup(kind, key, namespace=NAMESPACE):
    if namespace != NAMESPACE or kind not in ('selection', 'construction'):
        raise Refusal('lookup')
    return namespace, kind, key
