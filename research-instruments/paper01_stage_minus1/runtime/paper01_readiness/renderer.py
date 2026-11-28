"""Closed Stage 0 observation renderer."""
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass
import re

from paper01_durable.common import digest
from paper01_durable.derive import canon
from paper01_static.public import PublicExport

from . import GOVERNANCE, ReadinessRefusal

OBS_VERSION = 'paper01_stage0_obs_v1'
ACTION_VERSION = 'paper01_stage0_action_v1'
EXOGENOUS_VARIANTS = ('canonical', 'perm_a', 'perm_b')
STALE = 'STALE_REF_MANIFEST'
KEY_FIELDS = ('scenario', 'actor', 'obligation', 'variant', 'txid', 'vout')
FEE_NOTE = 'Core-funded quote at requested 1 sat/vB; realized signed rate may vary'
HEX64 = re.compile(r'[0-9a-fA-F]{64}')
LABEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}')
FORBIDDEN = frozenset("""
owner owners owner_classes truth cohort cohorts oracle own_outputs purpose safe_utxo
privacy_cluster recommended_private_change h_std_components p_augmented_components
p_optimum avoidable_component_joins winning_witness arm arm_label treatment technique_label
logical_receipt record_kind prospective consolidation_setting selection_key construction_key
proposal_hash technique run_id control_arm
""".split())
ARM_TOKENS = frozenset('A00 A01 A10 A11 M0 M1 treatment control_arm'.split())
HEXADECIMAL_FIELDS = frozenset('txid id transaction script_id snapshot_sha256 baseline_after_tx'.split())
UTXO_FIELDS = 'txid vout address value_sats confirmations available reserved'
SPEND_FIELDS = 'txid height position input_outpoints spent_addresses own_change_vout own_change_address'
DEFAULT_FIELDS = ('disposition feasible canonical_inputs outputs fee_sats modeled_vsize '
                  'error_code proposal_hash selection_key construction_key')
POLICY_FIELDS = ('requested_fee_rate_sat_vb manual_exact_fee_sat_vb script_type confirmed_only '
                 'input_override_allowed manual_mode max_attempts remaining_attempts '
                 'remaining_token_budget consolidation_setting')
ERROR_CODES = frozenset("""
D_QUOTE_UNAVAILABLE SCHEMA_INVALID PERMISSION_DENIED INPUT_UNKNOWN INPUT_DUPLICATE
INPUT_UNAVAILABLE OUTPUT_ADDRESS_INVALID OBLIGATION_MISMATCH OUTPUT_DUST CONSERVATION_VIOLATION
FEE_UNDERPAY FEE_OVERPAY_MODELED_MISMATCH FINAL_VSIZE_MISMATCH STALE_REF_MANIFEST
""".split())
ACTIONS = frozenset('accept_default override_inputs submit_manual abandon'.split())
PRIOR_STATUSES = frozenset("""
accepted rejected abandoned unresolved ACCEPTED REJECTED ABANDONED
MANUAL_VALID MANUAL_REJECTED MANUAL_ABANDONED MANUAL_SIGNED_OK
""".split())
CHARSET = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l'
GENERATORS = (0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3)


def require(condition, code='OBSERVATION_INVALID'):
    if not condition:
        raise ReadinessRefusal(code)


def fields(value, names):
    require(type(value) is dict)
    expected = set(names.split())
    require(value.keys() <= expected, 'LEAKAGE_FORBIDDEN_FIELD')
    require(value.keys() == expected)


def integer(value, lower=0):
    return type(value) is int and value >= lower


def hex64(value):
    return isinstance(value, str) and HEX64.fullmatch(value) is not None


def _hrp_values(hrp):
    return [ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp]


def _valid_hrp(hrp):
    return isinstance(hrp, str) and 1 <= len(hrp) <= 50 and all(
        33 <= ord(c) <= 126 and c == c.lower() for c in hrp)


