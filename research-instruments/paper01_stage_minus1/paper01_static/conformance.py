from .rejection import pointer, Paper01Rejection, strict_load
from .contracts import case_shapes
'Compare hand-authored literals only after independent computation.'
from copy import deepcopy
import json
from pathlib import Path
from .evaluate import compute, validate_reporting
from .observers import OBSERVERS
from .public import canonical_json
FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures' / 'observer_cases'
SCHEMA_VERSION = 'paper01_observer_development_v4'
METRIC_KEYS = frozenset('cohort_addresses total_pairs true_pairs cross_owner_pairs TP FP predicted_pairs pair_recall precision FDR cross_owner_false_links cross_owner_false_link_rate link_coverage non_singleton_address_fraction largest_cluster_owner_purity actor_components eligible_pairs_by_actor newly_linked_eligible_pairs_by_actor R_run R_micro B3 pair_recovery_by_actor one_pair_resolution_by_actor eligible_actors global_cohort_component_count'.split())
VIEW_KEYS = frozenset({'public_partitions', 'evaluator_completion', 'conceptual_singletons', 'final_observed_universe'})
TOP_KEYS = frozenset({'schema_version', 'case_id', 'status', 'provenance', 'blocks', 'truth', 'cohort', 'reporting', 'expectations', 'derivation', 'discriminates'})

def b3_contract(value, enabled, location):
    if enabled:
        if type(value) is not dict or not {'precision', 'recall', 'F1'} <= set(value):
            raise Paper01Rejection('reporting', 'B3_DECLARATION', location, 'reporting b3=true requires complete B3 object')
    elif value is not None:
        raise Paper01Rejection('reporting', 'B3_DECLARATION', location, f'{location}: reporting b3=false requires null')

def validate_case(case, file_stem=None, *, allow_holdout=False):
    """Reject incomplete targets before any observer computation. Holdouts are disabled."""
    case_shapes(case)
    if case['schema_version'] != SCHEMA_VERSION:
        raise Paper01Rejection('case_contract', 'INVALID_SCHEMA_VERSION', '/schema_version', 'invalid schema_version')
    if file_stem is not None and case['case_id'] != file_stem:
        raise Paper01Rejection('case_contract', 'CASE_ID_DIFFERS_FROM_FILE_STEM', '/case_id', 'case_id differs from file stem')
    if case['status'] != 'development' and (not (allow_holdout and case['status'] == 'holdout')):
        raise Paper01Rejection('case_contract', 'CASE_STATUS', '/status', 'status must be development; holdout evaluation disabled')
    from .public import export_blocks
    from .truth import validate_truth
    public = export_blocks(case['blocks'], location='/blocks')
    validate_truth(public, case['truth'], case['cohort'])
    txids = {tx.id for tx in public.transactions}
    validate_reporting(case['reporting'], txids, case['cohort'].get('alternate_cohorts', {}))
    e, enabled = (case['expectations'], case['reporting']['b3'])
    declared_views = {k for k in e if k.endswith('_partitions') and k not in {'baseline_partitions', 'final_partitions'}}
    if declared_views != set(case['reporting']['named_checkpoints']):
        raise Paper01Rejection('reporting', 'CHECKPOINT_TARGET_DECLARATION', '/expectations', 'reporting named checkpoints inconsistent with expectations')
    if set(e.get('alternate_cohorts', {})) - set(case['cohort'].get('alternate_cohorts', {})):
        raise Paper01Rejection('reporting', 'ALTERNATE_DECLARATION', '/expectations/alternate_cohorts', 'unknown alternate cohort target')
    for section in ('baseline_metrics', 'metrics'):
        for name in OBSERVERS:
            m = e[section][name]
            b3_contract(m['B3'], enabled, pointer(pointer(pointer(pointer('', 'expectations'), section), name), 'B3'))
    for section in ('full_history_B3', 'baseline_full_history_B3'):
        if section in e:
            for name in OBSERVERS:
                b3_contract(e[section][name], enabled, pointer(pointer(pointer('', 'expectations'), section), name))

