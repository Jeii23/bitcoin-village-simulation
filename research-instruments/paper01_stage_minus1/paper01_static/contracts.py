"""Recursive exact-type contracts. Object traversal is lexical, lists retain supplied order."""
from fractions import Fraction
import re
from .rejection import Paper01Rejection, MAX_RATIONAL_DIGITS, pointer
OBS = ('H_std', 'CIOH_only', 'ORACLE_OWN_OUTPUT')
REASONS = {'undefined_denominator', 'not_computed', 'not_applicable'}

def _case_contract_scalar(value, kind, path):
    if type(value) is not kind or (kind is str and (not value)):
        raise Paper01Rejection('case_contract', 'EXACT_TYPE', path, f'{path}: expected {kind.__name__}')

def _public_history_scalar(value, kind, path):
    if type(value) is not kind or (kind is str and (not value)):
        raise Paper01Rejection('public_history', 'EXACT_TYPE', path, f'{path}: expected {kind.__name__}')

def _truth_ownership_scalar(value, kind, path):
    if type(value) is not kind or (kind is str and (not value)):
        raise Paper01Rejection('truth_ownership', 'EXACT_TYPE', path, f'{path}: expected {kind.__name__}')

def _cohort_structure_scalar(value, kind, path):
    if type(value) is not kind or (kind is str and (not value)):
        raise Paper01Rejection('cohort_structure', 'EXACT_TYPE', path, f'{path}: expected {kind.__name__}')

def _protocol_enrollment_scalar(value, kind, path):
    if type(value) is not kind or (kind is str and (not value)):
        raise Paper01Rejection('protocol_enrollment', 'EXACT_TYPE', path, f'{path}: expected {kind.__name__}')

def _reporting_scalar(value, kind, path):
    if type(value) is not kind or (kind is str and (not value)):
        raise Paper01Rejection('reporting', 'EXACT_TYPE', path, f'{path}: expected {kind.__name__}')

def scalar(value, kind, path, stage='case_contract'):
    if stage == 'case_contract':
        return _case_contract_scalar(value, kind, path)
    if stage == 'public_history':
        return _public_history_scalar(value, kind, path)
    if stage == 'truth_ownership':
        return _truth_ownership_scalar(value, kind, path)
    if stage == 'cohort_structure':
        return _cohort_structure_scalar(value, kind, path)
    if stage == 'protocol_enrollment':
        return _protocol_enrollment_scalar(value, kind, path)
    if stage == 'reporting':
        return _reporting_scalar(value, kind, path)
    raise RuntimeError('unknown grammar stage')

def _case_contract_obj(value, keys, path, optional=()):
    if type(value) is not dict or any((type(k) is not str or not k for k in value)):
        raise Paper01Rejection('case_contract', 'OBJECT', path, f'{path}: expected object')
    if keys is not None:
        missing = set(keys) - set(value)
        if missing:
            raise Paper01Rejection('case_contract', 'REQUIRED_KEYS', path, f'{path}: missing required keys {sorted(missing)}')
        if set(value) - set(keys) - set(optional):
            raise Paper01Rejection('case_contract', 'UNKNOWN_KEYS', path, f'{path}: unknown fields {sorted(set(value) - set(keys) - set(optional))}')

def _public_history_obj(value, keys, path, optional=()):
    if type(value) is not dict or any((type(k) is not str or not k for k in value)):
        raise Paper01Rejection('public_history', 'OBJECT', path, f'{path}: expected object')
    if keys is not None:
        missing = set(keys) - set(value)
        if missing:
            raise Paper01Rejection('public_history', 'REQUIRED_KEYS', path, f'{path}: missing required keys {sorted(missing)}')
        if set(value) - set(keys) - set(optional):
            raise Paper01Rejection('public_history', 'UNKNOWN_KEYS', path, f'{path}: unknown fields {sorted(set(value) - set(keys) - set(optional))}')

def _truth_ownership_obj(value, keys, path, optional=()):
    if type(value) is not dict or any((type(k) is not str or not k for k in value)):
        raise Paper01Rejection('truth_ownership', 'OBJECT', path, f'{path}: expected object')
    if keys is not None:
        missing = set(keys) - set(value)
        if missing:
            raise Paper01Rejection('truth_ownership', 'REQUIRED_KEYS', path, f'{path}: missing required keys {sorted(missing)}')
        if set(value) - set(keys) - set(optional):
            raise Paper01Rejection('truth_ownership', 'UNKNOWN_KEYS', path, f'{path}: unknown fields {sorted(set(value) - set(keys) - set(optional))}')

def _cohort_structure_obj(value, keys, path, optional=()):
    if type(value) is not dict or any((type(k) is not str or not k for k in value)):
        raise Paper01Rejection('cohort_structure', 'OBJECT', path, f'{path}: expected object')
    if keys is not None:
        missing = set(keys) - set(value)
        if missing:
            raise Paper01Rejection('cohort_structure', 'REQUIRED_KEYS', path, f'{path}: missing required keys {sorted(missing)}')
        if set(value) - set(keys) - set(optional):
            raise Paper01Rejection('cohort_structure', 'UNKNOWN_KEYS', path, f'{path}: unknown fields {sorted(set(value) - set(keys) - set(optional))}')

def _protocol_enrollment_obj(value, keys, path, optional=()):
    if type(value) is not dict or any((type(k) is not str or not k for k in value)):
        raise Paper01Rejection('protocol_enrollment', 'OBJECT', path, f'{path}: expected object')
    if keys is not None:
        missing = set(keys) - set(value)
        if missing:
            raise Paper01Rejection('protocol_enrollment', 'REQUIRED_KEYS', path, f'{path}: missing required keys {sorted(missing)}')
        if set(value) - set(keys) - set(optional):
            raise Paper01Rejection('protocol_enrollment', 'UNKNOWN_KEYS', path, f'{path}: unknown fields {sorted(set(value) - set(keys) - set(optional))}')

