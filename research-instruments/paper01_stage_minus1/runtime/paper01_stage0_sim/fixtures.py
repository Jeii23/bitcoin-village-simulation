"""Offline end-to-end experiments and read-only R4 compatibility checks."""
import argparse
from dataclasses import replace

from paper01_readiness.report import R4_DIR, _VerifiedExport

from . import ASSISTED_ARMS, GOVERNANCE, canon, require
from .cache import _load_cell, _verified_report
from .fixture_banks import manual_tape, synthetic_state
from .ledger import AttemptBudget, preflight_synthetic, run_session
from .missingness import _json_exact, evaluate_stage0_decision
from .provider import FakeAction, FakeProvider, TransportReply
from .scoring import build_balanced_manual_subset, score_hypothetical_proposal

SCENARIOS = (
    'go_signal', 'extend_then_stop_equivalent', 'extend_then_no_go_inconclusive',
    'redesign_ordering_only', 'redesign_validity_only', 'redesign_missingness_only',
    'oracle_restricts_claim_and_manual_subset',
)
ABANDON = FakeAction('abandon')
DEFAULT = FakeAction('accept_default')
CONFIRM = FakeAction('accept_override_quote')
INVALID = TransportReply(raw=b'{"opaque":true}')
DRIFT = TransportReply(raw=b'{}', resolved_model_snapshot='unregistered-snapshot')
PARTIAL = TransportReply(raw=b'\xff{"ac', outcome_kind='TRUNCATED_STREAM', finish_reason=None)
CORRUPT = TransportReply(outcome_kind='SNAPSHOT_CORRUPT', finish_reason=None)


def _run(obs, cache, arm, tape, **kwargs):
    return run_session(obs, arm, cache, FakeProvider(tape), **kwargs)


def _assessment(bundle, cache, cells, *, manuals=None):
    refs = {'D': cache.default, 'P': cache.p}
    records = {arm: dict(outcome='BEHAVIORAL_ACCEPTED' if quote and quote['disposition'] == 'feasible'
                         else 'BEHAVIORAL_ABANDONED', accepted_proposal=quote)
               for arm, quote in refs.items()}
    records.update(cells)
    records.update(manuals or {})
    return {arm: score_hypothetical_proposal(bundle, record) for arm, record in records.items()}


def _fixture_rows(name, roster=None):
    extension = name in SCENARIOS[1:3]
    oracle = name == SCENARIOS[-1]
    result = []
    for i in range(1, 17 if extension else 9):
        scenario_name = 'extension' if extension else f'synthetic-{SCENARIOS.index(name) + 1:02d}'
        state = f'{scenario_name}-{i:02d}'
        extra_signal = name == SCENARIOS[2] and i == 9
        geometry = ('oracle' if oracle else 'seventh' if extension and (i == 1 or extra_signal)
                    else 'zero' if extension else 'signal')
        # Initial signal stratum is of size three. Extension-only stratum is of size two.
        stratum = ('multi_source_overlap' if i <= 3 else 'own_change' if i in (9, 10)
                   else 'normal_single_source') if extension else (
                       MANUAL_STRATA[(i - 1) % 4] if oracle else 'normal_single_source')
        obs, cache, bundle, chosen = synthetic_state(state, geometry)
        # Additional planned replicates in an observed state keep the validity guard separate
        # from the two unavailable state means in the missingness fixture.
        replicates = range(7) if name == SCENARIOS[5] and i == 1 else range(1)
        for variant in ('canonical', 'perm_a', 'perm_b'):
            mode = 'canonical' if variant == 'canonical' else 'permuted'
            turn_obs = replace(obs, presentation=dict(mode=mode, variant=variant))
            preflight_synthetic(turn_obs, cache)
            for replicate in replicates if variant == 'canonical' else range(1):
                select = FakeAction('override_inputs', (0,) if name == SCENARIOS[3] else chosen)
                tape = {'A00': (select, DEFAULT), 'A01': (select, DEFAULT),
                        'A10': (INVALID, select, CONFIRM), 'A11': (select, CONFIRM)}
                if name == SCENARIOS[4] and i >= 7:
                    tape['A10'] = (INVALID,) * 3
                if name == SCENARIOS[5] and i >= 7 and variant == 'canonical':
                    tape['A11'] = (PARTIAL if i == 7 else CORRUPT,)
                cells = {arm: _run(turn_obs, cache, arm, tape[arm], replicate_id=replicate)
                         for arm in ASSISTED_ARMS}
                manual = {}
                if variant == 'canonical' and roster and state in roster['subset_state_ids']:
                    for arm in ('M0', 'M1'):
                        manual[arm] = _run(turn_obs, cache, arm, manual_tape(cache.default, repair=True,
                                                                           calculator=True))
                row = dict(state_id=state, consolidation_setting='c10', model_id=cells['A11']['model_id'],
                           presentation_variant=variant, planned_replicate_id=replicate, effective=True,
                           stratum=stratum, cells=cells, manual_cells=manual, manual_assigned_arms=sorted(manual),
                           attrition_table=[entry for s in cells.values() for entry in s['attrition_table']],
                           scores=_assessment(bundle, cache, cells, manuals=manual))
                result.append(row)
    return result


MANUAL_STRATA = ('own_change', 'normal_single_source', 'tag_discordant', 'multi_source_overlap')


