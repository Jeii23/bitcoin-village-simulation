"""C4: catalogue consumption, derived triples and caller-driven attempts."""
from dataclasses import asdict
from paper01_runtime.catalogue import Template, templates, DOutcome, bind_exact_d, check_identity
from paper01_runtime.records import Registry, Refusal
from paper01_runtime.keys import lookup, selection_key, construction_key
from paper01_runtime.eligibility import CHECKS
from .common import (Refused, enc, digest, integer, is_hash, snapshot, JOURNAL_TAG,
                     SEAL_TAG, MANIFEST_TAG)
from .seals import SLOTS, SLOT_REFS, validate_seal
from .store import Store
from .journal import frame, MAX_FRAME
from .profile import Profile
from . import derive
from paper01_runtime.inventory import QUOTE_CONTEXTS

READ_METHODS = frozenset(('getnetworkinfo', 'getblockchaininfo', 'getblockhash',
    'getblock', 'getindexinfo', 'getmempoolinfo', 'listwallets', 'getwalletinfo',
    'getaddressinfo', 'listunspent', 'listlockunspent', 'gettxout', 'getrawtransaction', 'decodepsbt'))
CALL_METHODS = ('walletprocesspsbt', 'finalizepsbt', 'decoderawtransaction', 'testmempoolaccept')
TERMINAL_REASONS = {
    'INELIGIBLE': frozenset(CHECKS) | {'outpoint_txid', 'outpoint_vout'},
    'UNRESOLVED_VALIDATION': frozenset(('tip', 'addresses', 'outpoints', 'wallet_flags',
        'height', 'descriptors', 'private_keys_enabled', 'external_signer', 'avoid_reuse',
        'script_hex', 'owner', 'txid', 'vout', 'value_sats', 'confirmations', 'coinbase',
        'origin_height', 'locked', 'reserved', 'safe', 'solvable', 'gettxout_present',
        'ismine', 'duplicate_observation', 'observation', 'observation_read_failed')),
    'INCOMPLETE': frozenset(('d_without_proposal', 'proposal_missing', 'proposal_failed', 'recheck_failed')),
    'ALIASED': frozenset(('aliased',)), 'SIGNED': frozenset(('signed',)),
    'SIGNING_FAILED': frozenset(('call_error', 'call_unresolved',)),
}
OUTCOME_REASONS = {'OK': None, 'PROPOSAL': None, 'INVALID': 'proposal_invalid',
                   'FAILURE': 'rpc_error', 'ERROR': 'rpc_error', 'UNRESOLVED': 'transport_unknown'}


def token(key):
    return enc(JOURNAL_TAG, key)


def template_value(value):
    if type(value) is not dict or set(value) != {'state', 'setting', 'intent', 'mode', 'submitted_set'}:
        raise Refused('CATALOGUE')
    v = dict(value)
    if type(v['submitted_set']) is list:
        v['submitted_set'] = tuple(v['submitted_set'])
    t = Template(**v)
    if t not in templates():
        raise Refused('CATALOGUE')
    return t


def template_dict(template):
    return snapshot(asdict(template))


