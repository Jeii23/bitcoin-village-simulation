"""D15 recovery, matched missingness, and provisional D17 decisions."""
from collections import defaultdict
from copy import deepcopy
from dataclasses import asdict, dataclass
from fractions import Fraction

from . import ASSISTED_ARMS, GOVERNANCE, ON_ARMS, OPEN, SimRefusal, canon, checksum, require
from .provider import RETRYABLE

BEHAVIORAL_OUTCOMES = frozenset(('BEHAVIORAL_ACCEPTED', 'BEHAVIORAL_ABANDONED', 'BEHAVIORAL_QUOTA_EXHAUSTED'))
SESSION_OUTCOMES = BEHAVIORAL_OUTCOMES | frozenset(
    ('INFRASTRUCTURE_OUTAGE', 'EXECUTION_ENVIRONMENT_UNATTRIBUTED', 'INSTRUMENT_HALT'))
NON_REPLACEABLE = frozenset(('EXECUTION_ENVIRONMENT_UNATTRIBUTED', 'INSTRUMENT_HALT'))
ASSIGNMENT_KEYS = ('state_id', 'consolidation_setting', 'model_id', 'presentation_variant', 'planned_replicate_id')


@dataclass(frozen=True, slots=True)
class D15Policy:
    max_resumes_per_turn: int = 1
    max_quartet_replacements: int = 1
    policy_status: str = OPEN

    def __post_init__(self):
        require(self.policy_status == OPEN and all(
            type(v) is int and 0 <= v <= 1 for v in (self.max_resumes_per_turn, self.max_quartet_replacements)),
            'D15_POLICY_INVALID')


def attrition_row(session, attempt=None, *, phase, resolution, replacement_replicate_id=None):
    a = attempt or {}
    pol = session['transport_policy']
    return dict(
        {k: session[k] for k in ('state_id', 'consolidation_setting', 'arm', 'planned_replicate_id', 'session_id')},
        attempt_replicate_id=session['replicate_id'],
        requested_provider=a.get('requested_provider', pol['pinned_provider']),
        requested_model=a.get('requested_model', pol['requested_model']),
        resolved_model_snapshot=a.get('resolved_model_snapshot'),
        turn_index=a.get('ledger_turn_index'), phase=phase, resolution=resolution,
        outage_kind=session.get('outage_kind') or (a.get('outcome_kind') if phase == 'transport' else None),
        provider_time_stratum=a.get('provider_time_stratum', session.get('provider_time_stratum')),
        replacement_replicate_id=replacement_replicate_id)


def _resume_eligible(a):
    return bool(a and a['outcome_kind'] in RETRYABLE and a['response_bytes_received'] == 0
                and a['safe_replay_verified'] is True and a['provider_version_drift'] is False)


def recorded_input_resume(session, attempt, request_envelope, *, resumes_used_on_turn, policy=D15Policy()):
    """Authorize a single exact-history replay of a recorded, safely replayable turn."""
    out = session.get('outcome')
    require(out not in NON_REPLACEABLE, 'INSTRUMENT_HALT_NON_REPLACEABLE')
    require(out in (None, 'INFRASTRUCTURE_OUTAGE'), 'SELECTIVE_RERUN_FORBIDDEN')
    if not (_resume_eligible(attempt) and resumes_used_on_turn < policy.max_resumes_per_turn):
        return None
    turns = session['turns']
    require(turns and turns[-1]['turn_index'] == attempt['ledger_turn_index']
            and attempt['session_id'] == session['session_id']
            and checksum(request_envelope) == turns[-1]['turn_envelope_sha256'] == attempt['turn_envelope_sha256']
            and canon(request_envelope) == canon(turns[-1]['request_envelope']), 'RESUME_ENVELOPE_CHANGED')
    return attrition_row(session, attempt, phase='transport', resolution='resumed_recorded_input')


def _validate_group(cells):
    require(type(cells) is dict and (set(cells) == set(ASSISTED_ARMS) or set(cells) == {'M0', 'M1'}),
            'SELECTIVE_RERUN_FORBIDDEN')
    require(all(arm == c['arm'] and c['outcome'] in SESSION_OUTCOMES for arm, c in cells.items()),
            'SELECTIVE_RERUN_FORBIDDEN')
    ids = {tuple(c[k] for k in (*ASSIGNMENT_KEYS, 'replicate_id')) for c in cells.values()}
    require(len(ids) == 1, 'SELECTIVE_RERUN_FORBIDDEN')
    return next(iter(ids))


