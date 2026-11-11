"""C3: one request and strict response classification, without transport."""
from dataclasses import dataclass
from decimal import Decimal, Clamped, DivisionByZero, FloatOperation, Inexact, InvalidOperation, Overflow, Rounded, Subnormal, Underflow
import base64
import json
from .records import Refusal

FAILURES = ()


def request_object(identifier, method, params):
    if type(identifier) is not int or type(method) is not str or type(params) is not dict:
        raise Refusal('request')
    return {'jsonrpc': '2.0', 'id': identifier, 'method': method, 'params': params}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Refusal('duplicate_key')
        result[key] = value
    return result


def constant(value):
    raise Refusal('nonfinite')


class IntegerToken(Decimal):
    """A Decimal retaining the JSON integer token category."""


def amount_sats(value):
    try:
        if not isinstance(value, Decimal) or not value.is_finite() or value.as_tuple().exponent < -8 or value < 0 or value > Decimal('21000000'):
            raise Refusal('amount_precision')
        sign, digits, exponent = value.as_tuple()
        coefficient = 0
        for digit in digits:
            coefficient = coefficient * 10 + digit
        return coefficient * 10 ** (exponent + 8) if coefficient else 0
    except (Clamped, DivisionByZero, FloatOperation, Inexact, InvalidOperation, Overflow, Rounded, Subnormal, Underflow) as error:
        raise Refusal('amount_precision') from error


def parse_response(raw, expected_id):
    if type(raw) is not bytes or type(expected_id) is not int:
        raise Refusal('response')
    try:
        obj = json.loads(raw.decode('utf-8', errors='strict'), parse_int=IntegerToken, parse_float=Decimal, parse_constant=constant, object_pairs_hook=unique)
    except (UnicodeDecodeError, json.JSONDecodeError, Clamped, DivisionByZero, FloatOperation, Inexact, InvalidOperation, Overflow, Rounded, Subnormal, Underflow) as error:
        raise Refusal('parse') from error
    if type(obj) is not dict or set(obj) - {'jsonrpc', 'id', 'result', 'error'} or obj.get('jsonrpc') != '2.0':
        raise Refusal('response_shape')
    identifier = obj.get('id')
    if type(identifier) is not IntegerToken or identifier.as_tuple().exponent != 0 or identifier != expected_id:
        raise Refusal('response_id')
    if type(obj.get('result')) is dict and 'fee' in obj['result']:
        amount_sats(obj['result']['fee'])
    return obj


@dataclass(frozen=True)
class Funding:
    status: str
    psbt: object = None
    fee_sats: object = None
    changepos: object = None


def classify_funding(raw, expected_id=1):
    try:
        obj = parse_response(raw, expected_id)
        error, result = obj.get('error'), obj.get('result')
        if error is not None:
            if result is None and type(error) is dict and set(error) == {'code', 'message'} and (error['code'], error['message']) in FAILURES:
                return Funding('FAILURE')
            return Funding('UNRESOLVED')
        if type(result) is not dict or set(result) != {'psbt', 'fee', 'changepos'}:
            return Funding('UNRESOLVED')
        if type(result['psbt']) is not str or not base64.b64decode(result['psbt'], validate=True).startswith(b'psbt\xff'):
            return Funding('UNRESOLVED')
        fee = amount_sats(result['fee'])
        pos = result['changepos']
        if not isinstance(pos, Decimal) or pos.as_tuple().exponent != 0 or pos < -1:
            return Funding('UNRESOLVED')
        return Funding('PROPOSAL', result['psbt'], fee, int(pos))
    except (Refusal, ValueError, Clamped, DivisionByZero, FloatOperation, Inexact, InvalidOperation, Overflow, Rounded, Subnormal, Underflow):
        return Funding('UNRESOLVED')
