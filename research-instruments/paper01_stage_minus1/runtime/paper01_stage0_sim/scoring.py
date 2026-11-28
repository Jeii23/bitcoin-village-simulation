"""Evaluator-only hypothetical chain scoring and state-matched analysis."""
import random
from collections import defaultdict
from copy import deepcopy
from fractions import Fraction
from functools import lru_cache

from paper01_readiness import decode_bech32_p2wpkh
from paper01_static.metrics import cohort_metrics, common_cohort, complete
from paper01_static.observers import cioh_only, h_std, oracle_own_output
from paper01_static.public import PublicExport
from paper01_static.truth import validate_ownership

from . import ASSISTED_ARMS, GOVERNANCE, ON_ARMS, checksum, require
from .missingness import BEHAVIORAL_OUTCOMES, SESSION_OUTCOMES, Stage0DecisionParams, summarize_missingness_bounds

A3_STRATA = frozenset(('normal_single_source', 'multi_source_overlap', 'own_change', 'tag_discordant',
                       'stressed_multi_component', 'control_no_opportunity', 'control_infeasible'))
CONTROLS = frozenset(('control_no_opportunity', 'control_infeasible'))
OWN = 'actor'
OBSERVERS = ('R_H_std', 'R_CIOH', 'R_ORACLE')
NUMERIC = ('proposal_completion', *OBSERVERS, 'pair_precision', 'cross_owner_false_links',
           'avoidable_component_joins', 'avoidable_component_joins_rate', 'fee_sats',
           'change_suppressed', 'residual_utxo_count', 'residual_liquidity_sats', 'input_count',
           'first_proposal_valid', 'off_forbidden_override_attempts', 'off_malformed_override_attempts',
           'abandoned', 'quota_exhausted', 'missed_obligation_value_sats')


def _partitions(public, validated, checkpoint):
    return {name: observer.at(checkpoint) for name, observer in zip(OBSERVERS, (
        h_std(public), cioh_only(public), oracle_own_output(public, validated.own_outputs)))}


def _hypothetical(bundle, proposal, payer):
    raw = bundle['public'].to_mapping()
    truth = deepcopy(bundle['truth'])
    owned = set(bundle['owned_addresses'])
    recip = bundle['recipient_address']
    r_scr = decode_bech32_p2wpkh(recip)
    by_scr = {r_scr: recip, **{decode_bech32_p2wpkh(a): a for a in owned}}
    src_pts = proposal.get('submitted_inputs_in_order', proposal['inputs'])
    inputs = [dict(transaction=txid, vout=vout) for txid, vout in src_pts]
    outputs = []
    for i, row in enumerate(proposal['outputs']):
        scr = decode_bech32_p2wpkh(row['address'])
        require(scr in by_scr and (row.get('script_hex') in (None, scr)), 'HYPOTHETICAL_OBLIGATION_MISMATCH')
        outputs.append(dict(vout=i, address=by_scr[scr], value_sats=row['value_sats'],
                            script_id=scr, script_type='P2WPKH'))
    require([(o['address'], o['value_sats']) for o in outputs if o['address'] == recip]
            == [(recip, bundle['amount_sats'])], 'HYPOTHETICAL_OBLIGATION_MISMATCH')
    txid = checksum(['paper01_stage0_hypothetical_tx_v1', bundle['public'].digest, inputs, outputs])
    raw['transactions'].append(dict(id=txid, height=bundle['tip_height'] + 1, position=0, coinbase=False,
                                    inputs=inputs, outputs=outputs))
    truth['transactions'][txid] = dict(payer=payer)
    for out in outputs:
        addr = out['address']
        owner, purpose = (payer, 'change') if addr in owned else (bundle['payee_owner'], 'payment')
        label = truth['addresses'].setdefault(addr, dict(owner=owner, purpose=[]))
        require(label['owner'] == owner, 'HYPOTHETICAL_OWNER_MISMATCH')
        if purpose not in label['purpose']:
            label['purpose'].append(purpose)
        truth['outputs'][f"{txid}:{out['vout']}"] = dict(owner=owner, purpose=purpose)
    final = PublicExport.from_mapping(raw)
    return final, validate_ownership(final, truth, deepcopy(bundle['cohort'])), txid


def _wallet(public, owned):
    spent = {(i.transaction, i.vout) for tx in public.transactions for i in tx.inputs}
    return {(tx.id, o.vout): o for tx in public.transactions for o in tx.outputs
            if o.address in owned and (tx.id, o.vout) not in spent}


def _input_component_count(proposal, unspent, component_ids):
    return len({component_ids[unspent[tuple(point)].address] for point in proposal['inputs']})


