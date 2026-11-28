"""Exact independent fixtures and adversarial offline contract checks."""
import ast
import base64
from copy import deepcopy
import json
from dataclasses import replace
from fractions import Fraction as Q
from functools import lru_cache
from math import comb
from pathlib import Path
import unittest

from paper01_readiness import assemble_arm_context, render_observation
from paper01_stage0_sim import (
    ASSISTED_ARMS, GOVERNANCE, AttemptBudget, D15Policy, FakeProvider, ProviderSession,
    ReplayProvider, QuoteCache, SimRefusal, Stage0DecisionParams, TransportPolicy,
    build_balanced_manual_subset, canon, checksum, compute_stage0_contrasts, digest,
    evaluate_stage0_decision, load_r4_quote_cache, prepare_arm_input, run_session,
    score_hypothetical_proposal, summarize_missingness_bounds, validate_complete_cache,
    verify_quartet_alignment, whole_quartet_replacement,
)
from paper01_stage0_sim.cache import R4_MANIFEST_SHA256
from paper01_stage0_sim.fixture_banks import manual_tape, synthetic_state
from paper01_stage0_sim.fixtures import (
    ABANDON, CONFIRM, CORRUPT, DEFAULT, DRIFT, INVALID, PARTIAL, SCENARIOS,
    _mismatched_size, audit_r4_stage0_compatibility, manual_fixture_roster, run_fixture,
)
from paper01_stage0_sim.ledger import parse_action, preflight_synthetic
from paper01_stage0_sim.provider import ENVELOPE_VERSION, FakeAction, TransportReply

from . import ACTIVE, BANK, DENIED


@lru_cache
def fixture(name):
    return run_fixture(name)


def _run(obs, cache, arm, *tape, **kw):
    return run_session(obs, arm, cache, FakeProvider(tape), **kw)


def _binary_distribution(n, p):
    return {k: comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(n + 1)}


def _analytic_quantiles(groups, n):
    dist = {0: Q(1)}
    for size, successes in groups:
        updated = {}
        for k, mass in _binary_distribution(size, Q(successes, size)).items():
            for prev, prev_mass in dist.items():
                updated[prev + k] = updated.get(prev + k, Q()) + mass * prev_mass
        dist = updated
    ordered = sorted((-Q(k, n * 7), mass) for k, mass in dist.items())

    def quantile(probability):
        cumulative = Q()
        for x, mass in ordered:
            cumulative += mass
            if cumulative >= probability:
                return x

    return quantile(Q(1, 40)), quantile(Q(39, 40))


TIMEOUT = TransportReply(outcome_kind='TIMEOUT', safe_replay_verified=True, finish_reason=None)


def recovery_fixture():
    """Exercise the mandatory D15 recorded input and unit-replacement paths."""
    from paper01_stage0_sim import require

    obs, cache, _, chosen = synthetic_state('recovery-fixture')
    preflight_synthetic(obs, cache)
    select = FakeAction('override_inputs', chosen)
    resume = _run(obs, cache, 'A11', INVALID, TIMEOUT, TIMEOUT, select, CONFIRM,
                  transport_policy=TransportPolicy(max_transport_retries_before_response=1))
    replay = run_session(obs, 'A11', cache, ReplayProvider(resume['transport_attempts']),
                         transport_policy=TransportPolicy(max_transport_retries_before_response=1))
    require(canon(replay) == canon(resume), 'FIXTURE_REPLAY_MISMATCH')
    retry = _run(obs, cache, 'A11', TIMEOUT, select, CONFIRM)

    def run_cells(replicate_id):
        return {arm: _run(obs, cache, arm, DRIFT if arm == 'A11' and replicate_id == 0 else DEFAULT,
                          replicate_id=replicate_id, planned_replicate_id=0) for arm in ASSISTED_ARMS}

    failed = run_cells(0)
    replaced = whole_quartet_replacement(failed, 1, run_cells)
    partial = QuoteCache(obs, default=cache.default, exact={})
    halted = dict(failed, A11=_run(obs, partial, 'A11', select))
    errors = {}
    for label, cells in [('selective', replaced['effective_cells']), ('instrument', halted),
                         ('individual', {'A11': failed['A11']})]:
        try:
            whole_quartet_replacement(cells, 2, run_cells)
        except SimRefusal as exc:
            errors[label] = exc.code
        else:
            raise SimRefusal('FIXTURE_EXPECTED_REFUSAL')
    return dict(GOVERNANCE, resumed=resume, retried=retry, replay_byte_identical=True,
                replacement=replaced, halted=halted['A11'], replacement_refusals=errors)


