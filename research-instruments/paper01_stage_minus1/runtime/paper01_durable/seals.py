"""C3: closed seal payloads and R1a registry validation."""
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