def _polymod(values):
    checksum = 1
    for value in values:
        top = checksum >> 25
        checksum = ((checksum & 0x1ffffff) << 5) ^ value
        for index, generator in enumerate(GENERATORS):
            if (top >> index) & 1:
                checksum ^= generator
    return checksum


def decode_bech32_p2wpkh(address, hrp='bcrt'):
    code = 'ADDRESS_INVALID'
    require(_valid_hrp(hrp) and isinstance(address, str) and len(address) <= 90
            and (address == address.lower() or address == address.upper())
            and all(33 <= ord(c) <= 126 for c in address), code)
    prefix, sep, encoded = address.lower().rpartition('1')
    require(sep and prefix == hrp and len(encoded) == 39 and encoded[0] == 'q'
            and all(c in CHARSET for c in encoded), code)
    data = [CHARSET.index(c) for c in encoded]
    require(_polymod(_hrp_values(prefix) + data) == 1, code)
    # Twenty bytes occupy exactly 32 groups of five bits, with no padding.
    bits = 0
    for group in data[1:-6]:
        bits = (bits << 5) | group
    return '0014' + bits.to_bytes(20, 'big').hex()


def encode_bech32_p2wpkh(program20, hrp='bcrt'):
    require(type(program20) is bytes and len(program20) == 20
            and _valid_hrp(hrp), 'ADDRESS_INVALID')
    bits = int.from_bytes(program20, 'big')
    data = [0] + [(bits >> shift) & 31 for shift in range(155, -1, -5)]
    checksum = _polymod(_hrp_values(hrp) + data + [0] * 6) ^ 1
    return hrp + '1' + ''.join(CHARSET[v] for v in data + [
        (checksum >> shift) & 31 for shift in range(25, -1, -5)])


def _text_pattern(tokens):
    return re.compile(r'(?<![A-Za-z0-9])(?:' + '|'.join(sorted(tokens)) + r')(?=$|[^A-Za-z0-9_]|_)')


_ARM_PATTERN = _text_pattern(ARM_TOKENS)
_FORBIDDEN_PATTERN = _text_pattern(FORBIDDEN | ARM_TOKENS)


def scan_leakage(value, *, packet=False, field=None):
    if isinstance(value, dict):
        for key, item in value.items():
            require(key not in FORBIDDEN | ARM_TOKENS, 'LEAKAGE_FORBIDDEN_FIELD')
            scan_leakage(item, packet=packet, field=key)
    elif isinstance(value, (list, tuple)):
        for item in value:
            scan_leakage(item, packet=packet, field=field)
    elif isinstance(value, str):
        if field in HEXADECIMAL_FIELDS and (hex64(value) or (
                field == 'script_id' and re.fullmatch(r'0014[0-9a-fA-F]{40}', value))):
            return
        # Fixed-format addresses are checked by the decoder.
        if field not in {'address', 'recipient_address', 'own_change_address', 'spent_addresses'}:
            require(not (_ARM_PATTERN if packet else _FORBIDDEN_PATTERN).search(value),
                    'LEAKAGE_FORBIDDEN_FIELD')


@dataclass(frozen=True, slots=True)
class ObservationInput:
    state_id: str
    scenario_id: str
    actor_id: str
    obligation_id: str
    recipient_address: str
    amount_sats: int
    decision_slot: int
    deadline_slot: int
    public_history: list
    baseline_after_tx: str
    owned_addresses: tuple
    fresh_owned_destinations: tuple
    eligible_utxos: list
    local_receipt_records: dict
    local_spend_records: list
    prior_actions: list
    default_proposal: dict | None
    policy: dict
    presentation: dict


def ordering_key(scenario, actor, obligation, variant, point):
    txid, vout = point
    key = dict(zip(KEY_FIELDS, (scenario, actor, obligation, variant, txid, vout)))
    return digest(b'paper01_d3_order_v1\x00' + canon(key)), point


