"""Pure, retained-byte derivations. Mock observations do not establish P-FROZEN."""
import json
from paper01_runtime.records import Registry, Refusal
from paper01_runtime.envelope import parse_response, classify_funding, amount_sats, IntegerToken
from paper01_runtime.rpc_contract import params_for, funding_params
from paper01_runtime.psbt import normalize, compare_d_exact
from paper01_runtime.funded import Request, validate_funded
from paper01_runtime.eligibility import validate
from .common import (Refused, enc, decode, digest, integer, is_hash, snapshot,
                     OBSERVED_TAG, ATTESTATION_TAG, RECORD_TAG)

OBS_METHODS = ('listunspent', 'listlockunspent', 'getwalletinfo', 'getblockchaininfo', 'getmempoolinfo')
READY_METHODS = ('getnetworkinfo', 'getblockchaininfo', 'getblockhash', 'getindexinfo', 'getmempoolinfo', 'listwallets', 'getwalletinfo')
ATT_FIELDS = ('context', 'generation', 'executable_sha256', 'pid', 'pid_start_ticks', 'pid_ns_inode',
    'net_ns_inode', 'endpoint', 'socket_owner_uid', 'datadir_lock_inode', 'settings_sha256', 'startup_ns', 'client_count')


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')


def read_state(raw, seq):
    if raw is None:
        return 'UNRESOLVED', 'transport_unknown'
    try:
        obj = parse_response(raw, seq)
    except Refusal:
        return 'UNRESOLVED', 'transport_unknown'
    if obj.get('error') is not None:
        return 'ERROR', 'rpc_error'
    return 'OK', None


def scalar(value, kind):
    if kind is int:
        if type(value) is not IntegerToken or value.as_tuple().exponent != 0:
            raise Refused('PROJECTION')
        return int(value)
    if type(value) is not kind:
        raise Refused('PROJECTION')
    return value


def fields(obj, spec):
    if type(obj) is not dict or any(k not in obj for k in spec):
        raise Refused('PROJECTION')
    return {k: scalar(obj[k], t) for k, t in spec.items()}


def projection(method, raw, seq):
    parsed = parse_response(raw, seq)
    if 'result' not in parsed:
        raise Refused('PROJECTION')
    obj = parsed['result']
    simple = {
        'getnetworkinfo': {'version': int, 'networkactive': bool, 'connections': int},
        'getblockchaininfo': {'chain': str, 'blocks': int, 'headers': int, 'bestblockhash': str, 'initialblockdownload': bool},
        'getmempoolinfo': {'loaded': bool, 'size': int},
        'getaddressinfo': {'address': str, 'scriptPubKey': str, 'ismine': bool, 'solvable': bool, 'iswatchonly': bool},
        'getrawtransaction': {'txid': str, 'blockhash': str, 'confirmations': int}}
    if method in simple:
        return fields(obj, simple[method])
    if method == 'getblockhash':
        return scalar(obj, str)
    if method == 'listwallets':
        return sorted(scalar(v, str) for v in scalar(obj, list))
    if method == 'getindexinfo':
        return {'txindex': fields(scalar(obj, dict).get('txindex'), {'synced': bool, 'best_block_height': int})}
    if method == 'getwalletinfo':
        value = fields(obj, {'descriptors': bool, 'private_keys_enabled': bool, 'avoid_reuse': bool, 'external_signer': bool})
        value['lastprocessedblock'] = fields(obj.get('lastprocessedblock'), {'hash': str, 'height': int})
        return value
    if method == 'listlockunspent':
        return sorted([v['txid'], v['vout']] for v in (fields(v, {'txid': str, 'vout': int}) for v in scalar(obj, list)))
    if method == 'listunspent':
        rows = []
        for v in scalar(obj, list):
            row = fields(v, {'txid': str, 'vout': int, 'scriptPubKey': str, 'confirmations': int, 'safe': bool, 'solvable': bool})
            if 'amount' not in v:
                raise Refused('PROJECTION')
            row['amount'] = amount_sats(v['amount'])
            rows.append(row)
        return sorted(rows, key=lambda v: (v['txid'], v['vout']))
    if method == 'gettxout':
        if obj is None:
            return None
        v = fields(obj, {'confirmations': int})
        if 'value' not in obj:
            raise Refused('PROJECTION')
        v['value'] = amount_sats(obj['value'])
        v['script_hex'] = fields(obj.get('scriptPubKey'), {'hex': str})['hex']
        return v
    raise Refused('PROJECTION')


def registry(model, context):
    return Registry.from_dict(model.seals[('context_registry', context)][0]['registry'])


def owned(r, context):
    return [a for a in r['addresses'] if a['owner'] == context.split('-')[0]]


def observation_specs(r, context):
    return [(m, {}) for m in OBS_METHODS] + [('getaddressinfo', {'address': a['address']}) for a in owned(r, context)]