def whole_quartet_replacement(cells, replacement_replicate_id, run_replacement, *,
                              replacements_used=0, policy=D15Policy()):
    """Replace a failed matched quartet or manual pair as a unit, retaining both ledgers."""
    ident = _validate_group(cells)
    require(all(c['outcome'] not in NON_REPLACEABLE for c in cells.values()), 'INSTRUMENT_HALT_NON_REPLACEABLE')
    outages = [c for c in cells.values() if c['outcome'] == 'INFRASTRUCTURE_OUTAGE']
    require(outages and replacement_replicate_id != ident[-1], 'SELECTIVE_RERUN_FORBIDDEN')
    for c in outages:
        last = c['transport_attempts'][-1] if c['transport_attempts'] else None
        if _resume_eligible(last):
            n = sum(r['resolution'] == 'resumed_recorded_input' and r['turn_index'] == last['ledger_turn_index']
                    for r in c['attrition_table'])
            require(n >= policy.max_resumes_per_turn, 'RECORD_INPUT_RESUME_REQUIRED')
    if replacements_used >= policy.max_quartet_replacements:
        return dict(GOVERNANCE, effective_cells=cells, failed_cells=[],
                    attrition_table=[r for a in sorted(cells) for r in cells[a]['attrition_table']],
                    replacements_used=replacements_used, replacement_disposition='REPLACEMENT_CAP_EXHAUSTED')
    rep = run_replacement(replacement_replicate_id)
    require(set(rep) == set(cells) and _validate_group(rep) == (*ident[:-1], replacement_replicate_id),
            'SELECTIVE_RERUN_FORBIDDEN')
    att = []
    for a in sorted(cells):
        c = cells[a]
        att.extend(c['attrition_table'])
        att.append(attrition_row(c, c['transport_attempts'][-1] if c['transport_attempts'] else None,
                                 phase='matched_replacement', resolution='whole_quartet_replacement',
                                 replacement_replicate_id=replacement_replicate_id))
        att.extend(rep[a]['attrition_table'])
    return dict(GOVERNANCE, effective_cells=rep, failed_cells=[cells], attrition_table=att,
                replacements_used=replacements_used + 1, replacement_disposition='REPLACED')


def _mean(values):
    return sum(values, Fraction()) / len(values) if values else None


def _fraction(value):
    return None if value is None else Fraction(value)


def _metric(assignment, arm, metric, support_metric=None):
    score = assignment['scores'].get(arm)
    if not score or score.get('missing') or (support_metric and score.get(support_metric) is None):
        return None
    return _fraction(score.get(metric))


def _group(assignments, setting, variant, model_id=None):
    rows = [row for row in assignments if row.get('effective', True)
            and row['consolidation_setting'] == setting and row['presentation_variant'] == variant
            and (model_id is None or row['model_id'] == model_id)]
    require(len({row['model_id'] for row in rows}) <= 1, 'MODEL_SELECTION_REQUIRED')
    seen = set()
    strata = {}
    states = defaultdict(list)
    for row in rows:
        state = row['state_id']
        key = tuple(row[field] for field in ASSIGNMENT_KEYS)
        require(key not in seen, 'DUPLICATE_EFFECTIVE_ASSIGNMENT')
        seen.add(key)
        if 'cells' in row:
            require(_validate_group(row['cells'])[:-1] == key, 'SELECTIVE_RERUN_FORBIDDEN')
        stratum = row.get('stratum', 'unstratified')
        require(strata.setdefault(state, stratum) == stratum, 'STATE_STRATUM_MISMATCH')
        states[state].append(row)
    return {state: states[state] for state in sorted(states)}, strata