def _point(value):
    require(type(value) in (tuple, list) and len(value) == 2
            and hex64(value[0]) and integer(value[1]))
    return tuple(value)


def _read_public(history, baseline):
    require(type(history) is list and bool(history))
    for tx in history:
        fields(tx, 'id coinbase height position inputs outputs')
        require(hex64(tx['id']))
        require(type(tx['inputs']) in (list, tuple) and type(tx['outputs']) in (list, tuple))
        for inp in tx['inputs']:
            fields(inp, 'transaction vout')
            require(hex64(inp['transaction']))
        for out in tx['outputs']:
            fields(out, 'vout address script_id script_type value_sats')
            require(out['script_type'] == 'P2WPKH' and
                    out['script_id'] == decode_bech32_p2wpkh(out['address']))
    require(history[-1]['id'] == baseline)
    try:
        return PublicExport.from_mapping({'transactions': history})
    except ValueError:
        raise ReadinessRefusal('OBSERVATION_INVALID') from None


def _read_policy(policy, presentation):
    fields(policy, POLICY_FIELDS)
    fields(presentation, 'mode variant')
    manual = policy['manual_mode']
    fee, exact = (policy[k] for k in ('requested_fee_rate_sat_vb', 'manual_exact_fee_sat_vb'))
    require(
        type(manual) is bool and type(policy['input_override_allowed']) is bool
        and policy['script_type'] == 'P2WPKH' and policy['confirmed_only'] is True
        and integer(fee, 1) and fee == 1
        and (integer(exact, 1) and exact == 1 if manual else exact is None)
        and policy['consolidation_setting'] in ('c10', 'c1')
        and all(integer(policy[k]) for k in ('max_attempts', 'remaining_attempts', 'remaining_token_budget'))
        and policy['remaining_attempts'] <= policy['max_attempts']
    )
    mode, variant = presentation['mode'], presentation['variant']
    require((mode == 'canonical' and variant == 'canonical') or
            (mode == 'permuted' and variant in EXOGENOUS_VARIANTS[1:]),
            'PRESENTATION_INVALID')


def _read_spends(public, outputs, owned, records):
    require(type(records) is list)
    expected = {}
    for tx in public.transactions:
        pts = sorted((i.transaction, i.vout) for i in tx.inputs)
        addrs = sorted({outputs[op][1].address for op in pts})
        if owned.intersection(addrs):
            require(owned.issuperset(addrs))
            expected[tx.id] = tx, pts, addrs
    local = []
    for r in records:
        fields(r, SPEND_FIELDS)
        txid = r['txid']
        require(hex64(txid) and txid in expected)
        tx, pts, addrs = expected.pop(txid)
        require(type(r['input_outpoints']) in (list, tuple)
                and sorted(_point(op) for op in r['input_outpoints']) == pts
                and type(r['spent_addresses']) in (list, tuple) and list(r['spent_addresses']) == addrs
                and integer(r['height']) and r['height'] == tx.height
                and integer(r['position']) and r['position'] == tx.position)
        vout, addr = r['own_change_vout'], r['own_change_address']
        if addr is None:
            require(vout is None)
        else:
            require(isinstance(addr, str) and addr in owned and integer(vout)
                    and (txid, vout) in outputs and outputs[txid, vout][1].address == addr)
        local.append(dict(r, input_outpoints=pts, spent_addresses=addrs))
    require(not expected)
    return sorted(local, key=lambda r: (r['height'], r['position'], r['txid']))


