"""Typed quote reads and one-shot canonical dispatch for admitted attempts."""
from dataclasses import dataclass
from threading import Lock
from typing import Protocol

from paper01_runtime import rpc_contract
from paper01_runtime.envelope import request_object
from paper01_durable.common import digest
from paper01_durable.derive import canon
from .boundary import QuoteRefusal, TransportError


class Transport(Protocol):
    def send(self, context: str, role: str, route: str,
             body: bytes, credential_ref: str) -> bytes: ...


FUNDING_METHOD = 'walletcreatefundedpsbt'


@dataclass
class Dispatch:
    payload: bytes | None = None
    failure: str | None = None
    sent: bool = False


class Adapter:
    def __init__(self, ledger, transport, credentials, registry, admit):
        self.ledger = ledger
        self.transport = transport
        self.credentials = credentials
        self.registry = registry
        self.admit = admit
        self._lock = Lock()
        self._trace = {}

    def telemetry(self):
        with self._lock:
            return [list(self._trace[seq]) for seq in sorted(self._trace)]

    def not_sent(self, seq, context, method=FUNDING_METHOD):
        self._remember(seq, context, method, 'not_sent', None, None)

    def _remember(self, seq, context, method, status, kind, sampled):
        with self._lock:
            self._trace[seq] = (seq, context, method, status, kind, sampled)

    def _params(self, context, method, **binding):
        return rpc_contract.params_for(method, self.registry(context), context,
                                       context.split('-')[0], **binding)

    def dispatch(self, seq, context, method, params=None, **binding):
        """Capture a worker result. The admission owner handles completion."""
        result = Dispatch()
        status, kind, sampled = 'not_sent', None, None
        try:
            body = self.ledger.attempt_of(seq)['body']
            registry = self.registry(context)
            wallet = context.split('-')[0]
            route = '/wallet/' + wallet if rpc_contract.method(method).route_kind == 'wallet' else '/'
            if method == FUNDING_METHOD:
                params = self.ledger.funding_params_of(seq)
                template = body['template']
                binding = dict(intent_id=template['intent'], mode=template['mode'],
                               submitted_set=params['inputs'])
            rpc_contract.validate_call(context, 'QUOTE', route, method, params, registry,
                                       wallet, **binding)
            if body['method'] != method or body['context'] != context or digest(canon(params)) != body['input_hash']:
                raise QuoteRefusal('INTERNAL')
            request = canon(request_object(seq, method, params))
            send, credential = self.transport.send, self.credentials[context]
            sampled = self.ledger.live_snapshot()['state'] == 'STOPPED'
            result.sent = True
            try:
                raw = send(context, 'QUOTE', route, request, credential)
            except TransportError as error:
                status, kind = 'transport_error', error.kind if error.kind in (
                    'timeout', 'connection', 'size_limit', 'other') else 'other'
            except Exception:
                status, kind = 'transport_error', 'other'
            else:
                if type(raw) is bytes:
                    result.payload = raw
                    status = 'oversize' if len(raw) > 262144 else 'sent'
                else:
                    status = 'non_bytes'
        except Exception:
            result.failure = 'INTERNAL'
        finally:
            self._remember(seq, context, method, status, kind, sampled)
        return result

    def complete(self, seq, result):
        try:
            self.ledger.complete(seq, payload=result.payload)
        except Exception:
            raise QuoteRefusal('INTERNAL') from None

    def _read(self, context, method, slots):
        self.admit()
        params = self._params(context, method, slots=slots)
        seq = self.ledger.begin_read(context, None, method, digest(canon(params)))
        result = Dispatch(failure='INTERNAL')
        try:
            result = self.dispatch(seq, context, method, params, slots=slots)
        finally:
            self.complete(seq, result)
        return seq, result.failure

    def getnetworkinfo(self, context: str):
        return self._read(context, 'getnetworkinfo', {})

    def getblockchaininfo(self, context: str):
        return self._read(context, 'getblockchaininfo', {})

    def getblockhash(self, context: str, height: int):
        return self._read(context, 'getblockhash', dict(height=height))

    def getindexinfo(self, context: str):
        return self._read(context, 'getindexinfo', {})

    def getmempoolinfo(self, context: str):
        return self._read(context, 'getmempoolinfo', {})

    def listwallets(self, context: str):
        return self._read(context, 'listwallets', {})

    def getwalletinfo(self, context: str):
        return self._read(context, 'getwalletinfo', {})

    def getaddressinfo(self, context: str, address: str):
        return self._read(context, 'getaddressinfo', dict(address=address))

    def listunspent(self, context: str):
        return self._read(context, 'listunspent', {})

    def listlockunspent(self, context: str):
        return self._read(context, 'listlockunspent', {})

    def gettxout(self, context: str, txid: str, n: int):
        return self._read(context, 'gettxout', dict(txid=txid, n=n))

    def getrawtransaction(self, context: str, txid: str, blockhash: str):
        return self._read(context, 'getrawtransaction', dict(txid=txid, blockhash=blockhash))

    def group(self, context, specs, prefix=False):
        reads, failure = [], None
        for name, slots in specs:
            seq, error = READERS[name](self, context, **slots)
            reads.append(seq)
            failure = failure or error
            if prefix and not self.ledger.read_status_of(seq)['projection_ok']:
                break
        return reads, failure


READERS = {method.__name__: method for method in (
    Adapter.getnetworkinfo, Adapter.getblockchaininfo, Adapter.getblockhash,
    Adapter.getindexinfo, Adapter.getmempoolinfo, Adapter.listwallets, Adapter.getwalletinfo,
    Adapter.getaddressinfo, Adapter.listunspent, Adapter.listlockunspent, Adapter.gettxout,
    Adapter.getrawtransaction)}
