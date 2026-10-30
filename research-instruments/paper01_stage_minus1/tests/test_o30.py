"""O30–O32 determinate rules D1–D9 and R1–R11, the O32 header cap and the O35 corrections, with isolated HEAD witnesses.

Only public entry points and development fixtures are used. No writes, workers,
or nested suites occur here. WITNESSES exposes the same isolated observations to
the external discrimination harness; each unittest asserts the candidate result.
"""
from copy import deepcopy
from fractions import Fraction
import io
import unittest

from paper01_static import acceptance, conformance, evaluate, rejection
from paper01_static.public import canonical_json
from tests.test_instrument import load

OBS = ('H_std', 'CIOH_only', 'ORACLE_OWN_OUTPUT')
MATCH = ('MATCH',)


def renamed(value, old, new):
    """Replace every occurrence of the identifier, in both keys and values."""
    if isinstance(value, dict):
        return {(new if k == old else k): renamed(v, old, new) for k, v in value.items()}
    if isinstance(value, list):
        return [renamed(v, old, new) for v in value]
    return new if isinstance(value, str) and value == old else value


def report(case):
    return evaluate.compute(**conformance.remove_expectations(case))


def golden(case, annotations=True):
    case = deepcopy(case)
    result = report(case)
    case['expectations'] = deepcopy(result['expectations'])
    if annotations:
        for block in case['blocks']:
            for tx in block['transactions']:
                tx['expectation'] = deepcopy(result['annotations'][tx['id']])
    return case


def outcome(case):
    try:
        _, mismatches = conformance.check_case(case)
    except rejection.Paper01Rejection as error:
        return (error.stage, error.code, error.location)
    return ('MISMATCH', tuple(m['path'] for m in mismatches)) if mismatches else MATCH


def error(stage, code, path):
    return (stage, code, path)


def mismatch(path):
    return ('MISMATCH', (path,))


def preceding_case(label, rotate=False, complete=False):
    case = renamed(load(6), 'a', label)
    if complete:
        case = golden(case)
    for bi, block in enumerate(case['blocks']):
        for ti, tx in enumerate(block['transactions']):
            evidence = tx['expectation']['strictly_preceding_output_evidence']
            if label in evidence:
                path = f'/blocks/{bi}/transactions/{ti}/expectation/strictly_preceding_output_evidence/{label}/0'
                if rotate:
                    s = evidence[label][0]
                    evidence[label][0] = s[1:] + s[:1]
                return case, path
    raise AssertionError('fixture 06 must contain the preceding-output witness')


def named_case():
    case = load(13)
    case['reporting']['named_checkpoints'] = {'public_partitions': 'cb'}
    case['expectations']['public_partitions'] = report(case)['expectations']['public_partitions']
    return case


def alternate_null_case(label):
    case = renamed(load(13), 'unreachable_view', label)
    case['expectations']['alternate_cohorts'] = {label: {
        'all_observers_metrics': {'R_run': None, 'null_reasons': {'R_run': 'not_applicable'}}}}
    return case


def extra_subset(label, value):
    case = load(25)
    case['expectations']['cohort_subsets_all_observers'][label] = value
    return case


def receipt_incomplete():
    case = load(25)
    del case['expectations']['cohort_subsets_all_observers']['receipt_only']['R_micro']
    return case


def diagnostic_case():
    case = load(13)
    case['expectations']['observer_diagnostics'] = report(case)['expectations']['observer_diagnostics']
    return case


def metric_optional():
    case = load(1)
    case['expectations']['metrics']['H_std']['incremental_TP'] = report(case)['expectations']['metrics']['H_std']['incremental_TP']
    return case


def oracle_optional():
    case = load(1)
    case['blocks'][0]['transactions'][0]['expectation']['ORACLE_OWN_OUTPUT']['suppressed_identity_edges'] = []
    return case


def subset_addresses():
    case = load(25)
    case['expectations']['cohort_subsets_all_observers']['bootstrap_only']['addresses'] = 0
    return case


def full_addresses():
    case = load(13)
    case['expectations']['full_history_pair_counts'] = {'all_observers': {'addresses': []}}
    return case


def alias_reasons(number):
    v = report(load(number))['expectations']['full_history_pair_counts']['all_observers']
    return {k for k, child in v.items() if child is None} == set(v.get('null_reasons', {}))


def undeclared_case(target=None, partitions=False):
    """Fixture 13 plus an alternate target under the undeclared label `undeclared` (a copy of the declared
    target when none is given), optionally with an undeclared checkpoint view z_partitions."""
    case = load(13)
    if partitions:
        case['expectations']['z_partitions'] = deepcopy(case['expectations']['baseline_partitions'])
    alternates = case['expectations']['alternate_cohorts']
    alternates['undeclared'] = deepcopy(alternates['unreachable_view'] if target is None else target)
    return case


def checkpoint_case(name, kind):
    """Fixture 10 with its checkpoint renamed to `name` (no suffix): the complete view, the minimal target
    {"total_pairs": 0}, or the view without public_partitions and evaluator_completion."""
    case = load(10)
    case['reporting']['named_checkpoints'][name] = case['reporting']['named_checkpoints'].pop('after_t_partitions')
    view = case['expectations'].pop('after_t_partitions')
    if kind == 'minimal':
        view = {'total_pairs': 0}
    elif kind == 'without partitions':
        for observer in OBS:
            del view[observer]['public_partitions'], view[observer]['evaluator_completion']
    case['expectations'][name] = view
    return case


def compute_outcome(case):
    try:
        evaluate.compute(**conformance.remove_expectations(case))
    except rejection.Paper01Rejection as error:
        return (error.stage, error.code, error.location)
    return ('COMPUTED',)