class Model(Profile):
    """Deterministic semantic rules also used to validate recovery's journal replay."""
    def _model_init(self):
        self._profile_init()
        self.counters = {'funding': 0, 'signing': 0}
        self.seals = {}
        self.intents = {}
        self.outcomes = {}
        self.terminals = {}
        self.keys = {}
        self.slots = {}
        self.triples = {}
        self.accepts = {}
        self.payloads = {}
        self.calls = {}
        self.signing_terminal = {}

    def _apply(self, b, content=None):
        kind = b['type']
        if kind == 'OPEN':
            self.payloads['private/open.json'] = [len(enc('paper01_o9_open_v1', content)), b['open_sha256']]
        elif kind == 'SEAL':
            self.seals[(b['kind'], b['key'])] = (content, b['sha256'])
        elif kind == 'INTENT':
            seq = b['seq']
            self.intents[seq] = b
            if b['kind'] in ('funding', 'signing'):
                self.counters[b['kind']] = b['counter']
            if b['kind'] == 'funding':
                self.keys[token(b['key'])] = (b['key'], seq, False)
                self.triples[token(b['triple'])] = seq
            if b['kind'] == 'signing':
                self.slots[b['slot']] = (b['slot'], seq, False)
            if b['kind'] == 'signing_call':
                self.calls[(b['parent'], b['index'])] = seq
        elif kind == 'OUTCOME':
            self.outcomes[b['attempt']] = b
        elif kind == 'TERMINAL':
            self.terminals[b['seq']] = b
            if b['state'] in ('SIGNED', 'SIGNING_FAILED'):
                parent = self.slots[b['key']][1]
                self.signing_terminal[parent] = b
            else:
                target = self.slots if type(b['key']) is str else self.keys
                k = b['key'] if type(b['key']) is str else token(b['key'])
                target[k] = (b['key'], b['seq'], True)
                if b['triple'] is not None and b['state'] != 'ALIASED':
                    self.triples[token(b['triple'])] = b['seq']
        elif kind == 'ACCEPT':
            self.accepts[token(b['triple'])] = b
        if kind in ('SEAL', 'OUTCOME', 'WRITE') and b['name'] is not None:
            self.payloads[b['name']] = [b['size'], b['sha256']]

        self._profile_apply(b, content)

    def _state(self, allowed=('OPEN',)):
        if self.state not in allowed:
            raise Refused('STORE_STATE')

    def _context(self, context, slot=None):
        if context == 'preparation':
            return None
        kind, key = ('validation_registry', slot) if context == 'validation' else ('context_registry', context)
        if (kind, key) not in self.seals:
            raise Refused('SEAL_MISSING')
        return self.seals[(kind, key)][0].get('tip_time')

    def _tip(self, context, slot=None):
        # Called only after the semantic admission gate, under the same lock.
        kind, key = ('validation_registry', slot) if context == 'validation' else ('context_registry', context)
        return self.seals.get((kind, key), ({}, None))[0].get('tip_time')

    def _derive(self, value, d_outcome_seq):
        t = template_value(value)
        if ((t.submitted_set != 'X_D' and d_outcome_seq is not None)
            or (t.submitted_set == 'X_D' and not integer(d_outcome_seq))):
            raise Refused('BINDING')
        self._context(t.context)
        registry = Registry.from_dict(self.seals[('context_registry', t.context)][0]['registry'])
        bound_set = None
        if t.submitted_set == 'X_D':
            outcome = next((o for o in self.outcomes.values() if o['seq'] == d_outcome_seq), None)
            source = self.intents.get(outcome['attempt']) if outcome is not None else None
            if (outcome is None or outcome['state'] != 'PROPOSAL' or source['kind'] != 'funding'
                or source['template']['mode'] != 'automatic' or source['context'] != t.context
                or source['template']['intent'] != t.intent):
                raise Refused('BINDING')
            try:
                binding = bind_exact_d(t, DOutcome(selection_key(registry, t), 'automatic', True,
                                                  outcome['selected_set']), registry)
            except Refusal as error:
                raise Refused('BINDING') from error
            if binding.status not in ('BOUND', 'BOUND_SAME_AS_X_ALL'):
                raise Refused('BINDING')
            t = binding.template
            bound_set = list(t.submitted_set)
        try:
            if t.mode == 'automatic':
                triple = list(lookup('selection', selection_key(registry, t)))
            else:
                triple = list(lookup('construction', construction_key(registry, t)))
        except Refusal as error:
            raise Refused('BINDING') from error
        return t, triple, bound_set

    def _consumption(self, key, triple):
        if token(key) in self.keys:
            raise Refused('CONSUMED')
        other = self.triples.get(token(triple))
        if other is None:
            return None
        if key['submitted_set'] != 'X_D':
            raise Refused('CONSUMED')
        if other in self.intents and other not in self.outcomes:
            raise Refused('IN_FLIGHT')
        return self.outcomes[other]['seq'] if other in self.intents else other

    def _intent(self, kind, context, slot=None, key=None, template=None, bound_set=None,
                triple=None, d_outcome_seq=None, parent=None, index=None, method=None,
                input_hash=None, counter=None):
        return dict(type='INTENT', kind=kind, context=context, slot=slot, key=key,
                    template=template, bound_set=bound_set, triple=triple,
                    d_outcome_seq=d_outcome_seq, parent=parent, index=index,
                    method=method, input_hash=input_hash, counter=counter)

    def _read(self, context, slot, method, input_hash):
        if method not in READ_METHODS:
            raise Refused('METHOD_CLASS')
        if context != 'validation' and slot is not None:
            raise Refused('SEAL_MISSING')
        self._context(context, slot)
        if not is_hash(input_hash):
            raise Refused('OUTCOME_FORM')
        self._profile_read(context, method)
        return self._intent('read', context, slot=slot, method=method, input_hash=input_hash)

    def _funding(self, template, d_outcome_seq):
        t, triple, bound = self._derive(template, d_outcome_seq)
        key = snapshot(template)
        ref = self._consumption(key, triple)
        if ref is not None:
            return self._profile_funding(dict(type='TERMINAL', key=key, triple=triple, bound_set=bound,
                        state='ALIASED', reason='aliased', ref=ref))
        if self.counters['funding'] >= 32:
            raise Refused('CAP_REACHED')
        return self._profile_funding(self._intent('funding', t.context, key=key, template=template_dict(t),
            bound_set=bound, triple=triple, d_outcome_seq=d_outcome_seq,
            method='walletcreatefundedpsbt', counter=self.counters['funding'] + 1))

    def _terminal(self, key, state, reason, d_outcome_seq):
        slot = type(key) is str
        if slot and key not in SLOTS:
            raise Refused('CATALOGUE')
        if not slot:
            t = template_value(key)
            self._profile_terminal(t.context, state)
        if d_outcome_seq is not None and (slot or t.submitted_set != 'X_D' or state == 'INCOMPLETE' or not integer(d_outcome_seq)):
            raise Refused('BINDING')
        target, ident = (self.slots, key) if slot else (self.keys, token(key))
        if ident in target:
            raise Refused('CONSUMED')
        if state not in ('INELIGIBLE', 'UNRESOLVED_VALIDATION', 'INCOMPLETE') or (slot and state != 'INCOMPLETE'):
            raise Refused('TERMINAL_STATE')
        if reason not in TERMINAL_REASONS[state]:
            raise Refused('REASON')
        triple, bound = None, None
        if state == 'INCOMPLETE':
            if slot:
                if reason not in ('proposal_missing', 'proposal_failed', 'recheck_failed'):
                    raise Refused('REASON')
            elif t.submitted_set != 'X_D' or reason != 'd_without_proposal':
                raise Refused('TERMINAL_STATE')
            else:
                self._context(t.context)
                automatic = dict(key, mode='automatic', submitted_set=None)
                row = self.keys.get(token(automatic))
                if not self._d_ended(row):
                    raise Refused('BINDING')
        else:
            t, triple, bound = self._derive(key, d_outcome_seq)
            ref = self._consumption(key, triple)
            if ref is not None:
                return dict(type='TERMINAL', key=key, triple=triple, bound_set=bound,
                            state='ALIASED', reason='aliased', ref=ref)
        return dict(type='TERMINAL', key=key, triple=triple, bound_set=bound,
                    state=state, reason=reason, ref=None)

    def _d_ended(self, row):
        if row is None:
            return False
        if row[2]:
            return self.terminals[row[1]]['state'] in ('INELIGIBLE', 'UNRESOLVED_VALIDATION')
        return row[1] in self.outcomes and self.outcomes[row[1]]['state'] != 'PROPOSAL'

    def _accept(self, key, triple, outcome, psbt_hash, observed_digest, generation, observation=None):
        if not integer(outcome):
            raise Refused('ACCEPT')
        b = next((v for v in self.outcomes.values() if v['seq'] == outcome), None)
        intent = self.intents.get(b['attempt']) if b is not None else None
        if (b is None or b['state'] != 'PROPOSAL' or intent['kind'] != 'funding'
            or intent['triple'] != triple or intent['key'] != key
            or psbt_hash != b['output_hash'] or token(triple) in self.accepts
            or not is_hash(observed_digest) or not integer(generation)):
            raise Refused('ACCEPT')
        return self._profile_accept(dict(type='ACCEPT', key=key, triple=triple, outcome=outcome,
                    normalized_psbt_sha256=psbt_hash, observed_digest=observed_digest, generation=generation), observation)

    def _signing(self, slot, start):
        if slot not in SLOTS or slot in self.slots:
            raise Refused('CONSUMED')
        kind = 'preparation_psbt' if slot == 'preparation' else 'validation_registry'
        if (kind, slot) not in self.seals:
            raise Refused('SEAL_MISSING')
        if slot == 'preparation':
            expected = self.seals[(kind, slot)][0]['normalized_psbt_sha256']
        else:
            ref = SLOT_REFS[SLOTS.index(slot)]
            matches = [a for a in self.accepts.values() if self._proposal_matches(a, ref)]
            if len(matches) != 1:
                raise Refused('CHAIN')
            expected = matches[0]['normalized_psbt_sha256']
        if start != expected:
            raise Refused('CHAIN')
        if self.counters['signing'] >= 4:
            raise Refused('CAP_REACHED')
        return self._intent('signing', 'preparation' if slot == 'preparation' else 'validation',
                            slot=slot, input_hash=start, counter=self.counters['signing'] + 1)

    def _proposal_matches(self, accept, ref):
        t = accept['key']
        return (t['state'] + '-' + t['setting'] == ref['context'] and t['intent'] == ref['intent']
                and t['mode'] == ref['mode'] and (ref['mode'] != 'exact' or t['submitted_set'] == ref['set']))

    def _call(self, attempt, index, method, input_hash):
        if not integer(attempt) or not integer(index, 1):
            raise Refused('CONSUMED')
        parent = self.intents.get(attempt)
        if (parent is None or parent['kind'] != 'signing' or attempt in self.signing_terminal
            or not integer(index, 1) or index > 4):
            raise Refused('CONSUMED')
        if (attempt, index) in self.calls: raise Refused('CONSUMED')
        issued = [i for (p, i) in self.calls if p == attempt]
        if index != len(issued) + 1:
            raise Refused('CONSUMED')
        if index > 1:
            previous = self.outcomes.get(self.calls[(attempt, index - 1)])
            if previous is None or previous['state'] != 'OK':
                raise Refused('CONSUMED')
        expected = parent['input_hash'] if index == 1 else self.outcomes[self.calls[(attempt, 1 if index == 2 else 2)]]['output_hash']
        if method != CALL_METHODS[index - 1] or input_hash != expected:
            raise Refused('CHAIN')
        return self._intent('signing_call', parent['context'], slot=parent['slot'],
                            parent=attempt, index=index, method=method, input_hash=input_hash)

    def _outcome(self, attempt, state, payload, output_hash, selected_set, reason):
        if not integer(attempt):
            raise Refused('COMPLETED')
        intent = self.intents.get(attempt)
        if intent is None or attempt in self.outcomes or intent['kind'] == 'signing':
            raise Refused('COMPLETED')
        if self.profile and intent['context'] in QUOTE_CONTEXTS and intent['kind'] in ('read', 'funding'):
            if any(v is not None for v in (state, output_hash, selected_set, reason)) or payload is not None and type(payload) is not bytes:
                raise Refused('OUTCOME_FORM')
            state, reason, output_hash, selected_set = self._derived_outcome(intent, payload if payload is not None and len(payload) <= 262144 else None)
        funding = intent['kind'] == 'funding'
        states = ('PROPOSAL', 'INVALID', 'FAILURE', 'UNRESOLVED') if funding else ('OK', 'ERROR', 'UNRESOLVED')
        if state not in states or reason != OUTCOME_REASONS[state] or (payload is not None and type(payload) is not bytes):
            raise Refused('OUTCOME_FORM')
        needs_hash = state == 'PROPOSAL' or (intent['kind'] == 'signing_call' and intent['index'] in (1, 2) and state == 'OK')
        if (needs_hash and not is_hash(output_hash)) or (not needs_hash and output_hash is not None):
            raise Refused('OUTCOME_FORM')
        auto = state == 'PROPOSAL' and intent['template']['mode'] == 'automatic'
        if auto:
            if (type(selected_set) is not list or not selected_set or any(type(s) is not str for s in selected_set)
                or selected_set != sorted(set(selected_set))):
                raise Refused('OUTCOME_FORM')
        elif selected_set is not None:
            raise Refused('OUTCOME_FORM')
        if state == 'PROPOSAL' and payload is None:
            raise Refused('OUTCOME_FORM')
        return dict(type='OUTCOME', attempt=attempt, state=state, name=None,
                    size=len(payload) if payload is not None else None,
                    sha256=digest(payload) if payload is not None else None,
                    output_hash=output_hash, selected_set=selected_set, reason=reason)

    def _derived_outcome(self, intent, payload):
        if intent['kind'] == 'read':
            state, reason = derive.read_state(payload, intent['seq'])
            return state, reason, None, None
        decision = derive.funding(self, intent, payload)
        return tuple(decision[k] for k in ('state', 'reason', 'output_hash', 'selected_set'))

    def in_flight(self):
        return [s for s, b in self.intents.items() if
                (b['kind'] == 'signing' and s not in self.signing_terminal)
                or (b['kind'] != 'signing' and s not in self.outcomes)]

    def manifest(self, last_seq):
        return dict(counters=dict(self.counters), last_seq=dict(last_seq),
                    payloads=sorted([name, *v] for name, v in self.payloads.items() if name != 'manifest.json'))


