"""Configuration, identity, and sanitized report boundaries."""
import json
import re

from paper01_durable import Refused
from paper01_durable.derive import canon
from paper01_runtime.inventory import QUOTE_CONTEXTS
from paper01_runtime.keys import SETTING_FIELDS


class SigningRefusal(ValueError):
    def __init__(self, code):
        self.code = code if code in ('CONFIG', 'STATE', 'TRANSPORT',
                                     'DISCLOSURE', 'STOPPED', 'INTERNAL') else 'INTERNAL'
        super().__init__(self.code)


def checked_credentials(credentials):
    if (type(credentials) is not dict
            or set(credentials) != {'preparation', *QUOTE_CONTEXTS, 'validation'}
            or any(type(value) is not str or not value for value in credentials.values())
            or len(set(credentials.values())) != 10):
        raise SigningRefusal('CONFIG')
    return dict(credentials)


def checked_settings(settings):
    if (type(settings) is not dict or set(settings) != {'preparation', 'c10', 'c1'}
            or any(type(value) is not dict or not value for value in settings.values())):
        raise SigningRefusal('CONFIG')
    for setting in ('c10', 'c1'):
        row = settings[setting]
        if set(row) != set(SETTING_FIELDS) or any(
                type(value) is not (bool if key.startswith('avoid_') else int)
                for key, value in row.items()):
            raise SigningRefusal('CONFIG')
    try:
        return json.loads(canon(settings))
    except (ValueError, TypeError, RecursionError):
        raise SigningRefusal('CONFIG') from None


def attestation_bytes(attest, gate, generation):
    try:
        raw = attest(gate, generation)
        if type(raw) is bytes:
            return raw
    except Exception:
        pass
    raise SigningRefusal('CONFIG')


def identity_gate(operation, attest, gate, generation):
    raw = attestation_bytes(attest, gate, generation)
    try:
        return operation(gate, raw)
    except Refused as error:
        if error.code in ('IDENTITY_MISMATCH', 'STORE_STATE'):
            raise SigningRefusal('STOPPED') from None
        if error.code in ('ATTESTATION_FORM', 'MISSING_ASSUMPTION', 'SEAL_MISSING'):
            raise SigningRefusal('CONFIG') from None
        raise


FORBIDDEN_KEYS = frozenset(('psbt', 'normalized_psbt_b64', 'raw_tx', 'rawtx',
                            'rawtxs', 'hexstring', 'txinwitness', 'credential',
                            'credentials', 'descriptor', 'descriptors', 'desc', 'xprv', 'xpub'))
ARTIFACT = re.compile(
    r'cHNidP8|(?i:020000000001[0-9a-f]+'
    r'|(?:[xtyuz]prv|[xtyuz]pub)[1-9a-km-z]+'
    r'|\b(?:pk|pkh|wpkh|sh|wsh|tr|rawtr|combo|multi|sortedmulti|multi_a|sortedmulti_a|addr|raw)\()'
)
DER_HEADER = re.compile(r'30([0-9a-f]{2})02([0-9a-f]{2})', re.IGNORECASE)


def contains_der(text):
    for header in DER_HEADER.finditer(text):
        size, r_size = (int(part, 16) for part in header.groups())
        s_header_at = header.end() + 2 * r_size
        end = header.start() + 2 * (size + 2)
        if not 1 <= r_size <= 33 or not r_size + 5 <= size <= r_size + 37 or len(text) < end:
            continue
        if (text[s_header_at:s_header_at + 2] != '02'
                or not re.fullmatch(r'[0-9a-fA-F]+', text[header.end():end])):
            continue
        s_size = int(text[s_header_at + 2:s_header_at + 4], 16)
        if 1 <= s_size <= 33 and size == r_size + s_size + 4:
            return True
    return False


def check_report(raw, credentials):
    """Scan both the serialization and decoded strings, including object keys."""
    credentials = tuple(credentials)
    try:
        prefix, payload = raw.split(b'\x00', 1)
        if any(canon(value)[1:-1] in raw or
               value.encode('utf-8', errors='surrogatepass') in raw for value in credentials):
            raise SigningRefusal('DISCLOSURE')
        report = json.loads(payload)
        if not prefix or type(report) is not dict:
            raise SigningRefusal('DISCLOSURE')
        pending = [(None, report)]
        while pending:
            key, value = pending.pop()
            if type(value) is dict:
                for name, item in value.items():
                    if (name.lower() in FORBIDDEN_KEYS or ARTIFACT.search(name) or contains_der(name)
                            or any(secret in name for secret in credentials)):
                        raise SigningRefusal('DISCLOSURE')
                    pending.append((name, item))
            elif type(value) is list:
                pending.extend((None, item) for item in value)
            elif type(value) is str:
                if any(secret in value for secret in credentials):
                    raise SigningRefusal('DISCLOSURE')
                digest_field = key is not None and (key in ('txid', 'wtxid', 'sha256')
                                                    or key.endswith('_sha256'))
                if digest_field and re.fullmatch(r'[0-9a-fA-F]{64}', value):
                    continue
                if ARTIFACT.search(value) or contains_der(value):
                    raise SigningRefusal('DISCLOSURE')
    except (ValueError, TypeError, AttributeError, RecursionError):
        raise SigningRefusal('DISCLOSURE') from None
