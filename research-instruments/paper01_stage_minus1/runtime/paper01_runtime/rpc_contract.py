"""C2: closed method data and registry-bound named parameters."""
import base64
from dataclasses import dataclass
import json
import re
from .inventory import roles, check_wallet
from .records import Refusal, intent, address, outpoint, btc, required, registry_schema


@dataclass(frozen=True)
class Method:
    name: str
    roles: tuple
    route_kind: str
    template_json: str

    @property
    def template(self):
        return json.loads(self.template_json)


METHODS = (
    Method('getnetworkinfo', ('PREP', 'QUOTE', 'VALID', 'LIFE'), 'root', '{}'),
    Method('getblockchaininfo', ('PREP', 'QUOTE', 'VALID', 'LIFE'), 'root', '{}'),
    Method('getblockhash', ('PREP', 'QUOTE', 'VALID'), 'root', '{"height":0}'),
    Method('getblock', ('PREP', 'QUOTE', 'VALID'), 'root', '{"blockhash":"BLOCK_HASH","verbosity":2}'),
    Method('getindexinfo', ('PREP', 'QUOTE', 'VALID'), 'root', '{"index_name":"txindex"}'),
    Method('getmempoolinfo', ('PREP', 'QUOTE', 'VALID'), 'root', '{}'),
    Method('listwallets', ('PREP', 'QUOTE', 'VALID', 'LIFE'), 'root', '{}'),
    Method('createwallet', ('PREP',), 'root', '{"wallet_name":"S1","disable_private_keys":false,"blank":false,"avoid_reuse":false,"descriptors":true,"load_on_startup":false,"external_signer":false}'),
    Method('loadwallet', ('QUOTE', 'VALID'), 'root', '{"filename":"S1","load_on_startup":false}'),
    Method('unloadwallet', ('PREP', 'QUOTE', 'VALID', 'LIFE'), 'root', '{"wallet_name":"S1","load_on_startup":false}'),
    Method('getwalletinfo', ('PREP', 'QUOTE', 'VALID'), 'wallet', '{}'),
    Method('getnewaddress', ('PREP',), 'wallet', '{"label":"ISSUANCE_ID","address_type":"bech32"}'),
    Method('getaddressinfo', ('PREP', 'QUOTE', 'VALID'), 'wallet', '{"address":"REGISTERED_ADDRESS"}'),
    Method('listunspent', ('PREP', 'QUOTE', 'VALID'), 'wallet', '{"minconf":1,"maxconf":9999999,"addresses":[],"include_unsafe":false,"query_options":{}}'),
    Method('listlockunspent', ('PREP', 'QUOTE', 'VALID'), 'wallet', '{}'),
    Method('gettxout', ('PREP', 'QUOTE', 'VALID'), 'root', '{"txid":"TXID","n":0,"include_mempool":true}'),
    Method('getrawtransaction', ('PREP', 'QUOTE', 'VALID'), 'root', '{"txid":"TXID","verbosity":2,"blockhash":"BLOCK_HASH"}'),
    Method('createpsbt', ('PREP',), 'root', '{"inputs":[{"txid":"PREPARATION_COINBASE_TXID","vout":0,"sequence":4294967294}],"outputs":[{"S1_A1":"0.00010110"},{"S1_A2":"0.00003450"},{"S1_A3":"0.00003450"},{"S1_A4":"0.00003450"},{"S2_A1":"0.00010150"},{"S3_A1":"0.00014000"},{"S4_A01":"0.00002000"},{"S4_A02":"0.00002000"},{"S4_A03":"0.00002000"},{"S4_A04":"0.00002000"},{"S4_A05":"0.00002000"},{"S4_A06":"0.00002000"},{"S4_A07":"0.00002000"},{"S4_A08":"0.00002000"},{"S4_A09":"0.00002000"},{"S4_A10":"0.00002000"},{"S4_A11":"0.00002000"},{"S4_A12":"0.00002000"},{"S4_A13":"0.00002000"},{"S4_A14":"0.00002000"},{"S4_A15":"0.00002000"},{"S4_A16":"0.00002000"},{"TECHNICAL_CHANGE":"49.99922390"}],"locktime":0,"replaceable":false,"version":2}'),
    Method('walletcreatefundedpsbt', ('QUOTE',), 'wallet', '{"inputs":[],"outputs":[{"REGISTERED_RECIPIENT":"0.00010000"}],"locktime":0,"options":{"add_inputs":true,"include_unsafe":false,"minconf":1,"maxconf":9999999,"changeAddress":"REGISTERED_CHANGE","changePosition":0,"lockUnspents":false,"fee_rate":1,"subtractFeeFromOutputs":[],"max_tx_weight":400000,"replaceable":false},"bip32derivs":false,"version":2}'),
    Method('decodepsbt', ('PREP', 'QUOTE', 'VALID'), 'root', '{"psbt":"PSBT"}'),
    Method('walletprocesspsbt', ('PREP', 'VALID'), 'wallet', '{"psbt":"PSBT","sign":true,"sighashtype":"ALL","bip32derivs":false,"finalize":false}'),
    Method('finalizepsbt', ('PREP', 'VALID'), 'root', '{"psbt":"PSBT","extract":true}'),
    Method('decoderawtransaction', ('PREP', 'VALID'), 'root', '{"hexstring":"RAW_TX","iswitness":true}'),
    Method('testmempoolaccept', ('PREP', 'VALID'), 'root', '{"rawtxs":["RAW_TX"],"maxfeerate":"0.00100000"}'),
    Method('sendrawtransaction', ('PREP',), 'root', '{"hexstring":"RAW_TX","maxfeerate":"0.00100000","maxburnamount":"0.00000000"}'),
    Method('generatetoaddress', ('PREP',), 'root', '{"nblocks":101,"address":"REGISTERED_ADDRESS","maxtries":1000000}'),
    Method('stop', ('LIFE',), 'root', '{}'),
)


