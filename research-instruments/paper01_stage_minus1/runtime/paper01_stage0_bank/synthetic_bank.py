"""Explicit input vectors for offline evaluator and mechanical-gate tests."""
import base64
from copy import copy, deepcopy

from paper01_bank.metrics_report import evaluate, joins, liquidity
from paper01_bank.solver_p import opportunity, solve_p

from . import GOVERNANCE, canon, checksum, digest
from .d10_evaluator import SYNTHETIC, funded
from .preflight import (
    AnalyticalP2WPKHFunder, _state_view, audit_inputs, baseline_evidence, check_fee_window,
    local_information, materialize_recipe_offline,
)
from .recipes import BATCHES, SETTINGS, STAGE0_BANK_SPEC, register_prospective_bank

# Each pair contains c10 and c1 selections expressed as recipe.live indices.
# These inputs are fixed test vectors. Their selection represents no Core behavior.
D_TEST_VECTORS = (
    ((0,), (0,)),
    ((0,1,2), (0,1,2)),
    ((0,1,2), (0,)),
    ((0,1,2), (0,1,3)),
    ((0,1,2), (0,1)),
    ((0,2), (1,3)),
    ((0,), (0,)),
    ((0,), (0,)),
    ((0,1,2), (0,1,3)),
    ((0,1,2,3,4,5,6,7,8,9), (0,1,2,3,4,6,8,9)),
    ((0,1,2), (0,1,3)),
    ((0,1,2), (0,1,3)),
    ((0,1,2), (0,1,2,3)),
    ((0,1,2,3), (0,1,4)),
    ((0,1,2), (0,1,3)),
    ((0,1,3,4), (0,2,4)),
    ((0,1), (0,2)),
    ((0,1,2), (0,1,2)),
    ((0,1,2), (0,1,2)),
    ((0,1,2), (0,)),
    ((0,1,2), (0,1)),
    ((0,1,2), (0,3)),
    ((0,1,2), (0,3,4)),
    ((0,1,2), (0,3)),
    ((0,1,2), (0,1,2,3)),
    ((0,1,2), (0,1,3)),
    ((0,1,2,3), (0,1,4)),
    ((0,1,2), (0,1,3)),
    ((0,1,2), (0,1,2,3)),
    ((0,1,2), (0,1,3)),
    ((0,1,2,3), (0,1,3)),
    ((0,1,2), (0,3)),
)


def _launch(pid):
    return dict(simulated=True, identity=dict(pid=pid, pid_start_ticks=10*pid),
                pre_auth_attested=True, stop_attested=True, clean_shutdown=True, returncode=0)