class FixtureDecisions(unittest.TestCase):
    def test_seven_exact_decisions(self):
        third = Q(-1, 3)
        constant = (third, third)
        zero = (Q(), Q())
        cases = (
            ('GO', third, constant, constant, constant, constant, ()),
            ('STOP_EQUIVALENT', Q(-1, 112), (Q(-3, 112), Q()), (Q(-3, 112), Q()),
             (Q(-1, 112), Q(-1, 112)), zero, ()),
            ('NO_GO_INCONCLUSIVE', Q(-1, 56), (Q(-4, 112), Q()), (Q(-4, 112), Q()),
             (Q(-1, 56), Q(-1, 56)), zero, ()),
            ('REDESIGN', third, constant, constant, constant, constant, ('ORDER_FLIP_RATE_EXCEEDED',)),
            ('REDESIGN', third, constant, constant, constant, constant, ('FINAL_VALIDITY_BELOW_FLOOR',)),
            ('REDESIGN', third, constant, (third, Q(1, 6)), (third, Q(-1, 12)),
             (third, Q(1, 6)), ('MISSINGNESS_BLOCKS_IDENTIFICATION',)),
            ('GO', third, constant, constant, constant, zero, ()),
        )
        for name, expected in zip(SCENARIOS, cases):
            with self.subTest(scenario=name):
                result = fixture(name)
                decision = result['decision']
                primary = decision['primary']
                self.assertEqual((decision['verdict'], primary['complete_case_mean'],
                                  primary['complete_case_ci'], primary['all_assigned_outer_ci'],
                                  primary['manski_bounds'], decision['oracle_outer_ci'],
                                  tuple(decision['reason_codes'])), expected)
                self.assertEqual(primary['bootstrap_indices'], (50, 1949))
                self.assertEqual(decision['oracle_claim_restriction_triggered'], expected[-2][1] >= -Q(1, 20))
                for key, flag in GOVERNANCE.items():
                    self.assertEqual(decision[key], flag)
                self.assertEqual(primary['N_complete_states'], 6 if name == SCENARIOS[5] else len(decision['state_ids']))

    def test_extension_binding_and_exact_quantiles(self):
        for name in SCENARIOS[1:3]:
            result = fixture(name)
            first, second = result['initial_decision'], result['decision']
            expected = (Q(-3, 56), Q())
            self.assertEqual(_analytic_quantiles([(8, 1)], 8), expected)
            self.assertEqual(_analytic_quantiles([(16, 1)], 16), (Q(-3, 112), Q()))
            self.assertEqual(_analytic_quantiles([(3, 1), (5, 0)], 8), expected)
            extensions = [(3, 1), (2, int(name == SCENARIOS[2])), (11, 0)]
            self.assertEqual(second['primary']['complete_case_ci'], _analytic_quantiles(extensions, 16))
            self.assertEqual(first['verdict'], 'EXTEND_ONCE')
            self.assertEqual(first['primary']['complete_case_ci'], expected)
            self.assertEqual(first['primary']['all_assigned_outer_ci'], expected)
            self.assertEqual(first['primary']['manski_bounds'], (Q(-1, 56),) * 2)
            record = first['extension_record']
            self.assertEqual(record['prior_decision_sha256'], first['decision_sha256'])
            rows = result['assignments']
            signal = rows[0]['scores']['D']['observer_metrics']['R_H_std']
            self.assertEqual(sum(signal['eligible_pairs_by_actor'].values()), 7)
            self.assertEqual(sum(signal['newly_linked_eligible_pairs_by_actor'].values()), 1)
            self.assertEqual(signal['cohort_addresses'], 8)
            for code, kw in (
                ('EXTENSION_CAP_EXCEEDED', dict(extension_used=2)),
                ('EXTENSION_PARAMS_CHANGED', dict(params=replace(Stage0DecisionParams(), signal_margin=Q(1, 10)))),
                ('EXTENSION_RECORD_INVALID', dict(prior_extension_record=dict(record, prior_decision_sha256='bad'))),
            ):
                with self.assertRaisesRegex(SimRefusal, code):
                    evaluate_stage0_decision(rows, **(dict(extension_used=1, prior_extension_record=record) | kw))
            with self.assertRaisesRegex(SimRefusal, 'EXTENSION_ROSTER_INVALID'):
                evaluate_stage0_decision(rows[3:], extension_used=1, prior_extension_record=record)

    def test_matched_joint_outcomes_and_isolated_guards(self):
        missing = fixture(SCENARIOS[5])['decision']
        self.assertEqual(missing['complete_case_verdict'], 'GO')
        self.assertEqual(missing['all_assigned_verdict'], 'EXTEND_ONCE')
        self.assertTrue(missing['conclusion_depends_on_excluding_missing'])
        self.assertEqual(missing['validity']['A11']['worst_case_validity'], Q(6, 7))
        self.assertEqual(missing['validity']['A11']['final_validity'], 1)
        self.assertEqual(missing['primary']['all_available_by_arm']['A11']['n_arm'], 6)
        self.assertEqual({r['outage_kind'] for r in missing['attrition_table']},
                         {'PARTIAL_AMBIGUOUS_DELIVERY', 'SNAPSHOT_CORRUPT'})
        ordered = fixture(SCENARIOS[3])['decision']['ordering']
        self.assertEqual(ordered['decision_flip_rate'], Q(5, 8))
        self.assertEqual(ordered['mean_abs_delta_R_order'], 0)
        validity = fixture(SCENARIOS[4])['decision']['validity']
        self.assertEqual(validity['A10']['final_validity'], Q(3, 4))
        self.assertEqual(validity['A11']['final_validity'], 1)

    def test_off_on_and_manual_trajectories(self):
        row = fixture(SCENARIOS[0])['assignments'][0]
        sessions = row['cells']
        self.assertEqual(sessions['A00']['off_forbidden_override_attempts'], 1)
        self.assertEqual(sessions['A01']['off_forbidden_override_attempts'], 1)
        quote, accept = sessions['A11']['attempts']
        self.assertEqual(quote['status'], 'quoted')
        self.assertFalse(quote['submission_consumed'])
        self.assertEqual(accept['original_proposal']['quote_ref'], quote['quote_ref'])
        self.assertEqual(sessions['A11']['prior_actions'], [])
        repair = sessions['A10']
        self.assertEqual(repair['attempts'][0]['original_proposal'], {'opaque': True})
        self.assertEqual(repair['transport_attempts'][0]['raw_response_text'], '{"opaque":true}')
        self.assertEqual(repair['attempts'][-1]['status'], 'accepted')
        oracle_fixture = fixture(SCENARIOS[-1])
        obs, cache, _, _ = synthetic_state('manual-replay-fixture', 'oracle')
        signed = _run(obs, cache, 'M1', *manual_tape(cache.default, repair=True, calculator=True))
        replay = run_session(obs, 'M1', cache, ReplayProvider(signed['transport_attempts']))
        self.assertEqual(canon(signed), canon(replay))
        self.assertEqual([r['status'] for r in signed['attempts']],
                         ['tool_result', 'MANUAL_REJECTED', 'MANUAL_SIGNED_OK'])
        self.assertEqual(signed['submissions_used'], 2)
        mismatch = _run(obs, cache, 'M0', *manual_tape(cache.default), signed_vsize_oracle=_mismatched_size)
        self.assertEqual((mismatch['outcome'], mismatch['error_code'], mismatch['submissions_used']),
                         ('EXECUTION_ENVIRONMENT_UNATTRIBUTED', 'FINAL_VSIZE_MISMATCH', 0))
        self.assertIsNone(mismatch['proposal_completion'])
        for row in oracle_fixture['assignments']:
            if row['manual_cells']:
                accepted = row['manual_cells']['M1']['accepted_proposal']
                tx = row['scores']['M1']['hypothetical_tx']
                self.assertEqual([(x['transaction'], x['vout']) for x in tx['inputs']],
                                 accepted['submitted_inputs_in_order'])
                self.assertEqual([o['address'] for o in tx['outputs']], [o['address'] for o in accepted['outputs']])
        scores = oracle_fixture['assignments'][0]['scores']
        self.assertEqual((scores['D']['R_H_std'], scores['D']['R_ORACLE'], scores['A11']['R_H_std']),
                         ('1/3', '0', '0'))
        self.assertEqual(sum(scores['D']['observer_metrics']['R_ORACLE']['eligible_pairs_by_actor'].values()), 2)

    def test_recovery_and_attrition(self):
        recovery = recovery_fixture()
        self.assertTrue(recovery['replay_byte_identical'])
        resumed = recovery['resumed']
        turns = [row for row in resumed['transport_attempts'] if row['ledger_turn_index'] == 1]
        self.assertEqual([x['outcome_kind'] for x in turns], ['TIMEOUT', 'TIMEOUT', 'COMPLETE_RESPONSE'])
        self.assertEqual(len({x['idempotency_key'] for x in turns}), 1)
        self.assertEqual(len({x['turn_envelope_sha256'] for x in turns}), 1)
        self.assertEqual(resumed['attempts'][0]['original_proposal'], {'opaque': True})
        self.assertEqual(resumed['attrition_table'][0]['resolution'], 'resumed_recorded_input')
        self.assertEqual(recovery['retried']['transport_attempts'][0]['outcome_kind'], 'TIMEOUT')
        self.assertEqual(recovery['halted']['outage_kind'], 'QUOTE_CACHE_MISS')
        replacement = recovery['replacement']
        self.assertEqual(set(replacement['effective_cells']), set(ASSISTED_ARMS))
        self.assertTrue(all(x['replicate_id'] == 1 for x in replacement['effective_cells'].values()))
        self.assertEqual(len(replacement['failed_cells'][0]), 4)
        rows = [x for x in replacement['attrition_table'] if x['resolution'] == 'whole_quartet_replacement']
        self.assertEqual(len(rows), 4)
        self.assertEqual(set(rows[0]), {'state_id', 'consolidation_setting', 'arm', 'planned_replicate_id',
                                       'attempt_replicate_id', 'requested_provider', 'requested_model',
                                       'resolved_model_snapshot', 'session_id', 'turn_index', 'phase',
                                       'outage_kind', 'provider_time_stratum', 'resolution', 'replacement_replicate_id'})
        self.assertEqual(recovery['replacement_refusals']['selective'], 'SELECTIVE_RERUN_FORBIDDEN')
        self.assertEqual(recovery['replacement_refusals']['individual'], 'SELECTIVE_RERUN_FORBIDDEN')
        self.assertEqual(recovery['replacement_refusals']['instrument'], 'INSTRUMENT_HALT_NON_REPLACEABLE')