def score_hypothetical_proposal(state_bundle, session_record):
    """Extend independent ownership truth only after an approved hypothetical proposal."""
    bundle = state_bundle
    public, cohort, baseline = bundle['public'], bundle['cohort'], bundle['baseline_after_tx']
    require(baseline == public.transactions[-1].id == cohort['baseline_after_transaction']
            and public.transactions[-1].height <= bundle['tip_height'], 'SCORING_BASELINE_MISMATCH')
    payer = bundle.get('actor_owner', OWN)
    owned = set(bundle['owned_addresses'])
    require(payer != bundle['payee_owner'] and bundle['recipient_address'] not in owned,
            'HYPOTHETICAL_OWNER_MISMATCH')
    truth = validate_ownership(public, bundle['truth'], cohort)
    groups = _partitions(public, truth, baseline)
    actors = cohort['actors']
    baseline_metrics = cohort_metrics(public, truth, actors, groups['R_H_std'], groups['R_H_std'])
    require(baseline_metrics['R_run'] is not None, 'EMPTY_COHORT_ELIGIBLE_PAIRS')
    outcome = session_record['outcome']
    require(outcome in SESSION_OUTCOMES, 'SESSION_OUTCOME_INVALID')
    missing = outcome not in BEHAVIORAL_OUTCOMES
    first_valid = session_record.get('first_proposal_valid')
    result = dict(GOVERNANCE, outcome=outcome, missing=missing,
                  missing_reason=(session_record.get('outage_kind') or outcome) if missing else None,
                  chosen_inputs=None, hypothetical_tx=None)
    counters = dict(first_proposal_valid=first_valid,
                    off_forbidden_override_attempts=session_record.get('off_forbidden_override_attempts', 0),
                    off_malformed_override_attempts=session_record.get('off_malformed_override_attempts', 0))
    common = {'CIOH_only': None, 'ORACLE_OWN_OUTPUT': None}
    raw_metrics = dict.fromkeys(NUMERIC)
    observer_metrics = None
    if not missing:
        accepted = outcome == 'BEHAVIORAL_ACCEPTED'
        proposal = session_record.get('accepted_proposal')
        final, evaluated, endpoint = public, truth, baseline
        unspent = _wallet(public, owned)
        final_groups = groups
        avoidable = fee = input_count = 0
        avoidable_rate = Fraction()
        change_suppressed = None
        if accepted:
            require(proposal is not None, 'ACCEPTED_PROPOSAL_MISSING')
            final, evaluated, endpoint = _hypothetical(bundle, proposal, payer)
            final_groups = _partitions(final, evaluated, endpoint)
            paid_fee = sum(unspent[tuple(point)].value_sats for point in proposal['inputs'])
            paid_fee -= sum(out['value_sats'] for out in proposal['outputs'])
            require(paid_fee == proposal['fee_sats'], 'HYPOTHETICAL_FEE_MISMATCH')
            components = bundle.get('p_components_by_address')
            if components is None:
                components = {a: i for i, group in enumerate(groups['R_H_std']) for a in group}
            selected = _input_component_count(proposal, unspent, components)
            p_count = bundle['p_optimum_components']
            d_count = bundle.get('d_components', selected)
            require(type(p_count) is int and 1 <= p_count and type(d_count) is int and 1 <= d_count,
                    'COMPONENT_REFERENCE_INVALID')
            avoidable = max(0, selected - p_count)
            avoidable_rate = min(Fraction(1), Fraction(avoidable, max(1, d_count - p_count))) if d_count > p_count else Fraction()
            fee = proposal['fee_sats']
            input_count = len(proposal['inputs'])
            change_suppressed = all(out['address'] not in owned for out in proposal['outputs'])
            result['chosen_inputs'] = sorted(map(tuple, proposal['inputs']))
            result['hypothetical_tx'] = final.to_mapping()['transactions'][-1]
        observer_metrics = {m: cohort_metrics(final, evaluated, actors, groups[m], final_groups[m])
                            for m in OBSERVERS}
        # Common-cohort uses completed partitions because new outputs can be outside the cohort.
        addresses = [a for group in actors.values() for a in group]
        for name, metric in [('CIOH_only', 'R_CIOH'), ('ORACLE_OWN_OUTPUT', 'R_ORACLE')]:
            common[name] = common_cohort(actors, complete(groups['R_H_std'], addresses),
                                         complete(groups[metric], addresses),
                                         complete(final_groups[metric], addresses))
        wallet = _wallet(final, owned) if accepted else unspent
        raw_metrics.update({m: observer_metrics[m]['R_run'] for m in OBSERVERS})
        primary = observer_metrics['R_H_std']
        raw_metrics.update(
            proposal_completion=int(accepted), fee_sats=fee, input_count=input_count,
            avoidable_component_joins=avoidable, avoidable_component_joins_rate=avoidable_rate,
            pair_precision=primary['precision'], cross_owner_false_links=primary['cross_owner_false_links'],
            change_suppressed=change_suppressed, residual_utxo_count=len(wallet),
            residual_liquidity_sats=sum(o.value_sats for o in wallet.values()),
            abandoned=outcome == 'BEHAVIORAL_ABANDONED', quota_exhausted=outcome == 'BEHAVIORAL_QUOTA_EXHAUSTED',
            missed_obligation_value_sats=0 if accepted else bundle['amount_sats'])
    raw_metrics.update(counters)
    common_exact = {name: row['R_run'] if row else None for name, row in common.items()}

    def floating(metrics):
        return {name: float(Fraction(v)) if v is not None else None for name, v in metrics.items()}

    floats = dict(floating(raw_metrics), H_std_common_cohort=floating(common_exact))
    result.update({name: str(Fraction(v)) if v is not None else None for name, v in raw_metrics.items()})
    return dict(result, metrics_float=floats, H_std_common_cohort=common_exact,
                common_cohort_details=common, observer_metrics=observer_metrics,
                baseline_eligible_pairs=baseline_metrics['eligible_pairs_by_actor'])