def _reporting_obj(value, keys, path, optional=()):
    if type(value) is not dict or any((type(k) is not str or not k for k in value)):
        raise Paper01Rejection('reporting', 'OBJECT', path, f'{path}: expected object')
    if keys is not None:
        missing = set(keys) - set(value)
        if missing:
            raise Paper01Rejection('reporting', 'REQUIRED_KEYS', path, f'{path}: missing required keys {sorted(missing)}')
        if set(value) - set(keys) - set(optional):
            raise Paper01Rejection('reporting', 'UNKNOWN_KEYS', path, f'{path}: unknown fields {sorted(set(value) - set(keys) - set(optional))}')

def obj(value, keys, path, stage='case_contract', optional=()):
    if stage == 'case_contract':
        return _case_contract_obj(value, keys, path, optional)
    if stage == 'public_history':
        return _public_history_obj(value, keys, path, optional)
    if stage == 'truth_ownership':
        return _truth_ownership_obj(value, keys, path, optional)
    if stage == 'cohort_structure':
        return _cohort_structure_obj(value, keys, path, optional)
    if stage == 'protocol_enrollment':
        return _protocol_enrollment_obj(value, keys, path, optional)
    if stage == 'reporting':
        return _reporting_obj(value, keys, path, optional)
    raise RuntimeError('unknown grammar stage')

def _case_contract_sequence(value, path, nonempty=False):
    if type(value) is not list or (nonempty and (not value)):
        raise Paper01Rejection('case_contract', 'ARRAY', path, f'{path}: expected ' + ('nonempty ' if nonempty else '') + 'array')

def _public_history_sequence(value, path, nonempty=False):
    if type(value) is not list or (nonempty and (not value)):
        raise Paper01Rejection('public_history', 'ARRAY', path, f'{path}: expected ' + ('nonempty ' if nonempty else '') + 'array')

def _truth_ownership_sequence(value, path, nonempty=False):
    if type(value) is not list or (nonempty and (not value)):
        raise Paper01Rejection('truth_ownership', 'ARRAY', path, f'{path}: expected ' + ('nonempty ' if nonempty else '') + 'array')

def _cohort_structure_sequence(value, path, nonempty=False):
    if type(value) is not list or (nonempty and (not value)):
        raise Paper01Rejection('cohort_structure', 'ARRAY', path, f'{path}: expected ' + ('nonempty ' if nonempty else '') + 'array')

def _protocol_enrollment_sequence(value, path, nonempty=False):
    if type(value) is not list or (nonempty and (not value)):
        raise Paper01Rejection('protocol_enrollment', 'ARRAY', path, f'{path}: expected ' + ('nonempty ' if nonempty else '') + 'array')

def sequence(value, path, stage='case_contract', nonempty=False):
    if stage == 'case_contract':
        return _case_contract_sequence(value, path, nonempty)
    if stage == 'public_history':
        return _public_history_sequence(value, path, nonempty)
    if stage == 'truth_ownership':
        return _truth_ownership_sequence(value, path, nonempty)
    if stage == 'cohort_structure':
        return _cohort_structure_sequence(value, path, nonempty)
    if stage == 'protocol_enrollment':
        return _protocol_enrollment_sequence(value, path, nonempty)
    raise RuntimeError('unknown grammar stage')

def _case_contract_strings(value, path, nonempty=False, unique=True):
    sequence(value, path, 'case_contract', nonempty)
    for i, child in enumerate(value):
        scalar(child, str, pointer(path, i), 'case_contract')
    if unique and len(set(value)) != len(value):
        raise Paper01Rejection('case_contract', 'UNIQUE_ARRAY', path, 'duplicate array members')

def _truth_ownership_strings(value, path, nonempty=False, unique=True):
    sequence(value, path, 'truth_ownership', nonempty)
    for i, child in enumerate(value):
        scalar(child, str, pointer(path, i), 'truth_ownership')
    if unique and len(set(value)) != len(value):
        raise Paper01Rejection('truth_ownership', 'UNIQUE_ARRAY', path, 'duplicate array members')

def _cohort_structure_strings(value, path, nonempty=False, unique=True):
    sequence(value, path, 'cohort_structure', nonempty)
    for i, child in enumerate(value):
        scalar(child, str, pointer(path, i), 'cohort_structure')
    if unique and len(set(value)) != len(value):
        raise Paper01Rejection('cohort_structure', 'UNIQUE_ARRAY', path, 'duplicate array members')

def _protocol_enrollment_strings(value, path, nonempty=False, unique=True):
    sequence(value, path, 'protocol_enrollment', nonempty)
    for i, child in enumerate(value):
        scalar(child, str, pointer(path, i), 'protocol_enrollment')
    if unique and len(set(value)) != len(value):
        raise Paper01Rejection('protocol_enrollment', 'UNIQUE_ARRAY', path, 'duplicate array members')

def strings(value, path, stage='case_contract', nonempty=False, unique=True):
    if stage == 'case_contract':
        return _case_contract_strings(value, path, nonempty, unique)
    if stage == 'truth_ownership':
        return _truth_ownership_strings(value, path, nonempty, unique)
    if stage == 'cohort_structure':
        return _cohort_structure_strings(value, path, nonempty, unique)
    if stage == 'protocol_enrollment':
        return _protocol_enrollment_strings(value, path, nonempty, unique)
    raise RuntimeError('unknown grammar stage')

def _case_contract_integer(value, path, minimum=0):
    if type(value) is not int:
        raise Paper01Rejection('case_contract', 'EXACT_TYPE', path, f'{path}: expected int; scheduled first-appearance slot integers reject bool')
    if value < minimum:
        raise Paper01Rejection('case_contract', 'INTEGER_RANGE', path, 'integer below minimum')

def _public_history_integer(value, path, minimum=0):
    if type(value) is not int:
        raise Paper01Rejection('public_history', 'EXACT_TYPE', path, f'{path}: expected int; scheduled first-appearance slot integers reject bool')
    if value < minimum:
        raise Paper01Rejection('public_history', 'INTEGER_RANGE', path, 'integer below minimum')