def remove_expectations(case):
    inputs = deepcopy({key: case[key] for key in ('blocks', 'truth', 'cohort', 'reporting')})
    for block in inputs['blocks']:
        for tx in block['transactions']:
            tx.pop('expectation', None)
    return inputs

def compare(expected, actual, path=''):
    """Report every mismatch, using escaped JSON pointers. Extra computed fields are allowed."""
    mismatches = []
    segments = path.split('/')
    # Partition reports are selected by structural position only; identifiers never select a comparison rule.
    is_partition = segments[:2] == ['', 'expectations'] and (
        (len(segments) == 4 and segments[2] in {'final_partitions', 'final_evaluator_completion'} and segments[3] in OBSERVERS)
        or (len(segments) == 5 and segments[2] != 'final_partitions' and segments[2].endswith('_partitions')
            and segments[3] in OBSERVERS and segments[4] in {'public_partitions', 'evaluator_completion'}))
    if is_partition and isinstance(expected, list) and isinstance(actual, list):
        expected, actual = (sorted((sorted(c) for c in expected)), sorted((sorted(c) for c in actual)))
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key, value in expected.items():
            child_path = pointer(path, key)
            if key not in actual:
                mismatches.append({'path': child_path, 'expected': value, 'actual': '<missing>'})
            else:
                mismatches.extend(compare(value, actual[key], child_path))
    elif isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            mismatches.append({'path': pointer(path, 'length'), 'expected': len(expected), 'actual': len(actual)})
        for index, (value, other) in enumerate(zip(expected, actual)):
            mismatches.extend(compare(value, other, path + pointer('', index)))
    elif type(expected) is not type(actual) or expected != actual:
        mismatches.append({'path': path, 'expected': expected, 'actual': actual})
    return mismatches

def check_case(case, file_stem=None, *, allow_holdout=False):
    validate_case(case, file_stem, allow_holdout=allow_holdout)
    inputs = remove_expectations(case)
    actual = compute(**inputs)
    mismatches = compare(case['expectations'], actual['expectations'], '/expectations')
    for bi, block in enumerate(case['blocks']):
        for ti, tx in enumerate(block['transactions']):
            mismatches.extend(compare(tx['expectation'], actual['annotations'][tx['id']], pointer(pointer(pointer(pointer(pointer('', 'blocks'), bi), 'transactions'), ti), 'expectation')))
    return (actual, mismatches)

def report(fixture_directory=FIXTURES):
    cases, seen = ([], set())
    paths = sorted(Path(fixture_directory).glob('*.json'))
    if not paths:
        return {'schema_version': 'paper01_static_conformance_v2', 'case_count': 0, 'mismatch_count': 1, 'cases': [], 'errors': ['empty fixture directory']}
    for path in paths:
        identifier = path.stem
        try:
            case = strict_load(path)
            if isinstance(case, dict):
                identifier = case.get('case_id', path.stem)
            if not isinstance(identifier, str) or identifier in seen:
                raise Paper01Rejection('case_contract', 'INVALID_DUPLICATE_CASE_ID', 'api:/conformance/report', 'invalid/duplicate case_id')
            seen.add(identifier)
            actual, mismatches = check_case(case, path.stem)
            import hashlib
            digest = hashlib.sha256(canonical_json(actual).encode()).hexdigest()
            cases.append({'case_id': identifier, 'mismatches': mismatches, 'computed_sha256': digest})
        except Paper01Rejection as error:
            cases.append({'case_id': identifier, 'mismatches': [{'path': error.location, 'stage': error.stage, 'code': error.code, 'error': str(error)}]})
        except Exception as error:
            cases.append({'case_id': identifier, 'mismatches': [{'path': '/uncontrolled', 'failure': 'uncontrolled_exception', 'type': type(error).__name__, 'error': str(error)}]})
    return {'schema_version': 'paper01_static_conformance_v2', 'case_count': len(cases), 'mismatch_count': sum((len(c['mismatches']) for c in cases)), 'cases': cases, 'scope': 'development conformance only; no freeze, holdout or instrument acceptance', 'comparison': 'Required schema/expectation contract validated before computation; every supplied literal compared; partitions compared as sets of sets, ordered edge traces exact; declared supplemental diagnostics allowed.'}
