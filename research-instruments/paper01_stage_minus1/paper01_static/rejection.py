"""Controlled rejection and bounded, duplicate-preserving JSON validation."""
import json
from pathlib import Path
from functools import lru_cache

STAGES = ('json_input', 'case_contract', 'public_history', 'truth_ownership',
          'cohort_structure', 'protocol_enrollment', 'reporting')
MAX_INPUT_BYTES = 4 * 1024 * 1024
MAX_JSON_DEPTH = 64
MAX_INTEGER_DIGITS = 256
MAX_RATIONAL_DIGITS = 256


def token(value):
    return str(value).replace('~', '~0').replace('/', '~1')


def pointer(path, value):
    return path + '/' + token(value)


@lru_cache(maxsize=1)
def _classes():
    entries=json.loads(Path(__file__).with_name("rejection_contract.json").read_text())["codes"]
    return {(e["stage"],e["code"]):e["class"] for e in entries}


class Paper01Rejection(ValueError):
    def __init__(self, stage, code, location, message):
        if stage not in STAGES or not code or code.upper() != code:
            raise RuntimeError('invalid rejection identity')
        self.stage, self.code, self.location = stage, code, location
        # Internal API locations use a disjoint namespace, including protected callers.
        if _classes().get((stage,code)) == 'internal' and not location.startswith('api:'):
            self.location = 'api:' + location
        super().__init__(message)


class _Pairs(list):
    """Keep object pairs until the full nesting path is available."""


def strict_loads(payload):
    if type(payload) not in (bytes, str):
        raise Paper01Rejection('json_input', 'JSON_TEXT', '', 'input must be JSON bytes or text')
    if type(payload) is bytes:
        if len(payload) > MAX_INPUT_BYTES:
            raise Paper01Rejection('json_input', 'INPUT_SIZE', '', 'input exceeds byte bound')
        try:
            payload = payload.decode('utf-8', errors='strict')
        except UnicodeDecodeError as error:
            raise Paper01Rejection('json_input', 'UTF8', '', 'input must be UTF-8') from error
    else:
        try:
            size = len(payload.encode('utf-8', errors='strict'))
        except UnicodeEncodeError as error:
            raise Paper01Rejection('json_input', 'UNICODE_SCALAR', '', 'unpaired Unicode surrogate') from error
        if size > MAX_INPUT_BYTES:
            raise Paper01Rejection('json_input', 'INPUT_SIZE', '', 'input exceeds byte bound')
    # Lexical depth guard runs before the recursive JSON parser. Quoted brackets
    # and escaped quotes do not change depth; malformed syntax is handled below.
    depth = 0
    quoted = escaped = False
    for c in payload:
        if quoted:
            if escaped: escaped = False
            elif c == '\\': escaped = True
            elif c == '"': quoted = False
        elif c == '"': quoted = True
        elif c in '[{':
            depth += 1
            if depth > MAX_JSON_DEPTH:
                raise Paper01Rejection('json_input', 'NESTING_DEPTH', '', 'input exceeds nesting bound')
        elif c in ']}': depth -= 1
    def integer(value):
        if len(value.lstrip('-')) > MAX_INTEGER_DIGITS:
            raise Paper01Rejection('json_input', 'INTEGER_DIGITS', '', 'integer exceeds digit bound')
        return int(value)
    def constant(value):
        raise Paper01Rejection('json_input', 'NONFINITE', '', 'nonfinite number prohibited')
    def floating(value):
        import math
        number = float(value)
        if not math.isfinite(number): constant(value)
        return number
    try:
        value = json.loads(payload, object_pairs_hook=_Pairs, parse_int=integer,
                           parse_constant=constant, parse_float=floating)
    except json.JSONDecodeError as error:
        raise Paper01Rejection('json_input', 'JSON_SYNTAX', '', 'invalid JSON syntax; location is root pointer') from error
    def materialize(v, path):
        if isinstance(v, str) and any(0xD800 <= ord(c) <= 0xDFFF for c in v):
            raise Paper01Rejection('json_input', 'UNICODE_SCALAR', path, 'unpaired Unicode surrogate')
        if type(v) is _Pairs:
            result = {}
            for k, child in v:
                q = pointer(path, k)
                materialize(k, q)
                if k in result:
                    raise Paper01Rejection('json_input', 'DUPLICATE_KEY', q, 'duplicate JSON key')
                result[k] = materialize(child, q)
            return result
        if type(v) is list:
            return [materialize(child, pointer(path, i)) for i, child in enumerate(v)]
        return v
    return materialize(value, '')


def strict_load(path):
    with Path(path).open('rb') as handle:
        return strict_loads(handle.read(MAX_INPUT_BYTES + 1))