def _cohort_structure_integer(value, path, minimum=0):
    if type(value) is not int:
        raise Paper01Rejection('cohort_structure', 'EXACT_TYPE', path, f'{path}: expected int; scheduled first-appearance slot integers reject bool')
    if value < minimum:
        raise Paper01Rejection('cohort_structure', 'INTEGER_RANGE', path, 'integer below minimum')

def _protocol_enrollment_integer(value, path, minimum=0):
    if type(value) is not int:
        raise Paper01Rejection('protocol_enrollment', 'EXACT_TYPE', path, f'{path}: expected int; scheduled first-appearance slot integers reject bool')
    if value < minimum:
        raise Paper01Rejection('protocol_enrollment', 'INTEGER_RANGE', path, 'integer below minimum')

def integer(value, path, stage='case_contract', minimum=0):
    if stage == 'case_contract':
        return _case_contract_integer(value, path, minimum)
    if stage == 'public_history':
        return _public_history_integer(value, path, minimum)
    if stage == 'cohort_structure':
        return _cohort_structure_integer(value, path, minimum)
    if stage == 'protocol_enrollment':
        return _protocol_enrollment_integer(value, path, minimum)
    raise RuntimeError('unknown grammar stage')

def rational(value, path):
    if value is None:
        return
    if type(value) is not str or re.fullmatch('-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?', value) is None:
        raise Paper01Rejection('case_contract', 'RATIONAL', path, 'expected exact rational string or null')
    if any((len(part.lstrip('-')) > MAX_RATIONAL_DIGITS for part in value.split('/'))):
        raise Paper01Rejection('case_contract', 'RATIONAL_DIGITS', path, 'rational exceeds digit bound')
    Fraction(value)

def partition(value, path):
    sequence(value, path, nonempty=True)
    flat = []
    for i, group in enumerate(value):
        strings(group, pointer(path, i), nonempty=True)
        flat.extend(group)
    if len(flat) != len(set(flat)):
        raise Paper01Rejection('case_contract', 'PARTITION_DISJOINT', path, 'partition groups must be disjoint')

def _cohort_structure_slot(value, path, unreachable=False):
    if type(value) is dict and 'scheduled' in value and unreachable:
        obj(value, {'scheduled', 'slot'}, path, 'cohort_structure')
        if value != {'scheduled': False, 'slot': 'precommitted_unreachable'} or type(value['scheduled']) is not bool:
            raise Paper01Rejection('cohort_structure', 'UNREACHABLE_SLOT', path, 'invalid unreachable enrollment')
        return
    obj(value, {'block_height', 'in_block_position', 'transaction', 'vout'}, path, 'cohort_structure')
    for k in sorted(value):
        if k == 'transaction':
            scalar(value[k], str, pointer(path, k), 'cohort_structure')
        else:
            integer(value[k], pointer(path, k), 'cohort_structure')

def _protocol_enrollment_slot(value, path, unreachable=False):
    if type(value) is dict and 'scheduled' in value and unreachable:
        obj(value, {'scheduled', 'slot'}, path, 'protocol_enrollment')
        if value != {'scheduled': False, 'slot': 'precommitted_unreachable'} or type(value['scheduled']) is not bool:
            raise Paper01Rejection('protocol_enrollment', 'UNREACHABLE_SLOT', path, 'invalid unreachable enrollment')
        return
    obj(value, {'block_height', 'in_block_position', 'transaction', 'vout'}, path, 'protocol_enrollment')
    for k in sorted(value):
        if k == 'transaction':
            scalar(value[k], str, pointer(path, k), 'protocol_enrollment')
        else:
            integer(value[k], pointer(path, k), 'protocol_enrollment')

def slot(value, path, stage='cohort_structure', unreachable=False):
    if stage == 'cohort_structure':
        return _cohort_structure_slot(value, path, unreachable)
    if stage == 'protocol_enrollment':
        return _protocol_enrollment_slot(value, path, unreachable)
    raise RuntimeError('unknown grammar stage')

def _case_contract_actors(value, path, empty=False):
    obj(value, None, path, 'case_contract')
    if not value and (not empty):
        raise Paper01Rejection('case_contract', 'ACTOR_COHORT_EMPTY', path, 'empty/invalid actor cohort')
    flat = []
    for owner in sorted(value):
        scalar(owner, str, path, 'case_contract')
        strings(value[owner], pointer(path, owner), 'case_contract', nonempty=True)
        flat.extend(value[owner])
    if len(flat) != len(set(flat)):
        raise Paper01Rejection('case_contract', 'COHORT_DISJOINT', path, 'duplicate cohort address')

def _cohort_structure_actors(value, path, empty=False):
    obj(value, None, path, 'cohort_structure')
    if not value and (not empty):
        raise Paper01Rejection('cohort_structure', 'ACTOR_COHORT_EMPTY', path, 'empty/invalid actor cohort')
    flat = []
    for owner in sorted(value):
        scalar(owner, str, path, 'cohort_structure')
        strings(value[owner], pointer(path, owner), 'cohort_structure', nonempty=True)
        flat.extend(value[owner])
    if len(flat) != len(set(flat)):
        raise Paper01Rejection('cohort_structure', 'COHORT_DISJOINT', path, 'duplicate cohort address')

def _protocol_enrollment_actors(value, path, empty=False):
    obj(value, None, path, 'protocol_enrollment')
    if not value and (not empty):
        raise Paper01Rejection('protocol_enrollment', 'ACTOR_COHORT_EMPTY', path, 'empty/invalid actor cohort')
    flat = []
    for owner in sorted(value):
        scalar(owner, str, path, 'protocol_enrollment')
        strings(value[owner], pointer(path, owner), 'protocol_enrollment', nonempty=True)
        flat.extend(value[owner])
    if len(flat) != len(set(flat)):
        raise Paper01Rejection('protocol_enrollment', 'COHORT_DISJOINT', path, 'duplicate cohort address')

def actors(value, path, stage='cohort_structure', empty=False):
    if stage == 'case_contract':
        return _case_contract_actors(value, path, empty)
    if stage == 'cohort_structure':
        return _cohort_structure_actors(value, path, empty)
    if stage == 'protocol_enrollment':
        return _protocol_enrollment_actors(value, path, empty)
    raise RuntimeError('unknown grammar stage')

