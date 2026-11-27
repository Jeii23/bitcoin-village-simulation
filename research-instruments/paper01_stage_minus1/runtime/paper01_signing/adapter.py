"""Submit one typed request for a durable intent and complete that intent."""
import base64
from threading import Lock

from paper01_durable.common import digest
from paper01_durable.derive import canon
from paper01_durable.ledger import CALL_METHODS
from paper01_durable.seals import SLOTS, SLOT_REFS
from paper01_quote import TransportError
from paper01_runtime import rpc_contract
from paper01_runtime.catalogue import slot_for
from paper01_runtime.envelope import request_object
from paper01_runtime.inventory import check_wallet

from .boundary import SigningRefusal


class SigningAdapter:
    def __init__(self, ledger, transport, credentials, registry, slot=None):
        self.ledger = ledger
        self.transport = transport
        self.registry = registry
        self.slot = slot
        self.context, self.role = ('preparation', 'PREP') if slot is None else ('validation', 'VALID')
        self.proposal_ref = None if slot is None else SLOT_REFS[SLOTS.index(slot)]
        self.credential = credentials[self.context]
        self._lock = Lock()
        self._trace = {}

    def telemetry(self):
        with self._lock:
            return [list(self._trace[seq]) for seq in sorted(self._trace)
                    if self._trace[seq] is not None]

    def dispatch(self, seq, method, params=None, *, wallet=None, slots=None):
        with self._lock:
            if seq in self._trace or self.ledger.outcome_of(seq) is not None:
                raise SigningRefusal('STATE')
            self._trace[seq] = None
        raw = None
        status, kind, sampled = 'not_sent', None, None
        actual_method = None
        try:
            try:
                body = self.ledger.attempt_of(seq)['body']
                actual_method = body['method']
                expected_slot = self.slot
                if body['kind'] == 'signing_call' and expected_slot is None:
                    expected_slot = 'preparation'
                if (body['context'], actual_method, body['slot']) != (self.context, method, expected_slot):
                    raise SigningRefusal('INTERNAL')
                route = '/'
                if wallet is not None:
                    check_wallet(self.context, wallet, self.proposal_ref)
                if rpc_contract.method(method).route_kind == 'wallet':
                    route += 'wallet/' + wallet
                if body['kind'] == 'signing_call':
                    ref = SLOT_REFS[SLOTS.index(expected_slot)]
                    if wallet != slot_for(ref).wallet:
                        raise SigningRefusal('INTERNAL')
                    params = self.ledger.signing_params_of(seq)
                    index = body['index']
                    if not 1 <= index <= 4 or method != CALL_METHODS[index - 1]:
                        raise SigningRefusal('INTERNAL')
                    if index in (1, 2):
                        artifact = base64.b64decode(params['psbt'], validate=True)
                        slots = {'psbt': params['psbt']}
                    else:
                        value = params['hexstring'] if index == 3 else params['rawtxs'][0]
                        artifact = bytes.fromhex(value)
                        slots = {'rawtx': value}
                elif body['kind'] in ('read', 'mutation'):
                    artifact = canon(params)
                else:
                    raise SigningRefusal('INTERNAL')
                rpc_contract.validate_call(self.context, self.role, route, method, params,
                                           self.registry, wallet=wallet,
                                           proposal_ref=self.proposal_ref, slots=slots)
                if digest(artifact) != body['input_hash']:
                    raise SigningRefusal('INTERNAL')
                request = canon(request_object(seq, method, params))
            except Exception:
                raise SigningRefusal('INTERNAL') from None

            sampled = self.ledger.live_snapshot()['state'] == 'STOPPED'
            if sampled:
                raise SigningRefusal('STOPPED')
            try:
                response = self.transport.send(self.context, self.role, route, request, self.credential)
            except TransportError as error:
                status, kind = 'transport_error', error.kind if error.kind in (
                    'timeout', 'connection', 'size_limit', 'other') else 'other'
            except Exception:
                status, kind = 'transport_error', 'other'
            else:
                if type(response) is bytes:
                    raw = response
                    status = 'oversize' if len(raw) > 262144 else 'sent'
                else:
                    status = 'non_bytes'
            return raw
        finally:
            with self._lock:
                self._trace[seq] = (seq, self.context, self.role, actual_method, status, kind, sampled)
            self.ledger.complete(seq, payload=raw)

    def request(self, kind, method, wallet=None, **slots):
        try:
            params = rpc_contract.params_for(method, self.registry, self.context,
                                             wallet, self.proposal_ref, slots=slots)
        except ValueError:
            raise SigningRefusal('INTERNAL') from None
        begin = self.ledger.begin_read if kind == 'read' else self.ledger.begin_mutation
        seq = begin(self.context, self.slot, method, digest(canon(params)))
        return seq, self.dispatch(seq, method, params, wallet=wallet, slots=slots)


def require_ok(ledger, seq):
    state = ledger.outcome_of(seq)['state']
    if state != 'OK':
        raise SigningRefusal('TRANSPORT' if state == 'UNRESOLVED' else 'STATE')


def sign(ledger, adapter, slot, start_hash, wallet):
    attempt = ledger.begin_signing(slot, start_hash)
    calls = []
    for index, method in enumerate(CALL_METHODS, 1):
        input_hash = start_hash
        if index > 1:
            previous = ledger.slot_state(slot)['calls'][0 if index == 2 else 1]
            input_hash = previous['output_hash']
        seq = ledger.begin_signing_call(attempt, index, method, input_hash)
        calls.append(seq)
        adapter.dispatch(seq, method, wallet=wallet)
        if ledger.outcome_of(seq)['state'] != 'OK' or ledger.live_snapshot()['state'] != 'OPEN':
            break
    return calls