def header_outcome(size=None, golden=None):
    """Encode a transport header (of exactly `size` bytes, or carrying `golden`) and read it back."""
    header = {'expected_case_id': 'c', 'freeze_record': '/r', 'payload_length': 2, 'oracle': None,
              'mandatory_targets': [], 'golden': golden or {'expectations': {}, 'annotations': {}, 'padding': ''}}
    if size is not None:
        header['golden']['padding'] = 'x' * (size - len(canonical_json(header).encode()))
        assert len(canonical_json(header).encode()) == size
    try:
        decoded, payload = acceptance.read_transport(io.BytesIO(acceptance.encode_transport(header, b'{}')))
    except acceptance.TransportFailure as error:
        return 'TransportFailure: ' + str(error)
    return 'transported' if (decoded, payload) == (header, b'{}') else 'altered'


def nested_golden(levels):
    """A golden sidecar with exactly `levels` levels of container nesting (the transport header adds one)."""
    value = {'TP': 0}
    for _ in range(levels - 3):
        value = {'all_observers': value}
    return {'expectations': {'full_history_pair_counts': value}, 'annotations': {}}


ENROLLMENT_TARGETS = ['/expectations/cohort_membership', '/expectations/cohort_subsets*']


def enrollment_targets(**sections):
    """Acceptance mandatory-target check of fixture 25's complete golden with the given subset sections (O35)."""
    case = golden(load(25))
    case['expectations'].update(deepcopy(sections))
    try:
        acceptance.validate_targets(case, ENROLLMENT_TARGETS)
    except acceptance.IntegrityFailure as error:
        return 'IntegrityFailure: ' + str(error)
    return 'accepted'


def witnesses():
    """id -> (observation, exact HEAD result, exact candidate result).

    The observations are callables, so importing this module does not compute or
    validate any fixture. Controls use the same builders as their witnesses.
    """
    result = {}
    for n in (2, 6, 13, 21):
        result[f'W1-{n:02}'] = (lambda n=n: alias_reasons(n), False, True)
    p = '/expectations/observer_diagnostics/H_std/change_prediction_coverage'
    result['W2'] = (lambda: outcome(diagnostic_case()), error('case_contract', 'FIELD_NULLABILITY', p), MATCH)
    for name in ('B3', 'C_run', 'x'):
        head = MATCH if name == 'x' else error('case_contract', 'FIELD_NULLABILITY',
            '/expectations/baseline_metrics/CIOH_only/one_pair_resolution_by_actor/' + name)
        result[('C3-' if name == 'x' else 'W3-') + name] = (
            lambda name=name: outcome(renamed(load(13), 'A', name)), head, MATCH)
    result['W4'] = (lambda: outcome(receipt_incomplete()), MATCH,
        error('case_contract', 'REQUIRED_KEYS', '/expectations/cohort_subsets_all_observers/receipt_only'))
    _, p = preceding_case('public_partitions')
    result['W5'] = (lambda: outcome(preceding_case('public_partitions', True)[0]), MATCH, mismatch(p))
    result['C5'] = (lambda: outcome(preceding_case('public_partitions')[0]), MATCH, MATCH)
    result['W6'] = (lambda: outcome(named_case()), error('case_contract', 'ARRAY', '/expectations/public_partitions'), MATCH)
    for name in ('cohort_subsets_custom', 'x'):
        p = '/expectations/alternate_cohorts/' + name + '/all_observers_metrics/R_run'
        candidate = error('case_contract', 'FIELD_NULLABILITY', p)
        # On HEAD the supplied null compares to computed 0 and its reason to <missing>.
        head = mismatch(p) if name == 'cohort_subsets_custom' else candidate
        if name == 'cohort_subsets_custom':
            head = ('MISMATCH', (p, p.rsplit('/', 1)[0] + '/null_reasons/R_run'))
        result['W7' if name != 'x' else 'C7'] = (lambda name=name: outcome(alternate_null_case(name)), head, candidate)
    p = '/expectations/cohort_subsets_all_observers/'
    result['W8'] = (lambda: outcome(extra_subset('full_history_B3', {'H_std': {'total_pairs': 0}})),
        error('case_contract', 'REQUIRED_KEYS', p + 'full_history_B3/H_std'), mismatch(p + 'full_history_B3'))
    result['C8'] = (lambda: outcome(extra_subset('x', {'H_std': {'total_pairs': 0}})), mismatch(p + 'x'), mismatch(p + 'x'))
    result['W9-metric'] = (lambda: outcome(metric_optional()),
        error('case_contract', 'UNKNOWN_KEYS', '/expectations/metrics/H_std'), MATCH)
    result['W9-annotation'] = (lambda: outcome(oracle_optional()),
        error('case_contract', 'UNKNOWN_KEYS', '/blocks/0/transactions/0/expectation/ORACLE_OWN_OUTPUT'), MATCH)
    p = '/expectations/cohort_subsets_all_observers/bootstrap_only/addresses'
    result['W10-subset'] = (lambda: outcome(subset_addresses()), mismatch(p), error('case_contract', 'ARRAY', p))
    p = '/expectations/full_history_pair_counts/all_observers/addresses'
    result['W10-full'] = (lambda: outcome(full_addresses()), mismatch(p), error('case_contract', 'EXACT_TYPE', p))
    result['W11'] = (lambda: outcome(renamed(load(10), 'after_t_partitions', 'final_partitions_b_partitions')),
        error('case_contract', 'ARRAY', '/expectations/final_partitions_b_partitions/CIOH_only'), MATCH)
    result['C11'] = (lambda: outcome(load(10)), MATCH, MATCH)
    result['W12'] = (lambda: outcome(checkpoint_case('T', 'minimal')), error('case_contract', 'REQUIRED_KEYS', '/expectations/T'),
        error('reporting', 'CHECKPOINT_LABEL_SUFFIX', '/reporting/named_checkpoints/T'))
    p = error('reporting', 'CHECKPOINT_LABEL_SUFFIX', '/reporting/named_checkpoints/x')
    result['C12'] = (lambda: outcome(checkpoint_case('x', 'minimal')), p, p)
    result['W13'] = (lambda: header_outcome(70000), 'TransportFailure: header exceeds 64 KiB cap', 'transported')
    result['C13'] = (lambda: header_outcome(60000), 'transported', 'transported')
    refused = 'IntegrityFailure: empty mandatory comparison object: /expectations/cohort_subsets*'
    result['W14-shared-empty'] = (lambda: enrollment_targets(cohort_subsets_all_observers={}), refused, 'accepted')
    result['W14-separate-empty'] = (lambda: enrollment_targets(cohort_subsets={}), refused, 'accepted')
    result['C14-both-empty'] = (lambda: enrollment_targets(cohort_subsets={}, cohort_subsets_all_observers={}), refused, refused)
    result['C14-both-complete'] = (lambda: enrollment_targets(), 'accepted', 'accepted')
    return result