def method(name):
    matches = [m for m in METHODS if m.name == name]
    if len(matches) != 1:
        raise Refusal('method')
    return matches[0]


def whitelist():
    names = (('PREP', 'preparer'), ('QUOTE', 'quoter'), ('VALID', 'validator'), ('LIFE', 'lifecycle'))
    return 'rpcwhitelistdefault=1\n' + ''.join('rpcwhitelist=paper01_' + user + ':' + ','.join(m.name for m in METHODS if role in m.roles) + '\n' for role, user in names)


def exact_shape(actual, expected):
    if type(actual) is not type(expected):
        raise Refusal('type')
    if type(expected) is dict:
        if set(actual) != set(expected):
            raise Refusal('shape')
        for key in expected:
            exact_shape(actual[key], expected[key])
    elif type(expected) is list:
        if len(actual) != len(expected):
            raise Refusal('shape')
        for a, b in zip(actual, expected):
            exact_shape(a, b)
    elif actual != expected:
        raise Refusal('literal')


def shape(value, kind):
    if type(value) is not str:
        raise Refusal(kind)
    if kind == 'PSBT':
        try:
            valid = base64.b64decode(value, validate=True).startswith(b'psbt\xff')
        except ValueError as error:
            raise Refusal(kind) from error
    else:
        valid = bool(re.fullmatch(r'(?:[0-9a-f]{2})+', value))
    if not valid:
        raise Refusal(kind)
    return value


def funding_params(registry, intent_id, mode, submitted_set=()):
    registry_schema(registry)
    wanted = intent(registry, intent_id)
    if mode not in ('automatic', 'exact'):
        raise Refusal('mode')
    params = method('walletcreatefundedpsbt').template
    params['outputs'] = [{required(wanted, 'recipient_address'): btc(required(wanted, 'amount_sats'))}]
    params['options']['changeAddress'] = required(wanted, 'change_address')
    params['options']['changePosition'] = required(wanted, 'change_position')
    params['options']['add_inputs'] = mode == 'automatic'
    selected = tuple(outpoint(p) for p in submitted_set)
    if selected != tuple(sorted(set(selected))) or (mode == 'automatic' and selected) or (mode == 'exact' and not selected):
        raise Refusal('submitted_set')
    if any(p not in {outpoint(c) for c in required(registry.record, 'outpoints')} for p in selected):
        raise Refusal('registered_outpoint')
    params['inputs'] = [{'txid': t, 'vout': v, 'sequence': 4294967294} for t, v in selected]
    return params