class Ledger(Model, Store):
    def _apply(self, body, content=None):
        Model._apply(self, body, self.guard.record if body['type'] == 'OPEN' else content)

    def _reading(self):
        if self.state in ('CLOSED', 'RECOVERED'):
            self.guard.clock()  # observe the call without changing the final guard
            raise Refused('STORE_STATE')
        try:
            return self.guard.read()
        except Refused as error:
            self._stop(error.code)
            raise

    def _checked(self, reading, op, tip=None):
        reason = self.guard.check(reading, op, tip)
        if reason is not None:
            self._stop(reason)
            raise Refused(reason)

    def _begin(self, b, reading, op):
        self._checked(reading, op, self._tip(b.get('context', 'preparation'), b.get('slot')))
        if b['type'] == 'TERMINAL':
            return self._append(b)
        seq = self.seq
        if b['kind'] in ('read', 'funding', 'signing'):
            self._hold(seq, b['kind'] == 'signing')
        owner = b['parent'] if b['kind'] == 'signing_call' else seq
        b.update(wall_ns=reading[0], mono_ns=reading[1], remaining_ns=self.guard.remaining(reading))
        return self._append(b, owner=owner)

    def begin_read(self, context, slot, method, input_hash):
        with self.lock:
            reading = self._reading()
            self._state()
            return self._begin(self._read(context, slot, method, input_hash), reading, 'begin_read')

    def begin_funding(self, template, d_outcome_seq=None):
        with self.lock:
            reading = self._reading()
            self._state()
            b = self._funding(template, d_outcome_seq)
            if b['type'] == 'TERMINAL':
                t = template_value(template)
                self._checked(reading, 'begin_funding', self._context(t.context))
                result = self._append(b)
                self._comparison_stop(result)
                return result
            return self._begin(b, reading, 'begin_funding')

    def begin_signing(self, slot, start):
        with self.lock:
            reading = self._reading()
            self._state()
            return self._begin(self._signing(slot, start), reading, 'begin_signing')

    def begin_signing_call(self, attempt, index, method, input_hash):
        with self.lock:
            reading = self._reading()
            self._state()
            return self._begin(self._call(attempt, index, method, input_hash), reading, 'begin_signing_call')

    def record_terminal(self, key, state, reason, d_outcome_seq=None):
        with self.lock:
            self._state()
            return self._append(self._terminal(key, state, reason, d_outcome_seq))

    def seal(self, kind, key, content):
        with self.lock:
            reading = self._reading()
            self._state()
            if (kind, key) in self.seals:
                raise Refused('CONSUMED')
            content = validate_seal(kind, key, content)
            self._checked(reading, 'seal')
            raw = enc(SEAL_TAG, content)
            name = 'private/seal-%d.json' % self.seq
            if len(raw) > 262144:
                raise Refused('PAYLOAD_FORM')
            return self._write_reference(dict(type='SEAL', kind=kind, key=key, name=name,
                                     size=len(raw), sha256=digest(raw)), raw, content)

    def record_accept(self, key, triple, outcome, psbt_hash, observed_digest, generation, observation=None):
        with self.lock:
            reading = self._reading()
            self._state()
            b = self._accept(key, triple, outcome, psbt_hash, observed_digest, generation, observation)
            self._checked(reading, 'record_accept', self._context(template_value(key).context))
            return self._append(b)

    def complete(self, attempt, state=None, payload=None, output_hash=None, selected_set=None, reason=None):
        with self.lock:
            reading = self._reading()
            self._state(('OPEN', 'STOPPED'))
            b = self._outcome(attempt, state, payload, output_hash, selected_set, reason)
            intent = self.intents[attempt]
            stop = self.guard.check(reading, 'complete', self._context(intent['context'], intent['slot']))
            owner = intent['parent'] if intent['kind'] == 'signing_call' else attempt
            b.update(wall_ns=reading[0], mono_ns=reading[1])
            name = 'private/out-%d.json' % self.seq
            if payload is not None and len(payload) <= 262144:
                b['name'] = name
            frame(dict(b, seq=self.seq))  # reject oversized bodies before any payload/charge
            payload_stop = None
            if payload is not None:
                try:
                    kept = self._payload(name, payload, owner, defer_stop=True)
                    if kept == 'ALLOCATION_MODEL':
                        payload_stop = kept
                except Refused as error:
                    if error.code not in ('FS_ERROR', 'STORE_IDENTITY', 'OVERWRITE_ATTEMPT'):
                        raise
                    payload_stop, b['name'] = error.code, None
            profiled = self.profile and intent['context'] in QUOTE_CONTEXTS and intent['kind'] in ('read', 'funding')
            kept_raw = payload if b['name'] is not None else None
            if profiled:
                b['state'], b['reason'], b['output_hash'], b['selected_set'] = self._derived_outcome(intent, kept_raw)
            result = self._append(b, content=kept_raw, owner=owner)
            if intent['kind'] == 'signing_call':
                if state != 'OK' or intent['index'] == 4:
                    ok = state == 'OK'
                    self._append(dict(type='TERMINAL', key=intent['slot'], triple=None, bound_set=None,
                        state='SIGNED' if ok else 'SIGNING_FAILED',
                        reason='signed' if ok else ('call_error' if state == 'ERROR' else 'call_unresolved'),
                        ref=result), owner=owner)
                    self.holds.pop(owner, None)
            else:
                self.holds.pop(owner, None)
            if payload_stop is not None:
                self._stop(payload_stop)
            elif self.state == 'OPEN':
                decision = derive.funding(self, intent, kept_raw) if profiled and intent['kind'] == 'funding' else None
                if decision is not None and decision['stop'] is not None:
                    self._stop(decision['stop'], decision['check'], result)
                elif not self._comparison_stop(result) and stop is not None:
                    self._stop(stop)
            return result

    def write_sanitized(self, payload):
        with self.lock:
            reading = self._reading()
            self._state(('OPEN', 'STOPPED'))
            self._checked(reading, 'write_sanitized')
            if type(payload) is not bytes:
                raise Refused('PAYLOAD_FORM')
            name = 'sanitized/s-%d.json' % self.seq
            frame(dict(type='WRITE', seq=self.seq, name=name, size=len(payload),
                       sha256=digest(payload), purpose='sanitized'))
            if not self._payload(name, payload):
                raise Refused('PAYLOAD_FORM')
            return self._append(dict(type='WRITE', name=name, size=len(payload),
                                     sha256=digest(payload), purpose='sanitized'))

    def close(self):
        with self.lock:
            reading = self._reading()
            self._state(('OPEN', 'STOPPED'))
            if self.in_flight():
                raise Refused('IN_FLIGHT')
            self._checked(reading, 'close')
            raw = enc(MANIFEST_TAG, self.manifest(self.last_seq))
            if not self._payload('manifest.json', raw):
                raise Refused('PAYLOAD_FORM')
            self._append(dict(type='WRITE', name='manifest.json', size=len(raw),
                              sha256=digest(raw), purpose='manifest'))
            seq = self._append(dict(type='CLOSE', manifest_sha256=digest(raw),
                funding=self.counters['funding'], signing=self.counters['signing'],
                last_dispatch_seq=self.last_seq['dispatch.log'], last_failure_seq=self.last_seq['failure.reserve']))
            self.state = 'CLOSED'
            return seq

    def _comparison_stop(self, seq):
        row = self._comparisons.get(seq)
        if self.state == 'OPEN' and row is not None and row[2] == 'structural':
            self._stop('O9_ASYMMETRY', next(v[0] for v in row[3] if v[1] == 'structural'), seq)
            return True
        return False

    def _gate_frame(self, context, generation, source, target, reading, reads=None, observation=None, raw=None):
        fields = dict(type='GATE', context=context, generation=generation,
            reads=[] if reads is None else reads, observation=observation,
            name=None, size=None, sha256=None, wall_ns=reading[0], mono_ns=reading[1])
        fields.update({'from': source, 'to': target})
        self._room(MAX_FRAME)
        if raw is not None:
            fields.update(name='private/gate-%d.json' % self.seq, size=len(raw), sha256=digest(raw))
            return self._write_reference(fields, raw, raw)
        return self._append(fields)

    def _identity_stop(self, context, generation, purpose, raw, detail):
        self._room(MAX_FRAME)
        fields = dict(type='EVIDENCE', context=context, generation=generation, purpose=purpose,
            name='private/ev-%d.json' % self.seq, size=len(raw), sha256=digest(raw))
        seq = self._write_reference(fields, raw, raw)
        self._stop('IDENTITY_MISMATCH', detail, seq)
        raise Refused('IDENTITY_MISMATCH')

    def gate_restore(self, context, attestation):
        with self.lock:
            reading = self._reading()
            self._state()
            self._profile_required()
            generation, detail = self._restore(context, attestation)
            self._checked(reading, 'seal', self._tip(context))
            if detail is not None:
                return self._identity_stop(context, generation, 'restore', attestation, detail)
            return self._gate_frame(context, generation, 'INACTIVE', 'RESTORED', reading, raw=attestation)

    def recheck(self, context, attestation):
        with self.lock:
            reading = self._reading()
            self._state()
            self._profile_required()
            generation, detail = self._recheck(context, attestation)
            self._checked(reading, 'seal', self._tip(context))
            if detail is not None:
                return self._identity_stop(context, generation, 'recheck', attestation, detail)
            return None

    def observe(self, context, reads):
        with self.lock:
            reading = self._reading()
            self._state()
            self._profile_required()
            b = self._observe(context, reads)
            self._checked(reading, 'seal', self._tip(context))
            self._room(MAX_FRAME)
            seq = self._append(b)
            if b['status'] != 'match':
                self._stop('QUOTE_SIDE_EFFECT', 'observation_incomplete' if b['status'] == 'incomplete' else b['detail'], seq)
                raise Refused('QUOTE_SIDE_EFFECT')
            return seq

    def gate_ready(self, context, reads, observation):
        with self.lock:
            reading = self._reading()
            self._state()
            self._profile_required()
            generation, (detail, evidence) = self._ready(context, reads, observation)
            if detail is not None:
                self._stop('READINESS_FAILURE', detail, evidence)
                raise Refused('READINESS_FAILURE')
            self._checked(reading, 'seal', self._tip(context))
            if reading[0] - self._tip(context) * 1000000000 > 82800000000000:
                self._stop('TIP_AGE')
                raise Refused('TIP_AGE')
            return self._gate_frame(context, generation, 'RESTORED', 'READY', reading, reads, observation)

    def check_eligibility(self, template, d_outcome_seq=None, observation=None, reads=None):
        with self.lock:
            reading = self._reading()
            self._state()
            self._profile_required()
            b = self._eligibility(template, d_outcome_seq, observation, reads)
            self._checked(reading, 'seal', self._tip(template_value(template).context))
            self._room(2 * MAX_FRAME)
            seq = self._append(b)
            if b['status'] != 'ELIGIBLE':
                self._append(dict(type='TERMINAL', key=b['key'], triple=b['triple'], bound_set=b['bound_set'],
                    state=b['status'], reason=b['check'], ref=seq))
            return seq

    def gate_done(self, context, observation):
        with self.lock:
            reading = self._reading()
            self._state()
            self._profile_required()
            generation = self._done(context, observation)
            self._checked(reading, 'seal', self._tip(context))
            return self._gate_frame(context, generation, 'READY', 'DONE', reading, observation=observation)

    def outcome_of(self, attempt):
        with self.lock:
            return super().outcome_of(attempt)

    def unreferenced_reads(self):
        with self.lock:
            return super().unreferenced_reads()

    def is_profiled(self):
        with self.lock:
            return bool(self.profile)

    def registry_of(self, context):
        with self.lock:
            return snapshot(self.seals.get(('context_registry', context), (None,))[0])

    def attempt_of(self, seq):
        with self.lock:
            if not integer(seq):
                return None
            if seq in self.intents:
                return dict(type='INTENT', body=snapshot(self.intents[seq]))
            if seq in self.terminals:
                return dict(type='TERMINAL', body=snapshot(self.terminals[seq]))
            return None

    def read_status_of(self, seq):
        with self.lock:
            if (not integer(seq) or seq not in self.outcomes
                or self.intents[seq]['kind'] != 'read'):
                return None
            _, error = derive.projected(self, seq)
            return dict(state=self.outcomes[seq]['state'], projection_ok=error is None, error=error)

    def raw_error_of(self, attempt):
        with self.lock:
            if (not integer(attempt) or attempt not in self.outcomes
                or self.intents[attempt]['kind'] != 'funding'):
                return None
            raw = self.raw_responses.get(attempt)
            try:
                response = derive.parse_response(raw, attempt)
            except Refusal:
                return None
            error = response.get('error')
            if (response.get('result') is None and type(error) is dict
                and type(error.get('code')) is derive.IntegerToken
                and error['code'].as_tuple().exponent == 0 and type(error.get('message')) is str):
                return snapshot(dict(code=int(error['code']), message=error['message']))
            return None

    def observation_of(self, seq):
        with self.lock:
            return snapshot(self.observations.get(seq)) if integer(seq) else None

    def eligibility_of(self, seq):
        with self.lock:
            return snapshot(self.eligibilities.get(seq)) if integer(seq) else None

    def gate_state(self, context):
        with self.lock:
            gate = self.gates.get(context, {})
            state = gate.get('to', 'INACTIVE')
            if self.state == 'STOPPED' and state in ('RESTORED', 'READY'):
                state = 'INVALIDATED'
            return dict(state=state, generation=gate.get('generation'))

    def comparisons(self):
        with self.lock:
            return snapshot([row for _, row in sorted(self._comparisons.items())])

    def _disposition(self, key):
        row = self.keys.get(token(key))
        if row is None:
            return None
        _, seq, terminal = row
        body = self.terminals[seq] if terminal else self.outcomes.get(seq)
        if body is None:
            return None
        binding = body if terminal else self.intents[seq]
        return dict(disposition='terminal' if terminal else 'outcome', ref=body['seq'],
            state=body['state'], reason=body['reason'], triple=binding['triple'],
            bound_set=binding['bound_set'], output_hash=body.get('output_hash'),
            selected_set=body.get('selected_set'),
            alias_of=body['ref'] if body['state'] == 'ALIASED' else None)

    def disposition_of(self, key):
        with self.lock:
            return snapshot(self._disposition(key))

    def record_of(self, key):
        with self.lock:
            if self._disposition(key) is None:
                raise Refused('RECORD_MISSING')
            return derive.record(self, key)

    def funding_params_of(self, attempt_seq):
        with self.lock:
            intent = self.intents.get(attempt_seq) if integer(attempt_seq) else None
            if intent is None or intent['kind'] != 'funding':
                return None
            return snapshot(derive.funding_request(self, intent)[1].params)

    def live_snapshot(self):
        with self.lock:
            result = self._profile_result(live=True)
            result.pop('profile')
            unwritten = self.state == 'STOPPED' and self.stop_body is None
            result.update(state=self.state, stop_reason=self.stop_reason, stop_unwritten=unwritten,
                owed_stop=[self.stop_reason] if unwritten else None,
                accepts=[[b.get(k) for k in ('key', 'triple', 'outcome', 'normalized_psbt_sha256',
                    'observed_digest', 'generation', 'observation')] for _, b in sorted(self.accepts.items())])
            for gate in result['gates']:
                gate[2] = self.gate_state(gate[0])['state']
            if unwritten:
                result['after_stop_dispatch'] = 'unknown'
            return snapshot(result)