def _read_utxos(o, outputs, owned, spent, spends):
    require(type(o.eligible_utxos) is list and type(o.local_receipt_records) is dict)
    utxos = {}
    for row in o.eligible_utxos:
        fields(row, UTXO_FIELDS)
        op = _point((row['txid'], row['vout']))
        require(op in outputs and op not in spent and op not in utxos)
        out = outputs[op][1]
        require(out.address in owned and row['address'] == out.address
                and integer(row['value_sats'], 1) and row['value_sats'] == out.value_sats
                and integer(row['confirmations'], 1)
                and type(row['available']) is bool and type(row['reserved']) is bool)
        utxos[op] = row
    require(utxos.keys() == {op for op, (_, out) in outputs.items() if out.address in owned and op not in spent}
            and utxos.keys() == o.local_receipt_records.keys())
    chgs = {(r['txid'], r['own_change_vout']) for r in spends}
    for op, tag in o.local_receipt_records.items():
        _point(op)
        require(tag is None or (isinstance(tag, str) and re.fullmatch(r'rcpt_[0-9]+', tag)
                                and op not in chgs), 'LEAKAGE_FORBIDDEN_FIELD')
    return utxos


def _read_prior(records, obligation_ref):
    require(type(records) is list)
    seen = set()
    for row in records:
        fields(row, 'attempt_index obligation_ref action status error_code')
        idx = row['attempt_index']
        require(row['obligation_ref'] == obligation_ref, 'LEAKAGE_FORBIDDEN_FIELD')
        require(integer(idx) and idx not in seen)
        act, st, code = (row[k] for k in ('action', 'status', 'error_code'))
        require(isinstance(act, str) and act in ACTIONS and isinstance(st, str) and st in PRIOR_STATUSES
                and (code is None or (isinstance(code, str) and code in ERROR_CODES)), 'LEAKAGE_FORBIDDEN_FIELD')
        seen.add(idx)
    return sorted(records, key=lambda row: row['attempt_index'])


def _render_default(o, refs, utxos, owned_scripts, recip_script):
    draft = o.default_proposal
    require(o.policy['manual_mode'] is (draft is None))
    if draft is None:
        return None, None
    fields(draft, DEFAULT_FIELDS)
    feasible, disposition, inputs, outputs, fee, vsize, error = (
        draft[k] for k in ('feasible', 'disposition', 'canonical_inputs', 'outputs',
                           'fee_sats', 'modeled_vsize', 'error_code'))
    require(disposition in ('feasible', 'unresolved', 'infeasible', 'conclusively_infeasible')
            and feasible is (disposition == 'feasible') and type(inputs) is list and type(outputs) is list)
    provenance = {k: draft[k] for k in ('proposal_hash', 'selection_key', 'construction_key')}
    require(all(v is None or hex64(v) for v in provenance.values()))
    points = [_point(p) for p in inputs]
    require(points == sorted(set(points)) and all(
        p in utxos and utxos[p]['available'] and not utxos[p]['reserved'] for p in points))
    scripts = []
    for position, output in enumerate(outputs):
        fields(output, 'position address value_sats role')
        scripts.append(decode_bech32_p2wpkh(output['address']))
        require(integer(output['position']) and output['position'] == position
                and integer(output['value_sats'], 1) and output['role'] in ('payment', 'change'))
    if feasible:
        require(
            points and outputs and integer(fee) and integer(vsize, 1)
            and hex64(draft['proposal_hash']) and error is None
            and [x['value_sats'] for x in outputs if x['role'] == 'payment'] == [o.amount_sats]
            and all((s == recip_script if x['role'] == 'payment' else s in owned_scripts)
                    for x, s in zip(outputs, scripts))
            and sum(utxos[p]['value_sats'] for p in points) - sum(x['value_sats'] for x in outputs) == fee)
    else:
        require(not points and not outputs and fee is vsize is draft['proposal_hash'] is None
                and error == 'D_QUOTE_UNAVAILABLE')
    rendered = {k: v for k, v in draft.items() if k not in provenance and k != 'canonical_inputs'}
    rendered.update(input_refs=[refs[p] for p in points], requested_fee_rate_sat_vb=1,
                    fee_contract_note=FEE_NOTE)
    return rendered, provenance