def public_shapes(blocks, root="/blocks"):
    stage = 'public_history'
    sequence(blocks, root, 'public_history', True)
    previous = -1
    for bi, block in enumerate(blocks):
        path = pointer(root, bi)
        obj(block, {'height', 'transactions'}, path, 'public_history', {'id'})
        if 'id' in block:
            scalar(block['id'], str, pointer(path, 'id'), 'public_history')
        integer(block['height'], pointer(path, 'height'), 'public_history')
        if block['height'] <= previous:
            raise Paper01Rejection('public_history', 'BLOCKS_ASCENDING', pointer(path, 'height'), 'supplied blocks must be strictly ascending')
        previous = block['height']
        sequence(block['transactions'], pointer(path, 'transactions'), 'public_history', True)
        for ti, tx in enumerate(block['transactions']):
            p = pointer(pointer(path, 'transactions'), ti)
            obj(tx, {'id', 'coinbase', 'inputs', 'outputs'}, p, 'public_history', {'expectation'})
            scalar(tx['id'], str, pointer(p, 'id'), 'public_history')
            scalar(tx['coinbase'], bool, pointer(p, 'coinbase'), 'public_history')
            sequence(tx['inputs'], pointer(p, 'inputs'), 'public_history')
            sequence(tx['outputs'], pointer(p, 'outputs'), 'public_history', True)
            for ii, inp in enumerate(tx['inputs']):
                q = pointer(pointer(p, 'inputs'), ii)
                obj(inp, {'transaction', 'vout'}, q, 'public_history')
                scalar(inp['transaction'], str, pointer(q, 'transaction'), 'public_history')
                integer(inp['vout'], pointer(q, 'vout'), 'public_history')
            for oi, out in enumerate(tx['outputs']):
                q = pointer(pointer(p, 'outputs'), oi)
                obj(out, {'vout', 'address', 'script_id', 'script_type', 'value_sats'}, q, 'public_history')
                for k in ('address', 'script_id', 'script_type'):
                    scalar(out[k], str, pointer(q, k), 'public_history')
                integer(out['vout'], pointer(q, 'vout'), 'public_history')
                integer(out['value_sats'], pointer(q, 'value_sats'), 'public_history', 1)

def truth_shapes(truth):
    stage = 'truth_ownership'
    obj(truth, {'owner_classes', 'addresses', 'outputs', 'transactions'}, '/truth', 'truth_ownership')
    for k in sorted(truth):
        obj(truth[k], None, pointer('/truth', k), 'truth_ownership')
    for owner in sorted(truth['owner_classes']):
        scalar(truth['owner_classes'][owner], str, pointer('/truth/owner_classes', owner), 'truth_ownership')
    for a in sorted(truth['addresses']):
        p = pointer('/truth/addresses', a)
        v = truth['addresses'][a]
        obj(v, {'owner', 'purpose'}, p, 'truth_ownership', {'precommitted'})
        scalar(v['owner'], str, pointer(p, 'owner'), 'truth_ownership')
        strings(v['purpose'], pointer(p, 'purpose'), 'truth_ownership', True)
        if 'precommitted' in v:
            scalar(v['precommitted'], bool, pointer(p, 'precommitted'), 'truth_ownership')
    for a in sorted(truth['outputs']):
        p = pointer('/truth/outputs', a)
        v = truth['outputs'][a]
        obj(v, {'owner', 'purpose'}, p, 'truth_ownership')
        for k in sorted(v):
            scalar(v[k], str, pointer(p, k), 'truth_ownership')
    for a in sorted(truth['transactions']):
        p = pointer('/truth/transactions', a)
        v = truth['transactions'][a]
        obj(v, {'payer'}, p, 'truth_ownership')
        if v['payer'] is not None:
            scalar(v['payer'], str, pointer(p, 'payer'), 'truth_ownership')

def cohort_shapes(cohort):
    stage = 'cohort_structure'
    p = '/cohort'
    obj(cohort, {'kind', 'actors', 'baseline_after_transaction', 'enrollment_slots', 'conceptual_future_addresses'}, p, 'cohort_structure', {'exclusions', 'alternate_cohorts', 'enrollment_manifest'})
    scalar(cohort['kind'], str, pointer(p, 'kind'), 'cohort_structure')
    scalar(cohort['baseline_after_transaction'], str, pointer(p, 'baseline_after_transaction'), 'cohort_structure')
    actors(cohort['actors'], pointer(p, 'actors'))
    strings(cohort['conceptual_future_addresses'], pointer(p, 'conceptual_future_addresses'), 'cohort_structure')
    if 'exclusions' in cohort:
        scalar(cohort['exclusions'], str, pointer(p, 'exclusions'), 'cohort_structure')
    obj(cohort.get('alternate_cohorts', {}), None, pointer(p, 'alternate_cohorts'), 'cohort_structure')
    for label in sorted(cohort.get('alternate_cohorts', {})):
        actors(cohort['alternate_cohorts'][label], pointer(pointer(p, 'alternate_cohorts'), label))
    obj(cohort['enrollment_slots'], None, pointer(p, 'enrollment_slots'), 'cohort_structure')
    for a in sorted(cohort['enrollment_slots']):
        slot(cohort['enrollment_slots'][a], pointer(pointer(p, 'enrollment_slots'), a), unreachable=cohort['kind'] == 'arbitrary_set_arithmetic')
    if cohort['kind'] == 'arbitrary_set_arithmetic' and 'enrollment_manifest' in cohort:
        raise Paper01Rejection('cohort_structure', 'ARITHMETIC_MANIFEST', pointer(p, 'enrollment_manifest'), 'arbitrary-set cohort cannot declare protocol certification evidence')

