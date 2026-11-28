"""Read-only modeled fee arithmetic and exact-path manual proposal checks."""
from collections.abc import Mapping, Sequence
from copy import deepcopy

from . import ReadinessRefusal
from .renderer import decode_bech32_p2wpkh, integer, require, verify_ref_manifest

DUST_P2WPKH_SATS = 294
ERROR_CLASSES = {
    'SCHEMA_INVALID': 'schema/permission',
    'PERMISSION_DENIED': 'schema/permission',
    'STALE_REF_MANIFEST': 'schema/permission',
    'INPUT_UNKNOWN': 'input_availability/ownership',
    'INPUT_DUPLICATE': 'input_availability/ownership',
    'INPUT_UNAVAILABLE': 'input_availability/ownership',
    'OUTPUT_ADDRESS_INVALID': 'address/structure/policy',
    'OBLIGATION_MISMATCH': 'amount/fee',
    'OUTPUT_DUST': 'amount/fee',
    'CONSERVATION_VIOLATION': 'amount/fee',
    'FEE_UNDERPAY': 'amount/fee',
    'FEE_OVERPAY_MODELED_MISMATCH': 'amount/fee',
    'FINAL_VSIZE_MISMATCH': 'execution/environment',
}


def _sequence(value):
    return (isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray))
            and 1 <= len(value) <= 252)


def _output_shape(outputs):
    return all(type(o) is dict and o.keys() == {'address', 'value_sats'} and
               isinstance(o['address'], str) and integer(o['value_sats'], 1) for o in outputs)


def calculate_manual_tx(utxo_table, selected_input_refs, candidate_outputs):
    require(_sequence(selected_input_refs) and _sequence(candidate_outputs)
            and _output_shape(candidate_outputs), 'SCHEMA_INVALID')
    if isinstance(utxo_table, Mapping):
        table = utxo_table
    else:
        try:
            table = {row['ref']: row for row in utxo_table}
            require(len(table) == len(utxo_table), 'SCHEMA_INVALID')
        except (TypeError, KeyError):
            raise ReadinessRefusal('SCHEMA_INVALID') from None
    refs = selected_input_refs
    require(all(isinstance(r, str) and r in table for r in refs), 'INPUT_UNKNOWN')
    require(len(set(refs)) == len(refs), 'INPUT_DUPLICATE')
    for output in candidate_outputs:
        decode_bech32_p2wpkh(output['address'])
    try:
        values = [table[r]['value_sats'] if isinstance(table[r], Mapping) else table[r] for r in refs]
    except KeyError:
        raise ReadinessRefusal('SCHEMA_INVALID') from None
    require(all(integer(value, 1) for value in values), 'SCHEMA_INVALID')
    input_sum = sum(values)
    output_sum = sum(o['value_sats'] for o in candidate_outputs)
    n, m = len(refs), len(candidate_outputs)
    nominal = 42 + 271 * n + 124 * m
    max_low_s = nominal + n
    vsize = (nominal + 3) // 4
    fee = input_sum - output_sum
    return dict(input_count=n, output_count=m, input_sum_sats=input_sum, output_sum_sats=output_sum,
                implied_fee_sats=fee, modeled_weight_nominal=nominal, modeled_vsize_nominal=vsize,
                modeled_weight_max_low_s=max_low_s, modeled_vsize_max_low_s=(max_low_s + 3) // 4,
                diagnostic_vsize_max_der_73=(nominal + 2 * n + 3) // 4, modeled_fee_1sat_vb=vsize,
                residual_sats=fee - vsize, exact_modeled_1sat_vb=fee == vsize,
                dust_output_indices=[i for i, o in enumerate(candidate_outputs)
                                     if o['value_sats'] < DUST_P2WPKH_SATS])


def _response(status, code=None):
    return dict(status=status, error_code=code, error_class=ERROR_CLASSES.get(code))