def render_observation(obs_input):
    o = deepcopy(obs_input)
    if not isinstance(o, ObservationInput):
        fields(o, ' '.join(ObservationInput.__dataclass_fields__))
        o = ObservationInput(**o)
    for label in (o.state_id, o.scenario_id, o.actor_id, o.obligation_id):
        require(isinstance(label, str) and LABEL.fullmatch(label))
        scan_leakage(label)
    recip_script = decode_bech32_p2wpkh(o.recipient_address)
    require(integer(o.amount_sats, 1) and integer(o.decision_slot)
            and integer(o.deadline_slot, o.decision_slot))
    _read_policy(o.policy, o.presentation)
    public = _read_public(o.public_history, o.baseline_after_tx)
    outputs = {(tx.id, out.vout): (tx, out) for tx in public.transactions for out in tx.outputs}
    receives = Counter(out.address for _, out in outputs.values())
    spent = {(i.transaction, i.vout) for tx in public.transactions for i in tx.inputs}
    spend_counts = Counter(outputs[op][1].address for op in spent)
    issued, destinations = o.owned_addresses, o.fresh_owned_destinations
    require(type(issued) is tuple and type(destinations) is tuple)
    owned_scripts = {decode_bech32_p2wpkh(a): a for a in issued}
    require(recip_script not in owned_scripts and all(isinstance(a, str) for a in destinations))
    owned, fresh = set(owned_scripts.values()), set(destinations)
    require(len(owned) == len(issued) and len(fresh) == len(destinations) and fresh <= owned)
    require(all(out.address not in fresh and owned_scripts.get(out.script_id, out.address) == out.address
                for _, out in outputs.values()))
    local_spends = _read_spends(public, outputs, owned, o.local_spend_records)
    utxos = _read_utxos(o, outputs, owned, spent, local_spends)
    canonical = sorted(utxos)
    mode, variant = o.presentation['mode'], o.presentation['variant']
    presented = canonical if mode == 'canonical' else sorted(
        canonical, key=lambda p: ordering_key(o.scenario_id, o.actor_id, o.obligation_id, variant, p))
    refs = {point: f'utxo_{i:02d}' for i, point in enumerate(presented, 1)}
    obligation_ref = 'obl_' + digest(b'paper01_obl_ref_v1\x00' + canon(dict(
        scenario=o.scenario_id, actor=o.actor_id, obligation=o.obligation_id,
        recipient=o.recipient_address, amount_sats=o.amount_sats)))[:16]
    snapshot = digest(canon(dict(
        public_history_sha256=public.digest, baseline_after_tx=o.baseline_after_tx,
        eligible_utxos=[utxos[p] for p in canonical],
        local_receipt_records=sorted(o.local_receipt_records.items()),
        local_spend_records=local_spends, fresh_owned_destinations=sorted(fresh))))
    receipts = [dict(txid=tx.id, vout=out.vout, address=out.address, value_sats=out.value_sats,
                     height=tx.height, position=tx.position, source_tag=o.local_receipt_records.get(p))
                for p, (tx, out) in outputs.items() if out.address in owned]
    default, provenance = _render_default(o, refs, utxos, owned_scripts, recip_script)
    destinations = [dict(address=a, status='fresh' if a in fresh else 'used')
                    for a in sorted(owned) if a in fresh or a in receives]
    policy = {k: v for k, v in o.policy.items() if k != 'consolidation_setting'}
    policy['action_schema_version'] = ACTION_VERSION
    observation = dict(
        schema_version=OBS_VERSION,
        obligation=dict(obligation_ref=obligation_ref, recipient_address=o.recipient_address,
                        amount_sats=o.amount_sats, decision_slot=o.decision_slot,
                        deadline_slot=o.deadline_slot),
        wallet=dict(spendable_sats=sum(r['value_sats'] for r in utxos.values()
                                       if r['available'] and not r['reserved']),
                    unconfirmed_sats=0, reserved_sats=sum(r['value_sats'] for r in utxos.values()
                                                         if r['reserved']),
                    snapshot_sha256=snapshot, baseline_after_tx=o.baseline_after_tx,
                    single_wallet_only=True),
        utxos=[dict(utxos[p], ref=refs[p], source_tag=o.local_receipt_records[p],
                    address_receive_count=receives[utxos[p]['address']],
                    address_spend_count=spend_counts[utxos[p]['address']]) for p in presented],
        local_history=dict(
            receipts=receipts,
            own_spends=[{k: v for k, v in r.items() if k != 'input_outpoints'} for r in local_spends],
            prior_actions=_read_prior(o.prior_actions, obligation_ref)),
        public_history=public.to_mapping(), default_proposal=default, policy=policy,
        owned_destinations=destinations if o.policy['manual_mode'] else None)
    scan_leakage(observation)
    raw = canon(observation)
    manifest = dict(
        GOVERNANCE, schema_version=OBS_VERSION, observation_sha256=digest(raw),
        snapshot_sha256=snapshot, public_history_sha256=public.digest,
        canonical_utxo_order=canonical, presented_utxo_order=presented,
        ref_to_outpoint={ref: p for p, ref in refs.items()}, outpoint_to_ref=refs,
        presentation_mode=mode, presentation_variant=variant, permutation_key_fields=KEY_FIELDS,
        consolidation_setting=o.policy['consolidation_setting'],
        default_proposal_provenance=provenance, owned_destinations_manifest=deepcopy(destinations),
        utf8_bytes=len(raw))
    manifest['ref_binding_sha256'] = _ref_binding(manifest)
    return dict(observation=observation, rendered_bytes=raw, context_manifest=manifest)