def manual_fixture_roster():
    strata = MANUAL_STRATA * 2 + ('control_infeasible', 'control_no_opportunity')
    return [dict(state_id=f'synthetic-07-{i:02d}' if i <= 8 else stratum, stratum=stratum,
                 has_own_change_recipe=i <= 8, recipient_reused_recipe=False)
            for i, stratum in enumerate(strata, 1)]


def run_fixture(name):
    require(name in SCENARIOS, 'FIXTURE_UNKNOWN')
    subset = build_balanced_manual_subset(manual_fixture_roster(), 4) if name == SCENARIOS[-1] else None
    assignments = _fixture_rows(name, subset)
    initial = None
    options = {}
    if name in SCENARIOS[1:3]:
        initial = evaluate_stage0_decision([r for r in assignments if r['state_id'][-2:] <= '08'])
        options = dict(extension_used=1, prior_extension_record=initial['extension_record'])
    decision = evaluate_stage0_decision(assignments, **options)

    return dict(GOVERNANCE, name=name, decision=decision, initial_decision=initial,
                assignments=assignments, manual_subset=subset)


def _mismatched_size(audit):
    return audit['arithmetic']['modeled_vsize_nominal'] + 1, 'synthetic_nominal_plus_one'


def _r4_reference(obs, cache):
    p = cache.p
    points = tuple(map(tuple, p['inputs']))
    off = _run(obs, cache, 'A00', (FakeAction('override_inputs', points), DEFAULT))
    on = _run(obs, cache, 'A11', (FakeAction('override_inputs', points), CONFIRM))
    manual = {}
    for arm in ('M0', 'M1'):
        record = _run(obs, cache, arm, manual_tape(p), signed_vsize_oracle=_mismatched_size)
        audit = record['attempts'][-1]['manual_validation']['audit_record']
        manual[arm] = dict(nominal=audit['arithmetic']['modeled_vsize_nominal'],
                           archived=p['modeled_vsize'], observed=record['attempts'][-1]['observed_final_vsize'],
                           outcome=record['outcome'])
    return dict(off_first=off['attempts'][0]['error_code'],
                off_forbidden_override_attempts=off['off_forbidden_override_attempts'],
                default_matches=off['accepted_proposal'] == cache.default,
                on_first=on['attempts'][0]['status'], on_second=on['attempts'][1]['status'],
                p_matches=on['accepted_proposal'] == p, manual=manual)


def _r4_cell(obs, cache):
    name = obs.state_id
    if name in ('DEV-02', 'DEV-03', 'DEV-04', 'DEV-05'):
        return _r4_reference(obs, cache)
    if name == 'DEV-06':
        points = next(((u['txid'], u['vout']),) for u in obs.eligible_utxos
                      if cache.lookup(((u['txid'], u['vout']),)) is None)
        record = _run(obs, cache, 'A11', (FakeAction('override_inputs', points),))
        return dict(exact_entries=len(cache.exact), universe=cache.universe_size, chosen_inputs=points,
                    outcome=record['outcome'], error=record['error_code'])
    if name == 'DEV-09':
        tight = _run(obs, cache, 'A11', (INVALID, DEFAULT), budget=AttemptBudget(max_session_tokens=65536))
        roomy = _run(obs, cache, 'A11', (INVALID, DEFAULT))
        return dict(tight_turn_one=tight['turns'][0]['estimated_tokens'],
                    tight_refused_turn_two=tight['refused_turn_admission']['estimated_tokens'],
                    tight_error=tight['error_code'], roomy_charged=roomy['cumulative_estimated_tokens'],
                    roomy_outcome=roomy['outcome'])
    record = _run(obs, cache, 'A11', (DEFAULT, ABANDON))
    return dict(certified_infeasible_liquidity=record['certified_infeasible_liquidity'],
                exact_entries=len(cache.exact), universe=cache.universe_size,
                default_response=record['attempts'][0]['error_code'], outcome=record['outcome'])


def audit_r4_stage0_compatibility(r4_dir=R4_DIR):
    """Verify hashes and framed bytes, run selected cache-backed cells, recheck immutability."""
    export = _VerifiedExport(r4_dir)
    rows = []
    try:
        report = _verified_report(export)
        for i in (2, 3, 4, 5, 6, 9, 10):
            name = f'DEV-{i:02d}'
            for setting in ('c10', 'c1'):
                obs, cache = _load_cell(export, report, name, setting)
                rows.append(dict(state_id=name, consolidation_setting=setting, **_r4_cell(obs, cache)))
    finally:
        integrity = export.verify_unchanged()
    return dict(GOVERNANCE, integrity=integrity, frame_verified=True, cells=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario', choices=SCENARIOS, action='append')
    parser.add_argument('--r4', action='store_true')
    args = parser.parse_args()
    fixtures = []
    for name in args.scenario or (() if args.r4 else SCENARIOS):
        fixture = run_fixture(name)
        fixtures.append({k: fixture[k] for k in ('name', 'decision', 'initial_decision', 'manual_subset')})
    print(canon(_json_exact(dict(GOVERNANCE, fixtures=fixtures,
                                 r4=audit_r4_stage0_compatibility() if args.r4 else None))).decode('ascii'))


if __name__ == '__main__':
    main()
