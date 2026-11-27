"""Deterministic coordinator for the retained, offline eight-context schedule."""
from threading import Barrier, RLock, Thread

from paper01_durable import Refused, derive
from paper01_durable.common import digest, enc, snapshot
from paper01_durable.ledger import template_dict
from paper01_runtime.catalogue import ALL_S4, Template, templates
from paper01_runtime.inventory import QUOTE_CONTEXTS
from paper01_runtime.records import Registry

from .adapter import Adapter
from .boundary import QuoteRefusal
from .funding import Funding, context_of
from .publish import COVERAGE_TAG, Publishing


class QuoteRunner(Funding, Publishing):
    def __init__(self, ledger, transport, credentials, attest):
        try:
            self._ledger = ledger
            if not ledger.is_profiled() or not callable(transport.send) or not callable(attest):
                raise QuoteRefusal('CONFIG')
            self._registries = {c: Registry.from_dict(ledger.registry_of(c)['registry'])
                                for c in QUOTE_CONTEXTS}
            if type(credentials) is str and credentials:
                self._credentials = dict.fromkeys(QUOTE_CONTEXTS, credentials)
            elif (type(credentials) is dict and set(credentials) == set(QUOTE_CONTEXTS)
                  and all(type(v) is str and v for v in credentials.values())
                  and len(set(credentials.values())) == len(QUOTE_CONTEXTS)):
                self._credentials = dict(credentials)
            else:
                raise QuoteRefusal('CONFIG')
        except Exception:
            raise QuoteRefusal('CONFIG') from None
        self._attest = attest
        self._flight_lock = RLock()
        self._contexts = {c: RLock() for c in QUOTE_CONTEXTS}
        self._flights = {}
        self._templates = {derive.canon(template_dict(t)): t for t in templates()}
        self._keys = {token: template_dict(t) for token, t in self._templates.items()}
        self._trace = {token: dict(dispatches=0, retrievals=0, coalesced_waiters=0,
                                  view_sha256=None) for token in self._keys}
        self._blockers = set()
        self._disclosure = False
        self._finishing = False
        self._running = False
        self._adapter = Adapter(ledger, transport, self._credentials, self._registry, self._admit)

    def _key(self, value):
        try:
            if type(value) is Template:
                value = template_dict(value)
            token = derive.canon(value)
            return snapshot(self._keys[token])
        except Exception:
            raise QuoteRefusal('CONFIG') from None

    def _registry(self, context):
        return self._registries[context]

    def _block(self, blocker):
        with self._flight_lock:
            self._blockers.add(blocker)

    def _code(self, error):
        if isinstance(error, QuoteRefusal):
            return error.code
        if isinstance(error, Refused):
            if self._ledger.live_snapshot()['state'] == 'STOPPED':
                return 'STOPPED'
            if error.code == 'ALIAS':
                return 'ALIAS'
            if error.code in ('ATTESTATION_FORM', 'SEAL_MISSING', 'MISSING_ASSUMPTION'):
                return 'CONFIG'
            if error.code in ('ACCEPT', 'BINDING', 'CATALOGUE', 'COMPARISON_DUE',
                              'CONSUMED', 'GATE', 'IN_FLIGHT', 'STORE_STATE'):
                return 'STATE'
        return 'INTERNAL'

    def _admit(self):
        with self._flight_lock:
            if self._disclosure:
                raise QuoteRefusal('DISCLOSURE')
            state = self._ledger.live_snapshot()['state']
            if state == 'STOPPED':
                raise QuoteRefusal('STOPPED')
            if state != 'OPEN' or self._finishing:
                raise QuoteRefusal('STATE')

    def _observe(self, context):
        registry = self._ledger.registry_of(context)['registry']
        reads, failure = self._adapter.group(context, derive.observation_specs(registry, context), prefix=True)
        try:
            seq = self._ledger.observe(context, reads)
        finally:
            if failure:
                raise QuoteRefusal(failure)
        return seq

    def _latest_observation(self, context, snap):
        return next((row for row in reversed(snap['observations']) if row[1] == context), None)

    def _current_observation(self, context):
        snap = self._ledger.live_snapshot()
        if any(context_of(row[1]) == context and row[2] == 'DERIVED_UNRESOLVED'
               for row in snap['fundings']):
            raise QuoteRefusal('STATE')
        latest = self._latest_observation(context, snap)
        stale = any(context_of(row[1]) == context and row[4] is None
                    for row in snap['fundings'])
        if latest is None or latest[2] != 'match' or stale:
            return self._observe(context)
        return latest[0]

    def _after_funding(self, context):
        if self._ledger.live_snapshot()['state'] == 'OPEN':
            self._observe(context)

    def accept(self, template):
        key = self._key(template)
        context = context_of(key)
        try:
            with self._contexts[context]:
                d = self._ledger.disposition_of(key)
                if d is None:
                    raise QuoteRefusal('STATE')
                view = self._publish(key, d)
                if view['mechanical_accepted']:
                    return view
                if d['state'] != 'PROPOSAL':
                    raise QuoteRefusal('STATE')
                self._admit()
                snap = self._ledger.live_snapshot()
                obs = self._latest_observation(context, snap)
                if obs is None:
                    raise QuoteRefusal('STATE')
                gate = self._ledger.gate_state(context)
                self._ledger.record_accept(key, d['triple'], d['ref'], d['output_hash'],
                                           obs[4], gate['generation'], obs[0])
                return self._publish(key, d)
        except Exception as error:
            raise QuoteRefusal(self._code(error)) from None

    def _restore(self, context, generation):
        self._admit()
        try:
            raw = self._attest(context, generation)
            if type(raw) is not bytes:
                raise QuoteRefusal('CONFIG')
        except Exception:
            self._block('config_or_attestation')
            raise QuoteRefusal('CONFIG') from None
        try:
            self._ledger.gate_restore(context, raw)
        except Refused as error:
            if error.code in ('ATTESTATION_FORM', 'IDENTITY_MISMATCH'):
                self._block('config_or_attestation')
            raise

    def _probe(self, key):
        before = self._adapter.telemetry()
        expected = digest(derive.canon(self.retrieve(key)))
        parallel = [None, None]
        start = Barrier(len(parallel))

        def retrieve(index):
            try:
                start.wait()
                parallel[index] = digest(derive.canon(self.retrieve(key)))
            except Exception:
                pass

        workers = []
        try:
            for index in range(len(parallel)):
                thread = Thread(target=retrieve, args=(index,))
                thread.start()
                workers.append(thread)
        except Exception:
            start.abort()
            raise
        finally:
            for thread in workers:
                thread.join()
        if self._disclosure:
            raise QuoteRefusal('DISCLOSURE')
        with self._flight_lock:
            first = self._trace[derive.canon(key)]['view_sha256']
        if [first, *parallel] != [expected] * 3 or self._adapter.telemetry() != before:
            raise QuoteRefusal('INTERNAL')

    def _run_context(self, context, generation):
        with self._contexts[context]:
            self._restore(context, generation)
            reads, failure = self._adapter.group(context, derive.readiness_specs(self._registry(context).record))
            baseline = self._observe(context)
            self._ledger.gate_ready(context, reads, baseline)
            if failure:
                raise QuoteRefusal(failure)

        keys = [key for key in self._keys.values() if context_of(key) == context]
        if context.startswith('S4-'):
            d, x_all, x_d, x_short = keys
            self._overlap(d, x_all)
            self._probe(d)
            self._probe(x_all)
            # These positions are fixed by retained P2 frames 848/852 and 1075/1125.
            keys_to_fund = (x_d, x_short)
        else:
            keys_to_fund = keys
        for key in keys_to_fund:
            self.fund(key)
            self._probe(key)
        with self._contexts[context]:
            self._admit()
            for key in keys:
                eligible = (key['mode'] == 'automatic' or
                            (context == 'S4-c1' and key['submitted_set'] == list(ALL_S4)))
                if eligible and self._ledger.disposition_of(key)['state'] == 'PROPOSAL':
                    self.accept(key)
            obs = self._latest_observation(context, self._ledger.live_snapshot())
            if obs is None:
                raise QuoteRefusal('STATE')
            self._ledger.gate_done(context, obs[0])

    def run_all(self, close=True):
        with self._flight_lock:
            if self._running or self._finishing:
                raise QuoteRefusal('STATE')
            self._running = True
        clean = False
        try:
            for generation, context in enumerate(QUOTE_CONTEXTS, 1):
                self._run_context(context, generation)
            clean = True
        except Exception as error:
            code = self._code(error)
            if code == 'INTERNAL':
                self._block('internal')
            elif code == 'CONFIG':
                self._block('config_or_attestation')
            elif code not in ('STOPPED', 'DISCLOSURE'):
                self._block('run_incomplete')
        finally:
            with self._flight_lock:
                self._finishing = True
                active = list(self._flights.values())
            for flight in active:
                flight.done.wait()

        snap = self._ledger.live_snapshot()
        report = self._coverage(snap, persisted=True)
        try:
            self._ledger.write_sanitized(enc(COVERAGE_TAG, report))
        except Exception as error:
            if not isinstance(error, Refused):
                self._block('internal')
            snap = self._ledger.live_snapshot()
            report = self._coverage(snap, persisted=False)
        if close and clean and snap['state'] == 'OPEN':
            try:
                self._ledger.close()
            except Exception as error:
                if self._code(error) not in ('STATE', 'STOPPED'):
                    self._block('internal')
                report = self._coverage(self._ledger.live_snapshot(), persisted=report['persisted'])
        return report
