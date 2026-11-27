"""C3: closed seal payloads and R1a registry validation."""
from paper01_runtime import psbt
from paper01_runtime.records import Registry, Refusal, registry_schema
from paper01_runtime.inventory import QUOTE_CONTEXTS
from .common import Refused, closed, integer, is_hash, snapshot

SLOT_REFS = (
    {'kind': 'preparation'},
    {'context': 'S1-c1', 'intent': 'I1', 'mode': 'automatic'},
    {'context': 'S3-c10', 'intent': 'I3-at', 'mode': 'automatic'},
    {'context': 'S4-c1', 'intent': 'I4', 'mode': 'exact',
     'set': ['u%02d' % i for i in range(1, 17)]},
)
from paper01_runtime.catalogue import slot_for
SLOTS = tuple(slot_for(ref).name for ref in SLOT_REFS)


PREP_OUTPUT_SATS = (10110, 3450, 3450, 3450, 10150, 14000) + (2000,) * 16 + (4999922390,)


def p2wpkh(script):
    return (type(script) is str and len(script) == 44 and script.startswith('0014')
            and all(c in '0123456789abcdef' for c in script))


def preparation_manifest(key, content, result):
    closed(content, ('coinbase_txid', 'coinbase_vout', 'coinbase_value_sats',
        'expected_fee_sats', 'output_scripts', 'createpsbt_attempt',
        'normalized_psbt_b64', 'normalized_psbt_sha256'), 'SEAL_FORM')
    scripts = content['output_scripts']
    txid = content['coinbase_txid']
    if (key != 'preparation' or not is_hash(txid) or
        not integer(content['coinbase_vout']) or content['coinbase_vout'] != 0 or
        not integer(content['coinbase_value_sats']) or content['coinbase_value_sats'] != 5000000000 or
        not integer(content['expected_fee_sats']) or content['expected_fee_sats'] != 1000 or
        type(scripts) is not list or len(scripts) != 23 or
        not all(p2wpkh(script) for script in scripts) or len(set(scripts)) != 23):
        raise Refused('SEAL_FORM')
    try:
        normalized = psbt.normalize(result)
    except Refusal as error:
        raise Refused('SEAL_FORM') from error
    tx = psbt.Transaction(2, (psbt.Input(txid, 0, 4294967294),),
                         tuple(psbt.Output(v, s) for v, s in zip(PREP_OUTPUT_SATS, scripts)), 0)
    if (normalized.psbt_b64 != content['normalized_psbt_b64'] or
        normalized.normalized_psbt_sha256 != content['normalized_psbt_sha256'] or
        normalized.parsed.tx != tx):
        raise Refused('SEAL_FORM')
    return snapshot(content)


def _registry_payload(content):
    closed(content, ('registry', 'tip_time'), 'SEAL_FORM')
    if not integer(content.get('tip_time'), 1):
        raise Refused('SEAL_FORM')


def validate_seal(kind, key, content):
    if kind == 'preparation_psbt':
        closed(content, ('normalized_psbt_sha256',), 'SEAL_FORM')
        if key != 'preparation' or not is_hash(content['normalized_psbt_sha256']):
            raise Refused('SEAL_FORM')
    elif kind in ('context_registry', 'validation_registry'):
        _registry_payload(content)
        expected = key if kind == 'context_registry' else 'validation'
        keys = QUOTE_CONTEXTS if kind == 'context_registry' else SLOTS[1:]
        if type(key) is not str or key not in keys or type(content['registry']) is not dict:
            raise Refused('SEAL_FORM')
        if content['registry'].get('context') != expected:
            raise Refused('SEAL_FORM')
        try:
            registry_schema(Registry.from_dict(content['registry']))
        except Refusal as error:
            raise Refused('SEAL_FORM') from error
    else:
        raise Refused('SEAL_FORM')
    return snapshot(content)