def summarize_missingness_bounds(assignments, coefficients, metric='R_H_std', *,
                                 setting='c10', variant='canonical', model_id=None, support_metric=None):
    """Keep the planned replicate denominator within each equally weighted state."""
    coeff = {arm: Fraction(value) for arm, value in sorted(coefficients.items()) if value}
    require(bool(coeff), 'EMPTY_CONTRAST')
    states, strata = _group(assignments, setting, variant, model_id)
    by_state = {}
    available = defaultdict(list)
    arms = set(coeff).union(*(r['scores'] for rows in states.values() for r in rows))
    for state, rows in states.items():
        complete, lows, highs = [], [], []
        for row in rows:
            lo = hi = Fraction()
            observed = True
            for arm, scale in coeff.items():
                value = _metric(row, arm, metric, support_metric)
                if value is None:
                    observed = False
                    lo += min(Fraction(), scale)
                    hi += max(Fraction(), scale)
                else:
                    require(0 <= value <= 1, 'BOUNDED_METRIC_OUT_OF_RANGE')
                    lo += scale * value
                    hi += scale * value
            lows.append(lo)
            highs.append(hi)
            if observed:
                complete.append(lo)
        by_state[state] = dict(stratum=strata[state], planned_replicates=len(rows),
                               complete_replicates=len(complete), complete_case=_mean(complete),
                               manski_low=_mean(lows), manski_high=_mean(highs))
        for arm in sorted(arms):
            values = [value for row in rows if (value := _metric(row, arm, metric, support_metric)) is not None]
            if values:
                available[arm].append(_mean(values))
    means = [r['complete_case'] for r in by_state.values() if r['complete_case'] is not None]
    n = len(states)
    return dict(
        GOVERNANCE, metric=metric, coefficients=coeff, consolidation_setting=setting,
        presentation_variant=variant, by_state=by_state, N_assigned=n,
        N_complete_states=len(means), complete_case_mean=_mean(means),
        complete_case_null_reason=None if means else 'no_complete_states',
        manski_bounds=(
            _mean([r['manski_low'] for r in by_state.values()]),
            _mean([r['manski_high'] for r in by_state.values()]),
        ) if n else None,
        all_available_by_arm={
            arm: dict(
                mean=_mean(available[arm]), n_arm=len(available[arm]), N_assigned=n,
                null_reason=None if available[arm] else 'no_observed_states',
            )
            for arm in sorted(arms)
        },
    )


@dataclass(frozen=True, slots=True)
class Stage0DecisionParams:
    primary_metric: str = 'R_H_std'
    primary_contrast: str = 'A11_vs_D'
    pathway: str = 'signal_vs_D'
    consequential_metrics: tuple[str, ...] = ('R_H_std', 'avoidable_component_joins_rate')
    min_final_validity_floor: Fraction = Fraction(17, 20)
    min_completion_floor: Fraction = Fraction(17, 20)
    completion_noninferiority_margin: Fraction | None = None
    max_order_flip_rate: Fraction = Fraction(1, 20)
    max_order_abs_delta_R: Fraction = Fraction(1, 20)
    signal_margin: Fraction = Fraction(1, 20)
    equivalence_margin: Fraction = Fraction(3, 100)
    oracle_margin: Fraction = Fraction(1, 20)
    max_extensions: int = 1
    extension_additional_state_cap: int = 16
    bootstrap_seed: int = 20261127
    n_resamples: int = 2000
    params_status: str = OPEN

    def __post_init__(self):
        require(self.pathway == 'signal_vs_D', 'UNSUPPORTED_PATHWAY')
        require(type(self.primary_metric) is str and self.primary_metric
            and self.primary_contrast in ('A10_vs_D', 'A11_vs_D')
            and type(self.consequential_metrics) is tuple and self.consequential_metrics
            and all(type(m) is str and m for m in self.consequential_metrics)
            and len(set(self.consequential_metrics)) == len(self.consequential_metrics)
            and type(self.max_extensions) is int and 0 <= self.max_extensions <= 1
            and type(self.extension_additional_state_cap) is int and self.extension_additional_state_cap > 0
            and type(self.bootstrap_seed) is int and type(self.n_resamples) is int and self.n_resamples >= 1
            and self.params_status == OPEN, 'DECISION_PARAMS_INVALID')
        t = (self.min_final_validity_floor, self.min_completion_floor, self.max_order_flip_rate,
            self.max_order_abs_delta_R, self.signal_margin, self.equivalence_margin, self.oracle_margin)
        if self.completion_noninferiority_margin is not None:
            t += (self.completion_noninferiority_margin,)
        require(all(type(v) is Fraction and 0 <= v <= 1 for v in t), 'DECISION_PARAMS_INVALID')


def _json_exact(v):
    if isinstance(v, Fraction):
        return str(v)
    if isinstance(v, dict):
        return {k: _json_exact(x) for k, x in v.items()}
    return [_json_exact(x) for x in v] if isinstance(v, (list, tuple)) else v


def _state_digests(states):
    return {s: checksum(_json_exact([
        (r['planned_replicate_id'], r['scores'],
         {a: (c['session_id'], [t['response_sha256'] for t in c.get('transport_attempts', [])])
          for a, c in sorted(r.get('cells', {}).items())})
        for r in sorted(rows, key=lambda x: str(x['planned_replicate_id']))]))
        for s, rows in sorted(states.items())}


