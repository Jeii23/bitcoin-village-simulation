from .rejection import Paper01Rejection, pointer
from .contracts import truth_shapes, cohort_shapes, manifest_shapes
'Independent truth validation and restricted own-output export (application boundary).'
from dataclasses import dataclass, field, replace
import json
from .public import canonical_json, require_public
_TOKEN = object()
PURPOSES = frozenset({'bootstrap', 'bootstrap_receipt', 'change', 'coinbase', 'extra_self_output', 'payment', 'receipt', 'recipient', 'self_output', 'source', 'source_funding', 'precommitted_future_receipt', 'invoice'})

@dataclass(frozen=True, slots=True)
class VerifiedOwnOutputs:
    public_digest: str
    outpoints: tuple[str, ...]
    _validation: object = field(repr=False, compare=False)

    def __post_init__(self):
        if self._validation is not _TOKEN:
            raise Paper01Rejection('truth_ownership', 'OWN_OUTPUTS_REQUIRE_TRUTH_VALIDATION', '/truth/__post_init__', 'own outputs require truth validation')

@dataclass(frozen=True, slots=True)
class ValidatedTruth:
    public_digest: str
    owners: tuple[tuple[str, str], ...]
    owner_classes: tuple[tuple[str, str], ...]
    address_purposes: tuple[tuple[str, tuple[str, ...]], ...]
    cohort_json: str
    own_outputs: VerifiedOwnOutputs
    _validation: object = field(repr=False, compare=False)
    address_truth_json: str = ''
    validation_level: str = 'structural_ownership'

    def __post_init__(self):
        if self._validation is not _TOKEN:
            raise Paper01Rejection('truth_ownership', 'METRICS_REQUIRE_INDEPENDENTLY_VALIDATED_TRUTH', '/truth/__post_init__', 'metrics require independently validated truth')

    @property
    def cohort(self):
        return json.loads(self.cohort_json)

def require_truth(public, truth):
    require_public(public)
    if type(truth) is not ValidatedTruth or truth.public_digest != public.digest:
        raise Paper01Rejection('truth_ownership', 'MISSING_MISMATCHED_VALIDATED_TRUTH', '/truth/require_truth', 'missing/mismatched validated truth')
    return truth