class LedgerAndTransport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.obs, cls.cache, cls.bundle, chosen = synthetic_state('transport-fixture')
        cls.select = FakeAction('override_inputs', chosen)

    def test_replay_raw_error_and_complete_cases(self):
        cases = (
            (PARTIAL, 'PARTIAL_AMBIGUOUS_DELIVERY', 'INFRASTRUCTURE_OUTAGE'),
            (TransportReply(outcome_kind='TIMEOUT'), 'PARTIAL_AMBIGUOUS_DELIVERY', 'INFRASTRUCTURE_OUTAGE'),
            (DRIFT, 'PROVIDER_VERSION_DRIFT', 'INFRASTRUCTURE_OUTAGE'),
            (CORRUPT, 'SNAPSHOT_CORRUPT', 'INFRASTRUCTURE_OUTAGE'),
            (TransportReply(raw=b'{}', resolved_model_snapshot=None),
             'RESOLUTION_UNVERIFIABLE', 'INFRASTRUCTURE_OUTAGE'),
            (TransportReply(raw=b'\xff'), 'COMPLETE_RESPONSE', 'BEHAVIORAL_QUOTA_EXHAUSTED'),
            (TransportReply(raw=b'', finish_reason='length'), 'COMPLETE_RESPONSE', 'BEHAVIORAL_QUOTA_EXHAUSTED'),
            (TransportReply(raw=b'{}', finish_reason='content_filter'),
             'COMPLETE_RESPONSE', 'BEHAVIORAL_QUOTA_EXHAUSTED'),
        )
        budget = AttemptBudget(max_submissions=1)
        for reply, kind, outcome in cases:
            with self.subTest(kind=kind, reply=reply):
                record = _run(self.obs, self.cache, 'A11', reply, budget=budget)
                self.assertEqual(record['outcome'], outcome)
                self.assertEqual(len(record['transport_attempts']), 1)
                a = record['transport_attempts'][0]
                self.assertEqual(a['outcome_kind'], kind)
                self.assertEqual(a['response_bytes_received'], len(reply.raw))
                self.assertEqual(a['requested_model'], 'fake-stage0-alias')
                self.assertEqual(a['pinned_model_snapshot'], 'fake-stage0-v1-20261128')
                self.assertEqual(set(a['usage_null_reasons']), set(a['usage']))
                if reply.raw or kind == 'COMPLETE_RESPONSE':
                    self.assertEqual(base64.b64decode(a['raw_response_bytes_b64']), reply.raw)
                    self.assertEqual(a['response_sha256'], digest(reply.raw))
                if b'\xff' in reply.raw:
                    self.assertIsNone(a['raw_response_text'])
                    self.assertEqual(a['decode_error'], 'INVALID_UTF8')
                if kind == 'RESOLUTION_UNVERIFIABLE':
                    self.assertTrue(a['resolution_unverifiable'])
                    self.assertIn('resolved_model_snapshot', a['resolved_null_reasons'])
                replay = run_session(self.obs, 'A11', self.cache, ReplayProvider(record['transport_attempts']),
                                     budget=budget)
                self.assertEqual(canon(record), canon(replay))

    def test_isolation_alignment_and_envelope_identity(self):
        provider = FakeProvider((self.select, DEFAULT))
        forward = {a: run_session(self.obs, a, self.cache, provider) for a in ASSISTED_ARMS}
        reverse = {a: run_session(self.obs, a, self.cache, provider) for a in reversed(ASSISTED_ARMS)}
        self.assertEqual(canon(forward), canon(reverse))
        contexts = {a: assemble_arm_context(prepare_arm_input(self.obs, a), a) for a in ASSISTED_ARMS}
        verify_quartet_alignment(contexts)
        contexts['A11']['context_manifest']['snapshot_sha256'] = 'changed'
        with self.assertRaisesRegex(SimRefusal, 'QUARTET_ALIGNMENT_MISMATCH'):
            verify_quartet_alignment(contexts)
        valid = contexts['A00']
        with self.assertRaisesRegex(SimRefusal, 'SESSION_ISOLATION_VIOLATION'):
            ProviderSession('x', 'c10', 'A00', 0, 'canonical', provider, conversation_handle='shared')
        session = ProviderSession('x', 'c10', 'A00', 0, 'canonical', provider)
        envelope = dict(envelope_version=ENVELOPE_VERSION, context=valid['delivered_payload'], turn_feedback=[])
        kw = dict(ledger_turn_index=0, utc_timestamp='2026-11-28T00:00:00Z', provider_time_stratum='test')
        with self.assertRaisesRegex(SimRefusal, 'CONTEXT_MANIFEST_MISMATCH'):
            session.dispatch(envelope, contexts['A11']['context_manifest'], **kw)
        with self.assertRaisesRegex(SimRefusal, 'TRANSPORT_TIME_INVALID'):
            session.dispatch(envelope, valid['context_manifest'], **(kw | {'utc_timestamp': '2026-02-30T00:00:00Z'}))
        with self.assertRaisesRegex(SimRefusal, 'SESSION_ISOLATION_VIOLATION'):
            session.dispatch(envelope, dict(valid['context_manifest'], arm='A11'), **kw)
        session.dispatch(envelope, valid['context_manifest'], **kw)
        with self.assertRaisesRegex(SimRefusal, 'SELECTIVE_RERUN_FORBIDDEN'):
            session.dispatch(envelope, valid['context_manifest'], resume=True, **kw)
        for left, right in (('A00', 'A01'), ('A10', 'A11')):
            self.assertEqual([t['charged_tokens'] for t in forward[left]['turns']],
                             [t['charged_tokens'] for t in forward[right]['turns']])
        self.assertNotIn('outpoint_to_ref', forward['A11']['turns'][0]['context_manifest'])

    def test_truthful_actions_and_malformed_off(self):
        ref = render_observation(self.obs)['observation']['obligation']['obligation_ref']
        malformed = TransportReply(raw=canon(dict(action='override_inputs', input_refs=[], obligation_ref=ref)))
        other = TransportReply(raw=canon(dict(action=['unknown'])))
        off = _run(self.obs, self.cache, 'A00', malformed, CONFIRM, other)
        self.assertEqual((off['off_malformed_override_attempts'], off['off_forbidden_override_attempts']), (1, 1))
        self.assertEqual([r['action'] for r in off['prior_actions']], ['override_inputs'])
        self.assertEqual([r['error_code'] for r in off['attempts']],
                         ['SCHEMA_INVALID', 'PERMISSION_DENIED', 'SCHEMA_INVALID'])
        on = _run(self.obs, self.cache, 'A11', self.select, ABANDON)
        self.assertEqual(on['outcome'], 'BEHAVIORAL_ABANDONED')
        self.assertIsNone(on['accepted_proposal'])
        self.assertEqual(on['submissions_used'], 0)
        first = on['turns'][1]['request_envelope']['turn_feedback'][0]
        self.assertEqual((first['kind'], first['quote_summary']['requested_fee_rate_sat_vb'],
                          first['quote_summary']['feasible']), ('override_quote', 1, True))

    def test_strict_parser_and_quota(self):
        for raw in (b'{"a":1,"a":2}', b'{"x":NaN}', b'{"x":Infinity}', b'{"x":1e1000}',
                    b'[]', b'```json\n{}```', b'{"x":' + b'[' * 16 + b'0' + b']' * 16 + b'}',
                    b'{"x":"' + b'a' * 65536 + b'"}'):
            transport = dict(raw_response_text=raw.decode(), response_bytes_received=len(raw), finish_reason='stop')
            self.assertIsNone(parse_action(transport))
        record = _run(self.obs, self.cache, 'A10', self.select, self.select, DEFAULT,
                      budget=AttemptBudget(max_quote_reads=1))
        self.assertEqual(record['attempts'][1]['error_code'], 'QUOTE_QUOTA_EXHAUSTED')
        self.assertEqual(record['quote_reads_used'], 1)
        tool = FakeAction('calculate_manual_tx')
        record = _run(self.obs, self.cache, 'A00', tool, tool, DEFAULT,
                      budget=AttemptBudget(max_calculator_calls=1))
        self.assertEqual(record['calculator_calls_used'], 1)
        self.assertEqual(record['attempts'][1]['error_code'], 'TOOL_QUOTA_EXHAUSTED')
        self.assertEqual(record['submissions_used'], 1)

    def test_cache_binding_integrity_and_incomplete_liquidity(self):
        validate_complete_cache(self.cache)
        exact = self.cache.exact
        exact.pop(next(iter(exact)))
        partial = QuoteCache(self.obs, default=self.cache.default, exact=exact)
        with self.assertRaisesRegex(SimRefusal, 'QUOTE_CACHE_INCOMPLETE'):
            preflight_synthetic(self.obs, partial)
        default = self.cache.default
        default['modeled_vsize'] += 1
        with self.assertRaisesRegex(SimRefusal, 'SNAPSHOT_CORRUPT'):
            QuoteCache(self.obs, default=default, exact=exact)
        exact[next(iter(exact))]['fee_sats'] += 1
        with self.assertRaisesRegex(SimRefusal, 'SNAPSHOT_CORRUPT'):
            QuoteCache(self.obs, default=self.cache.default, exact=exact)
        changed = replace(self.obs, policy=dict(self.obs.policy, consolidation_setting='c1'))
        out = _run(changed, self.cache, 'A00', DEFAULT)
        self.assertEqual((out['outcome'], out['outage_kind'], out['transport_attempts']),
                         ('INFRASTRUCTURE_OUTAGE', 'SNAPSHOT_CORRUPT', []))
        no_d = dict(self.cache.default, disposition='unresolved', inputs=[], outputs=[], fee_sats=None,
                    modeled_vsize=None, proposal_hash=None)
        from paper01_stage0_sim.cache import _default_view
        obs = replace(self.obs, default_proposal=_default_view(no_d))
        record = _run(obs, QuoteCache(obs, default=no_d, exact={}), 'A11', DEFAULT)
        self.assertEqual(record['outage_kind'], 'D_UNRESOLVED_UNCERTIFIED')
        self.assertEqual(record['transport_attempts'], [])


