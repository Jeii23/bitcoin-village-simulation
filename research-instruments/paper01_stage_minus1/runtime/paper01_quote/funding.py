"""Per-template flights, exclusive observation windows and S4 paired dispatch."""
from dataclasses import dataclass, field
from threading import Barrier, Event, Thread

from paper01_durable import Refused, derive
from paper01_durable.common import snapshot
from paper01_runtime.catalogue import DOutcome, bind_exact_d
from paper01_runtime.keys import selection_key

from .adapter import Dispatch, FUNDING_METHOD
from .boundary import QuoteRefusal


def context_of(key):
    return key['state'] + '-' + key['setting']


def automatic_of(key):
    return dict(key, mode='automatic', submitted_set=None)


@dataclass
class Flight:
    done: Event = field(default_factory=Event)
    joined: Event = field(default_factory=Event)
    view: dict | None = None
    error: str = 'INTERNAL'


class Funding:
    def fund(self, template):
        key = self._key(template)
        token = derive.canon(key)
        try:
            with self._flight_lock:
                flight = self._flights.get(token)
                if flight is not None:
                    self._trace[token]['coalesced_waiters'] += 1
                    flight.joined.set()
                    leader = False
                elif self._ledger.disposition_of(key) is not None:
                    return self.retrieve(key)
                else:
                    self._admit()
                    flight = self._flights[token] = Flight()
                    leader = True
            if not leader:
                flight.done.wait()
                if flight.view is None:
                    raise QuoteRefusal(flight.error)
                return snapshot(flight.view)
            try:
                context = context_of(key)
                self._reject_bound_in_flight(key)
                with self._contexts[context]:
                    self._admit()
                    flight.view = self._fund_one(key, context)
                    return snapshot(flight.view)
            except Exception as error:
                flight.error = self._code(error)
                raise QuoteRefusal(flight.error) from None
            finally:
                self._release_flights(((token, flight),))
        except Exception as error:
            raise QuoteRefusal(self._code(error)) from None

    def _release_flights(self, entries):
        with self._flight_lock:
            for token, flight in entries:
                del self._flights[token]
                flight.done.set()

    def _binding(self, key, context):
        d = self._ledger.disposition_of(automatic_of(key))
        if d is None:
            raise QuoteRefusal('STATE')
        if d['state'] != 'PROPOSAL':
            return d, None
        registry = self._registry(context)
        template = self._templates[derive.canon(key)]
        binding = bind_exact_d(template, DOutcome(selection_key(registry, template),
                               'automatic', True, d['selected_set']), registry)
        material = dict(key, submitted_set=list(binding.template.submitted_set))
        return d, material

    def _reject_bound_in_flight(self, key):
        if key['submitted_set'] == 'X_D':
            _, material = self._binding(key, context_of(key))
            if material is not None:
                with self._flight_lock:
                    if derive.canon(material) in self._flights:
                        raise QuoteRefusal('STATE')
                for _, candidate, state, _, _ in self._ledger.live_snapshot()['fundings']:
                    if candidate == material and state == 'DERIVED_UNRESOLVED':
                        raise QuoteRefusal('STATE')

    def _eligibility(self, key, context, material, d_seq, observation):
        coins = derive.submitted(self._registry(context).record, material)
        specs = [('gettxout', dict(txid=c['txid'], n=c['vout'])) for c in coins]
        reads, failure = self._adapter.group(context, specs)
        seq = self._ledger.check_eligibility(key, d_seq, observation, reads)
        if failure:
            raise QuoteRefusal(failure)
        return self._ledger.eligibility_of(seq)['status']

    def _fund_one(self, key, context):
        d_seq, material = None, key
        if key['submitted_set'] == 'X_D':
            d, material = self._binding(key, context)
            if material is None:
                self._ledger.record_terminal(key, 'INCOMPLETE', 'd_without_proposal')
                return self._publish(key)
            d_seq = d['ref']
            if self._ledger.disposition_of(material) is not None:
                self._ledger.begin_funding(key, d_seq)
                return self._publish(key)
        observation = self._current_observation(context)
        if key['mode'] == 'exact':
            if self._eligibility(key, context, material, d_seq, observation) != 'ELIGIBLE':
                return self._publish(key)
        self._admit()
        seq = self._ledger.begin_funding(key, d_seq)
        result = Dispatch(failure='INTERNAL')
        terminal = False
        try:
            terminal = self._ledger.attempt_of(seq)['type'] == 'TERMINAL'
            if not terminal:
                result = self._adapter.dispatch(seq, context, FUNDING_METHOD)
        finally:
            if not terminal:
                self._adapter.complete(seq, result)
        if terminal:
            return self._publish(key)
        if result.failure and not result.sent:
            raise QuoteRefusal(result.failure)
        self._after_funding(context)
        if result.failure:
            raise QuoteRefusal(result.failure)
        return self._publish(key)

    def _overlap(self, d, x):
        """Reserve both leaders before launching ordinary fund() waiters."""
        keys = (d, x)
        tokens = tuple(map(derive.canon, keys))
        while True:
            with self._flight_lock:
                self._admit()
                active = [self._flights[t] for t in tokens if t in self._flights]
                if not active:
                    flights = tuple(Flight() for _ in keys)
                    entries = tuple(zip(tokens, flights))
                    self._flights.update(entries)
                    break
            for flight in active:
                flight.done.wait()
        waiters = []
        errors = [None, None]
        views = [None, None]

        def wait_for_view(index, key):
            try:
                views[index] = self.fund(key)
            except QuoteRefusal as error:
                errors[index] = error.code

        try:
            for index, key in enumerate(keys):
                thread = Thread(target=wait_for_view, args=(index, key))
                thread.start()
                waiters.append(thread)
                flights[index].joined.wait()
            context = context_of(d)
            with self._contexts[context]:
                self._overlap_leaders(d, x, context)
                for key, flight in zip(keys, flights):
                    flight.view = self._publish(key)
        except Exception as error:
            for flight in flights:
                flight.view = None
                flight.error = self._code(error)
            raise QuoteRefusal(flights[0].error) from None
        finally:
            self._release_flights(entries)
            for thread in waiters:
                thread.join()
        if any(errors) or any(v != f.view for v, f in zip(views, flights)):
            raise QuoteRefusal('INTERNAL')

    def _overlap_leaders(self, d, x, context):
        self._admit()
        if any(self._ledger.disposition_of(key) is not None for key in (d, x)):
            self._block('s4_no_overlap')
            for key in (d, x):
                if self._ledger.disposition_of(key) is None:
                    self._fund_one(key, context)
            return

        observation = self._current_observation(context)
        if self._eligibility(x, context, x, None, observation) != 'ELIGIBLE':
            self._block('s4_no_overlap')
            self._fund_one(d, context)
            return

        self._admit()
        d_seq = self._ledger.begin_funding(d)
        x_seq = None
        try:
            x_seq = self._ledger.begin_funding(x)
        finally:
            if x_seq is None:
                self._adapter.not_sent(d_seq, context)
                self._adapter.complete(d_seq, Dispatch())
        results, completion_error = self._send_pair(d_seq, x_seq, context)
        if any(result.sent for result in results):
            self._after_funding(context)
        if completion_error or any(result.failure for result in results):
            raise QuoteRefusal('INTERNAL')

    def _send_pair(self, d_seq, x_seq, context):
        seqs = (d_seq, x_seq)
        results = [Dispatch(failure='INTERNAL'), Dispatch(failure='INTERNAL')]
        start = Barrier(2)

        def send(index, seq):
            try:
                start.wait()
                results[index] = self._adapter.dispatch(seq, context, FUNDING_METHOD)
            except Exception:
                self._adapter.not_sent(seq, context)

        workers = []
        completion_error = None
        try:
            for index, seq in enumerate(seqs):
                thread = Thread(target=send, args=(index, seq))
                thread.start()
                workers.append(thread)
        except Exception:
            start.abort()
            for seq in seqs[len(workers):]:
                self._adapter.not_sent(seq, context)
        finally:
            for thread in workers:
                thread.join()
            for seq, result in zip(seqs, results):
                try:
                    self._adapter.complete(seq, result)
                except QuoteRefusal as error:
                    completion_error = error.code
        return results, completion_error