def _cell(state, data, setting, selected, registration):
    extra = data[-1]
    funder = copy(extra['funder'])
    funder.namespace = f'{state.name}/{setting}/exact'
    selected = tuple(extra['live_outpoints'][i] for i in selected)
    d = dict(funder(selected), draw_id=f'{state.name}/{setting}/automatic',
             simulated_test_vector=True)
    if d['disposition'] == 'feasible':
        d['proposal_hash'] = checksum({k: v for k,v in d.items() if k != 'proposal_hash'})
    x = funder(selected) if d['disposition'] == 'feasible' else None
    search = solve_p(*state.p_inputs, funder)
    choice = opportunity(search, x)
    cat = dict(search.catalogue(), timings_ms={})
    p = search.exact.get(search.winner)
    proposals = dict(D=d, X_D=x, P=p)
    metrics = {arm: evaluate(state, prop) for arm,prop in proposals.items()}
    liquidity_rows = {}
    for arm, prop in proposals.items():
        result = liquidity(state,prop)
        if result is not None:
            result.update(fee_sats=prop['fee_sats'],
                          lockup=result['unspent_input_sats'] < registration['amount'])
        liquidity_rows[arm] = result
    cert = search.certificate()
    expected = registration['prospective']
    realized = list((search.best or (None,None))[:2])
    deviations = dict(optimum_tiers=realized != expected[:2],
                      opportunity=choice['opportunity_status'] != expected[2],
                      P_feasibility=cert['feasibility_status'] != expected[3],
                      D_feasibility=(d['disposition'] == 'feasible') != (expected[3] == 'feasible'))
    compared = ('inputs','outputs','fee_sats','change_sats','modeled_vsize','bump_fee_sats')
    diffs = [k for k in compared if x is not None and d[k] != x[k]]
    parity = dict(matched=not diffs if x else None, diffs=diffs,
                  distinct_draws=d['draw_id'] != x['draw_id'] if x else None)
    retention = dict(prospective=expected, deviations=deviations, split=registration['split'],
                     automatic_attempts=1, dropped=0, redraws=0, reclassified=0, abandonment=False)
    cell = dict(simulated=True, setting=setting, proposals=proposals, metrics=metrics,
                liquidity=liquidity_rows, joins=joins(search,d), optimum=search.best,
                opportunity=choice, certificates=cert, parity=parity, counts=cat['counts'],
                retention=retention, catalogue=cat, catalogue_sha256=checksum(cat),
                exhaustive_vs_bnb=search.exhaustive_valid, universe=cat['universe'],
                exact_control_draws=len(search.exact) if search.exhaustive else 0,
                pruning_counts=cat['pruning_counts'], post_quote_mutations=0,
                matched_frozen_state=True, cache_integrity=True)
    return cell, len(search.exact)+1  # Automatic draw plus all distinct exact draws.


def _unresolved_controls(data):
    public, _, _, baseline, coins, inputs, *_ = data
    amount = 1000
    funder = AnalyticalP2WPKHFunder(amount, coins)
    blocked = (coins[0].outpoint,)
    controls = {}
    for key,size in (('lower_component',2), ('same_component',1)):
        winner = tuple(c.outpoint for c in coins[1:1+size])

        def inject(points):
            if points == blocked:
                return dict(disposition='unresolved')
            if points == winner:
                return funder(points)
            return dict(disposition='conclusively_infeasible')

        inject.amount = amount
        search = solve_p(public, baseline, coins, inputs[3], (), inject)
        cert = search.certificate()
        unresolved = search.exact[search.universe.mask(blocked)]['disposition']
        retained = search.best[-1] == winner
        passed = (retained and unresolved == 'unresolved'
                  and cert['complete_lexicographic_optimum'] is False
                  and cert['minimum_component'] is (size == 1))
        controls[key] = dict(simulated=True, **cert, passed=passed,
                             unresolved_disposition=unresolved, no_automatic_fallback=retained)
    return controls


def _clean_signings(report):
    validations = {}
    batches = report['execution']['batches']
    for i, (name, row) in enumerate(report['states'].items(),1):
        for j, (setting,cell) in enumerate(row['cells'].items()):
            if (cell['opportunity']['opportunity_status'] != 'present'
                    or not all(funded(cell,arm) for arm in ('D','P'))):
                continue
            proposals = {arm: cell['proposals'][arm] for arm in ('D','P')}
            if not all(p['fee_sats'] == p['modeled_vsize'] for p in proposals.values()):
                continue
            # A clone validates both proposals without publishing either transaction.
            clone = f'{name}/{setting}/validation'
            batch = batches[row['batch_id']]
            batch['validation_clones'][clone] = dict(_launch(3000+2*i+j), state_id=name, setting=setting)
            batch['daemon_launches'] += 1
            validations.setdefault(name,{})[setting] = {
                arm: dict(simulated=True, proposal_hash=p['proposal_hash'], disposable_clone_id=clone,
                          signed=True, policy_allowed=True, structure_preserved=True,
                          fee_sats=p['fee_sats'], final_vsize=p['modeled_vsize'],
                          final_weight=p['modeled_weight']) for arm,p in proposals.items()}
    return validations