def _extension(prior, used, params, pdig, states):
    sids = sorted(states)
    require(type(used) is int and 0 <= used <= params.max_extensions, 'EXTENSION_CAP_EXCEEDED')
    if used == 0:
        require(prior is None, 'EXTENSION_RECORD_INVALID')
        return
    require(type(prior) is dict and prior.keys() == {
        'prior_decision_sha256', 'params_digest', 'retained_state_ids', 'retained_state_digests',
        'authorized_additional_states', 'prior_decision'}, 'EXTENSION_RECORD_INVALID')
    d = prior['prior_decision']
    require(type(d) is dict and d.get('verdict') == 'EXTEND_ONCE' and d.get('extension_used') == 0
        and checksum(d) == prior['prior_decision_sha256'] and d.get('params_digest') == prior['params_digest']
        and d.get('state_ids') == prior['retained_state_ids']
        and d.get('retained_state_digests') == prior['retained_state_digests'], 'EXTENSION_RECORD_INVALID')
    require(prior['params_digest'] == pdig, 'EXTENSION_PARAMS_CHANGED')
    ret = set(prior['retained_state_ids'])
    require(prior['authorized_additional_states'] == params.extension_additional_state_cap
        and ret < set(sids) and len(set(sids) - ret) <= params.extension_additional_state_cap
        and _state_digests({s: states[s] for s in ret}) == prior['retained_state_digests'],
        'EXTENSION_ROSTER_INVALID')


def _validity(rows):
    out = {}
    for arm in ON_ARMS:
        obs = [s for r in rows if (s := r['scores'].get(arm)) and s.get('proposal_completion') is not None]
        acc = sum(_fraction(s['proposal_completion']) == 1 for s in obs)
        fst = sum(s.get('first_proposal_valid') in (True, '1') for s in obs)
        out[arm] = dict(accepted=acc, behavioral_sessions=len(obs), assigned_sessions=len(rows),
            final_validity=Fraction(acc, len(obs)) if obs else None,
            first_proposal_validity=Fraction(fst, len(obs)) if obs else None,
            worst_case_validity=Fraction(acc, len(rows)) if rows else None)
    return out


def _choice_and_omission(rows, parm, metric):
    diff, cons, ja, missed = set(), set(), defaultdict(list), 0
    for r in rows:
        d = r['scores'].get('D') or {}
        for arm in ON_ARMS:
            s = r['scores'].get(arm) or {}
            ch = s.get('chosen_inputs')
            if ch and d.get('chosen_inputs') and ch != d['chosen_inputs']:
                diff.add(r['state_id'])
                lv, rv = s.get(metric), d.get(metric)
                if lv is not None and rv is not None and _fraction(lv) != _fraction(rv):
                    cons.add(r['state_id'])
        s = r['scores'].get(parm) or {}
        if _fraction(d.get('proposal_completion')) != 1:
            continue
        ac = _fraction(s.get('proposal_completion'))
        missed += ac == 0
        if ac == 1 and s.get(metric) is not None and d.get(metric) is not None:
            ja[r['state_id']].append(_fraction(s[metric]) - _fraction(d[metric]))
    return sorted(diff), sorted(cons), missed, _mean([_mean(v) for v in ja.values()])


def _statistical_verdict(primary, cons, ci_key, params, used):
    ci = primary[ci_key]
    if ci is not None and ci[1] < -params.signal_margin:
        return 'GO'
    if used == params.max_extensions:
        m = params.equivalence_margin
        eq = all(r[ci_key] is not None and -m <= r[ci_key][0] <= r[ci_key][1] <= m for r in cons)
        return 'STOP_EQUIVALENT' if eq and used == 1 else 'NO_GO_INCONCLUSIVE'
    return 'EXTEND_ONCE'