class O30Regressions(unittest.TestCase):
    def assertCase(self, case, expected=MATCH):
        self.assertEqual(outcome(case), expected)

    def assertReject(self, call, stage, code, path):
        with self.assertRaises(rejection.Paper01Rejection) as caught:
            call()
        e = caught.exception
        self.assertEqual((e.stage, e.code, e.location), (stage, code, path))

    def witness(self, prefix):
        for name, (observe, _, candidate) in witnesses().items():
            if name == prefix or name.startswith(prefix + '-'):
                with self.subTest(witness=name):
                    self.assertEqual(observe(), candidate)

    def test_D1_truth_address_namespaces(self):
        case = load(25)
        m = report(case)['expectations']['cohort_membership']
        addresses = case['truth']['addresses']
        self.assertEqual(m['change_namespace'], sorted(a for a, v in addresses.items() if 'change' in v['purpose']))
        self.assertEqual(m['invoice_namespace'], sorted(a for a, v in addresses.items()
            if set(v['purpose']) & {'payment', 'recipient', 'invoice'}))

    def test_D2_all_transaction_output_predicates(self):
        for n in range(1, 26):
            case = load(n)
            annotations = report(case)['annotations']
            for block in case['blocks']:
                for tx in block['transactions']:
                    with self.subTest(case=n, transaction=tx['id']):
                        v, outputs = annotations[tx['id']], tx['outputs']
                        distinct = len({(o['address'], o['script_id']) for o in outputs})
                        self.assertEqual(v['output_count'], len(outputs))
                        self.assertEqual(v['distinct_address_script_count'], distinct)
                        self.assertEqual(v['predicates'], {
                            'exactly_two_outputs': len(outputs) == 2,
                            'exactly_two_distinct_address_scripts': distinct == 2,
                            'both_scripts_P2WPKH': all(o['script_type'] == 'P2WPKH' for o in outputs)})

    def test_D3_prior_outputs_all_fixtures(self):
        for n in range(1, 26):
            case = load(n)
            annotations, prior = report(case)['annotations'], {}
            for block in case['blocks']:
                for tx in block['transactions']:
                    v = annotations[tx['id']]
                    for o in v['output_freshness']:
                        a = o['address']
                        self.assertEqual(o['prior_outputs'], prior.get(a, []))
                        if a in prior:
                            self.assertEqual(v['strictly_preceding_output_evidence'][a], o['prior_outputs'])
                        else:
                            self.assertNotIn(a, v['strictly_preceding_output_evidence'])
                    for o in sorted(tx['outputs'], key=lambda o: o['vout']):
                        prior.setdefault(o['address'], []).append(f"{tx['id']}:{o['vout']}")

    def test_D3_opaque_address_comparison_W5(self):
        self.witness('W5')

    def test_D3_opaque_address_control_C5(self):
        self.witness('C5')

    def test_D3_opaque_addresses_complete_goldens_and_rotation(self):
        for name in ('public_partitions', 'evaluator_completion', 'final_partitions'):
            with self.subTest(address=name):
                case, _ = preceding_case(name, complete=True)
                self.assertCase(case)
                case, p = preceding_case(name, True, True)
                self.assertCase(case, mismatch(p))

    def test_D3_checkpoint_grammar_W6(self):
        self.witness('W6')
        self.assertCase(golden(named_case()))
        case = named_case()
        case['expectations']['public_partitions'] = [['a']]
        self.assertCase(case, error('case_contract', 'OBJECT', '/expectations/public_partitions'))

    def test_D3_alternate_null_policy_W7(self):
        self.witness('W7')

    def test_D3_alternate_null_control_C7(self):
        self.witness('C7')

    def test_D3_subset_labels_W8(self):
        self.witness('W8')
        for label in ('eligible_pair_sets', 'suppressed_identity_edges', 'closure_pairs',
                      'observer_diagnostics', 'H_std_common_cohort_comparison', 'x'):
            with self.subTest(label=label):
                self.assertCase(extra_subset(label, {'H_std': {'total_pairs': 0}}),
                    mismatch('/expectations/cohort_subsets_all_observers/' + label))

    def test_D3_subset_label_control_C8(self):
        self.witness('C8')

    def test_D3_checkpoint_prefix_W11(self):
        self.witness('W11')
        self.assertCase(renamed(load(10), 'after_t_partitions', 'final_evaluator_completion_partitions'))

    def test_D3_checkpoint_control_C11(self):
        self.witness('C11')

    def test_D3_alternate_and_partition_order(self):
        case = renamed(load(13), 'unreachable_view', 'final_partitions_x')
        self.assertCase(golden(case, annotations=False))
        case = load(1)
        case['expectations']['final_partitions']['H_std'].reverse()
        self.assertCase(case)

    def test_D4_common_cohort_actor_counts_and_ratios(self):
        def linked(pair, partition):
            return any(set(pair) <= set(group) for group in partition)
        def ratio(n, d):
            return str(Fraction(n, d)) if d else None
        for number in range(1, 26):
            e = report(load(number))['expectations']
            if 'H_std_common_cohort_comparison' not in e:
                continue
            eligible = e['eligible_pair_sets']['H_std']
            for observer in OBS[1:]:
                v = e['H_std_common_cohort_comparison'][observer]
                p0 = e['baseline_partitions'][observer]['evaluator_completion']
                pt = e['final_evaluator_completion'][observer]
                counts = {a: len(pairs) for a, pairs in eligible.items()}
                base = {a: sum(linked(p, p0) for p in pairs) for a, pairs in eligible.items()}
                final = {a: sum(linked(p, pt) for p in pairs) for a, pairs in eligible.items()}
                new = {a: sum(linked(p, pt) and not linked(p, p0) for p in pairs) for a, pairs in eligible.items()}
                for key, expected in (('eligible_pairs_by_actor', counts), ('baseline_linked_by_actor', base),
                    ('final_linked_by_actor', final), ('newly_linked_since_own_baseline_by_actor', new)):
                    self.assertEqual(v[key], expected)
                actors = [a for a, count in counts.items() if count]
                for prefix, numerators in (('', final), ('incremental_', new)):
                    mean = str(sum((Fraction(numerators[a], counts[a]) for a in actors), Fraction()) / len(actors)) if actors else None
                    self.assertEqual(v[prefix + 'R_run'], mean)
                    self.assertEqual(v[prefix + 'R_micro'], ratio(sum(numerators[a] for a in actors), sum(counts[a] for a in actors)))

    def test_D5_shared_alias_null_reasons_W1(self):
        self.witness('W1')
        for number in (2, 6, 13, 21):
            with self.subTest(case=number):
                v = report(load(number))['expectations']['full_history_pair_counts']['all_observers']
                self.assertIn('recall', v)
                self.assertIsNone(v['recall'])
                self.assertEqual(v['null_reasons']['recall'], 'undefined_denominator')
                self.assertIn('coverage', v)
                if number == 13:
                    self.assertIsNone(v['coverage'])
                    self.assertEqual(v['null_reasons']['coverage'], 'undefined_denominator')
                else:
                    self.assertEqual(v['coverage'], '0')
                    self.assertNotIn('coverage', v['null_reasons'])

    def test_D6_local_null_reasons_every_computed_expectation(self):
        def walk(value):
            if isinstance(value, dict):
                nulls = {k for k, v in value.items() if v is None}
                self.assertEqual('null_reasons' in value, bool(nulls), value)
                self.assertEqual(set(value.get('null_reasons', {})), nulls, value)
                for k, v in value.items():
                    if k != 'null_reasons':
                        walk(v)
            elif isinstance(value, list):
                for v in value:
                    walk(v)
        for n in range(1, 26):
            with self.subTest(case=n):
                walk(report(load(n))['expectations'])
        case = load(13)
        case['expectations']['full_history_pair_counts'] = {'H_std': {'total_pairs': 0, 'null_reasons': {}}}
        self.assertCase(case)

    def test_D7_subset_completeness_W4(self):
        self.witness('W4')

    def test_D7_registered_subset_placement_and_extra_labels(self):
        p = '/expectations/cohort_subsets_all_observers/'
        case = load(25)
        case['expectations']['cohort_subsets_all_observers']['bootstrap_only'] = {'total_pairs': 6}
        self.assertCase(case, error('case_contract', 'REQUIRED_KEYS', p + 'bootstrap_only'))
        case = load(25)
        del case['expectations']['cohort_subsets_all_observers']['bootstrap_only']
        case['expectations']['cohort_subsets'] = {'bootstrap_only': report(case)['expectations']['cohort_subsets']['bootstrap_only']}
        self.assertCase(case)
        case['expectations']['cohort_subsets']['bootstrap_only']['null_reasons'] = {}
        self.assertCase(case, mismatch('/expectations/cohort_subsets/bootstrap_only/null_reasons'))
        for label in ('x', 'B3', 'metrics', 'other_partitions', 'precision', 'addresses'):
            with self.subTest(label=label):
                self.assertCase(extra_subset(label, {'total_pairs': 0}), mismatch(p + label))
        self.assertCase(extra_subset('x', {}), error('case_contract', 'EMPTY_TARGET', p + 'x'))

    def test_D7_empty_enrollment_section_accepted_W14(self):
        self.witness('W14')

    def test_D7_enrollment_section_controls_C14(self):
        self.witness('C14')

    def test_D7_other_empty_mandatory_objects_still_refused(self):
        case = golden(load(25))
        case['expectations']['metrics'] = {}
        with self.assertRaises(acceptance.IntegrityFailure) as caught:
            acceptance.validate_targets(case, ['/expectations/metrics'])
        self.assertEqual(str(caught.exception), 'empty mandatory comparison object: /expectations/metrics')
        case = golden(load(25))
        case['expectations']['cohort_subsets'] = {}
        del case['expectations']['cohort_subsets_all_observers']
        self.assertEqual(enrollment_targets(cohort_subsets={}, cohort_subsets_all_observers={}),
                         'IntegrityFailure: empty mandatory comparison object: /expectations/cohort_subsets*')
        with self.assertRaises(acceptance.IntegrityFailure):
            acceptance.validate_targets(case, ENROLLMENT_TARGETS)
        # The exception is for the enrollment subset target only: another wildcard keeps refusing an empty match.
        annotations = {'annotations': {'t1': {'predicates': {'a': True}}, 't2': {'predicates': {}}}}
        with self.assertRaises(acceptance.IntegrityFailure) as caught:
            acceptance.validate_targets(annotations, ['/annotations/*/predicates'])
        self.assertEqual(str(caught.exception), 'empty mandatory comparison object: /annotations/*/predicates')

    def test_D7_empty_section_beside_complete_section_matches(self):
        for empty in ('cohort_subsets', 'cohort_subsets_all_observers'):
            with self.subTest(empty=empty):
                case = golden(load(25), annotations=False)
                case['expectations'][empty] = {}
                self.assertCase(case)

    def test_D8_optional_counts_W9_metric(self):
        self.witness('W9-metric')

    def test_D8_optional_oracle_W9_annotation(self):
        self.witness('W9-annotation')

    def test_D8_all_25_complete_goldens(self):
        for n in range(1, 26):
            with self.subTest(case=n):
                self.assertCase(golden(load(n)))

    def test_D8_metric_count_types_and_definitions(self):
        for n in range(1, 26):
            e = report(load(n))['expectations']
            for observer in OBS:
                for section in ('metrics', 'baseline_metrics'):
                    m, base = e[section][observer], e['baseline_metrics'][observer]
                    self.assertEqual(m['component_eligible_actor_count'], sum(v['k0'] > 1 for v in m['actor_components'].values()))
                    for suffix in ('TP', 'FP'):
                        self.assertEqual(m['incremental_' + suffix], m[suffix] - base[suffix])
        for section in ('metrics', 'baseline_metrics'):
            for field in ('component_eligible_actor_count', 'incremental_TP', 'incremental_FP'):
                case = load(1)
                m = case['expectations'][section]['H_std']
                m[field] = report(case)['expectations'][section]['H_std'][field]
                self.assertCase(case)
                for value, code in ((-1, 'INTEGER_RANGE'), ('1', 'EXACT_TYPE')):
                    with self.subTest(section=section, field=field, value=value):
                        m[field] = value
                        self.assertCase(case, error('case_contract', code, f'/expectations/{section}/H_std/{field}'))

    def test_D8_oracle_array_shapes_and_order(self):
        prefix = '/blocks/0/transactions/0/expectation/ORACLE_OWN_OUTPUT/'
        for field in ('suppressed_identity_edges', 'deduplicated_own_output_edges'):
            for value, code, suffix in (([['a', 'b']], 'EDGE_TRIPLE', ''), (['a'], 'ARRAY', '/0'),
                                        ([['a', '', 'c']], 'EXACT_TYPE', '/0/1')):
                case = load(1)
                case['blocks'][0]['transactions'][0]['expectation']['ORACLE_OWN_OUTPUT'][field] = value
                self.assertCase(case, error('case_contract', code, prefix + field + suffix))
        for fields, first in ((('verified_payer_owned_outpoints', 'suppressed_identity_edges', 'deduplicated_own_output_edges'), 'verified_payer_owned_outpoints'),
                              (('suppressed_identity_edges', 'deduplicated_own_output_edges'), 'suppressed_identity_edges')):
            case = load(1)
            v = case['blocks'][0]['transactions'][0]['expectation']['ORACLE_OWN_OUTPUT']
            v.update({k: 0 for k in fields})
            self.assertCase(case, error('case_contract', 'ARRAY', prefix + first))

    def test_D9_one_address_link_coverage(self):
        m = report(load(13))['expectations']['metrics']['H_std']
        self.assertIsNone(m['link_coverage'])
        self.assertEqual(m['null_reasons']['link_coverage'], 'undefined_denominator')

    def test_R1_numeric_token_precedence_and_envelopes(self):
        for text, code in (('[NaN,]', 'NONFINITE'), ('[' + '1' * 257 + ',]', 'INTEGER_DIGITS')):
            self.assertReject(lambda: rejection.strict_loads(text), 'json_input', code, '')
        for fields, path in ((('blocks', 'truth'), '/truth'), (('blocks', 'cohort'), '/cohort'),
                             (('blocks', 'reporting'), '/blocks')):
            payload = conformance.remove_expectations(load(13))
            payload.update({k: None for k in fields})
            self.assertReject(lambda: acceptance.validate_entry_envelope('compute', payload), 'case_contract', 'ENTRY_ENVELOPE', path)
        payload = conformance.remove_expectations(load(25))
        del payload['reporting']
        payload.update(blocks=None, certification_address_truth=None)
        self.assertReject(lambda: acceptance.validate_entry_envelope('certify_protocol_enrollment', payload), 'case_contract', 'ENTRY_ENVELOPE', '/blocks')
        case = load(13)
        case[''] = 0
        self.assertCase(case, error('case_contract', 'OBJECT', ''))

    def test_R2_addresses_structural_role_W10(self):
        self.witness('W10')

    def test_R2_integer_addresses_outside_registered_subsets(self):
        case = full_addresses()
        case['expectations']['full_history_pair_counts']['all_observers']['addresses'] = 1
        self.assertCase(case)
        self.assertCase(extra_subset('x', {'addresses': ['a']}),
            error('case_contract', 'EXACT_TYPE', '/expectations/cohort_subsets_all_observers/x/addresses'))

    def test_R3_public_shape_before_semantics(self):
        txp = '/blocks/0/transactions/0'
        mutations = (
            ({'/blocks/0/height': -1, '/blocks/0/id': 0}, 'EXACT_TYPE', '/blocks/0/id'),
            ({txp + '/outputs/0/vout': -1, txp + '/outputs/0/address': None}, 'EXACT_TYPE', txp + '/outputs/0/address'),
            ({txp + '/outputs/0/script_type': '', txp + '/outputs/0/value_sats': 0}, 'EXACT_TYPE', txp + '/outputs/0/script_type'),
            ({txp + '/outputs/0/address': 'a:b', txp + '/outputs/0/value_sats': 0}, 'INTEGER_RANGE', txp + '/outputs/0/value_sats'),
            ({txp + '/coinbase': 'yes', txp + '/outputs': 0}, 'EXACT_TYPE', txp + '/coinbase'))
        self.payload_mutations(13, mutations, 'public_history')

    def test_R4_diagnostics_coverage_W2(self):
        self.witness('W2')
        case = diagnostic_case()
        case['expectations']['observer_diagnostics']['H_std']['null_reasons']['change_prediction_coverage'] = 'not_applicable'
        self.assertCase(case, mismatch('/expectations/observer_diagnostics/H_std/null_reasons/change_prediction_coverage'))

    def test_R4_actor_policy_W3(self):
        self.witness('W3')

    def test_R4_actor_control_C3(self):
        self.witness('C3')

    def test_R4_opaque_actor_complete_goldens_and_B3_order(self):
        for name in ('B3', 'C_run', 'precision', 'H_std', 'change_prediction_count'):
            with self.subTest(actor=name):
                self.assertCase(golden(renamed(load(13), 'A', name)))
        case = load(1)
        case['reporting']['b3'] = True
        case = golden(case)
        for section in ('metrics', 'full_history_B3'):
            modified = deepcopy(case)
            v = modified['expectations'][section]['H_std']
            if section == 'metrics':
                v = v['B3']
            v.update(precision=0, null_reasons=[])
            p = f'/expectations/{section}/H_std' + ('/B3' if section == 'metrics' else '') + '/precision'
            self.assertCase(modified, error('case_contract', 'RATIONAL', p))

    def test_R4_annotation_validation_order(self):
        p = '/blocks/0/transactions/0/expectation'
        case = load(1)
        v = case['blocks'][0]['transactions'][0]['expectation']
        address = sorted(v['freshness'])[0]
        mutations = (
            ({p + '/output_count': 'x', p + '/distinct_address_script_count': -1}, 'EXACT_TYPE', p + '/output_count'),
            ({p + '/freshness/' + address: 'x', p + '/strictly_preceding_output_evidence': {'zz': 0}}, 'FRESHNESS_STATUS', p + '/freshness/' + address),
            ({p + '/freshness/zz': 'fresh', p + '/output_freshness': v['output_freshness'][1:]}, 'UNKNOWN_KEYS', p + '/freshness'),
            ({p + '/output_freshness/0/status': None, p + '/output_freshness/0/prior_outputs': None}, 'ARRAY', p + '/output_freshness/0/prior_outputs'),
            ({p + '/output_freshness/0/address': None, p + '/output_freshness/0/vout': -1}, 'INTEGER_RANGE', p + '/output_freshness/0/vout'),
            ({p + '/output_freshness/0/status': 'x', p + '/H_std/applicable': 'x'}, 'FRESHNESS_STATUS', p + '/output_freshness/0/status'),
            ({p + '/H_std/applicable': 'x', p + '/H_std/union_edges': 0}, 'EXACT_TYPE', p + '/H_std/applicable'),
            ({p + '/CIOH_only/change_rule': '', p + '/CIOH_only/union_edges': 0}, 'EXACT_TYPE', p + '/CIOH_only/change_rule'),
            ({p + '/H_std/union_edges': 0, p + '/CIOH_only/applicable': 'x'}, 'ARRAY', p + '/H_std/union_edges'))
        self.case_mutations(1, mutations)
        v['predicates'].pop(next(iter(v['predicates'])))
        v['freshness'][address] = 'x'
        self.assertCase(case, error('case_contract', 'REQUIRED_KEYS', p + '/predicates'))

    def test_R5_pair_and_edge_item_precedence(self):
        p = '/expectations/closure_pairs/H_std/true'
        for value, code, suffix in (([[]], 'ARRAY', '/0'), ([['a', 'a', 'b']], 'UNIQUE_ARRAY', '/0'),
            ([['', 'b', 'c']], 'EXACT_TYPE', '/0/0'), ([['a']], 'PAIR_SHAPE', '')):
            case = load(13)
            case['expectations']['closure_pairs'] = {'H_std': {'true': value, 'false': []}}
            self.assertCase(case, error('case_contract', code, p + suffix))
        p = '/expectations/deduplicated_own_output_edges'
        for value, code, suffix in (([['a', 'b']], 'EDGE_TRIPLE', ''), ([7], 'ARRAY', '/0')):
            case = load(13)
            case['expectations']['deduplicated_own_output_edges'] = value
            self.assertCase(case, error('case_contract', code, p + suffix))

    def test_R6_named_views_alternates_and_B3(self):
        case = load(13)
        case['expectations']['alternate_cohorts']['unreachable_view']['all_observers_metrics']['B3'] = {'precision': '1', 'recall': '1', 'F1': '1'}
        del case['expectations']['alternate_cohorts']['unreachable_view']['all_observers_metrics']['null_reasons']['B3']
        self.assertCase(case, mismatch('/expectations/alternate_cohorts/unreachable_view/all_observers_metrics/B3'))
        case = load(13)
        case['reporting']['named_checkpoints']['x'] = 'cb'
        case['expectations']['x'] = {'total_pairs': 0}
        self.assertCase(case, error('reporting', 'CHECKPOINT_LABEL_SUFFIX', '/reporting/named_checkpoints/x'))
        case = undeclared_case({'all_observers_metrics': {'total_pairs': 0}}, partitions=True)
        self.assertCase(case, error('reporting', 'CHECKPOINT_TARGET_DECLARATION', '/expectations'))

    def test_R6_checkpoint_names_without_suffix_W12(self):
        self.witness('W12')
        for name in ('x', 'T', 't_E', 'TP', 'B3', 'null_reasons', 'eligible_actors', 'cohort'):
            with self.subTest(checkpoint=name):
                self.assertCase(checkpoint_case(name, 'complete'), error('case_contract', 'UNKNOWN_KEYS', f'/expectations/{name}/CIOH_only'))
                for kind in ('minimal', 'without partitions'):
                    self.assertCase(checkpoint_case(name, kind),
                        error('reporting', 'CHECKPOINT_LABEL_SUFFIX', '/reporting/named_checkpoints/' + name))

    def test_R6_checkpoint_name_control_C12(self):
        self.witness('C12')

    def test_R10_undeclared_alternate_targets(self):
        p = '/expectations/alternate_cohorts/undeclared/all_observers_metrics/'
        for partitions in (False, True):
            with self.subTest(z_partitions=partitions):
                self.assertCase(undeclared_case(partitions=partitions), error('case_contract', 'UNKNOWN_KEYS', p + 'actor_components'))
        self.assertCase(undeclared_case({'all_observers_metrics': {'eligible_actors': ['A']}}),
            error('case_contract', 'ELIGIBLE_ACTOR', p + 'eligible_actors'))
        for target in ({'all_observers_metrics': {'total_pairs': 0}}, {'all_observers_metrics': {'eligible_pairs_by_actor': {}}}):
            with self.subTest(target=target):
                self.assertCase(undeclared_case(target), error('reporting', 'ALTERNATE_DECLARATION', '/expectations/alternate_cohorts'))

    def test_R10_declaration_edits_check_case_and_compute(self):
        p = '/expectations/cohort_subsets_all_observers/'
        manifest = '/cohort/enrollment_manifest'
        edits = (
            (lambda m: m['bootstrap'].pop('A'), error('case_contract', 'UNKNOWN_KEYS', p + 'bootstrap_only/eligible_pairs_by_actor'),
             error('protocol_enrollment', 'ENROLLMENT_MANIFEST_ACTOR_MISMATCH', manifest)),
            (lambda m: m.__setitem__('receipts', []), error('case_contract', 'UNKNOWN_KEYS', p + 'receipt_only/eligible_pairs_by_actor'),
             error('protocol_enrollment', 'ENROLLMENT_MANIFEST_ACTOR_MISMATCH', manifest)),
            (lambda m: m['receipts'][0].__setitem__('actor', 'B'), error('case_contract', 'REQUIRED_KEYS', p + 'receipt_only/eligible_pairs_by_actor'),
             error('protocol_enrollment', 'MANIFEST_MEMBERSHIP', manifest + '/receipts/0/address')))
        for i, (edit, checked, computed) in enumerate(edits):
            with self.subTest(edit=i):
                case = load(25)
                edit(case['cohort']['enrollment_manifest'])
                self.assertCase(case, checked)
                self.assertEqual(compute_outcome(case), computed)
        case = load(25)
        del case['cohort']['enrollment_manifest']
        self.assertCase(case, error('case_contract', 'UNKNOWN_KEYS', p + 'bootstrap_only/eligible_pairs_by_actor'))
        self.assertEqual(compute_outcome(case), error('protocol_enrollment', 'OBJECT', manifest))
        for value in (None, []):
            with self.subTest(actors=value):
                case = load(13)
                case['cohort']['actors'] = value
                self.assertCase(case, error('case_contract', 'UNKNOWN_KEYS', '/expectations/baseline_metrics/CIOH_only/actor_components'))
                self.assertEqual(compute_outcome(case), error('cohort_structure', 'OBJECT', '/cohort/actors'))
        self.assertCase(extra_subset('x', {'eligible_pairs_by_actor': {'A': 0}}), error('case_contract', 'UNKNOWN_KEYS', p + 'x/eligible_pairs_by_actor'))
        self.assertCase(extra_subset('x', {'eligible_pairs_by_actor': {}}), mismatch(p + 'x'))

    def test_R11_ordinary_report_objects(self):
        p = '/expectations/full_history_pair_counts/H_std'
        for name, value, expected in (('eligible_pairs', 1, mismatch(p + '/eligible_pairs')),
                                      ('R_run', '1', mismatch(p + '/R_run')),
                                      ('linked_count', 'x', error('case_contract', 'EXACT_TYPE', p + '/linked_count')),
                                      ('metrics', {'H_std': {'TP': 0}}, error('case_contract', 'REQUIRED_KEYS', p + '/metrics')),
                                      ('zz_unlisted', 1, error('case_contract', 'UNKNOWN_KEYS', p))):
            with self.subTest(member=name):
                case = load(24)
                case['expectations']['full_history_pair_counts']['H_std'][name] = value
                self.assertCase(case, expected)
        p = '/expectations/alternate_cohorts/unreachable_view'
        for name, expected in (('TP', mismatch(p + '/TP')), ('zz_unlisted', error('case_contract', 'UNKNOWN_KEYS', p))):
            with self.subTest(member=name):
                case = load(13)
                case['expectations']['alternate_cohorts']['unreachable_view'][name] = 0
                self.assertCase(case, expected)

    def test_O32_header_cap_W13(self):
        self.witness('W13')
        self.assertEqual(acceptance.MAX_TRANSPORT_HEADER_BYTES, rejection.MAX_INPUT_BYTES)
        self.assertEqual(header_outcome(acceptance.MAX_TRANSPORT_HEADER_BYTES), 'transported')
        self.assertEqual(header_outcome(acceptance.MAX_TRANSPORT_HEADER_BYTES + 1), 'TransportFailure: header exceeds 4 MiB cap')
        self.assertEqual(header_outcome(golden=nested_golden(63)), 'transported')
        self.assertEqual(header_outcome(golden=nested_golden(64)), 'TransportFailure: header is not strict JSON: NESTING_DEPTH')

    def test_O32_header_cap_control_C13(self):
        self.witness('C13')

    def test_R7_cohort_and_owner_corners(self):
        case = load(13)
        case['cohort']['enrollment_slots']['a']['slot'] = 'extra'
        self.assertCase(case, error('cohort_structure', 'UNKNOWN_KEYS', '/cohort/enrollment_slots/a'))
        case = load(25)
        address = sorted(case['cohort']['enrollment_slots'])[0]
        case['cohort']['enrollment_slots'][address] = {'scheduled': False, 'slot': 'precommitted_unreachable'}
        self.assertCase(case, error('cohort_structure', 'REQUIRED_KEYS', '/cohort/enrollment_slots/' + address))
        payload = conformance.remove_expectations(load(13))
        payload['cohort'].update(actors=[], baseline_after_transaction=0)
        self.assertReject(lambda: evaluate.compute(**payload), 'cohort_structure', 'EXACT_TYPE', '/cohort/baseline_after_transaction')
        payload = conformance.remove_expectations(load(13))
        payload['truth']['owner_classes']['null_reasons'] = 'bogus'
        self.assertReject(lambda: evaluate.compute(**payload), 'truth_ownership', 'INVALID_OWNER_CLASS', '/truth/owner_classes')

    def test_R7_unreachable_declaration_codes(self):
        p = '/cohort/enrollment_slots/f'
        for slot, code in (({'scheduled': False}, 'REQUIRED_KEYS'), ({'slot': 'precommitted_unreachable', 'scheduled': False, 'x': 1}, 'UNKNOWN_KEYS'),
                           ({'scheduled': False, 'x': 1}, 'REQUIRED_KEYS'), ({'scheduled': True, 'x': 1}, 'REQUIRED_KEYS'),
                           ({'scheduled': True, 'slot': 'precommitted_unreachable', 'x': 1}, 'UNKNOWN_KEYS'),
                           ({'scheduled': True, 'slot': 'precommitted_unreachable'}, 'UNREACHABLE_SLOT'),
                           ({'scheduled': False, 'slot': 'other'}, 'UNREACHABLE_SLOT')):
            with self.subTest(slot=slot):
                case = load(13)
                case['cohort']['enrollment_slots']['f'] = slot
                self.assertCase(case, error('cohort_structure', code, p))

    def test_R8_manifest_receipt_traversal(self):
        p = '/cohort/enrollment_manifest/receipts/0'
        mutations = (
            ({p + '/actor': 0, p + '/address': 0}, 'EXACT_TYPE', p + '/actor'),
            ({p + '/committed': None, p + '/scheduled_slot': None}, 'EXACT_TYPE', p + '/committed'),
            ({p + '/unconditional': None, p + '/source_outpoint': None}, 'EXACT_TYPE', p + '/unconditional'),
            ({p + '/scheduled_slot': None, p + '/source_outpoint': None}, 'OBJECT', p + '/scheduled_slot'),
            ({p + '/scheduled_slot/vout': -1, p + '/scheduled_slot/block_height': 'x'}, 'EXACT_TYPE', p + '/scheduled_slot/block_height'),
            ({p + '/scheduled_slot/transaction': 0, p + '/scheduled_slot/in_block_position': -1}, 'INTEGER_RANGE', p + '/scheduled_slot/in_block_position'),
            ({p + '/source_outpoint/vout': -1, p + '/source_outpoint/transaction': 0}, 'EXACT_TYPE', p + '/source_outpoint/transaction'))
        self.payload_mutations(25, mutations, 'protocol_enrollment')

    def test_R9_transaction_expectations_ignored_by_compute(self):
        case = load(1)
        payload = {k: deepcopy(case[k]) for k in ('blocks', 'truth', 'cohort', 'reporting')}
        self.assertEqual(evaluate.compute(**payload), report(case))

    def case_mutations(self, number, mutations):
        for edits, code, path in mutations:
            with self.subTest(edits=edits):
                case = load(number)
                for pointer, value in edits.items():
                    set_at(case, pointer, value)
                self.assertCase(case, error('case_contract', code, path))

    def payload_mutations(self, number, mutations, stage):
        for edits, code, path in mutations:
            with self.subTest(edits=edits):
                payload = conformance.remove_expectations(load(number))
                for pointer, value in edits.items():
                    set_at(payload, pointer, value)
                self.assertReject(lambda: evaluate.compute(**payload), stage, code, path)


def set_at(value, path, child):
    parts = path.lstrip('/').split('/')
    for key in parts[:-1]:
        value = value[int(key)] if isinstance(value, list) else value[key]
    key = int(parts[-1]) if isinstance(value, list) else parts[-1]
    value[key] = child


WITNESSES = witnesses