def build_passing_synthetic_holdout_report(recipes=STAGE0_BANK_SPEC):
    """Return the report, its verified registry, and separate audit/scanner inputs."""
    recipes = tuple(sorted(recipes, key=lambda r:r.state_id))
    registry = register_prospective_bank(recipes)
    report = dict(GOVERNANCE, verdict_scope=SYNTHETIC, simulated=True,
                  registry_sha256=registry['registry_sha256'], states={},
                  rerun_record=dict(rerun_count=0), disclosure_scan_clean=False)
    evidence, files = {}, {}
    chains = {}
    batches = {b: dict(daemon_launches=0, validation_clones={}) for b in BATCHES}
    report['execution'] = dict(simulated=True, chains=chains, batches=batches, failure=None)
    for i,(recipe, vector) in enumerate(zip(recipes,D_TEST_VECTORS), 1):
        name = recipe.state_id
        check_fee_window(recipe)
        data = materialize_recipe_offline(recipe)
        state = _state_view(recipe,data)
        baseline, full_history, _ = baseline_evidence(state)
        reg = registry['states'][name]
        histories = {tx.id: tx.height for tx in state.public.transactions if not tx.coinbase}
        material = dict(issued=deepcopy(state.prep.issued), histories=histories,
                        wallet_snapshot_sha256={wallet: checksum([name,wallet])
                                                for wallet in ('technical','S1','S2')},
                        eligible_utxos=data[6].eligible_utxos)
        cohort = state.cohort['actors']['actor']
        row = dict(simulated=True, state_id=name, batch_id=recipe.batch_id, split=recipe.split,
                   prehistory_sha256=state.public.digest, baseline_after_tx=data[3],
                   truth_bundle_sha256=checksum(dict(truth=state.truth,cohort=state.cohort)),
                   local_information=local_information(state.prep),
                   frozen_unchanged=True, actor_cohort=cohort,
                   cohort_addresses_by_observer={o:cohort for o in baseline},
                   baseline_metrics=baseline, baseline_full_history_cross_owner_diagnostic=full_history,
                   materialized_manifest=material, first_block=checksum([name,'first']),
                   tip=dict(height=state.tip['height'],hash=checksum([name,'tip'])), cells={})
        report['states'][name] = row
        exact = 0
        for setting, selection in zip(SETTINGS,vector):
            cell, dispatch = _cell(state,data,setting,selection,reg)
            row['cells'][setting] = cell
            exact += dispatch
        predicted = reg['predicted_prep_signings']
        chains[name] = dict(simulated=True, datadir=f'synthetic/{name}', frozen_unchanged=True,
                            restores=[dict(matched=True, simulated=True) for _ in SETTINGS],
                            launches=[_launch(1000+3*i+j) for j in range(3)],
                            predicted_prep_signings=predicted, signing_dispatches=predicted,
                            funding_dispatches=exact)
        batches[recipe.batch_id]['daemon_launches'] += len(chains[name]['launches'])
        evidence[name] = audit_inputs(data,{s: row['cells'][s]['catalogue'] for s in SETTINGS})
        files[f'public/{name}.json'] = canon(state.public.to_mapping())
        if name == 'S0-03':
            report['unresolved_controls'] = _unresolved_controls(data)
    report['signing_validation'] = _clean_signings(report)
    report['execution'].update(daemon_launches=sum(b['daemon_launches'] for b in batches.values()),
                               funding_dispatches=sum(c['funding_dispatches'] for c in chains.values()))
    response = canon(dict(simulated=True, result='offline_test_vector_response'))
    raw = canon(dict(raw_response_b64=base64.b64encode(response).decode('ascii'),
                     response_sha256=digest(response), simulated=True))
    return dict(report=report, registry=registry, d2_audit_inputs=evidence, files=files,
                raw_objects={digest(raw):raw}, passwords=('synthetic-validation-secret-86d977',))