def evaluate_stage0_decision(assignments, *, params=Stage0DecisionParams(), model_id=None,
                             extension_used=0, prior_extension_record=None):
    """Evaluate exact provisional gates for the registered canonical c10 assignment set."""
    from .scoring import compute_ordering_noise, compute_stage0_contrasts

    assignments = list(assignments)
    states, _ = _group(assignments, 'c10', 'canonical', model_id)
    sids = sorted(states)
    rows = [r for s in sids for r in states[s]]
    pdig = checksum(_json_exact(asdict(params)))
    _extension(prior_extension_record, extension_used, params, pdig, states)
    sdigs = _state_digests(states)
    metrics = tuple(dict.fromkeys((params.primary_metric, *params.consequential_metrics, 'proposal_completion')))
    ct = compute_stage0_contrasts(assignments, params=params, model_id=model_id, metrics=metrics, decision_only=True)
    key = params.primary_contrast
    primary = ct['metrics'][params.primary_metric][key]
    cons = [ct['metrics'][m][f'{a}_vs_D'] for m in params.consequential_metrics for a in ON_ARMS]
    comp = ct['metrics']['proposal_completion'][key]
    oracle = ct['oracle_on_primary_support']
    cc = _statistical_verdict(primary, cons, 'complete_case_ci', params, extension_used)
    ass = _statistical_verdict(primary, cons, 'all_assigned_outer_ci', params, extension_used)
    val = _validity(rows)
    order = compute_ordering_noise(assignments, model_id=model_id or (rows[0]['model_id'] if rows else None),
        metric=params.primary_metric)
    miss = any(r['scores'].get(a) is None or r['scores'][a].get('missing', False)
        for r in rows for a in (*ASSISTED_ARMS, 'D'))
    dep = miss and cc != ass
    parm = key.removesuffix('_vs_D')
    c_st, q_st, missed, joint = _choice_and_omission(rows, parm, params.primary_metric)
    cm, cci, cmean = comp['all_available_by_arm'][parm]['mean'], comp['all_assigned_outer_ci'], primary['complete_case_mean']
    fl, ni = params.min_final_validity_floor, params.completion_noninferiority_margin
    guards = {
        'FINAL_VALIDITY_BELOW_FLOOR': any(v['final_validity'] is None or v['final_validity'] < fl for v in val.values()),
        'WORST_CASE_VALIDITY_OUTAGE_BREACH': any(
            v['assigned_sessions'] > v['behavioral_sessions'] and v['worst_case_validity'] < fl for v in val.values()),
        'ORDER_EVIDENCE_MISSING': order['paired_arm_count'] == 0 or order['missing_order_pairs_count'] > 0,
        'ORDER_FLIP_RATE_EXCEEDED': (order['decision_flip_rate'] or Fraction()) > params.max_order_flip_rate,
        'ORDER_DELTA_R_EXCEEDED': (order['mean_abs_delta_R_order'] or Fraction()) > params.max_order_abs_delta_R,
        'COMPLETION_BELOW_FLOOR': cm is None or cm < params.min_completion_floor or (
            ni is not None and (cci is None or cci[0] < -ni)),
        'MISSED_PAYMENT_PRIVACY_ARTIFACT': bool(missed and cmean is not None and cmean < 0 and (joint is None or joint >= 0)),
        'INPUT_CHOICE_VARIATION_INSUFFICIENT': len(c_st) <= 1 or (ass == 'GO' and not q_st),
        'MISSINGNESS_BLOCKS_IDENTIFICATION': dep,
    }
    reasons = [r for r, on in guards.items() if on]
    oci = oracle['all_assigned_outer_ci'] if oracle['N_complete_states'] else None
    rest = oci is None or oci[1] >= -params.oracle_margin
    res = dict(
        GOVERNANCE, params=asdict(params), params_digest=pdig, state_ids=sids,
        retained_state_digests=sdigs, extension_used=extension_used,
        verdict='REDESIGN' if reasons else ass, complete_case_verdict=cc, all_assigned_verdict=ass,
        reason_codes=reasons, validity=val,
        failed_quartet_validity_diagnostics=[
            dict(state_id=r['state_id'], arm=a, replicate_id=s['replicate_id'], outcome=s['outcome'],
                 first_submission_valid=s['first_submission_valid'], submissions_used=s['submissions_used'])
            for r in rows for g in r.get('failed_cells', []) for a, s in sorted(g.items())],
        attrition_table=[deepcopy(e) for r in rows for e in r.get('attrition_table', [])],
        ordering=order, conclusion_depends_on_excluding_missing=dep, unresolved_missing=miss,
        primary=primary, completion=comp, consequential=cons, primary_completion=cm,
        choice_variation_state_ids=c_st, consequential_choice_state_ids=q_st,
        missed_payment_count=missed, jointly_accepted_contrast=joint,
        forced_choices_guard_status='NOT_EVALUATED_OFFLINE',
        loaded_field_mirroring_status='NOT_EVALUATED_OFFLINE',
        dominant_arithmetic_guard_status='NOT_EVALUATED_OFFLINE',
        oracle=oracle, oracle_outer_ci=oci, oracle_claim_restriction_triggered=rest,
        oracle_claim_restriction='restricted to reduced recovery by H_std' if rest else None)
    ser = _json_exact(res)
    res['decision_sha256'] = checksum(ser)
    if res['verdict'] == 'EXTEND_ONCE':
        res['extension_record'] = dict(
            prior_decision_sha256=res['decision_sha256'], params_digest=pdig,
            retained_state_ids=sids.copy(), retained_state_digests=deepcopy(sdigs),
            authorized_additional_states=params.extension_additional_state_cap, prior_decision=ser)
    return res