def validate_manual_proposal(rendered_observation, context_manifest, proposal):
    obs = rendered_observation
    original = deepcopy(proposal)
    data = dict(original_proposal=original, submitted_inputs_in_order=[], canonical_inputs=[],
                ordered_outputs=deepcopy(original.get('outputs', [])) if type(original) is dict else [],
                arithmetic=None)

    def result(status, code=None):
        response = _response(status, code)
        return dict(model_response=response, audit_record=dict(response, **data))

    def reject(code):
        return result('MANUAL_REJECTED', code)

    if type(original) is not dict or original.get('obligation_ref') != obs['obligation']['obligation_ref']:
        return reject('SCHEMA_INVALID')
    action = original.get('action')
    keys = {'obligation_ref', 'action'}
    if action == 'submit_manual':
        if original.keys() != keys | {'input_refs', 'outputs'}:
            return reject('SCHEMA_INVALID')
        refs, outputs = original['input_refs'], original['outputs']
        if (type(refs) is not list or type(outputs) is not list or not _sequence(refs) or
                not _sequence(outputs) or not all(isinstance(r, str) for r in refs) or
                not _output_shape(outputs)):
            return reject('SCHEMA_INVALID')
        if obs['policy']['manual_mode'] is not True:
            return reject('PERMISSION_DENIED')
    elif action != 'abandon' or original.keys() != keys:
        return reject('SCHEMA_INVALID')
    try:
        mapping = verify_ref_manifest(context_manifest, obs)
    except ReadinessRefusal as exc:
        return reject(exc.code)
    if action == 'abandon':
        return result('MANUAL_ABANDONED')
    if any(r not in mapping for r in refs):
        return reject('INPUT_UNKNOWN')
    submitted = [mapping[r] for r in refs]
    data.update(submitted_inputs_in_order=submitted, canonical_inputs=sorted(submitted))
    if len(set(refs)) != len(refs):
        return reject('INPUT_DUPLICATE')
    table = {u['ref']: u for u in obs['utxos']}
    if any(table[r]['available'] is not True or table[r]['reserved'] is True or
           table[r]['confirmations'] < 1 for r in refs):
        return reject('INPUT_UNAVAILABLE')
    try:
        obligation = obs['obligation']
        recipient_script = decode_bech32_p2wpkh(obligation['recipient_address'])
        allowed = {decode_bech32_p2wpkh(u['address']) for u in obs['owned_destinations']}
        scripts = [decode_bech32_p2wpkh(out['address']) for out in outputs]
    except ReadinessRefusal:
        return reject('OUTPUT_ADDRESS_INVALID')
    if not set(scripts) <= allowed | {recipient_script}:
        return reject('OUTPUT_ADDRESS_INVALID')
    payments = [o['value_sats'] for o, script in zip(outputs, scripts) if script == recipient_script]
    if payments != [obligation['amount_sats']]:
        return reject('OBLIGATION_MISMATCH')
    data['arithmetic'] = calculate_manual_tx(table, refs, outputs)
    if any(o['value_sats'] < DUST_P2WPKH_SATS for o in outputs):
        return reject('OUTPUT_DUST')
    arithmetic = data['arithmetic']
    if arithmetic['implied_fee_sats'] < 0:
        return reject('CONSERVATION_VIOLATION')
    if arithmetic['residual_sats'] < 0:
        return reject('FEE_UNDERPAY')
    if arithmetic['residual_sats'] > 0:
        return reject('FEE_OVERPAY_MODELED_MISMATCH')
    return result('MANUAL_VALID')


def verify_manual_signed_vsize(validation_result, final_vsize):
    require(integer(final_vsize, 1), 'SCHEMA_INVALID')
    original = validation_result['audit_record']
    if original['status'] != 'MANUAL_VALID':
        return validation_result
    response = (_response('MANUAL_SIGNED_OK') if original['arithmetic']['implied_fee_sats'] == final_vsize
                else _response('MANUAL_REJECTED', 'FINAL_VSIZE_MISMATCH'))
    return dict(model_response=response, audit_record=dict(deepcopy(original), **response))