def readiness_specs(r):
    return [(m, {'height': 0} if m == 'getblockhash' else {}) for m in READY_METHODS] + [
        ('getrawtransaction', {'txid': h['txid'], 'blockhash': h['blockhash']}) for h in r['history']]


def params_digest(r, context, method, slots):
    return digest(canon(params_for(method, Registry.from_dict(r), context, context.split('-')[0], slots=slots)))


def predicted(r, context):
    return dict(utxos=sorted([dict(txid=c['txid'], vout=c['vout'], amount=c['value_sats'],
        scriptPubKey=c['script_hex'], confirmations=c['confirmations'], safe=c['safe'], solvable=c['solvable'])
        for c in r['outpoints'] if not c['locked']], key=lambda v: (v['txid'], v['vout'])),
        locks=sorted([c['txid'], c['vout']] for c in r['outpoints'] if c['locked']),
        wallet=dict(r['wallet_flags'], lastprocessedblock=r['tip']),
        tip=dict(chain='regtest', blocks=r['tip']['height'], headers=r['tip']['height'], bestblockhash=r['tip']['hash'], initialblockdownload=False),
        mempool=dict(loaded=True, size=r['mempool_size']),
        addresses=[dict(address=a['address'], scriptPubKey=a['script_hex'], ismine=True, solvable=True, iswatchonly=False) for a in owned(r, context)])


def projected(model, seq):
    b = model.outcomes[seq]
    if b['state'] != 'OK':
        return None, 'read_not_ok'
    try:
        return projection(model.intents[seq]['method'], model.raw_responses.get(seq), seq), None
    except (Refused, Refusal):
        return None, 'read_projection'


def observation(model, context, reads):
    values = []
    for seq in reads:
        value, error = projected(model, seq)
        if error:
            return 'incomplete', error, None, None
        values.append(value)
    result = dict(zip(('utxos', 'locks', 'wallet', 'tip', 'mempool'), values[:5]))
    result['addresses'] = values[5:]
    prediction = predicted(registry(model, context).record, context)
    detail = next((k for k in ('utxos', 'locks', 'wallet', 'tip', 'mempool', 'addresses') if result[k] != prediction[k]), None)
    return ('match' if detail is None else 'mismatch'), detail, digest(enc(OBSERVED_TAG, result)), result


def readiness_one(method, value, r, record, context, slots):
    tip = r['tip']
    checks = {
        'getnetworkinfo': [('network_version', value.get('version') == 300300), ('network_active', value.get('networkactive') is False), ('network_connections', value.get('connections') == 0)],
        'getblockchaininfo': [('chain', value.get('chain') == 'regtest'), ('headers_blocks', value.get('headers') == value.get('blocks')), ('ibd', value.get('initialblockdownload') is False), ('tip_hash', value.get('bestblockhash') == tip['hash']), ('tip_height', value.get('blocks') == tip['height'])],
        'getmempoolinfo': [('mempool_loaded', value.get('loaded') is True), ('mempool_size', value.get('size') == 0)],
    } if type(value) is dict else {}
    if method == 'getblockhash':
        return None if value == record['expected_identity']['genesis_hash'] else 'genesis'
    if method == 'listwallets':
        return None if value == [context.split('-')[0]] else 'wallets'
    if method == 'getindexinfo':
        checks[method] = [('txindex_synced', value['txindex']['synced'] is True), ('txindex_height', value['txindex']['best_block_height'] == tip['height'])]
    if method == 'getwalletinfo':
        checks[method] = [('wallet_tip', value['lastprocessedblock'] == tip)]
    if method == 'getrawtransaction':
        h = next(h for h in r['history'] if h['txid'] == slots['txid'])
        checks[method] = [('history_txid', value['txid'] == h['txid']), ('history_blockhash', value['blockhash'] == h['blockhash']), ('history_confirmations', value['confirmations'] == tip['height'] - h['height'] + 1)]
    return next((name for name, ok in checks[method] if not ok), None)


def readiness(model, context, reads, record):
    r = registry(model, context).record
    for seq, (method, slots) in zip(reads, readiness_specs(r)):
        value, error = projected(model, seq)
        detail = error or readiness_one(method, value, r, record, context, slots)
        if detail:
            return detail, seq
    return None, None


def attestation(raw):
    if type(raw) is not bytes or len(raw) > 65536:
        raise Refused('ATTESTATION_FORM')
    try:
        obj = decode(ATTESTATION_TAG, raw)
    except Refused as error:
        raise Refused('ATTESTATION_FORM') from error
    if type(obj) is not dict:
        raise Refused('ATTESTATION_FORM')
    return obj


def settings_digest(r):
    return digest(enc(ATTESTATION_TAG, r['effective_settings']))