def params_for(name, registry, context, wallet=None, proposal_ref=None, slots=None, intent_id=None, mode='automatic', submitted_set=()):
    registry_schema(registry)
    slots = {} if slots is None else slots
    m, r = method(name), registry.record
    for coin in required(r, 'outpoints'):
        outpoint(coin)
    if name == 'walletcreatefundedpsbt':
        if slots:
            raise Refusal('slot')
        return funding_params(registry, intent_id, mode, submitted_set)
    p = m.template
    consumed = set()
    def slot(key, allowed):
        consumed.add(key)
        if key not in slots or not any(type(slots[key]) is type(v) and slots[key] == v for v in allowed):
            raise Refusal('slot_' + key)
        return slots[key]
    if name in ('createwallet', 'loadwallet', 'unloadwallet'):
        from .inventory import wallets
        key = 'filename' if name == 'loadwallet' else 'wallet_name'
        p[key] = slot(key, wallets(context, proposal_ref))
    if name == 'getblockhash':
        p['height'] = slot('height', (0, required(required(r, 'tip'), 'height')) + tuple(required(h, 'height') for h in required(r, 'history')))
    if name == 'getblock':
        p['blockhash'] = slot('blockhash', (required(required(r, 'tip'), 'hash'),) + tuple(required(h, 'blockhash') for h in required(r, 'history') if 'blockhash' in h))
    if name == 'getrawtransaction':
        history = required(r, 'history')
        p['txid'] = slot('txid', tuple(required(h, 'txid') for h in history))
        p['blockhash'] = slot('blockhash', tuple(required(h, 'blockhash') for h in history if required(h, 'txid') == p['txid']))
    if name == 'gettxout':
        p['txid'] = slot('txid', tuple(required(h, 'txid') for h in required(r, 'history')) + tuple(required(c, 'txid') for c in required(r, 'outpoints')))
        if name == 'gettxout':
            p['n'] = slot('n', tuple(required(c, 'vout') for c in required(r, 'outpoints') if required(c, 'txid') == p['txid']))
    if name == 'getnewaddress':
        p['label'] = slot('label', tuple(required(a, 'issuance_id') for a in required(r, 'addresses') if 'issuance_id' in a))
    if name in ('getaddressinfo', 'generatetoaddress'):
        p['address'] = slot('address', tuple(required(a, 'address') for a in required(r, 'addresses') if required(a, 'owner') == wallet and (name != 'generatetoaddress' or required(a, 'purpose') == 'technical')))
    if name == 'generatetoaddress':
        p['nblocks'] = slot('nblocks', tuple(required(r, 'mining_counts')))
    if 'psbt' in p:
        consumed.add('psbt')
        p['psbt'] = shape(slots.get('psbt'), 'PSBT')
    if 'hexstring' in p or 'rawtxs' in p:
        consumed.add('rawtx')
        value = shape(slots.get('rawtx'), 'RAW_TX')
        if 'hexstring' in p:
            p['hexstring'] = value
        else:
            p['rawtxs'] = [value]
    if name == 'createpsbt':
        coinbases = [c for c in required(r, 'outpoints') if required(c, 'coinbase') and required(c, 'vout') == 0]
        if len(coinbases) != 1:
            raise Refusal('preparation_coinbase')
        p['inputs'][0]['txid'] = coinbases[0]['txid']
        issued = {required(a, 'issuance_id'): required(a, 'address') for a in required(r, 'addresses') if 'issuance_id' in a}
        p['outputs'] = [{required(issued, k): v for k, v in o.items()} for o in p['outputs']]
    if set(slots) != consumed:
        raise Refusal('slot')
    return p


def validate_call(context, role, route, name, params, registry, wallet=None, proposal_ref=None, **binding):
    m = method(name)
    if required(registry.record, 'context') != context:
        raise Refusal('registry_context')
    if role not in roles(context) or role not in m.roles:
        raise Refusal('role')
    if m.route_kind == 'wallet':
        check_wallet(context, wallet, proposal_ref)
        expected_route = '/wallet/' + wallet
    else:
        expected_route = '/'
    if route != expected_route:
        raise Refusal('route')
    expected = params_for(name, registry, context, wallet, proposal_ref, **binding)
    exact_shape(params, expected)
    return params


@dataclass(frozen=True)
class SlotSpec:
    path: tuple
    type_name: str
    source: str


def slot_specs(name, exact=False):
    """Closed slot provenance; '*' is the index in a canonical exact set."""
    method(name)
    rows = {
        'createwallet': ((('wallet_name',), 'str', 'context.wallets'),),
        'loadwallet': ((('filename',), 'str', 'context.wallets'),),
        'unloadwallet': ((('wallet_name',), 'str', 'context.wallets'),),
        'getblockhash': ((('height',), 'int', 'registry.history.height'),),
        'getblock': ((('blockhash',), 'str', 'registry.chain'),),
        'getnewaddress': ((('label',), 'str', 'registry.addresses.issuance_id'),),
        'getaddressinfo': ((('address',), 'str', 'registry.addresses'),),
        'gettxout': ((('txid',), 'str', 'registry.outpoints'), (('n',), 'int', 'registry.outpoints.vout')),
        'getrawtransaction': ((('txid',), 'str', 'registry.history'), (('blockhash',), 'str', 'registry.history.blockhash')),
        'walletcreatefundedpsbt': ((('outputs', 0, '*'), 'eight_decimal_str', 'registry.intent.recipient'), (('options', 'changeAddress'), 'str', 'registry.intent.change'), (('options', 'changePosition'), 'int', 'registry.intent.position')),
        'generatetoaddress': ((('nblocks',), 'int', 'registry.mining_counts'), (('address',), 'str', 'registry.technical_target'))}
    result = tuple(SlotSpec(*row) for row in rows.get(name, ()))
    if 'psbt' in method(name).template:
        result += (SlotSpec(('psbt',), 'str', 'PSBT_shape'),)
    if 'hexstring' in method(name).template:
        result += (SlotSpec(('hexstring',), 'str', 'RAW_TX_shape'),)
    if name == 'testmempoolaccept':
        result += (SlotSpec(('rawtxs', 0), 'str', 'RAW_TX_shape'),)
    if name == 'createpsbt':
        result += (SlotSpec(('inputs', 0, 'txid'), 'str', 'registry.preparation_coinbase'),)
        result += tuple(SlotSpec(('outputs', j, next(iter(o))), 'address_key', 'registry.addresses.issuance_id') for j, o in enumerate(method(name).template['outputs']))
    if name == 'walletcreatefundedpsbt' and exact:
        result += (SlotSpec(('inputs', '*', 'txid'), 'str', 'registry.outpoints'), SlotSpec(('inputs', '*', 'vout'), 'int', 'registry.outpoints'))
    return result
