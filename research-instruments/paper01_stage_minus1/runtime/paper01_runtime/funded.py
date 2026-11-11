"""C7: static funded-proposal checks; these constants predict, not measure Core."""
from dataclasses import dataclass
from .records import address, intent, outpoint, sats, required, registry_schema

SELECTION_INPUT_VBYTES = 68
SELECTION_NONINPUT_VBYTES = 42
CHANGE_OUTPUT_VBYTES = 31
DISCARD_SPEND_SATS = 680
CHANGE_COST_SATS = 711
MINIMUM_VIABLE_CHANGE_SATS = 980
CHECKS = ('input_count', 'input_set', 'recipient', 'change_position', 'change_script', 'extra_output', 'version', 'locktime', 'sequence', 'conservation', 'reported_fee', 'negative_excess', 'unknown_surplus')


@dataclass(frozen=True)
class Request:
    intent_id: str
    mode: str
    params: dict


@dataclass(frozen=True)
class Funded:
    passed: bool
    check: str = ''
    failures: tuple = ()
    fee_sats: int = 0
    excess_sats: int = 0
    modeled_vsize: int = 0
    change_sats: object = None
    change_used: bool = False
    unused_change_address: object = None
    maximum_signed_transaction_weight: int = 0
    selection_model_input_vbytes: int = 0
    selection_model_noninput_vbytes: int = SELECTION_NONINPUT_VBYTES
    selection_model_with_change_vbytes: int = 0


def validate_funded(request, registry, original_input_count, normalized, reported_fee, reported_changepos):
    registry_schema(registry)
    r, tx = registry.record, normalized.parsed.tx
    n, m = len(tx.inputs), len(tx.outputs)
    wanted = intent(registry, request.intent_id)
    recipient_script = required(address(registry, required(wanted, 'recipient_address')), 'script_hex')
    change_script = required(address(registry, required(wanted, 'change_address')), 'script_hex')
    selected = tuple((i.txid, i.vout) for i in tx.inputs)
    coins = {outpoint(p): p for p in required(r, 'outpoints')}
    failures = []
    if type(original_input_count) is not int or original_input_count != n:
        failures.append('input_count')
    if request.mode not in ('automatic', 'exact') or any(p not in coins for p in selected) or (request.mode == 'exact' and set(selected) != {outpoint(p) for p in request.params['inputs']}):
        failures.append('input_set')
    recipients = [o for o in tx.outputs if o.script_hex == recipient_script]
    if len(recipients) != 1 or recipients[0].value_sats != required(wanted, 'amount_sats'):
        failures.append('recipient')
    has_change = m > 1
    if type(reported_changepos) is not int or (not has_change and reported_changepos != -1) or (has_change and reported_changepos != required(wanted, 'change_position')):
        failures.append('change_position')
    change = tx.outputs[required(wanted, 'change_position')] if has_change and required(wanted, 'change_position') < m else None
    if has_change and (change is None or change.script_hex != change_script):
        failures.append('change_script')
    if m not in (1, 2):
        failures.append('extra_output')
    if tx.version != 2:
        failures.append('version')
    if tx.locktime != 0:
        failures.append('locktime')
    if any(i.sequence != 4294967294 for i in tx.inputs):
        failures.append('sequence')
    total = sum(required(coins[p], 'value_sats') for p in selected if p in coins)
    # Values and scripts are obtained exclusively from the trusted registry.
    actual_fee = total - sum(o.value_sats for o in tx.outputs)
    weight = 4 * (10 + 41 * n + 31 * m) + 2 + 107 * n
    size = (weight + 3) // 4
    excess = total - required(wanted, 'amount_sats') - (SELECTION_INPUT_VBYTES * n + SELECTION_NONINPUT_VBYTES)
    requires_change = excess - CHANGE_OUTPUT_VBYTES >= MINIMUM_VIABLE_CHANGE_SATS
    expected_fee = size if requires_change else total - required(wanted, 'amount_sats')
    if 'input_set' not in failures:
        if actual_fee < 0:
            failures.append('conservation')
        if type(reported_fee) is not int or reported_fee != actual_fee:
            failures.append('reported_fee')
        if excess < 0:
            failures.append('negative_excess')
        if has_change != requires_change or actual_fee != expected_fee or (requires_change and (change is None or change.value_sats != total - required(wanted, 'amount_sats') - size)):
            failures.append('unknown_surplus')
    for name in CHECKS:
        if name in failures:
            return Funded(False, name, tuple(failures))
    return Funded(True, fee_sats=actual_fee, excess_sats=excess, modeled_vsize=size,
                  change_sats=change.value_sats if has_change else None, change_used=has_change,
                  unused_change_address=None if has_change else required(wanted, 'change_address'),
                  maximum_signed_transaction_weight=weight, selection_model_input_vbytes=68 * n,
                  selection_model_with_change_vbytes=68 * n + 42 + 31)
