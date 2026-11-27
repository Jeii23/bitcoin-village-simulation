"""C2: chained, preallocated frames. Damage is diagnostic, never repaired."""
import hashlib
import os
from .common import JOURNAL_TAG, Refused, enc, decode, integer

MAGIC = b'P9J1'
MAX_BODY = 65536
MAX_FRAME = 65576
SIZES = {'dispatch.log': 15728640, 'failure.reserve': 1048576}
FAILURE_TYPES = frozenset(('STOP', 'RECOVERY', 'CLOSE'))
FIELDS = {
    'GATE': 'context generation from to reads observation name size sha256 wall_ns mono_ns',
    'OBSERVATION': 'context generation reads status detail observed_digest',
    'ELIGIBILITY': 'key triple bound_set observation reads status check',
    'EVIDENCE': 'purpose context generation name size sha256',
    'OPEN': 'open_sha256 e_device e_inode block_size attestation',
    'SEAL': 'kind key name size sha256',
    'INTENT': 'kind context slot key template bound_set triple d_outcome_seq parent index method input_hash counter wall_ns mono_ns remaining_ns',
    'OUTCOME': 'attempt state name size sha256 output_hash selected_set reason wall_ns mono_ns',
    'TERMINAL': 'key triple bound_set state reason ref',
    'ACCEPT': 'key triple outcome normalized_psbt_sha256 observed_digest generation',
    'WRITE': 'name size sha256 purpose',
    'STOP': 'reason detail evidence_sha256 last_dispatch_seq last_dispatch_hash',
    'RECOVERY': 'result_sha256 counts',
    'CLOSE': 'manifest_sha256 funding signing last_dispatch_seq last_failure_seq',
}


# Validate numeric forms before replay can compare values or resolve references.
NUMERIC_FIELDS = {
    'GATE': (('generation', 'wall_ns', 'mono_ns'), ('size', 'observation')),
    'OBSERVATION': (('generation',), ()),
    'ELIGIBILITY': (('observation',), ()),
    'EVIDENCE': (('generation', 'size'), ()),
    'INTENT': (('wall_ns', 'mono_ns', 'remaining_ns'),
               ('counter', 'd_outcome_seq', 'parent', 'index')),
    'OUTCOME': (('attempt', 'wall_ns', 'mono_ns'), ('size',)),
    'SEAL': (('size',), ()),
    'WRITE': (('size',), ()),
    'TERMINAL': ((), ('ref',)),
    'ACCEPT': (('outcome', 'generation'), ()),
    'STOP': ((), ('last_dispatch_seq',)),
    'CLOSE': (('funding', 'signing'), ('last_dispatch_seq', 'last_failure_seq')),
}


def schema(body):
    if type(body) is not dict or not integer(body.get('seq')):
        raise Refused('INTEGRITY_FAILURE')
    kind = body.get('type')
    if type(kind) is not str or kind not in FIELDS: raise Refused('INTEGRITY_FAILURE')
    fields = set(FIELDS[kind].split()) | {'seq', 'type'}
    extra = {'ACCEPT': 'observation', 'STOP': 'evidence_ref'}.get(kind)
    if set(body) != fields and (extra is None or set(body) != fields | {extra}):
        raise Refused('INTEGRITY_FAILURE')
    required, nullable = NUMERIC_FIELDS.get(kind, ((), ()))
    if (any(not integer(body[field]) for field in required)
        or any(body[field] is not None and not integer(body[field]) for field in nullable)):
        raise Refused('INTEGRITY_FAILURE')
    if extra in body and body[extra] is not None and not integer(body[extra]):
        raise Refused('INTEGRITY_FAILURE')
    if kind in ('GATE', 'OBSERVATION', 'ELIGIBILITY') and (type(body['reads']) is not list or any(not integer(v) for v in body['reads'])):
        raise Refused('INTEGRITY_FAILURE')
    if kind == 'RECOVERY':
        counts = body['counts']
        if (type(counts) is not dict
            or set(counts) != {'attempts_unresolved', 'signing_incomplete', 'orphans'}
            or any(not integer(value) for value in counts.values())):
            raise Refused('INTEGRITY_FAILURE')


def frame(body, previous=bytes(32)):
    schema(body)
    raw = enc(JOURNAL_TAG, body)
    if not 1 <= len(raw) <= MAX_BODY:
        raise Refused('FRAME_SIZE')
    hashed = hashlib.sha256(previous + raw).digest()
    return MAGIC + len(raw).to_bytes(4, 'big') + raw + hashed


def read_frames(data):
    """Return ([(offset, body, hash)], end, damage_offset)."""
    rows, offset, previous = [], 0, bytes(32)
    while offset < len(data):
        remaining = memoryview(data)[offset:]
        if len(remaining) < 8 or remaining[:4] == bytes(4):
            if any(remaining):
                return rows, offset, offset
            return rows, offset, None
        if remaining[:4] != MAGIC:
            return rows, offset, offset
        n = int.from_bytes(remaining[4:8], 'big')
        if not 1 <= n <= MAX_BODY: return rows, offset, offset
        end = offset + n + 40
        if end > len(data):
            return rows, offset, offset
        raw, hashed = data[offset + 8:end - 32], data[end - 32:end]
        if hashlib.sha256(previous + raw).digest() != hashed:
            return rows, offset, offset
        try:
            body = decode(JOURNAL_TAG, raw)
            schema(body)
        except Refused:
            return rows, offset, offset
        if rows and body['seq'] <= rows[-1][1]['seq']:
            return rows, offset, offset
        rows.append((offset, body, hashed))
        offset, previous = end, hashed
    return rows, offset, None


def read_all(fs, fd):
    fs.lseek(fd, 0, os.SEEK_SET)
    parts = []
    while True:
        part = fs.read(fd, 1048576)
        if not part:
            return b''.join(parts)
        parts.append(part)


def write_all(fs, fd, data, recheck):
    offset = 0
    while offset < len(data):
        recheck()
        n = fs.write(fd, data[offset:])
        if n <= 0:
            raise OSError('zero-length write')
        offset += n
