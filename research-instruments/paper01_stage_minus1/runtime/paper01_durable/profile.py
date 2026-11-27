"""Profile admission and replay rules, without file access, clock reads or transport."""
from paper01_runtime.inventory import QUOTE_CONTEXTS
from .common import Refused, PROFILE, SIGNING_PROFILE, QUOTE_REASONS, enc, digest, integer, snapshot, terminal_frame
from .seals import SLOTS
from . import derive, derive_signing


def ident(value):
    return enc('paper01_o9_journal_v1', value)


class Profile:
    def _profile_init(self):
        self.profile = False
        self.signing_profile = False
        self.gates = {}
        self.gate_reads = set()
        self.restored = {}
        self.gate_payloads = {}
        self.observations = {}
        self.eligibilities = {}
        self.evidences = {}
        self.raw_responses = {}
        self._comparisons = {}
        self.stop_body = None

    def _profile_apply(self, b, content):
        kind = b['type']
        if kind == 'OPEN':
            self.profile = content.get('profile') in (PROFILE, SIGNING_PROFILE)
            self.signing_profile = content.get('profile') == SIGNING_PROFILE
        if kind == 'GATE':
            self.gate_reads.update(b['reads'])
            self.gates[b['context']] = b
            if b['to'] == 'RESTORED':
                self.restored[b['context']] = b
                self.gate_payloads[b['seq']] = content
        if kind == 'OBSERVATION':
            self.observations[b['seq']] = b
        if kind == 'ELIGIBILITY':
            self.eligibilities[b['seq']] = b
        if kind == 'EVIDENCE':
            self.evidences[b['seq']] = (b, content)
        if kind == 'OUTCOME':
            self.raw_responses[b['attempt']] = content
        if kind == 'STOP':
            self.stop_body = b
        if kind in ('GATE', 'EVIDENCE'):
            if b['name'] is not None:
                self.payloads[b['name']] = [b['size'], b['sha256']]
        if self.profile and (kind == 'TERMINAL' and b['state'] == 'ALIASED' or kind == 'OUTCOME' and self.intents[b['attempt']]['kind'] == 'funding'):
            row = derive.comparison_for(self, b)
            if row is not None:
                self._comparisons[b['seq']] = row

    def _profile_required(self):
        if not self.profile:
            raise Refused('PROFILE')

    def _signing_gate(self, context):
        return self.signing_profile and context in SLOTS

    def _gate(self, context, states):
        signing = self._signing_gate(context)
        if type(context) is not str or not signing and context not in QUOTE_CONTEXTS:
            raise Refused('GATE')
        state = self.gates.get(context, {}).get('to', 'INACTIVE')
        if state not in states:
            raise Refused('GATE')
        if signing:
            return 0 if context == 'preparation' else 8 + SLOTS.index(context)
        return QUOTE_CONTEXTS.index(context) + 1

    def _restore(self, context, raw):
        generation = self._gate(context, ('INACTIVE',))
        if self._signing_gate(context):
            return generation, self._signing_attestation(context, generation, raw)
        self._context(context)
        if any(self.gates.get(c, {}).get('to') != 'DONE' for c in QUOTE_CONTEXTS[:generation - 1]):
            raise Refused('GATE')
        r = derive.registry(self, context).record
        if (any(k not in r for k in ('tip', 'history', 'addresses', 'outpoints', 'intents', 'wallet_flags', 'mempool_size', 'effective_settings'))
            or type(r['tip']) is not dict or 'hash' not in r['tip'] or 'height' not in r['tip']):
            raise Refused('MISSING_ASSUMPTION')
        derive.attestation(raw)
        return generation, derive.attestation_detail(raw, context, generation, self.guard.record, r)

    def _signing_attestation(self, gate, generation, raw, restored=None):
        prep = gate == 'preparation'
        key = ('preparation_config' if prep else 'validation_registry', gate)
        if key not in self.seals:
            raise Refused('SEAL_MISSING')
        if not prep and len(self._slot_accepts(gate)) != 1:
            raise Refused('GATE')
        seal = self.seals[key][0]
        return derive.attestation_detail(raw, 'preparation' if prep else 'validation',
            generation, self.guard.record, seal if prep else seal['registry'], restored)

    def _recheck(self, context, raw):
        generation = self._gate(context, ('RESTORED', 'READY'))
        derive.attestation(raw)
        restored = self.gate_payloads[self.restored[context]['seq']]
        if self._signing_gate(context):
            return generation, self._signing_attestation(context, generation, raw, restored)
        return generation, derive.attestation_detail(raw, context, generation, self.guard.record, derive.registry(self, context).record, restored)

    def _profile_read(self, context, method):
        if self.profile and context in QUOTE_CONTEXTS:
            self._gate(context, ('RESTORED', 'READY'))
            allowed = set(derive.OBS_METHODS) | {'getaddressinfo'}
            if self.gates[context]['to'] == 'RESTORED':
                allowed |= set(derive.READY_METHODS) | {'getrawtransaction'}
            else:
                allowed |= {'gettxout'}
            if method not in allowed:
                raise Refused('GATE')

    def _latest(self, context):
        return max((seq for seq, o in self.observations.items() if o['context'] == context), default=None)

    def _current(self, context, seq, acceptance=False):
        if not integer(seq) or seq != self._latest(context) or self.observations[seq]['status'] != 'match':
            return False
        for s, i in self.intents.items():
            if i['kind'] != 'funding' or i['context'] != context:
                continue
            o = self.outcomes.get(s)
            if o is not None and o['seq'] > seq:
                return False
            if acceptance and (s > seq or o is None):
                return False
        return True

    def _window(self, context, first):
        return not any(i['context'] == context and i['kind'] == 'funding' and
            (s > first or s < first and (s not in self.outcomes or self.outcomes[s]['seq'] > first)) for s, i in self.intents.items())

    def _reads(self, context, reads, specs, after, prefix=False, reuse=False, ordered=False):
        if (type(reads) is not list or any(not integer(s) for s in reads) or not reads
            or (reads != sorted(set(reads)) if ordered else len(set(reads)) != len(reads))
            or len(reads) > len(specs) or not prefix and len(reads) != len(specs)):
            raise Refused('READS_FORM')
        signing = self._signing_gate(context)
        r = None if signing else derive.registry(self, context).record
        for n, (seq, (method, slots)) in enumerate(zip(reads, specs)):
            i = self.intents.get(seq)
            if (i is None or i['kind'] != 'read' or self._read_gate(i) != context or seq not in self.outcomes or seq <= after
                or i['method'] != method or i['input_hash'] != (slots if signing else derive.params_digest(r, context, method, slots))):
                raise Refused('READS_FORM')
            if reuse and any(seq in o['reads'] for o in self.observations.values()):
                raise Refused('READS_FORM')
            if prefix:
                _, error = derive.projected(self, seq)
                if error:
                    if n != len(reads) - 1:
                        raise Refused('READS_FORM')
                    return
        if len(reads) != len(specs):
            raise Refused('READS_FORM')

    def _observe(self, context, reads):
        if self._signing_gate(context):
            raise Refused('GATE')
        generation = self._gate(context, ('RESTORED', 'READY'))
        r = derive.registry(self, context).record
        self._reads(context, reads, derive.observation_specs(r, context), self.restored[context]['seq'], prefix=True, reuse=True, ordered=True)
        if not self._window(context, reads[0]):
            raise Refused('STALE_STATE')
        status, detail, hashed, _ = derive.observation(self, context, reads)
        return dict(type='OBSERVATION', context=context, generation=generation, reads=reads, status=status, detail=detail, observed_digest=hashed)

    def _ready(self, context, reads, observation):
        generation = self._gate(context, ('RESTORED',))
        if self._signing_gate(context):
            if observation is not None:
                raise Refused('READS_FORM')
            self._reads(context, reads, derive_signing.readiness_specs(self, context),
                        self.restored[context]['seq'], ordered=True)
            for seq in reads:
                detail = derive_signing.readiness_one(self, context, seq)
                if detail is not None:
                    return generation, (detail, seq)
            return generation, (None, None)
        r = derive.registry(self, context).record
        self._reads(context, reads, derive.readiness_specs(r), self.restored[context]['seq'])
        if not self._current(context, observation):
            raise Refused('STALE_STATE')
        return generation, derive.readiness(self, context, reads, self.guard.record)

    def _profile_funding(self, b):
        if not self.profile:
            return b
        context = b['context'] if b['type'] == 'INTENT' else b['key']['state'] + '-' + b['key']['setting']
        self._gate(context, ('READY',))
        if b['type'] == 'TERMINAL':
            return b
        observation = self._latest(context)
        if not self._current(context, observation):
            raise Refused('OBSERVATION_DUE')
        if b['template']['mode'] == 'exact' and not any(e['key'] == b['key'] and e['observation'] == observation and e['status'] == 'ELIGIBLE' for e in self.eligibilities.values()):
            raise Refused('ELIGIBILITY_DUE')
        _, request = derive.funding_request(self, b)
        b['input_hash'] = digest(derive.canon(request.params))
        return b

    def _eligibility(self, template, d, observation, reads):
        t, triple, bound = self._derive(template, d)
        if t.mode != 'exact':
            raise Refused('CATALOGUE')
        context = t.context
        self._gate(context, ('READY',))
        if self._consumption(template, triple) is not None:
            raise Refused('ALIAS')
        if not self._current(context, observation):
            raise Refused('STALE_STATE')
        material = dict(state=t.state, setting=t.setting, intent=t.intent, mode=t.mode, submitted_set=t.submitted_set)
        r = derive.registry(self, context).record
        specs = [('gettxout', dict(txid=c['txid'], n=c['vout'])) for c in derive.submitted(r, material)]
        self._reads(context, reads, specs, observation)
        status, check = derive.eligibility(self, context, material, observation, reads)
        return dict(type='ELIGIBILITY', key=template, triple=triple, bound_set=bound, observation=observation, reads=reads, status=status, check=check)

    def _eligibility_terminal(self, b, seq):
        return terminal_frame(b['key'], b['status'], b['check'], seq, b['triple'], b['bound_set'])

    def _profile_terminal(self, context, state):
        if self.profile:
            if state in ('INELIGIBLE', 'UNRESOLVED_VALIDATION'):
                raise Refused('TERMINAL_STATE')
            self._gate(context, ('READY',))

    def _profile_accept(self, b, observation):
        if not self.profile:
            if observation is not None:
                raise Refused('ACCEPT')
            return b
        context = b['key']['state'] + '-' + b['key']['setting']
        generation = self._gate(context, ('READY',))
        if generation != b['generation']:
            raise Refused('GATE')
        if b['key']['mode'] == 'automatic':
            exact = dict(b['key'], mode='exact', submitted_set='X_D')
            row = self.keys.get(ident(exact))
            if row is None or not row[2] and row[1] not in self.outcomes:
                raise Refused('COMPARISON_DUE')
        if not self._current(context, observation, True) or b['observed_digest'] != self.observations[observation]['observed_digest']:
            raise Refused('STALE_STATE')
        b['observation'] = observation
        return b

    def _done(self, context, observation):
        generation = self._gate(context, ('READY',))
        if self._signing_gate(context):
            prep = context == 'preparation'
            if any(self._read_gate(self.intents[s]) == context for s in self.in_flight()):
                raise Refused('IN_FLIGHT')
            if observation is not None or context not in self.slots:
                raise Refused('GATE')
            terminal = self.signing_terminal.get(self.slots[context][1])
            if terminal is None or prep and terminal['state'] != 'SIGNED':
                raise Refused('GATE')
            if prep:
                sent = next((o['seq'] for s, o in self.outcomes.items()
                             if self.intents[s]['method'] == 'sendrawtransaction' and o['state'] == 'OK'), None)
                mined = [s for s, i in self.intents.items() if
                         sent is not None and s > sent and i['method'] == 'generatetoaddress']
                if len(mined) != 1 or len(derive_signing.ok_result(self, mined[0]) or []) != 1:
                    raise Refused('GATE')
            return generation
        if any(s in self.in_flight() for s, i in self.intents.items() if i['context'] == context):
            raise Refused('IN_FLIGHT')
        if not self._current(context, observation, True):
            raise Refused('STALE_STATE')
        return generation

    def outcome_of(self, attempt):
        return snapshot(self.outcomes.get(attempt)) if integer(attempt) else None

    def unreferenced_reads(self):
        referenced = set()
        for b in list(self.gates.values()) + list(self.observations.values()) + list(self.eligibilities.values()):
            referenced.update(b['reads'])
        # Readiness GATEs remain referenced after DONE.
        referenced.update(getattr(self, 'gate_reads', set()))
        if self.stop_body is not None:
            referenced.add(self.stop_body.get('evidence_ref'))
        return sorted(s for s, i in self.intents.items() if i['kind'] == 'read' and s in self.outcomes and s not in referenced)

    def _profile_result(self, live=False):
        fundings = []
        for s, i in sorted(self.intents.items()):
            if i['kind'] != 'funding' or i['context'] not in QUOTE_CONTEXTS:
                continue
            o = self.outcomes.get(s)
            decision = None
            if o is not None and (not live or o['state'] == 'INVALID'):
                decision = derive.funding(self, i, self.raw_responses.get(s))
            post = next(([n, b['status']] for n, b in sorted(self.observations.items()) if b['context'] == i['context'] and o is not None and b['reads'][0] > o['seq']), None)
            fundings.append([s, i['key'], o['state'] if o else 'DERIVED_UNRESOLVED', decision['stop'] if decision else None, post])
        stopped = self.stop_body
        result = dict(profile=PROFILE,
            gates=[[c, b['generation'], 'INVALIDATED' if stopped is not None and b['to'] in ('RESTORED', 'READY') else b['to']] for c, b in sorted(self.gates.items(), key=lambda row: row[1]['generation'])],
            observations=[[s, b['context'], b['status'], b['detail'], b['observed_digest']] for s, b in sorted(self.observations.items())],
            eligibility=[[s, b['key'], b['status'], b['check']] for s, b in sorted(self.eligibilities.items())],
            fundings=fundings, comparisons=[v for s, v in sorted(self._comparisons.items())],
            stop=None if stopped is None else [stopped['reason'], stopped['detail'], stopped['evidence_ref']],
            owed_stop=sorted(self.pending_stop) if getattr(self, 'pending_stop', None) is not None else None,
            after_stop_dispatch=sorted(s for s, i in self.intents.items() if stopped is not None and i['kind'] in ('read', 'funding') and s < stopped['seq'] and (s not in self.outcomes or self.outcomes[s]['seq'] > stopped['seq'])),
            unreferenced_reads=self.unreferenced_reads())
        if self.signing_profile:
            result['profile'] = SIGNING_PROFILE
            if stopped is not None:
                result['after_stop_dispatch'] = sorted(result['after_stop_dispatch'] + [
                    s for s, i in self.intents.items() if i['kind'] in ('signing_call', 'mutation')
                    and s < stopped['seq'] and (s not in self.outcomes or self.outcomes[s]['seq'] > stopped['seq'])])
        return result

    def _new_frame(self, b, raw):
        self._profile_required()
        context = b.get('context')
        kind = b['type']
        expected = dict(b)
        expected.pop('seq')
        if kind == 'GATE':
            reading = (b['wall_ns'], b['mono_ns'])
            if b['to'] == 'RESTORED':
                generation, detail = self._restore(context, raw)
                if detail is not None:
                    raise Refused('GATE')
                source, reads, observation = 'INACTIVE', [], None
            elif b['to'] == 'READY':
                generation, (detail, _) = self._ready(context, b['reads'], b['observation'])
                tip = self._tip(context)
                if detail is not None or (tip is not None and reading[0] - tip * 1000000000 > 82800000000000):
                    raise Refused('GATE')
                source, reads, observation = 'RESTORED', b['reads'], b['observation']
            elif b['to'] == 'DONE':
                generation = self._done(context, b['observation'])
                source, reads, observation = 'READY', [], b['observation']
            else:
                raise Refused('GATE')
            if self.guard.check(reading, 'seal', self._tip(context)) is not None:
                raise Refused('GATE')
            expected.update(generation=generation, reads=reads, observation=observation)
            expected['from'] = source
            if b['to'] != 'RESTORED':
                expected.update(name=None, size=None, sha256=None)
        elif kind == 'OBSERVATION':
            expected = self._observe(context, b['reads'])
        elif kind == 'ELIGIBILITY':
            d = self._bound_source(b['key'])
            expected = self._eligibility(b['key'], d, b['observation'], b['reads'])
            if expected['status'] != 'ELIGIBLE':
                self.pending_eligibility = self._eligibility_terminal(expected, b['seq'])
        elif kind == 'EVIDENCE':
            if b['purpose'] == 'restore':
                generation, detail = self._restore(context, raw)
            elif b['purpose'] == 'recheck':
                generation, detail = self._recheck(context, raw)
            else:
                raise Refused('EVIDENCE')
            if detail is None:
                raise Refused('EVIDENCE')
            expected['generation'] = generation
        return expected

    def _bound_source(self, key):
        if key['submitted_set'] != 'X_D':
            return None
        row = self.keys.get(ident(dict(key, mode='automatic', submitted_set=None)))
        return self.outcomes.get(row[1], {}).get('seq') if row and not row[2] else None

    def _quote_owed(self, b):
        if b['type'] == 'EVIDENCE':
            raw = self.evidences[b['seq']][1]
            _, detail = self._restore(b['context'], raw) if b['purpose'] == 'restore' else self._recheck(b['context'], raw)
            return 'IDENTITY_MISMATCH', detail, b['seq']
        if b['type'] == 'OBSERVATION' and b['status'] != 'match':
            return 'QUOTE_SIDE_EFFECT', 'observation_incomplete' if b['status'] == 'incomplete' else b['detail'], b['seq']
        if b['type'] == 'OUTCOME':
            i = self.intents[b['attempt']]
            if i['kind'] == 'funding':
                decision = derive.funding(self, i, self.raw_responses.get(i['seq']))
                if decision['stop']:
                    return decision['stop'], decision['check'], b['seq']
        row = self._comparisons.get(b['seq'])
        if row is not None and row[2] == 'structural':
            return 'O9_ASYMMETRY', next(v[0] for v in row[3] if v[1] == 'structural'), b['seq']
        return None

    def _read_gate(self, intent):
        return intent['slot'] if intent['context'] == 'validation' else intent['context']

    def _readiness_evidence(self, b):
        if self.signing_profile:
            seq = b['evidence_ref']
            i = self.intents.get(seq, {})
            if i.get('context') in ('preparation', 'validation'):
                gate = self._read_gate(i)
                self._gate(gate, ('RESTORED',))
                spec = (i['method'], i['input_hash'])
                if spec not in derive_signing.readiness_specs(self, gate):
                    raise Refused('READS_FORM')
                self._reads(gate, [seq], [spec], self.restored[gate]['seq'])
                return derive_signing.readiness_one(self, gate, seq)
        context = self.intents.get(b['evidence_ref'], {}).get('context')
        self._gate(context, ('RESTORED',))
        r = derive.registry(self, context).record
        i = self.intents[b['evidence_ref']]
        for spec in derive.readiness_specs(r):
            if i['method'] == spec[0] and i['input_hash'] == derive.params_digest(r, context, *spec):
                self._reads(context, [i['seq']], [spec], self.restored[context]['seq'])
                value, error = derive.projected(self, i['seq'])
                return error or derive.readiness_one(spec[0], value, r, self.guard.record, context, spec[1])
        raise Refused('READS_FORM')