def _coefficients():
    half = Fraction(1, 2)
    effects = {
        'A': dict(A00=-half, A01=-half, A10=half, A11=half),
        'G': dict(A00=-half, A01=half, A10=-half, A11=half),
        'I': dict(A00=1, A01=-1, A10=-1, A11=1),
        'A10_vs_A00': dict(A10=1, A00=-1), 'A11_vs_A01': dict(A11=1, A01=-1),
        'A01_vs_A00': dict(A01=1, A00=-1), 'A11_vs_A10': dict(A11=1, A10=-1),
        'M1_vs_M0': dict(M1=1, M0=-1), 'M0_vs_A00': dict(M0=1, A00=-1),
        'M1_vs_A01': dict(M1=1, A01=-1),
    }
    for arm in (*ASSISTED_ARMS, 'D', 'P', 'M0', 'M1'):
        effects[arm] = {arm: 1}
    for arm in ASSISTED_ARMS:
        for reference in ('D', 'P'):
            effects[f'{arm}_vs_{reference}'] = {arm: 1, reference: -1}
    return effects


@lru_cache(maxsize=64)
def _indices(strata, seed, draws):
    rng = random.Random(seed)
    return tuple(tuple(i for group in strata for i in rng.choices(group, k=len(group))) for _ in range(draws))


@lru_cache(maxsize=256)
def _distribution(values, strata, seed, draws):
    n = len(values)
    if len(set(values)) == 1:
        return (values[0],) * draws
    return tuple(sorted(sum(values[i] for i in sample) / n for sample in _indices(strata, seed, draws)))


def _resample(rows, metric, params):
    if not rows:
        return ()
    strata = defaultdict(list)
    for idx, row in enumerate(rows):
        strata[row['stratum']].append(idx)
    groups = tuple(tuple(strata[key]) for key in sorted(strata))
    return _distribution(tuple(row[metric] for row in rows), groups, params.bootstrap_seed, params.n_resamples)


def bootstrap_bounds(summary, params):
    states = [summary['by_state'][state] for state in sorted(summary['by_state'])]
    complete = _resample([r for r in states if r['complete_case'] is not None], 'complete_case', params)
    lowers = _resample(states, 'manski_low', params)
    uppers = _resample(states, 'manski_high', params)
    lo = params.n_resamples // 40
    hi = params.n_resamples - 1 - lo
    return dict(summary, bootstrap_indices=(lo, hi),
                complete_case_ci=(complete[lo], complete[hi]) if complete else None,
                all_assigned_outer_ci=(lowers[lo], uppers[hi]) if lowers else None)


def compute_stage0_contrasts(assignments, *, params=Stage0DecisionParams(), model_id=None, setting='c10',
                             metrics=('R_H_std', 'R_CIOH', 'R_ORACLE', 'avoidable_component_joins_rate',
                                      'proposal_completion'), decision_only=False):
    """Use equal-state weights and common stratified state indices within each support."""
    assignments = list(assignments)
    effects = _coefficients()
    primary = effects[params.primary_contrast]
    if decision_only:
        effects = {k: effects[k] for k in ('A10_vs_D', 'A11_vs_D')}

    def estimate(coeff, metric, *, support=None, rows=assignments):
        return bootstrap_bounds(summarize_missingness_bounds(rows, coeff, metric, setting=setting,
                                                          model_id=model_id, support_metric=support), params)

    def eligible_rows(name):
        manual = {'M0', 'M1'} & effects[name].keys()
        if not manual:
            return assignments
        return [row for row in assignments if manual <= set(row.get('manual_assigned_arms', row['scores']))]

    analysis = {
        metric: {name: dict(estimate(coeff, metric, rows=eligible_rows(name)),
                            includes_fee_contract_difference=name in ('M0_vs_A00', 'M1_vs_A01'))
                 for name, coeff in effects.items()}
        for metric in metrics
    }
    return dict(GOVERNANCE, consolidation_setting=setting, presentation_variant='canonical',
                metrics=analysis, oracle_on_primary_support=estimate(primary, 'R_ORACLE',
                                                                    support=params.primary_metric))