def validate_ownership(public, truth, cohort):
    """Validate structural ownership and first appearances; no protocol certification."""
    require_public(public)
    truth_shapes(truth)
    classes, labels = (truth['owner_classes'], truth['addresses'])
    if not classes or any((v not in {'actor', 'technical', 'source'} for v in classes.values())):
        raise Paper01Rejection('truth_ownership', 'INVALID_OWNER_CLASS', '/truth/owner_classes', 'invalid owner class')
    if any((not isinstance(o, str) or not o or o == 'null_reasons' for o in classes)):
        raise Paper01Rejection('truth_ownership', 'INVALID_OWNER_IDENTIFIER', '/truth/owner_classes', 'invalid owner identifier')
    owners, purposes = ({}, {})
    for address, label in sorted(labels.items()):
        if label['owner'] not in classes:
            raise Paper01Rejection('truth_ownership', 'MISSING_ADDRESS_OWNER_CLASS', pointer(pointer('/truth/addresses', address), 'owner'), 'missing address owner class')
        ps = label['purpose']
        if not isinstance(ps, list) or not ps or len(set(ps)) != len(ps) or (not set(ps) <= PURPOSES):
            raise Paper01Rejection('truth_ownership', 'INVALID_ADDRESS_PURPOSES', pointer(pointer('/truth/addresses', address), 'purpose'), 'invalid address purposes')
        owners[address], purposes[address] = (label['owner'], tuple(sorted(ps)))
    first, bypoint, own = ({}, {}, [])
    txids = {tx.id for tx in public.transactions}
    if set(truth['transactions']) != txids:
        raise Paper01Rejection('truth_ownership', 'MISSING_EXTRA_TRANSACTION_PAYER', '/truth/transactions', 'missing/extra transaction payer')
    expected_points = {f'{tx.id}:{o.vout}' for tx in public.transactions for o in tx.outputs}
    if set(truth['outputs']) != expected_points:
        raise Paper01Rejection('truth_ownership', 'MISSING_EXTRA_OUTPUT_TRUTH', '/truth/outputs', 'missing/extra output truth')
    for tx in public.transactions:
        payer_label = truth['transactions'][tx.id]
        payer = payer_label['payer']
        if tx.coinbase and payer is not None or (not tx.coinbase and payer not in classes):
            raise Paper01Rejection('truth_ownership', 'MISSING_INVALID_PAYER', pointer(pointer('/truth/transactions', tx.id), 'payer'), 'missing/invalid payer')
        if not tx.coinbase and any((owners[bypoint[i.transaction, i.vout]] != payer for i in tx.inputs)):
            raise Paper01Rejection('truth_ownership', 'PAYER_INPUT_OWNERSHIP_INCONSISTENCY', pointer(pointer('/truth/transactions', tx.id), 'payer'), 'payer/input ownership inconsistency')
        for out in tx.outputs:
            point = f'{tx.id}:{out.vout}'
            label = truth['outputs'][point]
            if set(label) != {'owner', 'purpose'} or out.address not in owners:
                raise Paper01Rejection('truth_ownership', 'INVALID_OUTPUT_TRUTH_FIELDS_ADDRESS', pointer('/truth/outputs', point), 'invalid output truth fields/address')
            if label['owner'] != owners[out.address] or label['purpose'] not in purposes[out.address]:
                raise Paper01Rejection('truth_ownership', 'OUTPUT_OWNER_PURPOSE_INCONSISTENT_WITH_ADDRESS', pointer('/truth/outputs', point), 'output owner/purpose inconsistent with address')
            bypoint[tx.id, out.vout] = out.address
            first.setdefault(out.address, {'block_height': tx.height, 'in_block_position': tx.position, 'transaction': tx.id, 'vout': out.vout})
            if not tx.coinbase and label['owner'] == payer:
                own.append(point)
    if type(cohort) is not dict:
        raise Paper01Rejection('case_contract', 'ENTRY_ENVELOPE', '/cohort', 'cohort envelope must be an object')
    if type(cohort.get('kind')) is not str or cohort['kind'] not in {'arbitrary_set_arithmetic', 'protocol_enrollment'}:
        raise Paper01Rejection('truth_ownership', 'INVALID_COHORT_KIND', '/cohort/kind' if 'kind' in cohort else '/cohort', 'invalid cohort kind')
    cohort_shapes(cohort)
    if cohort.get('baseline_after_transaction') not in txids:
        raise Paper01Rejection('cohort_structure', 'INVALID_BASELINE_CHECKPOINT', '/cohort/baseline_after_transaction', 'invalid baseline checkpoint')
    cohorts = [('/cohort/actors', cohort['actors']), *((pointer('/cohort/alternate_cohorts', label), cohort['alternate_cohorts'][label]) for label in sorted(cohort.get('alternate_cohorts', {})))]
    enrolled = set()
    for cohort_path, actors in cohorts:
        flat = [a for values in actors.values() for a in values]
        for owner, addresses in sorted(actors.items()):
            if classes.get(owner) != 'actor' or not addresses or len(addresses) != len(set(addresses)):
                raise Paper01Rejection('cohort_structure', 'INVALID_ACTOR_COHORT', pointer(cohort_path, owner), 'invalid actor cohort')
            if any((owners.get(a) != owner for a in addresses)):
                raise Paper01Rejection('cohort_structure', 'COHORT_ADDRESS_OWNERSHIP_CONFLICT', pointer(cohort_path, owner), 'cohort/address ownership conflict')
        enrolled.update(flat)
    slots = cohort['enrollment_slots']
    if set(slots) != enrolled:
        raise Paper01Rejection('cohort_structure', 'MISSING_EXTRA_ENROLLMENT_SLOT', '/cohort/enrollment_slots', 'missing/extra enrollment slot')
    if set(labels) != set(first) | enrolled:
        raise Paper01Rejection('cohort_structure', 'UNREGISTERED_OR_EXTRA_ADDRESS_TRUTH', '/truth/addresses', 'unregistered or extra address truth')
    for address, slot in sorted(slots.items()):
        if address in first:
            if slot != first[address]:
                raise Paper01Rejection('cohort_structure', 'ENROLLMENT_IS_NOT_FIRST_OUTPUT_SLOT', pointer('/cohort/enrollment_slots', address), 'enrollment is not first output slot')
        elif slot != {'scheduled': False, 'slot': 'precommitted_unreachable'} or cohort['kind'] != 'arbitrary_set_arithmetic':
            raise Paper01Rejection('cohort_structure', 'INVALID_UNREACHABLE_ENROLLMENT', pointer('/cohort/enrollment_slots', address), 'invalid unreachable enrollment')
    baseline_index = next((i for i, tx in enumerate(public.transactions) if tx.id == cohort['baseline_after_transaction']))
    baseline_public = {o.address for tx in public.transactions[:baseline_index + 1] for o in tx.outputs}
    if set(cohort.get('conceptual_future_addresses', [])) != enrolled - baseline_public:
        raise Paper01Rejection('cohort_structure', 'INCORRECT_CONCEPTUAL_FUTURE_ADDRESSES', '/cohort/conceptual_future_addresses', 'incorrect conceptual future addresses')
    own_export = VerifiedOwnOutputs(public.digest, tuple(own), _TOKEN)
    return ValidatedTruth(public.digest, tuple(sorted(owners.items())), tuple(sorted(classes.items())), tuple(sorted(purposes.items())), canonical_json(cohort), own_export, _TOKEN, canonical_json(labels))

