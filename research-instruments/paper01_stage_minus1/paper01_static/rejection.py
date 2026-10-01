"""Stable controlled rejection and strict JSON input; no generic exception conversion."""
import json
from pathlib import Path

STAGES = ('json_input', 'case_contract', 'public_history', 'truth_ownership',
          'cohort_structure', 'protocol_enrollment', 'reporting')


class Paper01Rejection(ValueError):
    def __init__(self, stage, code, location, message):
        if stage not in STAGES or not code or code.upper() != code:
            raise RuntimeError('invalid rejection identity')
        self.stage, self.code, self.location = stage, code, location
        super().__init__(message)


def strict_loads(payload):
    if type(payload) is bytes:
        try:
            payload = payload.decode('utf-8', errors='strict')
        except UnicodeDecodeError as error:
            raise Paper01Rejection('json_input', 'UTF8', '/', 'input must be UTF-8') from error
    if type(payload) is not str:
        raise Paper01Rejection('json_input', 'JSON_TEXT', '/', 'input must be JSON bytes or text')
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise Paper01Rejection('json_input', 'DUPLICATE_KEY', '/' + key, 'duplicate JSON key')
            result[key] = value
        return result
    def constant(value):
        raise Paper01Rejection('json_input', 'NONFINITE', '/', 'NaN/Infinity prohibited')
    def floating(value):
        # Finite floats are parsed; exact field contracts prohibit them where inappropriate.
        import math
        number = float(value)
        if not math.isfinite(number):
            constant(value)
        return number
    try:
        value = json.loads(payload, object_pairs_hook=pairs, parse_constant=constant, parse_float=floating)
    except json.JSONDecodeError as error:
        raise Paper01Rejection('json_input', 'JSON_SYNTAX', f'/byte/{error.pos}', 'invalid JSON syntax') from error
    # Escaped lone surrogates are not Unicode scalar values and cannot be serialized as UTF-8.
    def unicode_values(v):
        if isinstance(v, str) and any(0xD800 <= ord(c) <= 0xDFFF for c in v):
            raise Paper01Rejection('json_input', 'UNICODE_SCALAR', '/', 'unpaired Unicode surrogate')
        if isinstance(v, dict):
            for k, child in v.items(): unicode_values(k); unicode_values(child)
        elif isinstance(v, list):
            for child in v: unicode_values(child)
    unicode_values(value)
    return value


def strict_load(path):
    return strict_loads(Path(path).read_bytes())