def manifest_shapes(m):
    stage = 'protocol_enrollment'
    p = '/cohort/enrollment_manifest'
    obj(m, {'bootstrap', 'receipts', 't_E', 'T'}, p, 'protocol_enrollment')
    actors(m['bootstrap'], pointer(p, 'bootstrap'), 'protocol_enrollment', True)
    sequence(m['receipts'], pointer(p, 'receipts'), 'protocol_enrollment')
    for i, r in enumerate(m['receipts']):
        q = pointer(pointer(p, 'receipts'), i)
        obj(r, {'actor', 'address', 'scheduled_slot', 'source_outpoint', 'committed', 'unconditional'}, q, 'protocol_enrollment')
        for k in ('actor', 'address'):
            scalar(r[k], str, pointer(q, k), 'protocol_enrollment')
        for k in ('committed', 'unconditional'):
            scalar(r[k], bool, pointer(q, k), 'protocol_enrollment')
        slot(r['scheduled_slot'], pointer(q, 'scheduled_slot'), 'protocol_enrollment')
        obj(r['source_outpoint'], {'transaction', 'vout'}, pointer(q, 'source_outpoint'), 'protocol_enrollment')
        scalar(r['source_outpoint']['transaction'], str, pointer(pointer(q, 'source_outpoint'), 'transaction'), 'protocol_enrollment')
        integer(r['source_outpoint']['vout'], pointer(pointer(q, 'source_outpoint'), 'vout'), 'protocol_enrollment')
    for k in ('t_E', 'T'):
        obj(m[k], {'after_transaction', 'height'}, pointer(p, k), 'protocol_enrollment')
        scalar(m[k]['after_transaction'], str, pointer(pointer(p, k), 'after_transaction'), 'protocol_enrollment')
        integer(m[k]['height'], pointer(pointer(p, k), 'height'), 'protocol_enrollment')
COUNTS = set('component_eligible_actor_count incremental_TP incremental_FP cohort_addresses total_pairs true_pairs cross_owner_pairs TP FP predicted_pairs cross_owner_false_links global_cohort_component_count k0 kT headroom addresses pairs ordinary_transactions applicable_transactions change_prediction_count eligible_pair_count linked_count observer_baseline_linked_count newly_linked_since_observer_baseline eligible_pairs newly_linked_eligible_pairs'.split())
RATIOS = set('pair_recall precision recall F1 FDR cross_owner_false_link_rate link_coverage non_singleton_address_fraction largest_cluster_owner_purity component_merge_fraction one_join_component_resolution R_run R_micro B3 component_merge_run_mean applicability_coverage change_prediction_coverage incremental_R_run incremental_R_micro coverage actor_weight'.split())
MAP_COUNTS = {'baseline_linked_by_actor', 'final_linked_by_actor', 'newly_linked_since_own_baseline_by_actor', 'eligible_pairs_by_actor', 'newly_linked_eligible_pairs_by_actor', 'linked_H_std_eligible_pairs_by_actor', 'observer_baseline_linked_H_std_eligible_pairs_by_actor', 'newly_linked_H_std_eligible_pairs_since_observer_baseline_by_actor'}
MAP_RATIOS = {'pair_recovery_by_actor', 'one_pair_resolution_by_actor', 'equal_actor_weights', 'recovery_by_actor', 'incremental_recovery_by_actor'}
STRING_ARRAYS = {'final_observed_universe', 'conceptual_singletons', 'eligible_actors', 'universe', 'change_namespace', 'invoice_namespace', 'receipt_completed_before_t0', 'precommitted_future_receipts_at_t0', 'verified_payer_owned_outpoints'}
TEXT_KEYS = {'definition', 'opportunity_status', 'level'}

REGISTERED_SUBSETS = ('bootstrap_only', 'receipt_only')

def at(path, *pattern):
    """Structural position: the escaped pointer has exactly these segments below the root. A string matches
    one segment exactly, a tuple any of its members, None any segment. Identifiers never select a grammar."""
    segments = path.split('/')
    if segments[0] != '' or len(segments) != len(pattern) + 1:
        return False
    return all(q is None or (s == q if isinstance(q, str) else s in q) for s, q in zip(segments[1:], pattern))

def checkpoint_view(path):
    """An observer entry of baseline_partitions or of a named checkpoint view (top-level name ending _partitions)."""
    segments = path.split('/')
    return at(path, 'expectations', None, OBS) and segments[2].endswith('_partitions') and segments[2] != 'final_partitions'

def subset_object(path):
    return at(path, 'expectations', 'cohort_subsets_all_observers', REGISTERED_SUBSETS) or at(path, 'expectations', 'cohort_subsets', REGISTERED_SUBSETS, OBS)

def nulls(value, path, actors=()):
    reasons = value.get('null_reasons', {})
    obj(reasons, None, pointer(path, 'null_reasons'))
    for k in sorted(reasons):
        if type(reasons[k]) is not str or reasons[k] not in REASONS or k not in value or (value[k] is not None):
            raise Paper01Rejection('case_contract', 'NULL_REASON', pointer(pointer(path, 'null_reasons'), k), 'invalid null_reason')
    for k in sorted(value):
        if value[k] is None:
            allowed = {'undefined_denominator'}
            if k in actors:
                pass
            elif k == 'B3' or (k in OBS and at(path, 'expectations', ('full_history_B3', 'baseline_full_history_B3'))):
                allowed = {'not_computed'}
            elif k == 'C_run' or (k in {'change_prediction_count', 'change_prediction_coverage'} and at(path, 'expectations', 'observer_diagnostics', OBS)):
                allowed = {'not_applicable'}
                if k == 'change_prediction_coverage' and at(path, 'expectations', 'observer_diagnostics', 'H_std'):
                    allowed |= {'undefined_denominator'}
            elif k in {'R_run', 'R_micro'} and subset_object(path):
                allowed |= {'not_applicable'}
            if reasons.get(k) not in allowed:
                raise Paper01Rejection('case_contract', 'FIELD_NULLABILITY', pointer(path, k), 'null_reason is not permitted for this field')
        if value[k] is None and k != 'null_reasons' and (type(reasons.get(k)) is not str or reasons.get(k) not in REASONS):
            raise Paper01Rejection('case_contract', 'NULL_REASON', pointer(path, k), 'missing or invalid null_reason')