class AnalysisAndAudit(unittest.TestCase):
    def test_replicate_matching_primary_filter_and_no_complete(self):
        def row(state, rep, values, *, setting='c10', variant='canonical', effective=True):
            return dict(state_id=state, planned_replicate_id=rep, consolidation_setting=setting,
                        presentation_variant=variant, model_id='m', effective=effective,
                        scores={k: dict(R_H_std=v) for k, v in values.items()})

        rows = [row('s', 0, {'A11': 0, 'D': 1}),
                row('s', 1, {'A11': None, 'D': 0}),
                row('t', 0, {'A11': Q(1, 2), 'D': None}),
                row('s', 0, {'A11': 1, 'D': 0}, effective=False),
                row('ignored-setting', 0, {'A11': 1, 'D': 0}, setting='c1'),
                row('ignored-order', 0, {'A11': 1, 'D': 0}, variant='perm_a')]
        summary = summarize_missingness_bounds(rows, {'A11': 1, 'D': -1})
        self.assertEqual(summary['N_assigned'], 2)
        self.assertEqual(summary['N_complete_states'], 1)
        self.assertEqual(summary['complete_case_mean'], -1)
        self.assertEqual(summary['manski_bounds'], (Q(-1, 2), Q(1, 4)))
        self.assertEqual(summary['all_available_by_arm']['D']['n_arm'], 1)
        summary = summarize_missingness_bounds(rows[1:3], {'A11': 1, 'D': -1})
        self.assertIsNone(summary['complete_case_mean'])
        self.assertEqual(summary['complete_case_null_reason'], 'no_complete_states')
        with self.assertRaisesRegex(SimRefusal, 'DUPLICATE_EFFECTIVE_ASSIGNMENT'):
            summarize_missingness_bounds(rows + rows[:1], {'A11': 1, 'D': -1})

    def test_manual_manifest_and_contrasts(self):
        roster = manual_fixture_roster()
        manifest = build_balanced_manual_subset(roster, 4)
        self.assertEqual(manifest, build_balanced_manual_subset(reversed(roster), 4))
        self.assertEqual(manifest['arms']['M0'], manifest['arms']['M1'])
        self.assertEqual(sorted(v for v in manifest['stratum_quotas'].values() if v), [1] * 4)
        self.assertEqual(manifest['manifest_sha256'], checksum({k: v for k, v in manifest.items()
                                                               if k != 'manifest_sha256'}))
        with self.assertRaisesRegex(SimRefusal, 'OUTCOME_SELECTION_FORBIDDEN'):
            build_balanced_manual_subset([dict(roster[0], outcome='accepted')], 1)
        with self.assertRaisesRegex(SimRefusal, 'INSUFFICIENT_STRATUM_CAPACITY'):
            build_balanced_manual_subset(roster, 9)
        result = compute_stage0_contrasts(fixture(SCENARIOS[-1])['assignments'], metrics=('R_H_std',))
        rows = result['metrics']['R_H_std']
        self.assertEqual(rows['A']['complete_case_mean'], Q(-1, 3))
        self.assertEqual(rows['G']['complete_case_mean'], 0)
        self.assertEqual(rows['I']['complete_case_mean'], 0)
        self.assertEqual(rows['M1_vs_M0']['N_assigned'], 4)
        self.assertTrue(rows['M0_vs_A00']['includes_fee_contract_difference'])
        self.assertTrue(rows['M1_vs_A01']['includes_fee_contract_difference'])

    def test_r4_compatibility_and_read_only_audit(self):
        self.assertTrue(ACTIVE)
        report = audit_r4_stage0_compatibility(BANK)
        self.assertTrue(report['frame_verified'])
        self.assertEqual(report['integrity']['files_verified'], 23)
        self.assertTrue(report['integrity']['mtimes_unchanged'])
        self.assertEqual(report['integrity']['manifest_sha256_before'], R4_MANIFEST_SHA256)
        self.assertEqual(report['integrity']['manifest_sha256_after'], R4_MANIFEST_SHA256)
        cells = {(r['state_id'], r['consolidation_setting']): r for r in report['cells']}
        self.assertEqual(len(cells), 14)
        expected = {'DEV-02': 141, 'DEV-03': 141, 'DEV-04': 208, 'DEV-05': 110}
        for setting in ('c10', 'c1'):
            for state, nominal in expected.items():
                row = cells[state, setting]
                self.assertTrue(row['default_matches'])
                self.assertTrue(row['p_matches'])
                self.assertEqual(row['off_first'], 'PERMISSION_DENIED')
                self.assertEqual(row['off_forbidden_override_attempts'], 1)
                self.assertEqual((row['on_first'], row['on_second']), ('quoted', 'accepted'))
                for manual in row['manual'].values():
                    self.assertEqual((manual['nominal'], manual['archived'], manual['observed'],
                                      manual['outcome']),
                                     (nominal, nominal, nominal + 1, 'EXECUTION_ENVIRONMENT_UNATTRIBUTED'))
            quote = cells['DEV-09', setting]
            self.assertLess(quote['tight_turn_one'], 65536)
            self.assertGreater(quote['tight_turn_one'] + quote['tight_refused_turn_two'], 65536)
            self.assertEqual(quote['roomy_outcome'], 'BEHAVIORAL_ACCEPTED')
            self.assertTrue(cells['DEV-10', setting]['certified_infeasible_liquidity'])
        for setting in ('c10', 'c1'):
            miss = cells['DEV-06', setting]
            self.assertEqual((miss['exact_entries'], miss['universe'], miss['outcome'], miss['error']),
                             (2, 255, 'INSTRUMENT_HALT', 'QUOTE_CACHE_MISS'))
        _, cache = load_r4_quote_cache(BANK, 'DEV-10', 'c1')
        self.assertTrue(cache.certified_infeasible_liquidity)
        self.assertEqual(DENIED, [])

    def test_ast_size_and_bytecode_hygiene(self):
        runtime = Path(__file__).resolve().parents[1]
        modules = list((runtime / 'paper01_stage0_sim').glob('*.py'))
        self.assertLessEqual(len(modules), 8)
        self.assertLessEqual(sum(p.stat().st_size for p in modules), 112000)
        banned = {'subprocess', 'socket', 'urllib', 'http', 'requests', 'ctypes', 'multiprocessing'}
        for path in modules + list((runtime / 'tests_stage0_sim').glob('*.py')):
            for node in ast.walk(ast.parse(path.read_bytes())):
                if isinstance(node, ast.Import):
                    self.assertFalse({name.name.split('.')[0] for name in node.names} & banned)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(node.module.split('.')[0], banned)
        instruments = runtime.parents[1]
        self.assertEqual(list(instruments.rglob('*.pyc')), [])
        self.assertEqual(list(instruments.rglob('__pycache__')), [])
        self.assertEqual(DENIED, [])


