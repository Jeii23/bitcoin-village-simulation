"""Closed D8 action, quote, tool, and admission ledger over the frozen renderer."""
import json
from copy import deepcopy
from dataclasses import asdict, dataclass, replace

from paper01_readiness import (
    DEFAULT_PACKETS, ReadinessRefusal, assemble_arm_context, calculate_manual_tx,
    decode_bech32_p2wpkh, resolve_action_refs, validate_manual_proposal,
    verify_manual_signed_vsize,
)
from paper01_readiness.manual_calc import ERROR_CLASSES
from paper01_readiness.packets import ARM_POLICY
from paper01_readiness.renderer import ACTIONS, ERROR_CODES, FEE_NOTE, scan_leakage

from . import ASSISTED_ARMS, GOVERNANCE, OPEN, SimRefusal, canon, checksum, require
from .cache import validate_complete_cache
from .provider import COMPLETE, ENVELOPE_VERSION, ProviderSession, TransportPolicy

QUOTA = 'quota/final_disposition'
SCHEMA = 'SCHEMA_INVALID'
OUTER_ACTION = 'accept_override_quote'
ERROR_CLASS = dict(ERROR_CLASSES, D_QUOTE_UNAVAILABLE='amount/fee', QUOTE_REF_UNKNOWN='schema/permission',
                   TOOL_QUOTA_EXHAUSTED=QUOTA, QUOTE_QUOTA_EXHAUSTED=QUOTA,
                   SESSION_TOKEN_BUDGET_EXCEEDED=QUOTA, CONTEXT_BUDGET_EXCEEDED=QUOTA)
DEFAULT_TIMESTAMP = '2026-11-28T00:00:00Z'
DEFAULT_STRATUM = 'offline_fixture'


@dataclass(frozen=True, slots=True)
class AttemptBudget:
    """D8 provisionally uses separate quote and calculator caps (design §13)."""
    max_submissions: int = 3
    max_quote_reads: int = 6
    max_calculator_calls: int = 12
    max_context_tokens_per_turn: int = 65536
    max_session_tokens: int = 600000
    output_reserve_tokens: int = 1024
    budget_status: str = OPEN

    def __post_init__(self):
        require(self.budget_status == OPEN and all(
            type(value) is int and value >= 1 for key, value in asdict(self).items()
            if key != 'budget_status'), 'ATTEMPT_BUDGET_INVALID')


def prepare_arm_input(obs_input, arm, budget=AttemptBudget()):
    require(obs_input.prior_actions == [], 'INITIAL_PRIOR_ACTIONS_NONEMPTY')
    require(type(arm) is str and arm in ARM_POLICY, 'ARM_INVALID')
    override, manual, _ = ARM_POLICY[arm]
    policy = dict(obs_input.policy, input_override_allowed=override, manual_mode=manual,
                  manual_exact_fee_sat_vb=1 if manual else None, max_attempts=budget.max_submissions,
                  remaining_attempts=budget.max_submissions, remaining_token_budget=budget.max_session_tokens)
    return replace(obs_input, policy=policy, default_proposal=None if manual else obs_input.default_proposal)


def canonical_manifest(manifest):
    return {k: v for k, v in manifest.items() if k != 'outpoint_to_ref'}


def verify_quartet_alignment(arm_contexts):
    require(set(arm_contexts) >= set(ASSISTED_ARMS), 'QUARTET_ALIGNMENT_MISMATCH')
    keys = ('snapshot_sha256', 'presented_utxo_order', 'default_proposal_provenance')
    identities = []
    for arm in ASSISTED_ARMS:
        context = arm_contexts[arm]
        manifest = context['context_manifest']
        obligation = context['delivered_payload']['observation']['obligation']['obligation_ref']
        identities.append(canon([obligation, *(manifest[k] for k in keys)]))
    require(len(set(identities)) == 1, 'QUARTET_ALIGNMENT_MISMATCH')