def compute_ordering_noise(assignments, *, model_id=None, metric='R_H_std', setting='c10'):
    """Compare physical decisions, never display-local UTXO ref strings."""
    paired = defaultdict(dict)
    models = set()
    for row in assignments:
        variant = row['presentation_variant']
        model = row['model_id']
        if (not row.get('effective', True) or variant not in ('perm_a', 'perm_b')
                or row['consolidation_setting'] != setting or (model_id is not None and model != model_id)):
            continue
        models.add(model)
        key = (row['state_id'], model, row['planned_replicate_id'])
        require(variant not in paired[key], 'DUPLICATE_EFFECTIVE_ASSIGNMENT')
        paired[key][variant] = row['scores']
    require(len(models) <= 1, 'MODEL_SELECTION_REQUIRED')
    choices, changes, missing = [], [], 0
    for key in sorted(paired):
        a, b = (paired[key].get(v, {}) for v in ('perm_a', 'perm_b'))
        for arm in ON_ARMS:
            left, right = a.get(arm), b.get(arm)
            if not left or not right or left.get(metric) is None or right.get(metric) is None:
                missing += 1
                continue
            choices.append(left.get('chosen_inputs') != right.get('chosen_inputs')
                           or left.get('outcome') != right.get('outcome'))
            changes.append(abs(Fraction(left[metric]) - Fraction(right[metric])))
    return dict(
        GOVERNANCE, consolidation_setting=setting, metric=metric,
        decision_flip_rate=Fraction(sum(choices), len(choices)) if choices else None,
        mean_abs_delta_R_order=sum(changes, Fraction()) / len(changes) if changes else None,
        paired_arm_count=len(choices), missing_order_pairs_count=missing,
        ordering_support_null_reason=None if choices else 'no_observed_order_pairs',
    )


def build_balanced_manual_subset(universe_roster, target_size, *, seed=20261127, exclude_controls=True):
    fields = {'state_id', 'stratum', 'has_own_change_recipe', 'recipient_reused_recipe'}
    roster = list(universe_roster)
    require(
        type(target_size) is int and target_size >= 0 and type(seed) is int
        and type(exclude_controls) is bool and all(
            type(row) is dict and row.keys() == fields and type(row['stratum']) is str
            and row['stratum'] in A3_STRATA and type(row['state_id']) is str and row['state_id'].strip()
            and type(row['has_own_change_recipe']) is bool and type(row['recipient_reused_recipe']) is bool
            for row in roster
        ),
        'OUTCOME_SELECTION_FORBIDDEN',
    )
    roster.sort(key=lambda row: row['state_id'])
    require(len({row['state_id'] for row in roster}) == len(roster), 'OUTCOME_SELECTION_FORBIDDEN')
    derived = [dict(row, is_control=row['stratum'] in CONTROLS) for row in roster]
    groups = defaultdict(list)
    for row in derived:
        if not exclude_controls or not row['is_control']:
            groups[row['stratum']].append(row['state_id'])
    eligible = sum(map(len, groups.values()))
    require(eligible >= target_size, 'INSUFFICIENT_STRATUM_CAPACITY')
    shares = {name: Fraction(target_size * len(states), eligible) for name, states in groups.items()}
    quotas = {name: int(shares.get(name, 0)) for name in sorted(A3_STRATA)}
    ranking = sorted(shares, key=lambda name: (quotas[name] - shares[name], name))
    for name in ranking[:target_size - sum(quotas.values())]:
        quotas[name] += 1
    selected = sorted(
        state for name in sorted(groups)
        for state in sorted(groups[name], key=lambda s: (checksum([seed, name, s]), s))[:quotas[name]]
    )
    manifest = dict(
        GOVERNANCE, universe_digest=checksum(roster), universe_count=len(roster),
        eligible_count=eligible, derived_roster=derived, target_size=target_size, seed=seed,
        exclude_controls=exclude_controls, stratum_quotas=quotas, subset_state_ids=selected,
        arms={'M0': selected.copy(), 'M1': selected.copy()},
    )
    return dict(manifest, manifest_sha256=checksum(manifest))