def attestation_detail(raw, context, generation, record, r, restored=None):
    obj = attestation(raw)
    if restored is not None:
        old = attestation(restored)
        return next((k for k in ATT_FIELDS if (k in obj) != (k in old) or type(obj.get(k)) is not type(old.get(k)) or obj.get(k) != old.get(k)), 'unknown_field' if obj != old else None)
    expected = {'context': context, 'generation': generation, 'executable_sha256': record['expected_identity']['executable_digest'],
        'endpoint': record['expected_identity']['endpoint'], 'settings_sha256': settings_digest(r), 'client_count': 1}
    for k in ATT_FIELDS:
        v = obj.get(k)
        if k in ('context', 'endpoint'):
            ok = type(v) is str and v == expected[k]
        elif k in ('executable_sha256', 'settings_sha256'):
            ok = is_hash(v) and v == expected[k]
        else:
            ok = integer(v, 1 if k in ('pid', 'pid_ns_inode', 'net_ns_inode', 'datadir_lock_inode') else 0)
            if k in ('generation', 'client_count'):
                ok = ok and v == expected[k]
            if k == 'startup_ns':
                ok = ok and v <= 120000000000
        if not ok:
            return k
    return 'unknown_field' if set(obj) - set(ATT_FIELDS) else None


def submitted(r, template):
    names = template['submitted_set']
    return sorted([c for c in r['outpoints'] if c['logical'] in names], key=lambda c: (c['txid'], c['vout'])) if template['mode'] == 'exact' else []


def funding_request(model, intent):
    r = registry(model, intent['context'])
    t = intent['template']
    params = funding_params(r, t['intent'], t['mode'], submitted(r.record, t))
    return r, Request(t['intent'], t['mode'], params)


def decision_stop(check):
    if check in ('input_count', 'input_set'):
        return 'INPUT_CHANGE'
    if check in ('negative_excess', 'unknown_surplus'):
        return 'UNEXPLAINED_SURPLUS'
    return 'OUTPUT_MISMATCH'


def funding(model, intent, raw, original_count=None):
    result = dict(state='UNRESOLVED', reason='transport_unknown', output_hash=None, selected_set=None, check=None, stop=None,
                  proposal=None, funded=None)
    if raw is None:
        return result
    envelope = classify_funding(raw, intent['seq'])
    if envelope.status != 'PROPOSAL':
        if envelope.status == 'FAILURE':
            result.update(state='FAILURE', reason='rpc_error')
        return result
    try:
        normalized = normalize(envelope.psbt)
    except Refusal:
        result.update(state='INVALID', reason='proposal_invalid', check='normalize_refused', stop=decision_stop('normalize_refused'))
        return result
    r, request = funding_request(model, intent)
    tx = normalized.parsed.tx
    count = len(tx.inputs) if original_count is None else original_count
    checked = validate_funded(request, r, count, normalized, envelope.fee_sats, envelope.changepos)
    coins = {(c['txid'], c['vout']): c for c in r.record['outpoints']}
    result['proposal'] = dict(normalized_psbt_sha256=normalized.normalized_psbt_sha256,
        normalized_unsigned_tx_sha256=normalized.normalized_unsigned_tx_sha256, old_to_new=list(normalized.old_to_new),
        inputs=[[i.txid, i.vout, coins.get((i.txid, i.vout), {}).get('value_sats'), coins.get((i.txid, i.vout), {}).get('script_hex')] for i in tx.inputs],
        outputs=[[o.script_hex, o.value_sats] for o in tx.outputs], fee_sats=envelope.fee_sats, changepos=envelope.changepos)
    if not checked.passed:
        result.update(state='INVALID', reason='proposal_invalid', check=checked.check, stop=decision_stop(checked.check))
        return result
    excess = checked.fee_sats - checked.modeled_vsize
    result.update(state='PROPOSAL', reason=None, output_hash=normalized.normalized_psbt_sha256,
        selected_set=sorted(coins[(i.txid, i.vout)]['logical'] for i in tx.inputs) if request.mode == 'automatic' else None,
        funded=dict(fee_sats=checked.fee_sats, modeled_vsize=checked.modeled_vsize, excess_over_modeled_sats=excess,
            excess_cause='none' if excess == 0 else 'declared_surplus_to_fee', maximum_signed_transaction_weight=checked.maximum_signed_transaction_weight,
            selection_model_input_vbytes=checked.selection_model_input_vbytes, selection_model_noninput_vbytes=checked.selection_model_noninput_vbytes,
            selection_model_with_change_vbytes=checked.selection_model_with_change_vbytes, change_sats=checked.change_sats,
            change_destination='used' if checked.change_used else 'registered_unused'))
    return result