def actor_map(value, owners, path, mode):
    obj(value, set(owners), path, optional={'null_reasons'})
    for a in sorted(owners):
        if mode == 'count':
            integer(value[a], pointer(path, a))
        elif mode == 'ratio':
            rational(value[a], pointer(path, a))
        elif mode == 'components':
            obj(value[a], {'k0', 'kT', 'headroom', 'component_merge_fraction', 'one_join_component_resolution'}, pointer(path, a), optional={'null_reasons'})
            report_tree(value[a], owners, pointer(path, a))
        elif mode == 'pairs':
            sequence(value[a], pointer(path, a))
            for i, pair in enumerate(value[a]):
                strings(pair, pointer(pointer(path, a), i), nonempty=True)
                if len(pair) != 2:
                    raise Paper01Rejection('case_contract', 'PAIR_SHAPE', pointer(path, a), 'pair must have two strings')
    nulls(value, path, set(owners))

def report_tree(v, owners, path, key=''):
    if key == 'B3' or at(path, 'expectations', ('full_history_B3', 'baseline_full_history_B3'), OBS):
        if v is None:
            return
        obj(v, {'precision', 'recall', 'F1'}, path, optional={'null_reasons'})
        for k in ('precision', 'recall', 'F1'):
            rational(v[k], pointer(path, k))
        nulls(v, path)
        return
    if at(path, 'expectations', 'eligible_pair_sets', OBS):
        actor_map(v, owners, path, 'pairs')
        return
    if key == 'deduplicated_own_output_edges' or at(path, 'expectations', 'suppressed_identity_edges', OBS):
        sequence(v, path)
        for i, edge in enumerate(v):
            strings(edge, pointer(path, i), unique=False)
            if len(edge) != 3:
                raise Paper01Rejection('case_contract', 'EDGE_TRIPLE', path, 'edge must be a triple')
        return
    if (key in {'public_partitions', 'evaluator_completion'} and checkpoint_view(path.rsplit('/', 1)[0])) or at(path, 'expectations', ('final_partitions', 'final_evaluator_completion'), OBS):
        partition(v, path)
        return
    if key in MAP_COUNTS:
        actor_map(v, owners, path, 'count')
        return
    if key in MAP_RATIOS:
        actor_map(v, owners, path, 'ratio')
        return
    if key == 'actor_components':
        actor_map(v, owners, path, 'components')
        return
    if key in STRING_ARRAYS:
        strings(v, path)
        if key == 'eligible_actors' and (not set(v) <= set(owners)):
            raise Paper01Rejection('case_contract', 'ELIGIBLE_ACTOR', path, 'unknown eligible actor')
        return
    if key == 'addresses' and subset_object(path.rsplit('/', 1)[0]):
        strings(v, path)
        return
    if key in COUNTS:
        if v is None and not at(path, 'expectations', 'observer_diagnostics', OBS, 'change_prediction_count'):
            raise Paper01Rejection('case_contract', 'FIELD_NULLABILITY', path, 'mandatory count cannot be null')
        if v is not None:
            integer(v, path)
        return
    if key in RATIOS and key != 'B3':
        rational(v, path)
        return
    if key in TEXT_KEYS:
        scalar(v, str, path)
        return
    if key in {'enrollment_cutoff', 't_E', 'T'}:
        obj(v, {'after_transaction', 'height'}, path)
        scalar(v['after_transaction'], str, pointer(path, 'after_transaction'))
        integer(v['height'], pointer(path, 'height'))
        return
    if key == 'measurement_end_height':
        integer(v, path)
        return
    if key in {'bootstrap', 'receipts', 'cohort'}:
        actors(v, path, 'case_contract', True)
        return
    if key == 'null_reasons':
        return
    if key in {'true', 'false'}:
        sequence(v, path)
        for i, pair in enumerate(v):
            strings(pair, pointer(path, i), nonempty=True)
            if len(pair) != 2:
                raise Paper01Rejection('case_contract', 'PAIR_SHAPE', path, 'pair must have two strings')
        return
    required = None
    optional = {'null_reasons'}
    if at(path, 'expectations', None) and (key.endswith('_partitions') or key == 'final_evaluator_completion'):
        required = set(OBS)
    elif key in {'baseline_metrics', 'metrics', 'full_history_B3', 'baseline_full_history_B3'}:
        required = set(OBS)
    elif checkpoint_view(path):
        required = {'public_partitions', 'evaluator_completion', 'conceptual_singletons', 'final_observed_universe'}
    elif at(path, 'expectations', ('baseline_metrics', 'metrics'), OBS) or at(path, 'expectations', 'alternate_cohorts', None, 'metrics', OBS):
        from .conformance import METRIC_KEYS
        required = set(METRIC_KEYS)
        optional |= {'equal_actor_weights', 'component_merge_run_mean', 'component_eligible_actor_count', 'incremental_TP', 'incremental_FP'}
    elif at(path, 'expectations', 'cohort_subsets_all_observers', REGISTERED_SUBSETS):
        required = {'addresses', 'total_pairs', 'true_pairs', 'TP', 'FP', 'eligible_pairs_by_actor', 'newly_linked_eligible_pairs_by_actor', 'R_run', 'R_micro'}
    elif key == 'cohort_membership':
        required = {'bootstrap', 'receipts', 'change_namespace', 'invoice_namespace', 'enrollment_cutoff', 'measurement_end_height', 'receipt_completed_before_t0', 'precommitted_future_receipts_at_t0'}
        optional |= {'t_E', 'T'}
    elif key == 'eligible_pair_sets':
        required = set(OBS)
    elif key == 'closure_pairs':
        required = set()
        optional |= set(OBS)
    elif at(path, 'expectations', 'closure_pairs', OBS):
        required = {'true', 'false'}
    elif key == 'H_std_common_cohort_comparison':
        required = {'definition', 'CIOH_only', 'ORACLE_OWN_OUTPUT'}
    elif at(path, 'expectations', 'H_std_common_cohort_comparison', OBS):
        required = {'eligible_pairs_by_actor', 'baseline_linked_by_actor', 'final_linked_by_actor', 'newly_linked_since_own_baseline_by_actor', 'R_run', 'R_micro', 'incremental_R_run', 'incremental_R_micro'}
    elif key == 'full_history_pair_counts':
        required = set()
        optional |= set(OBS) | {'all_observers', 'universe', 'total_pairs', 'true_pairs', 'cross_owner_pairs'}
    elif key == 'observer_diagnostics':
        required = set(OBS)
    elif key == 'suppressed_identity_edges':
        required = {'ORACLE_OWN_OUTPUT'}
    elif key == 'cohort_subsets':
        required = {'bootstrap_only', 'receipt_only'}
    elif at(path, 'expectations', 'cohort_subsets', REGISTERED_SUBSETS):
        required = set(OBS)
    elif at(path, 'expectations', 'cohort_subsets', REGISTERED_SUBSETS, OBS):
        required = {'addresses', 'total_pairs', 'true_pairs', 'TP', 'FP', 'eligible_pairs_by_actor', 'newly_linked_eligible_pairs_by_actor', 'R_run', 'R_micro'}
    elif key == 'validation':
        required = {'level'}
    elif key == 'operational_completion':
        required = {'C_run'}
    elif at(path, 'expectations', 'observer_diagnostics', OBS):
        required = {'ordinary_transactions', 'applicable_transactions', 'applicability_coverage', 'change_prediction_count', 'change_prediction_coverage'}
    if key == 'C_run':
        if v is not None:
            rational(v, path)
        return
    if required is None:
        allowed = COUNTS | RATIOS | MAP_COUNTS | MAP_RATIOS | STRING_ARRAYS | TEXT_KEYS | set(OBS) | {'actor_components', 'cohort', 'metrics', 'all_observers_metrics', 'all_observers', 'true', 'false', 'bootstrap_only', 'receipt_only', 'C_run'}
        required = set()
        optional |= allowed
    if type(v) is dict and 'equal_actor_weights' in v:
        required |= {'eligible_actors'}
    obj(v, required, path, optional=optional)
    if not required and (not set(v) - {'null_reasons'}):
        raise Paper01Rejection('case_contract', 'EMPTY_TARGET', path, 'comparison target requires at least one field')
    nulls(v, path)
    for k in sorted(v):
        if k == 'null_reasons':
            continue
        if k == 'equal_actor_weights':
            actor_map(v[k], v['eligible_actors'], pointer(path, k), 'ratio')
        else:
            report_tree(v[k], owners, pointer(path, k), k)

