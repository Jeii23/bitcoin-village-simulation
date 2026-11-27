"""Per-request HTTP connections and generation-scoped in-memory authentication."""
import base64
import http.client
import json
import re
from threading import Lock
from time import monotonic_ns

from paper01_quote import TransportError
from paper01_durable.ledger import READ_METHODS

USERS = dict(PREP='paper01_preparer', QUOTE='paper01_quoter',
             VALID='paper01_validator', LIFE='paper01_lifecycle')
ROUTES = {'/', *('/wallet/' + w for w in ('technical', 'S1', 'S2', 'S3', 'S4'))}
MAX_RESPONSE = 262144


class LiveRefusal(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


class HttpTransport:
    def __init__(self, read_timeout_s=5.0, write_timeout_s=10.0):
        if not (0 < read_timeout_s <= 5 and 0 < write_timeout_s <= 10):
            raise LiveRefusal('TIMEOUT_CONFIG')
        self.read_timeout_s = read_timeout_s
        self.write_timeout_s = write_timeout_s
        self._lock = Lock()
        self._scope = {}
        self.timings = {}

    def bind_scope(self, context, role_bindings, expected_identity_check=None):
        scope = {}
        for role, (ref, username, password) in role_bindings.items():
            if (role not in USERS or username != USERS[role]
                    or not re.fullmatch(r'ref-[0-9a-f]{32}', ref) or not password):
                raise LiveRefusal('CREDENTIAL_BINDING')
            scope[context, role, ref] = username, password, expected_identity_check
        with self._lock:
            self._scope = scope

    def clear_scope(self):
        with self._lock:
            self._scope = {}

    def send(self, context, role, route, body, credential_ref):
        if type(body) is not bytes or role not in USERS or route not in ROUTES:
            raise TransportError('other')
        with self._lock:
            binding = self._scope.get((context, role, credential_ref))
        if binding is None:
            raise TransportError('other')
        try:
            request = json.loads(body)
            name = request['method']
            if type(name) is not str:
                raise ValueError()
        except (ValueError, TypeError, KeyError, RecursionError):
            raise TransportError('other') from None
        username, password, identity_check = binding
        timeout = self.read_timeout_s if name in READ_METHODS else self.write_timeout_s
        started = monotonic_ns()
        try:
            status, raw = self.probe_raw(username, password, route, body, timeout,
                                         identity_check=identity_check)
        except LiveRefusal:
            raise TransportError('other') from None
        finally:
            if type(request.get('id')) is int:
                with self._lock:
                    self.timings[request['id']] = round((monotonic_ns() - started) / 1_000_000, 3)
        if status != 200:
            raise TransportError('other')
        return raw

    def probe_raw(self, username, password, route, body, timeout_s=5.0, *, identity_check=None):
        if type(body) is not bytes or route not in ROUTES:
            raise TransportError('other')
        if identity_check is not None:
            identity_check()
        conn = http.client.HTTPConnection('127.0.0.1', 19443, timeout=timeout_s)
        try:
            headers = {'Content-Type': 'application/json'}
            if username is not None:
                token = base64.b64encode((username + ':' + password).encode('ascii'))
                headers['Authorization'] = 'Basic ' + token.decode('ascii')
            conn.request('POST', route, body, headers)
            response = conn.getresponse()
            raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise TransportError('size_limit')
            return response.status, raw
        except TimeoutError:
            raise TransportError('timeout') from None
        except (OSError, http.client.HTTPException):
            raise TransportError('connection') from None
        finally:
            conn.close()