def certify_protocol_enrollment(public, validated, address_truth=None):
    """Certify separately declared prospective enrollment evidence, after ownership."""
    require_truth(public, validated)
    cohort = validated.cohort
    if cohort['kind'] != 'protocol_enrollment':
        raise Paper01Rejection('protocol_enrollment', 'CERTIFICATION_KIND', '/cohort/kind', 'certification requires protocol_enrollment')
    if address_truth is not None:
        from .contracts import obj, scalar, strings
        obj(address_truth, None, '/certification_address_truth', 'protocol_enrollment')
        for address in sorted(address_truth):
            q = pointer('/certification_address_truth', address)
            label = address_truth[address]
            obj(label, {'owner', 'purpose'}, q, 'protocol_enrollment', {'precommitted'})
            scalar(label['owner'], str, pointer(q, 'owner'), 'protocol_enrollment')
            strings(label['purpose'], pointer(q, 'purpose'), 'protocol_enrollment', True)
            if 'precommitted' in label:
                scalar(label['precommitted'], bool, pointer(q, 'precommitted'), 'protocol_enrollment')
    retained = json.loads(validated.address_truth_json)
    if address_truth is not None and (type(address_truth) is not dict or canonical_json(address_truth) != validated.address_truth_json):
        raise Paper01Rejection('protocol_enrollment', 'CERTIFICATION_TRUTH_BINDING', '/certification_address_truth', 'certification truth differs from validated evidence')
    address_truth = retained
    manifest = cohort.get('enrollment_manifest')
    manifest_shapes(manifest)
    if cohort.get('alternate_cohorts'):
        raise Paper01Rejection('protocol_enrollment', 'PROTOCOL_ENROLLMENT_CANNOT_BE_UNREACHABLE', '/cohort/alternate_cohorts', 'protocol enrollment cannot be unreachable')
    transactions = {tx.id: tx for tx in public.transactions}
    order = {tx.id: i for i, tx in enumerate(public.transactions)}
    t0 = order[cohort['baseline_after_transaction']]

    def endpoint(value, name):
        if not isinstance(value, dict) or set(value) != {'after_transaction', 'height'} or (not isinstance(value['after_transaction'], str)) or (value['after_transaction'] not in transactions) or (type(value['height']) is not int) or (transactions[value['after_transaction']].height != value['height']):
            raise Paper01Rejection('protocol_enrollment', 'ENROLLMENT_ENDPOINT', pointer('/cohort/enrollment_manifest', name), f'invalid declared {name} checkpoint')
        return order[value['after_transaction']]
    cutoff, end = (endpoint(manifest['t_E'], 't_E'), endpoint(manifest['T'], 'T'))
    if cutoff >= end:
        raise Paper01Rejection('protocol_enrollment', 'ENROLLMENT_REQUIRES_T_E_T', '/cohort/enrollment_manifest/T', 'enrollment requires t_E < T')
    if t0 >= end:
        raise Paper01Rejection('protocol_enrollment', 'BASELINE_BEFORE_END', '/cohort/baseline_after_transaction', 'protocol enrollment requires t0 before T')
    if len(public.transactions) - 1 > end:
        raise Paper01Rejection('protocol_enrollment', 'HISTORY_EXTENDS_BEYOND_T', '/cohort/enrollment_manifest/T', 'history extends beyond T')
    owners, purposes = (dict(validated.owners), dict(validated.address_purposes))
    slots = cohort['enrollment_slots']
    points = {(tx.id, out.vout): out for tx in public.transactions for out in tx.outputs}
    bootstrap, receipts = (manifest['bootstrap'], manifest['receipts'])
    declared, used_addresses, used_sources, used_points = ({}, set(), set(), set())

    def member(actor, address, purpose, member_path):
        if actor not in cohort['actors'] or address not in cohort['actors'][actor] or address not in slots or (address not in owners) or (address not in purposes) or (address not in address_truth):
            raise Paper01Rejection('protocol_enrollment', 'MANIFEST_MEMBERSHIP', member_path, 'manifest member must exist in cohort, slots and truth')
        if not isinstance(address, str) or address in used_addresses:
            raise Paper01Rejection('protocol_enrollment', 'REUSED_ENROLLMENT_RECEIPT_ADDRESS', member_path, 'reused enrollment/receipt address')
        ps = set(purposes[address])
        if not ps <= {'bootstrap', 'receipt'} or len(ps) != 1:
            raise Paper01Rejection('protocol_enrollment', 'ENROLLMENT_PURPOSE', member_path, 'protocol cohort includes change/invoice/payment or non-enrollment purpose')
        if ps != {purpose}:
            raise Paper01Rejection('protocol_enrollment', 'MANIFEST_ENROLLMENT_PURPOSE_MISMATCH', member_path, 'manifest enrollment purpose mismatch')
        used_addresses.add(address)
        declared.setdefault(actor, []).append(address)
    for actor, aa in sorted(cohort['actors'].items()):
        for ai, address in enumerate(aa):
            member_path = pointer(pointer('/cohort/actors', actor), ai)
            ps = set(purposes[address])
            if not ps <= {'bootstrap', 'receipt'} or len(ps) != 1:
                raise Paper01Rejection('protocol_enrollment', 'ENROLLMENT_PURPOSE', member_path, 'protocol cohort includes change/invoice/payment or non-enrollment purpose')
    for actor, addresses in sorted(bootstrap.items()):
        for ai, address in enumerate(addresses):
            member_path = pointer(pointer('/cohort/enrollment_manifest/bootstrap', actor), ai)
            member(actor, address, 'bootstrap', member_path)
            if order[slots[address]['transaction']] > cutoff:
                raise Paper01Rejection('protocol_enrollment', 'BOOTSTRAP_BY_ENROLLMENT_CUTOFF', member_path, 'bootstrap address after t_E')
            if address not in slots or order[slots[address]['transaction']] > t0:
                raise Paper01Rejection('protocol_enrollment', 'BOOTSTRAP_ADDRESS_AFTER_T0', member_path, 'bootstrap address after t0')
    for ri, record in enumerate(receipts):
        receipt_path = pointer('/cohort/enrollment_manifest/receipts', ri)
        actor, address = (record['actor'], record['address'])
        member(actor, address, 'receipt', pointer(receipt_path, 'address'))
        if record['committed'] is not True or record['unconditional'] is not True:
            raise Paper01Rejection('protocol_enrollment', 'RECEIPT_COMMITMENT', receipt_path, 'receipt must be committed in advance and unconditional')
        if address_truth[address].get('precommitted', True) is not True:
            raise Paper01Rejection('protocol_enrollment', 'RECEIPT_PRECOMMITTED_FLAG_CONTRADICTS_MANIFEST', pointer(receipt_path, 'address'), 'receipt precommitted flag contradicts manifest')
        if sum((out.address == address for out in points.values())) != 1:
            raise Paper01Rejection('protocol_enrollment', 'REUSED_RECEIPT_ADDRESS_IN_CONFIRMED_HISTORY', pointer(receipt_path, 'address'), 'reused receipt address in confirmed history')
        slot = record['scheduled_slot']
        if not isinstance(slot, dict) or set(slot) != {'block_height', 'in_block_position', 'transaction', 'vout'} or any((type(slot[k]) is not int for k in ('block_height', 'in_block_position', 'vout'))) or (not isinstance(slot['transaction'], str)) or (slot != slots.get(address)):
            raise Paper01Rejection('protocol_enrollment', 'RECEIPT_FIRST_SLOT', pointer(receipt_path, 'scheduled_slot'), 'receipt does not occur at scheduled first-appearance slot')
        tx = transactions[slot['transaction']]
        if order[tx.id] > cutoff:
            raise Paper01Rejection('protocol_enrollment', 'RECEIPT_AFTER_T_E', pointer(receipt_path, 'scheduled_slot'), 'receipt after t_E')
        source = record['source_outpoint']
        if not isinstance(source, dict) or set(source) != {'transaction', 'vout'} or (not isinstance(source['transaction'], str)) or (type(source['vout']) is not int) or ((source['transaction'], source['vout']) not in points):
            raise Paper01Rejection('protocol_enrollment', 'INVALID_DECLARED_RECEIPT_SOURCE_OUTPOINT', pointer(receipt_path, 'source_outpoint'), 'invalid declared receipt source outpoint')
        point = (source['transaction'], source['vout'])
        if tx.coinbase or len(tx.inputs) != 1:
            raise Paper01Rejection('protocol_enrollment', 'RECEIPT_MUST_SPEND_EXACTLY_ONE_INPUT', pointer(receipt_path, 'scheduled_slot'), 'receipt must spend exactly one input')
        if (tx.inputs[0].transaction, tx.inputs[0].vout) != point:
            raise Paper01Rejection('protocol_enrollment', 'RECEIPT_INPUT_DIFFERS_FROM_DEDICATED_SOURCE_OUTPOINT', pointer(receipt_path, 'source_outpoint'), 'receipt input differs from dedicated source outpoint')
        output = points[point]
        if dict(validated.owner_classes)[owners[output.address]] != 'source':
            raise Paper01Rejection('protocol_enrollment', 'RECEIPT_SOURCE_PRINCIPAL_MUST_HAVE_CLASS_SOURCE', pointer(receipt_path, 'source_outpoint'), 'receipt source principal must have class source')
        if order[source['transaction']] > t0:
            raise Paper01Rejection('protocol_enrollment', 'RECEIPT_SOURCE_OUTPOINT_CREATED_AFTER_T0', pointer(receipt_path, 'source_outpoint'), 'receipt source outpoint created after t0')
        if point in used_points or output.address in used_sources or sum((out.address == output.address for out in points.values())) != 1:
            raise Paper01Rejection('protocol_enrollment', 'REUSED_RECEIPT_SOURCE_ADDRESS_OUTPOINT', pointer(receipt_path, 'source_outpoint'), 'reused receipt source address/outpoint')
        used_sources.add(output.address)
        used_points.add(point)
        if len(tx.outputs) != 1 or tx.outputs[0].address != address or slot['vout'] != 0:
            raise Paper01Rejection('protocol_enrollment', 'RECEIPT_SINGLE_DESTINATION', pointer(receipt_path, 'scheduled_slot'), 'receipt must pay exactly one fresh cohort output with no change')
    expected = {actor: sorted(aa) for actor, aa in cohort['actors'].items()}
    if {actor: sorted(aa) for actor, aa in declared.items()} != expected:
        raise Paper01Rejection('protocol_enrollment', 'ENROLLMENT_MANIFEST_ACTOR_MISMATCH', '/cohort/enrollment_manifest', 'enrollment manifest/actor mismatch')
    return replace(validated, validation_level='protocol_enrollment')

def validate_truth(public, truth, cohort):
    validated = validate_ownership(public, truth, cohort)
    if cohort['kind'] == 'protocol_enrollment':
        return certify_protocol_enrollment(public, validated, truth['addresses'])
    return validated