def annotation(v, outputs, path):
    obj(v, {'output_count', 'distinct_address_script_count', 'predicates', 'freshness', 'strictly_preceding_output_evidence', 'output_freshness', *OBS}, path)
    for k in ('output_count', 'distinct_address_script_count'):
        integer(v[k], pointer(path, k))
    obj(v['predicates'], {'exactly_two_outputs', 'exactly_two_distinct_address_scripts', 'both_scripts_P2WPKH'}, pointer(path, 'predicates'))
    for k in sorted(v['predicates']):
        scalar(v['predicates'][k], bool, pointer(pointer(path, 'predicates'), k))
    for k in ('freshness', 'strictly_preceding_output_evidence'):
        obj(v[k], None, pointer(path, k))
        for a in sorted(v[k]):
            if k == 'freshness':
                if type(v[k][a]) is not str or v[k][a] not in {'fresh', 'seen'}:
                    raise Paper01Rejection('case_contract', 'FRESHNESS_STATUS', pointer(pointer(path, k), a), 'invalid freshness status')
            else:
                strings(v[k][a], pointer(pointer(path, k), a), nonempty=True)
    if type(outputs) is list and all((type(o) is dict and type(o.get('address')) is str for o in outputs)):
        addresses = {o['address'] for o in outputs}
        obj(v['freshness'], addresses, pointer(path, 'freshness'))
        seen = {a for a in addresses if v['freshness'][a] == 'seen'}
        obj(v['strictly_preceding_output_evidence'], seen, pointer(path, 'strictly_preceding_output_evidence'))
        if type(v['output_freshness']) is not list or len(v['output_freshness']) != len(outputs):
            raise Paper01Rejection('case_contract', 'OUTPUT_FRESHNESS_LENGTH', pointer(path, 'output_freshness'), 'incomplete per-output freshness annotations')
    sequence(v['output_freshness'], pointer(path, 'output_freshness'))
    for i, item in enumerate(v['output_freshness']):
        q = pointer(pointer(path, 'output_freshness'), i)
        obj(item, {'vout', 'address', 'status', 'prior_outputs'}, q)
        integer(item['vout'], pointer(q, 'vout'))
        scalar(item['address'], str, pointer(q, 'address'))
        strings(item['prior_outputs'], pointer(q, 'prior_outputs'))
        if type(item['status']) is not str or item['status'] not in {'fresh', 'seen'}:
            raise Paper01Rejection('case_contract', 'FRESHNESS_STATUS', pointer(q, 'status'), 'invalid freshness status')
    for name in OBS:
        q = pointer(path, name)
        item = v[name]
        keys = {'applicable', 'predicted_change', 'union_edges', 'abstention_reason' if name == 'H_std' else 'change_rule'}
        if name == 'ORACLE_OWN_OUTPUT':
            keys.add('verified_payer_owned_outpoints')
        obj(item, keys, q, optional={'suppressed_identity_edges', 'deduplicated_own_output_edges'} if name == 'ORACLE_OWN_OUTPUT' else ())
        scalar(item['applicable'], bool, pointer(q, 'applicable'))
        if name == 'H_std':
            if (item['predicted_change'] is None) == item['applicable']:
                raise Paper01Rejection('case_contract', 'FIELD_NULLABILITY', pointer(q, 'predicted_change'), 'prediction null requires abstention')
            if (item['abstention_reason'] is None) != item['applicable']:
                raise Paper01Rejection('case_contract', 'FIELD_NULLABILITY', pointer(q, 'abstention_reason'), 'abstention reason null requires applicability')
        elif item['predicted_change'] is not None:
            raise Paper01Rejection('case_contract', 'FIELD_NULLABILITY', pointer(q, 'predicted_change'), 'observers without change prediction require structural null')

        for k in ('predicted_change', 'abstention_reason', 'change_rule'):
            if k in item:
                if k == 'change_rule' or item[k] is not None:
                    scalar(item[k], str, pointer(q, k))
        sequence(item['union_edges'], pointer(q, 'union_edges'))
        for i, edge in enumerate(item['union_edges']):
            strings(edge, pointer(pointer(q, 'union_edges'), i), unique=False)
            if len(edge) != 3:
                raise Paper01Rejection('case_contract', 'EDGE_TRIPLE', pointer(q, 'union_edges'), 'edge must be a triple')
        if name == 'ORACLE_OWN_OUTPUT':
            strings(item['verified_payer_owned_outpoints'], pointer(q, 'verified_payer_owned_outpoints'))
            for k in ('suppressed_identity_edges', 'deduplicated_own_output_edges'):
                if k in item:
                    sequence(item[k], pointer(q, k))
                    for i, edge in enumerate(item[k]):
                        strings(edge, pointer(pointer(q, k), i), unique=False)
                        if len(edge) != 3:
                            raise Paper01Rejection('case_contract', 'EDGE_TRIPLE', pointer(q, k), 'edge must be a triple')