def eligibility(model, context, template, observation_seq, reads):
    r = registry(model, context)
    observation_body = model.observations[observation_seq]
    address_rows = observation(model, context, observation_body['reads'])[3]['addresses']
    rows = []
    for coin, seq in zip(submitted(r.record, template), reads):
        value, error = projected(model, seq)
        if error:
            return 'UNRESOLVED_VALIDATION', 'observation_read_failed'
        address = next((a for a in address_rows if a['scriptPubKey'] == coin['script_hex']), {})
        rows.append(dict(txid=coin['txid'], vout=coin['vout'], gettxout_present=value is not None,
            value_sats=value['value'] if value is not None else None, script_hex=value['script_hex'] if value is not None else None,
            ismine=address.get('ismine', False), solvable=address.get('solvable', False)))
    coins = submitted(r.record, template)
    result = validate(r, context.split('-')[0], coins, coins, rows)
    return ('INELIGIBLE' if result.status == 'REFUSED' else result.status), result.check or None


def comparison(d_raw, d_seq, exact_raw, exact_seq, exact_state):
    differing = None
    if d_raw is not None and exact_raw is not None:
        d, x = classify_funding(d_raw, d_seq), classify_funding(exact_raw, exact_seq)
        if d.status == x.status == 'PROPOSAL':
            try:
                differing = [list(v) for v in compare_d_exact(normalize(d.psbt), normalize(x.psbt), d.fee_sats, x.fee_sats, d.changepos, x.changepos)]
            except Refusal:
                differing = None
    if exact_state != 'PROPOSAL':
        return 'no_parity_evidence', differing
    if not differing:
        return 'parity', differing
    return ('metadata_only' if all(row[1] == 'metadata' for row in differing) else 'structural'), differing


def comparison_for(model, body):
    key = body.get('key')
    if body['type'] == 'OUTCOME':
        intent = model.intents[body['attempt']]
        key = intent['key']
        source = intent['d_outcome_seq']
    else:
        automatic = dict(key, mode='automatic', submitted_set=None)
        row = model.keys.get(enc('paper01_o9_journal_v1', automatic))
        source = model.outcomes.get(row[1], {}).get('seq') if row and not row[2] else None
    if type(key) is not dict or key.get('submitted_set') != 'X_D' or source is None:
        return None
    d = next((o for o in model.outcomes.values() if o['seq'] == source and o['state'] == 'PROPOSAL'), None)
    if d is None:
        return None
    exact = next((o for o in model.outcomes.values() if o['seq'] == body['ref']), None) if body['type'] == 'TERMINAL' else body
    x_seq = exact['attempt'] if exact is not None else -1
    state = exact['state'] if exact is not None else model.terminals[body['ref']]['state']
    status, differing = comparison(model.raw_responses.get(d['attempt']), d['attempt'], model.raw_responses.get(x_seq), x_seq, state)
    return [source, exact['seq'] if exact is not None else body['ref'], status, differing]


def record(model, key):
    ident = enc('paper01_o9_journal_v1', key)
    row = model.keys[ident]
    terminal = row[2]
    b = model.terminals[row[1]] if terminal else model.outcomes[row[1]]
    intent = None if terminal else model.intents[row[1]]
    context = key['state'] + '-' + key['setting']
    r = registry(model, context).record
    generation = model.restored[context]
    att = attestation(model.gate_payloads[generation['seq']])
    decision = None if terminal else funding(model, intent, model.raw_responses.get(intent['seq']))
    elig = None
    before = None
    if not terminal:
        before = max((s for s, o in model.observations.items() if o['context'] == context and s < intent['seq']), default=None)
        if key['mode'] == 'exact':
            elig = max((s for s, e in model.eligibilities.items() if e['key'] == intent['key'] and e['observation'] == before and s < intent['seq']), default=None)
    elif b['state'] in ('INELIGIBLE', 'UNRESOLVED_VALIDATION'):
        elig = b['ref']
        before = model.eligibilities[elig]['observation']
    result = dict(key=key, triple=b['triple'] if terminal else intent['triple'], bound_set=b['bound_set'] if terminal else intent['bound_set'],
        disposition='terminal' if terminal else 'outcome', ref=b['seq'], state=b['state'], reason=b['reason'],
        attempt=None if terminal else intent['seq'], counter=None if terminal else intent['counter'],
        request_params_sha256=None if terminal else intent['input_hash'],
        response=None if terminal or b['size'] is None else dict(size=b['size'], sha256=b['sha256'], stored=b['name'] is not None),
        decision=None if terminal else dict(check=decision['check'], stop=decision['stop']),
        proposal=None if terminal else decision['proposal'], funded=None if terminal else decision['funded'],
        selected_set=None if terminal else b['selected_set'], observation_before=before, eligibility=elig,
        alias_of=b['ref'] if terminal and b['state'] == 'ALIASED' else None,
        settings=dict(registry_settings_sha256=settings_digest(r), attestation_settings_sha256=att['settings_sha256']), final_measured='not_signed')
    return enc(RECORD_TAG, result)