class Pair338Regressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.obs, cls.cache, cls.bundle, cls.chosen = synthetic_state('pair338-regression')
        cls.select = FakeAction('override_inputs', cls.chosen)

    def test_non_retryable_transport_errors_preserve_kind(self):
        cases = (
            (TransportReply(outcome_kind='SNAPSHOT_CORRUPT', finish_reason=None), 'SNAPSHOT_CORRUPT', False),
            (TransportReply(outcome_kind='PROVIDER_4XX_TRANSPORT', finish_reason=None),
             'PROVIDER_4XX_TRANSPORT', False),
            (TransportReply(raw=b'{"error":"bad_request"}', outcome_kind='PROVIDER_4XX_TRANSPORT',
                            finish_reason=None), 'PROVIDER_4XX_TRANSPORT', False),
            (TransportReply(outcome_kind='PROVIDER_VERSION_DRIFT', finish_reason=None),
             'PROVIDER_VERSION_DRIFT', False),
            (TransportReply(outcome_kind='RESOLUTION_UNVERIFIABLE', finish_reason=None),
             'RESOLUTION_UNVERIFIABLE', True),
            (TransportReply(outcome_kind='TRUNCATED_STREAM', safe_replay_verified=True, finish_reason=None),
             'PARTIAL_AMBIGUOUS_DELIVERY', False),
            (TransportReply(raw=b'x', outcome_kind='TIMEOUT', safe_replay_verified=True, finish_reason=None),
             'PARTIAL_AMBIGUOUS_DELIVERY', False),
        )
        for reply, expected_kind, expected_unver in cases:
            with self.subTest(reply=reply):
                rec = _run(self.obs, self.cache, 'A11', reply)
                self.assertEqual((rec['outcome'], rec['outage_kind']), ('INFRASTRUCTURE_OUTAGE', expected_kind))
                att = rec['transport_attempts'][0]
                self.assertEqual((att['outcome_kind'], att['resolution_unverifiable']),
                                 (expected_kind, expected_unver))
                self.assertEqual(rec['attrition_table'][0]['outage_kind'], expected_kind)
                if reply.raw:
                    self.assertEqual(base64.b64decode(att['raw_response_bytes_b64']), reply.raw)
                replay = run_session(self.obs, 'A11', self.cache, ReplayProvider(rec['transport_attempts']))
                self.assertEqual(canon(rec), canon(replay))

    def test_uppercase_bech32_manual_proposal_and_scoring(self):
        quote = self.cache.default
        pts = tuple(reversed(quote['inputs']))
        full_upper = tuple((o['address'].upper(), o['value_sats']) for o in quote['outputs'])
        pay_upper = ((quote['outputs'][0]['address'].upper(), quote['outputs'][0]['value_sats']),
                     *((o['address'], o['value_sats']) for o in quote['outputs'][1:]))
        for arm, outs in (('M0', full_upper), ('M1', pay_upper)):
            with self.subTest(arm=arm):
                rec = _run(self.obs, self.cache, arm, FakeAction('submit_manual', pts, outs))
                self.assertEqual(rec['outcome'], 'BEHAVIORAL_ACCEPTED')
                acc_outs = rec['accepted_proposal']['outputs']
                self.assertEqual([o['role'] for o in acc_outs], [o['role'] for o in quote['outputs']])
                self.assertEqual([o['address'] for o in acc_outs], [o['address'] for o in quote['outputs']])
                self.assertEqual([o['submitted_address'] for o in acc_outs], [a for a, _ in outs])
                scored = score_hypothetical_proposal(self.bundle, rec)
                self.assertEqual((scored['proposal_completion'], scored['R_H_std']), ('1', '1/3'))
                self.assertEqual([o['address'] for o in scored['hypothetical_tx']['outputs']],
                                 [o['address'] for o in quote['outputs']])
                replay = run_session(self.obs, arm, self.cache, ReplayProvider(rec['transport_attempts']))
                self.assertEqual(canon(rec), canon(replay))

    def test_quote_quota_exhausted_does_not_consume_submission(self):
        rec = _run(self.obs, self.cache, 'A11', self.select, self.select, DEFAULT,
                   budget=AttemptBudget(max_submissions=1, max_quote_reads=1))
        self.assertEqual((rec['outcome'], rec['submissions_used'], rec['quote_reads_used']),
                         ('BEHAVIORAL_ACCEPTED', 1, 1))
        self.assertTrue(rec['first_submission_valid'])
        self.assertTrue(rec['first_proposal_valid'])
        qerr = rec['attempts'][1]
        self.assertEqual((qerr['status'], qerr['error_code'], qerr['submission_consumed']),
                         ('quote_error', 'QUOTE_QUOTA_EXHAUSTED', False))
        self.assertEqual(rec['turn_feedback'][1]['kind'], 'quote_error')

    def test_ordering_evidence_missing_fails_closed(self):
        rows = fixture(SCENARIOS[0])['assignments']
        canon_only = [r for r in rows if r['presentation_variant'] == 'canonical']
        dec = evaluate_stage0_decision(canon_only)
        self.assertEqual(dec['verdict'], 'REDESIGN')
        self.assertIn('ORDER_EVIDENCE_MISSING', dec['reason_codes'])
        partial_order = [r for r in rows if not (r['state_id'] == 'synthetic-01-01'
                                                 and r['presentation_variant'] == 'perm_b')]
        dec2 = evaluate_stage0_decision(partial_order)
        self.assertEqual(dec2['verdict'], 'REDESIGN')
        self.assertIn('ORDER_EVIDENCE_MISSING', dec2['reason_codes'])

    def test_extension_retained_state_digest_prevents_tampering(self):
        res = fixture(SCENARIOS[1])
        record = res['initial_decision']['extension_record']
        self.assertEqual(res['initial_decision']['retained_state_digests'], record['retained_state_digests'])
        tampered_score = deepcopy(res['assignments'])
        for row in tampered_score:
            if row['state_id'] == 'extension-01' and row['presentation_variant'] == 'canonical':
                row['scores']['D'] = deepcopy(row['scores']['A11'])
        with self.assertRaisesRegex(SimRefusal, 'EXTENSION_ROSTER_INVALID'):
            evaluate_stage0_decision(tampered_score, extension_used=1, prior_extension_record=record)
        tampered_cell = deepcopy(res['assignments'])
        for row in tampered_cell:
            if row['state_id'] == 'extension-01' and row['presentation_variant'] == 'canonical':
                row['cells']['A11']['transport_attempts'][0]['response_sha256'] = '0' * 64
        with self.assertRaisesRegex(SimRefusal, 'EXTENSION_ROSTER_INVALID'):
            evaluate_stage0_decision(tampered_cell, extension_used=1, prior_extension_record=record)
        bad_rec = deepcopy(record)
        bad_rec['retained_state_digests']['extension-01'] = '0' * 64
        with self.assertRaisesRegex(SimRefusal, 'EXTENSION_RECORD_INVALID'):
            evaluate_stage0_decision(res['assignments'], extension_used=1, prior_extension_record=bad_rec)

    def test_additional_guards_and_edge_paths(self):
        # 1. RECORD_INPUT_RESUME_REQUIRED before whole-quartet replacement
        no_resume = {arm: _run(self.obs, self.cache, arm,
                               TIMEOUT if arm == 'A11' else DEFAULT,
                               transport_policy=TransportPolicy(max_transport_retries_before_response=0),
                               d15_policy=D15Policy(max_resumes_per_turn=0))
                     for arm in ASSISTED_ARMS}
        with self.assertRaisesRegex(SimRefusal, 'RECORD_INPUT_RESUME_REQUIRED'):
            whole_quartet_replacement(no_resume, 1, lambda rep: no_resume)

        # 2. Manual pair EXECUTION_ENVIRONMENT_UNATTRIBUTED is non-replaceable
        manual_pair = {arm: _run(self.obs, self.cache, arm, *manual_tape(self.cache.default),
                                 signed_vsize_oracle=_mismatched_size if arm == 'M0' else None)
                       if arm == 'M0' else _run(self.obs, self.cache, arm, *manual_tape(self.cache.default))
                       for arm in ('M0', 'M1')}
        with self.assertRaisesRegex(SimRefusal, 'INSTRUMENT_HALT_NON_REPLACEABLE'):
            whole_quartet_replacement(manual_pair, 1, lambda rep: manual_pair)

        # 3. QUOTE_UNRESOLVED -> INSTRUMENT_HALT
        exact = self.cache.exact
        exact[self.chosen] = dict(disposition='unresolved', inputs=[], outputs=[], fee_sats=None,
                                  modeled_vsize=None, proposal_hash=None, selection_key=None, construction_key=None)
        unres_cache = QuoteCache(self.obs, default=self.cache.default, exact=exact)
        halted = _run(self.obs, unres_cache, 'A11', self.select)
        self.assertEqual((halted['outcome'], halted['outage_kind'], halted['error_code']),
                         ('INSTRUMENT_HALT', 'QUOTE_UNRESOLVED', 'QUOTE_UNRESOLVED'))

        # 4. ADDRESS_INVALID -> OUTPUT_ADDRESS_INVALID in calculator tool
        bad_tool = FakeAction('calculate_manual_tx', self.chosen, (('not-a-bech32-addr', 10000),))
        t_rec = _run(self.obs, self.cache, 'M1', bad_tool, ABANDON)
        self.assertEqual(t_rec['attempts'][0]['error_code'], 'OUTPUT_ADDRESS_INVALID')

        # 5. EMPTY_COHORT_ELIGIBLE_PAIRS
        singleton_bundle = deepcopy(self.bundle)
        a0 = singleton_bundle['cohort']['actors']['actor'][0]
        singleton_bundle['cohort']['actors'] = {'actor': [a0]}
        singleton_bundle['cohort']['enrollment_slots'] = {a0: singleton_bundle['cohort']['enrollment_slots'][a0]}
        with self.assertRaisesRegex(SimRefusal, 'EMPTY_COHORT_ELIGIBLE_PAIRS'):
            score_hypothetical_proposal(singleton_bundle, dict(outcome='BEHAVIORAL_ABANDONED'))

        # 6. Direct D17 guards on cloned go_signal rows
        base_rows = fixture(SCENARIOS[0])['assignments']

        # WORST_CASE_VALIDITY_OUTAGE_BREACH (2 of 8 A11 missing -> 6/8 < 17/20)
        wc = deepcopy(base_rows)
        for r in wc:
            if r['presentation_variant'] == 'canonical' and r['state_id'][-2:] in ('07', '08'):
                r['scores']['A11'] = dict(outcome='INFRASTRUCTURE_OUTAGE', missing=True,
                                          proposal_completion=None, R_H_std=None,
                                          avoidable_component_joins_rate=None, R_ORACLE=None)
        self.assertIn('WORST_CASE_VALIDITY_OUTAGE_BREACH', evaluate_stage0_decision(wc)['reason_codes'])

        # ORDER_DELTA_R_EXCEEDED
        od = deepcopy(base_rows)
        for r in od:
            if r['presentation_variant'] == 'perm_b':
                r['scores']['A11']['R_H_std'] = '1/3'
        self.assertIn('ORDER_DELTA_R_EXCEEDED', evaluate_stage0_decision(od)['reason_codes'])

        # COMPLETION_BELOW_FLOOR (raw + noninferiority margin) + MISSED_PAYMENT_PRIVACY_ARTIFACT
        mp = deepcopy(base_rows)
        for r in mp:
            if r['presentation_variant'] == 'canonical' and r['state_id'][-2:] in ('01', '02'):
                r['scores']['A11'].update(outcome='BEHAVIORAL_ABANDONED', proposal_completion='0',
                                          R_H_std='0', chosen_inputs=None)
            elif r['presentation_variant'] == 'canonical':
                r['scores']['D']['R_H_std'] = '0'
        mp_dec = evaluate_stage0_decision(mp)
        self.assertIn('COMPLETION_BELOW_FLOOR', mp_dec['reason_codes'])
        self.assertIn('MISSED_PAYMENT_PRIVACY_ARTIFACT', mp_dec['reason_codes'])

        # completion_noninferiority_margin alone (7/8 = 0.875 >= 17/20 floor, but CI lower = -1/4 < -1/20)
        ni = deepcopy(base_rows)
        for r in ni:
            if r['presentation_variant'] == 'canonical' and r['state_id'][-2:] == '01':
                r['scores']['A11'].update(outcome='BEHAVIORAL_ABANDONED', proposal_completion='0', chosen_inputs=None)
        ni_dec = evaluate_stage0_decision(
            ni, params=replace(Stage0DecisionParams(), completion_noninferiority_margin=Q(1, 20)))
        self.assertIn('COMPLETION_BELOW_FLOOR', ni_dec['reason_codes'])

        # INPUT_CHOICE_VARIATION_INSUFFICIENT
        iv = deepcopy(base_rows)
        for r in iv:
            if r['presentation_variant'] == 'canonical':
                for arm in ('A10', 'A11'):
                    r['scores'][arm]['chosen_inputs'] = deepcopy(r['scores']['D']['chosen_inputs'])
        self.assertIn('INPUT_CHOICE_VARIATION_INSUFFICIENT', evaluate_stage0_decision(iv)['reason_codes'])