def case_shapes(case):
    obj(case, {'schema_version', 'case_id', 'status', 'provenance', 'blocks', 'truth', 'cohort', 'reporting', 'expectations', 'derivation', 'discriminates'}, '')
    for k in ('blocks','truth','cohort','reporting','expectations'):
        if type(case[k]) is not (list if k=='blocks' else dict):
            raise Paper01Rejection('case_contract','ENTRY_ENVELOPE',pointer('', k),'case member has invalid envelope type')
    for k in ('schema_version', 'case_id', 'status', 'provenance', 'derivation'):
        scalar(case[k], str, pointer('', k))
    strings(case['discriminates'], '/discriminates', nonempty=True, unique=False)
    if type(case['blocks']) is list:
        for bi, b in enumerate(case['blocks']):
            if type(b) is dict and type(b.get('transactions')) is list:
                for ti, t in enumerate(b['transactions']):
                    if type(t) is dict:
                        if 'expectation' not in t:
                            raise Paper01Rejection('case_contract', 'REQUIRED_KEYS', pointer(pointer(pointer(pointer(pointer('', 'blocks'), bi), 'transactions'), ti), 'expectation'), 'missing required keys expectation')
                        annotation(t['expectation'], t.get('outputs'), pointer(pointer(pointer(pointer(pointer('', 'blocks'), bi), 'transactions'), ti), 'expectation'))
    mandatory = {'baseline_partitions', 'final_partitions', 'baseline_metrics', 'metrics', 'final_observed_universe', 'full_history_B3'}
    allowed = {'final_evaluator_completion', 'baseline_full_history_B3', 'eligible_pair_sets', 'H_std_common_cohort_comparison', 'closure_pairs', 'suppressed_identity_edges', 'deduplicated_own_output_edges', 'observer_diagnostics', 'operational_completion', 'validation', 'full_history_pair_counts', 'alternate_cohorts', 'cohort_membership', 'cohort_subsets', 'cohort_subsets_all_observers'}
    builtin = mandatory | allowed
    reporting = case['reporting'] if type(case['reporting']) is dict else {}
    named = reporting.get('named_checkpoints', {})
    if type(named) is dict:
        allowed.update(named)
    if type(case['expectations']) is dict:
        allowed.update((k for k in case['expectations'] if k.endswith('_partitions')))
    obj(case['expectations'], mandatory, '/expectations', optional=allowed)
    if reporting.get('b3') is True and 'baseline_full_history_B3' not in case['expectations']:
        raise Paper01Rejection('case_contract', 'REQUIRED_KEYS', '/expectations', 'missing required keys baseline_full_history_B3')
    if type(case['cohort']) is dict and case['cohort'].get('kind') == 'protocol_enrollment':
        e = case['expectations']
        if 'cohort_membership' not in e:
            raise Paper01Rejection('case_contract', 'REQUIRED_KEYS', '/expectations', 'missing required keys cohort_membership')
        shared = e.get('cohort_subsets_all_observers', {})
        separate = e.get('cohort_subsets', {})
        if type(shared) is dict and type(separate) is dict:
            for label in ('bootstrap_only', 'receipt_only'):
                if label not in shared and label not in separate:
                    raise Paper01Rejection('case_contract', 'REQUIRED_KEYS', '/expectations', 'missing required keys ' + label)
    owners = case['cohort'].get('actors', {}) if type(case['cohort']) is dict else {}
    if type(owners) is not dict:
        owners = {}
    for k in sorted(case['expectations']):
        v = case['expectations'][k]
        if k == 'alternate_cohorts':
            obj(v, None, pointer('/expectations', k))
            for label in sorted(v):
                alternates = case['cohort'].get('alternate_cohorts', {}) if type(case['cohort']) is dict else {}
                alternate = alternates.get(label, {}) if type(alternates) is dict else {}
                if type(alternate) is not dict:
                    alternate = {}
                report_tree(v[label], alternate, pointer(pointer('/expectations', k), label))
        elif k in {'cohort_subsets_all_observers', 'cohort_subsets'}:
            obj(v, None, pointer('/expectations', k))
            for label in sorted(v):
                manifest = case['cohort'].get('enrollment_manifest', {}) if type(case['cohort']) is dict else {}
                if type(manifest) is not dict:
                    manifest = {}
                members = manifest.get('bootstrap', {}) if label == 'bootstrap_only' else {}
                if type(members) is not dict:
                    members = {}
                if label == 'receipt_only':
                    receipts = manifest.get('receipts', [])
                    for r in receipts if type(receipts) is list else []:
                        if type(r) is dict and type(r.get('actor')) is str:
                            members[r['actor']] = []
                report_tree(v[label], members, pointer(pointer('/expectations', k), label), label if label in {'bootstrap_only', 'receipt_only'} else '')
        else:
            # A declared checkpoint name without the suffix never takes the grammar of a field with its spelling.
            report_tree(v, owners, pointer('/expectations', k), k if k in builtin or k.endswith('_partitions') else '')
