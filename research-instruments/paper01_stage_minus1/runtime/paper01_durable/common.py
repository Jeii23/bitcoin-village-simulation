"""Closed encodings and error vocabulary for the durable, offline core."""
import hashlib
import json

JOURNAL_TAG = 'paper01_o9_journal_v1'
OPEN_TAG = 'paper01_o9_open_v1'
SEAL_TAG = 'paper01_o9_seal_v1'
CODE_TAG = 'paper01_o9_code_v1'
RECOVERY_TAG = 'paper01_o9_recovery_v1'
MANIFEST_TAG = 'paper01_o9_manifest_v1'
PROFILE = 'paper01_o9_quote_profile_v1'
SIGNING_PROFILE = 'paper01_o9_signing_profile_v1'
OBSERVED_TAG = 'paper01_o9_observed_v1'
ATTESTATION_TAG = 'paper01_o9_attestation_v1'
RECORD_TAG = 'paper01_o9_record_v1'
QUOTE_REASONS = frozenset(('IDENTITY_MISMATCH', 'READINESS_FAILURE', 'QUOTE_SIDE_EFFECT',
    'INPUT_CHANGE', 'UNEXPLAINED_SURPLUS', 'OUTPUT_MISMATCH', 'O9_ASYMMETRY'))
SIGNING_REASONS = frozenset(('SIGNING_CHECK_FAILURE', 'PREPARATION_FAILURE'))
STOP_REASONS = frozenset(('OVERWRITE_ATTEMPT', 'STORE_IDENTITY', 'ALLOCATION_MODEL',
    'BUDGET_REFUSAL', 'FS_ERROR', 'JOURNAL_FAILURE', 'RESERVATION_EXHAUSTED',
    'INTEGRITY_FAILURE', 'CLOCK_FAILURE', 'TIP_AGE', 'DEADLINE_EXHAUSTED')) | QUOTE_REASONS | SIGNING_REASONS


class Refused(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def enc(tag, obj):
    return tag.encode('ascii') + b'\x00' + json.dumps(obj, sort_keys=True,
        separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')


def decode(tag, data):
    prefix = tag.encode('ascii') + b'\x00'
    if not data.startswith(prefix):
        raise Refused('ENCODING')
    try:
        obj = json.loads(data[len(prefix):])
        canonical = enc(tag, obj)
    except (ValueError, UnicodeError, TypeError) as error:
        raise Refused('ENCODING') from error
    if canonical != data:
        raise Refused('ENCODING')
    return obj


def digest(data):
    return hashlib.sha256(data).hexdigest()


def is_hash(value):
    return type(value) is str and len(value) == 64 and all(c in '0123456789abcdef' for c in value)


def integer(value, minimum=0):
    return type(value) is int and value >= minimum


def closed(obj, fields, code):
    if type(obj) is not dict or set(obj) != set(fields):
        raise Refused(code)


def snapshot(value):
    return json.loads(json.dumps(value, allow_nan=False))


def code_digest(module_hashes):
    """Hash the caller's complete module inventory in canonical path order."""
    rows = sorted([list(row) for row in module_hashes])
    if (any(len(row) != 2 or type(row[0]) is not str or not is_hash(row[1]) for row in rows)
        or len({row[0] for row in rows}) != len(rows)):
        raise Refused('CODE_FORM')
    return digest(enc(CODE_TAG, rows))



def terminal_frame(key, state, reason, ref=None, triple=None, bound_set=None):
    return dict(type='TERMINAL', key=key, state=state, reason=reason, ref=ref,
                triple=triple, bound_set=bound_set)