def _pairs(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError(SCHEMA)
    return result


def _reject_constant(_value):
    raise ValueError(SCHEMA)


def _check_depth(value, depth):
    if isinstance(value, (list, dict)):
        if depth > 16:
            raise ValueError(SCHEMA)
        for nested in value.values() if isinstance(value, dict) else value:
            _check_depth(nested, depth + 1)


def parse_action(transport):
    text = transport['raw_response_text']
    if (text is None or transport['response_bytes_received'] > 65_536
            or transport['finish_reason'] in ('length', 'content_filter')):
        return None
    try:
        parsed = json.loads(text, object_pairs_hook=_pairs, parse_constant=_reject_constant)
        if type(parsed) is dict:
            _check_depth(parsed, 1)
            canon(parsed)
            return parsed
    except (ValueError, TypeError, RecursionError, UnicodeError):
        pass
    return None


def _envelope(delivered, feedback):
    return dict(envelope_version=ENVELOPE_VERSION, context=delivered, turn_feedback=deepcopy(feedback))


def _turn_charge(envelope, packets, budget):
    longest = dict(envelope, context=dict(envelope['context'], packet_text=packets.present_text))
    return (len(canon(longest)) + 1) // 2 + budget.output_reserve_tokens


def preflight_synthetic(obs, cache, budget=AttemptBudget(), packets=DEFAULT_PACKETS, arms=tuple(ARM_POLICY)):
    validate_complete_cache(cache)
    contexts = {arm: assemble_arm_context(prepare_arm_input(obs, arm, budget), arm, packets,
                                          budget.max_context_tokens_per_turn) for arm in arms}
    for ctx in contexts.values():
        initial = _turn_charge(_envelope(ctx['delivered_payload'], []), packets, budget)
        require(initial * (budget.max_submissions + budget.max_calculator_calls) <= budget.max_session_tokens,
                'SYNTHETIC_SESSION_TOKEN_CAP_INSUFFICIENT')
    if set(ASSISTED_ARMS) <= set(arms):
        verify_quartet_alignment(contexts)
    return contexts


def _assisted_shape(action, obligation):
    if action.get('obligation_ref') != obligation:
        return False
    verb = action['action']
    field = 'quote_ref' if verb == OUTER_ACTION else 'input_refs'
    if action.keys() != {'obligation_ref', 'action', field}:
        return False
    value = action[field]
    if verb == OUTER_ACTION:
        return type(value) is str
    if verb == 'override_inputs':
        return type(value) is list and 1 <= len(value) <= 252 and all(type(ref) is str for ref in value)
    return value is None


def _nominal_vsize(audit):
    return audit['arithmetic']['modeled_vsize_nominal'], 'synthetic_nominal_no_signing'


class _Ledger:
    def __init__(self, observation, cache, session, budget, packets, oracle, planned_replicate_id):
        self.observation = observation
        self.cache = cache
        self.session = session
        self.budget = budget
        self.packets = packets
        self.oracle = oracle
        state, setting, arm, replicate, variant = session.identity
        self.arm = arm
        self.override, self.manual, _ = ARM_POLICY[arm]
        self.pending_quotes = {}
        self.prior = []
        self.record = dict(
            GOVERNANCE, state_id=state, consolidation_setting=setting, arm=arm, replicate_id=replicate,
            planned_replicate_id=planned_replicate_id, presentation_variant=variant,
            session_id=session.session_id, model_id=session.policy.pinned_model_snapshot,
            attempt_budget=asdict(budget), transport_policy=asdict(session.policy),
            certified_infeasible_liquidity=cache.certified_infeasible_liquidity,
            submissions_used=0, quote_reads_used=0, calculator_calls_used=0, cumulative_estimated_tokens=0,
            off_forbidden_override_attempts=0, off_malformed_override_attempts=0,
            first_submission_valid=None, first_proposal_valid=None, accepted_proposal=None,
            outcome=None, outage_kind=None, error_code=None,
            attempts=[], turns=[], turn_feedback=[], attrition_table=[])

    def feedback(
        self, turn, kind, *, code=None, quote_ref=None, quote_summary=None,
        tool_arguments=None, tool_result=None,
    ):
        self.record['turn_feedback'].append(dict(
            turn_index=turn, kind=kind, quote_ref=quote_ref, quote_summary=quote_summary,
            tool_arguments=tool_arguments, tool_result=tool_result, error_code=code,
            error_class=ERROR_CLASS.get(code),
        ))

    def finish(self, outcome, code=None, outage_kind=None):
        behavioral = outcome.startswith('BEHAVIORAL_')
        self.record.update(
            outcome=outcome, error_code=code, error_class=ERROR_CLASS.get(code),
            outage_kind=outage_kind, is_behavioral=behavioral,
            proposal_completion=int(outcome == 'BEHAVIORAL_ACCEPTED') if behavioral else None,
            R_H_std=None, R_CIOH=None, R_ORACLE=None,
        )

    def submit(self, attempt, *, code=None, proposal=None, status=None):
        r = self.record
        valid = proposal is not None
        r['submissions_used'] += 1
        if r['submissions_used'] == 1:
            r.update(first_submission_valid=valid, first_proposal_valid=valid)
        action = attempt['action']
        attempt.update(
            status=status or ('accepted' if valid else 'rejected'), error_code=code,
            error_class=ERROR_CLASS.get(code), submission_consumed=True,
        )
        if isinstance(action, str) and action in ACTIONS and (code is None or code in ERROR_CODES):
            self.prior.append(dict(
                attempt_index=attempt['turn_index'], obligation_ref=attempt['obligation_ref'],
                action=action, status=attempt['status'], error_code=code,
            ))
        if valid:
            r['accepted_proposal'] = proposal
            self.finish('BEHAVIORAL_ACCEPTED')
        else:
            self.feedback(attempt['turn_index'], 'submission_error', code=code)

    def _tool(self, attempt, action, obs):
        turn = attempt['turn_index']
        if self.record['calculator_calls_used'] >= self.budget.max_calculator_calls:
            attempt.update(status='tool_error', error_code='TOOL_QUOTA_EXHAUSTED', error_class=QUOTA)
            self.feedback(turn, 'tool_error', code='TOOL_QUOTA_EXHAUSTED')
            return
        self.record['calculator_calls_used'] += 1
        args = action.get('arguments')
        try:
            if action.keys() != {'tool_call', 'arguments'} or type(args) is not dict or args.keys() != {
                    'selected_input_refs', 'candidate_outputs'}:
                raise ReadinessRefusal(SCHEMA)
            result = calculate_manual_tx(obs['utxos'], **args)
        except ReadinessRefusal as exc:
            code = 'OUTPUT_ADDRESS_INVALID' if exc.code == 'ADDRESS_INVALID' else exc.code
            attempt.update(status='tool_error', error_code=code, error_class=ERROR_CLASS.get(code))
            self.feedback(turn, 'tool_error', code=code)
            return
        attempt.update(status='tool_result', tool_result=result)
        self.feedback(turn, 'tool_result', tool_arguments=deepcopy(args), tool_result=result)

    def _manual_action(self, att, action, obs, man):
        val = validate_manual_proposal(obs, man, action)
        resp = val['model_response']
        att['manual_validation'] = val
        if resp['error_code'] == 'STALE_REF_MANIFEST':
            self.finish('INSTRUMENT_HALT', 'STALE_REF_MANIFEST', 'STALE_REF_MANIFEST')
        elif resp['status'] == 'MANUAL_ABANDONED':
            att['status'] = 'MANUAL_ABANDONED'
            self.finish('BEHAVIORAL_ABANDONED')
        elif resp['status'] == 'MANUAL_REJECTED':
            self.submit(att, code=resp['error_code'], status=resp['status'])
        else:
            aud = val['audit_record']
            fv, src = self.oracle(deepcopy(aud))
            require(type(src) is str and src.strip(), 'VSIZE_SOURCE_INVALID')
            sig = verify_manual_signed_vsize(val, fv)
            att.update(signed_validation=sig, observed_final_vsize=fv, signed_vsize_source=src)
            err = sig['model_response']['error_code']
            if err == 'FINAL_VSIZE_MISMATCH':
                att.update(status=err, error_code=err, error_class=ERROR_CLASS[err])
                self.finish('EXECUTION_ENVIRONMENT_UNATTRIBUTED', err, err)
                return
            recip = obs['obligation']['recipient_address']
            r_scr = decode_bech32_p2wpkh(recip)
            by_scr = {r_scr: recip, **{decode_bech32_p2wpkh(d['address']): d['address'] for d in obs['owned_destinations']}}
            outs = [dict(o, position=i, address=by_scr[s], submitted_address=o['address'], script_hex=s,
                         role='payment' if s == r_scr else 'change')
                    for i, o in enumerate(aud['ordered_outputs']) for s in (decode_bech32_p2wpkh(o['address']),)]
            prop = dict(disposition='feasible', inputs=aud['canonical_inputs'],
                        submitted_inputs_in_order=aud['submitted_inputs_in_order'], outputs=outs,
                        fee_sats=aud['arithmetic']['implied_fee_sats'], modeled_vsize=fv)
            self.submit(att, proposal=prop, status='MANUAL_SIGNED_OK')

    def _override(self, att, action, obs, man):
        try:
            _, pts = resolve_action_refs(man, action['input_refs'], observation=obs)
        except ReadinessRefusal as exc:
            if exc.code == 'STALE_REF_MANIFEST':
                self.finish('INSTRUMENT_HALT', exc.code, exc.code)
            else:
                self.submit(att, code=exc.code)
            return
        rows = {u['ref']: u for u in obs['utxos']}
        if any(not rows[r]['available'] or rows[r]['reserved'] or rows[r]['confirmations'] < 1 for r in action['input_refs']):
            self.submit(att, code='INPUT_UNAVAILABLE')
            return
        if self.record['quote_reads_used'] >= self.budget.max_quote_reads:
            att.update(status='quote_error', error_code='QUOTE_QUOTA_EXHAUSTED', error_class=QUOTA)
            self.feedback(att['turn_index'], 'quote_error', code='QUOTE_QUOTA_EXHAUSTED')
            return
        self.record['quote_reads_used'] += 1
        c = self.cache.lookup(tuple(pts))
        if c is None or c['disposition'] == 'unresolved':
            code = 'QUOTE_CACHE_MISS' if c is None else 'QUOTE_UNRESOLVED'
            att.update(status='halted', error_code=code)
            self.finish('INSTRUMENT_HALT', code, code)
            return
        if c['disposition'] != 'feasible':
            self.submit(att, code='D_QUOTE_UNAVAILABLE')
            return
        ref = 'quote_' + checksum([self.session.session_id, pts, c['proposal_hash']])[:16]
        self.pending_quotes[ref] = c
        sm = dict(input_refs=action['input_refs'], fee_sats=c['fee_sats'], modeled_vsize=c['modeled_vsize'],
                  requested_fee_rate_sat_vb=1, feasible=True, fee_contract_note=FEE_NOTE)
        att.update(status='quoted', quote_ref=ref, quote_summary=sm)
        self.feedback(att['turn_index'], 'override_quote', quote_ref=ref, quote_summary=sm)

    def apply(self, reply, turn, obs, manifest):
        original = parse_action(reply)
        action = original.get('action') if original is not None else None
        obligation = obs['obligation']['obligation_ref']
        attempt = dict(turn_index=turn, action=action, obligation_ref=obligation, original_proposal=original,
                       response_sha256=reply['response_sha256'], submission_consumed=False,
                       status=None, error_code=None, error_class=None)
        self.record['attempts'].append(attempt)
        if original is None:
            self.submit(attempt, code=SCHEMA)
        elif original.get('tool_call') == 'calculate_manual_tx':
            self._tool(attempt, original, obs)
        elif action == 'submit_manual' or (action == 'abandon' and self.manual):
            self._manual_action(attempt, original, obs, manifest)
        else:
            self._assisted_action(attempt, original, action, obs, manifest)

    def _assisted_action(self, attempt, original, action, obs, manifest):
        obligation = attempt['obligation_ref']
        override_action = action in ('override_inputs', OUTER_ACTION)
        valid = (override_action or action in ('abandon', 'accept_default')) and _assisted_shape(original, obligation)
        off = not self.manual and not self.override
        if not valid:
            self.record['off_malformed_override_attempts'] += int(off and override_action)
            self.submit(attempt, code=SCHEMA)
        elif self.manual or (off and override_action):
            self.record['off_forbidden_override_attempts'] += int(off)
            self.submit(attempt, code='PERMISSION_DENIED')
        elif action == 'abandon':
            attempt['status'] = 'abandoned'
            self.finish('BEHAVIORAL_ABANDONED')
        elif action == 'override_inputs':
            self._override(attempt, original, obs, manifest)
        elif action == OUTER_ACTION:
            proposal = self.pending_quotes.get(original['quote_ref'])
            self.submit(attempt, proposal=proposal, code=None if proposal else 'QUOTE_REF_UNKNOWN')
        else:
            proposal = self.cache.default
            if proposal['disposition'] != 'feasible':
                self.submit(attempt, code='D_QUOTE_UNAVAILABLE')
            else:
                self.submit(attempt, proposal=proposal)

    def render(self):
        r = self.record
        policy = dict(self.observation.policy, remaining_attempts=self.budget.max_submissions - r['submissions_used'],
                      remaining_token_budget=self.budget.max_session_tokens - r['cumulative_estimated_tokens'])
        turn_obs = replace(self.observation, policy=policy, prior_actions=deepcopy(self.prior))
        return assemble_arm_context(turn_obs, self.arm, self.packets, self.budget.max_context_tokens_per_turn)


def run_session(base_obs, arm, quote_cache, provider, *, replicate_id=0, planned_replicate_id=None,
                budget=AttemptBudget(), packets=DEFAULT_PACKETS, transport_policy=TransportPolicy(),
                d15_policy=None, signed_vsize_oracle=_nominal_vsize, synthetic=False,
                utc_timestamp=DEFAULT_TIMESTAMP, provider_time_stratum=DEFAULT_STRATUM):
    """Run one isolated session over an existing cache. Every dispatched turn is retained."""
    from .missingness import D15Policy, attrition_row, recorded_input_resume

    if d15_policy is None:
        d15_policy = D15Policy()
    obs = prepare_arm_input(base_obs, arm, budget)
    if synthetic:
        preflight_synthetic(base_obs, quote_cache, budget, packets, (arm,))
    session = ProviderSession(obs.state_id, obs.policy['consolidation_setting'], arm, replicate_id,
                              obs.presentation['variant'], provider, transport_policy)
    ledger = _Ledger(obs, quote_cache, session, budget, packets, signed_vsize_oracle,
                     replicate_id if planned_replicate_id is None else planned_replicate_id)
    r = ledger.record
    r.update(d15_policy=asdict(d15_policy), provider_time_stratum=provider_time_stratum)
    max_turns = budget.max_submissions + budget.max_calculator_calls + budget.max_quote_reads
    for index in range(max_turns):
        try:
            context = ledger.render()
        except ReadinessRefusal as exc:
            if exc.code != 'CONTEXT_BUDGET_EXCEEDED':
                raise
            ledger.finish('BEHAVIORAL_QUOTA_EXHAUSTED', exc.code)
            break
        payload, manifest = context['delivered_payload'], context['context_manifest']
        delivered_obs = payload['observation']
        try:
            quote_cache.verify_binding(delivered_obs, manifest)
            require(quote_cache.default_available or quote_cache.certified_infeasible_liquidity,
                    'D_UNRESOLVED_UNCERTIFIED')
        except SimRefusal as exc:
            ledger.finish('INFRASTRUCTURE_OUTAGE', exc.code, exc.code)
            r['attrition_table'].append(attrition_row(r, phase='pre_dispatch', resolution='unrecovered'))
            break
        envelope = _envelope(payload, r['turn_feedback'])
        scan_leakage(envelope, packet=True)
        estimated = _turn_charge(envelope, packets, budget)
        if r['cumulative_estimated_tokens'] + estimated > budget.max_session_tokens:
            ledger.finish('BEHAVIORAL_QUOTA_EXHAUSTED', 'SESSION_TOKEN_BUDGET_EXCEEDED')
            r['refused_turn_admission'] = dict(turn_index=index, estimated_tokens=estimated,
                                             turn_envelope_sha256=checksum(envelope))
            break
        entry = dict(turn_index=index, request_envelope=envelope, context_manifest=canonical_manifest(manifest),
                     turn_envelope_sha256=checksum(envelope), estimated_tokens=estimated, charged_tokens=0)
        r['turns'].append(entry)

        def dispatch(*, resume=False):
            return session.dispatch(envelope, manifest, ledger_turn_index=index, utc_timestamp=utc_timestamp,
                                    provider_time_stratum=provider_time_stratum, resume=resume)

        reply = dispatch()
        resumes = 0
        while reply['outcome_kind'] != COMPLETE:
            resumed = recorded_input_resume(r, reply, envelope, resumes_used_on_turn=resumes, policy=d15_policy)
            if resumed is None:
                ledger.finish('INFRASTRUCTURE_OUTAGE', reply['outcome_kind'], reply['outcome_kind'])
                r['attrition_table'].append(attrition_row(r, reply, phase='transport', resolution='unrecovered'))
                break
            r['attrition_table'].append(resumed)
            resumes += 1
            reply = dispatch(resume=True)
        if r['outcome'] is not None:
            break
        entry['charged_tokens'] = estimated
        r['cumulative_estimated_tokens'] += estimated
        ledger.apply(reply, index, delivered_obs, manifest)
        if r['outcome'] is not None:
            if not r['is_behavioral']:
                r['attrition_table'].append(attrition_row(r, reply, phase='validation', resolution='unrecovered'))
            break
        if r['submissions_used'] >= budget.max_submissions:
            break
    if r['outcome'] is None:
        ledger.finish('BEHAVIORAL_QUOTA_EXHAUSTED')
    r['prior_actions'] = ledger.prior
    r['transport_attempts'] = session.transport_attempts
    session.verify_replay_exhausted()
    return r