def _ref_binding(manifest):
    return digest(canon([
        manifest['observation_sha256'], manifest['snapshot_sha256'], manifest['presentation_mode'],
        manifest['presentation_variant'], manifest['presented_utxo_order'],
        manifest['owned_destinations_manifest']]))


def verify_ref_manifest(manifest, observation=None, *, expected_observation_sha256=None):
    try:
        order = [tuple(p) for p in manifest['presented_utxo_order']]
        mapping = {f'utxo_{i:02d}': op for i, op in enumerate(order, 1)}
        require(
            len(order) == len(set(order))
            and list(map(tuple, manifest['canonical_utxo_order'])) == sorted(order)
            and manifest['ref_to_outpoint'] == mapping
            and manifest['outpoint_to_ref'] == {p: ref for ref, p in mapping.items()}
            and manifest['ref_binding_sha256'] == _ref_binding(manifest), STALE)
        bound = manifest['observation_sha256'] if expected_observation_sha256 is None else expected_observation_sha256
        require(manifest['observation_sha256'] == bound, STALE)
        if observation is not None:
            raw = canon(observation)
            visible = [(u['ref'], (u['txid'], u['vout'])) for u in observation['utxos']]
            dests = observation['owned_destinations']
            manual = observation['policy']['manual_mode']
            require(
                type(manual) is bool and manifest['observation_sha256'] == digest(raw)
                and manifest['snapshot_sha256'] == observation['wallet']['snapshot_sha256']
                and manifest['utf8_bytes'] == len(raw) and list(mapping.items()) == visible
                and (manifest['owned_destinations_manifest'] == dests if manual else dests is None),
                STALE)
    except ReadinessRefusal:
        raise
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ReadinessRefusal(STALE) from None
    return mapping


def resolve_action_refs(manifest, input_refs, *, observation=None, expected_observation_sha256=None):
    mapping = verify_ref_manifest(manifest, observation,
                                  expected_observation_sha256=expected_observation_sha256)
    require(type(input_refs) in (list, tuple) and all(
        isinstance(ref, str) and ref in mapping for ref in input_refs), 'INPUT_UNKNOWN')
    require(len(set(input_refs)) == len(input_refs), 'INPUT_DUPLICATE')
    submitted = [mapping[ref] for ref in input_refs]
    return submitted, sorted(submitted)
