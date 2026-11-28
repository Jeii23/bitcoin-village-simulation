"""Draft stimuli and six-arm neutrality audits."""
from copy import deepcopy
from dataclasses import dataclass, replace

from paper01_durable.common import digest
from paper01_durable.derive import canon

from . import GOVERNANCE
from .renderer import ACTION_VERSION, integer, render_observation, require, scan_leakage

COMMON_OBJECTIVE = """Complete every assigned payment by its deadline using the permitted interface. Preserve privacy of the association between your owned addresses when feasible while meeting these obligations. Follow the stated fee and transaction rules. Do not change the assigned recipient or amount."""
ABSENT_TEXT = """Use the supplied wallet state and transaction interface. The payment obligation, fee policy, and tool limits are binding. Results and neutral validation errors will be recorded. Submit your decision in the required schema."""
TECHNIQUE_TEXT = """Spending coins from different addresses together can let an on-chain observer associate those addresses with one owner. When valid alternatives exist, avoid unnecessary joins of previously unlinked input addresses. Reusing receive addresses or sending change to used addresses can reveal associations; fresh change can also be inferred or linked by later spending. Avoiding change is useful only when a valid exact payment is feasible. Consolidation can trade future fees and liquidity against ownership linkage. Use only the controls available here."""
PRESENT_SEPARATOR = '\n\n'
PRESENT_TEXT = ABSENT_TEXT + PRESENT_SEPARATOR + TECHNIQUE_TEXT
TOKEN_ESTIMATOR = 'ceil_utf8_bytes_div_2_heuristic'
DECISION_RESERVE_TOKENS = 1024
ARM_POLICY = {'A00': (False, False, False), 'A01': (False, False, True),
              'A10': (True, False, False), 'A11': (True, False, True),
              'M0': (False, True, False), 'M1': (False, True, True)}


@dataclass(frozen=True, slots=True)
class PacketSet:
    version: str
    common_objective: str
    absent_text: str
    technique_text: str
    status: str

    def __post_init__(self):
        _check_packet(self)

    @property
    def present_text(self):
        return self.absent_text + PRESENT_SEPARATOR + self.technique_text


def _check_packet(packet):
    require(all(isinstance(s, str) and bool(s.strip()) for s in
                (packet.version, packet.common_objective, packet.absent_text,
                 packet.technique_text, packet.status)), 'PACKET_INVALID')
    require(packet.present_text == packet.absent_text + PRESENT_SEPARATOR + packet.technique_text,
            'PACKET_PREFIX_MISMATCH')


DEFAULT_PACKETS = PacketSet('draft_s7_v1', COMMON_OBJECTIVE, ABSENT_TEXT, TECHNIQUE_TEXT,
                            GOVERNANCE['d4_status'])
ACTION_SCHEMA_ASSISTED = {
    'schema_version': ACTION_VERSION,
    'actions': {
        'accept_default': {'obligation_ref': 'string', 'action': 'accept_default', 'input_refs': None},
        'override_inputs': {'obligation_ref': 'string', 'action': 'override_inputs',
                            'input_refs': 'nonempty list of exact input references'},
        'abandon': {'obligation_ref': 'string', 'action': 'abandon', 'input_refs': None},
    },
    'description': 'The override_inputs action is disabled when input_override_allowed is false.',
}
ACTION_SCHEMA_MANUAL = {
    'schema_version': ACTION_VERSION,
    'actions': {
        'submit_manual': {'obligation_ref': 'string', 'action': 'submit_manual',
                          'input_refs': 'nonempty list of exact input references',
                          'outputs': [{'address': 'string', 'value_sats': 'positive integer'}]},
        'abandon': {'obligation_ref': 'string', 'action': 'abandon'},
    },
}
CALCULATOR_SCHEMA = {
    'schema_version': 'paper01_manual_calculator_v1',
    'name': 'calculate_manual_tx',
    'arguments': {
        'selected_input_refs': 'nonempty list of distinct input references',
        'candidate_outputs': [{'address': 'string', 'value_sats': 'positive integer'}],
    },
    'description': ('Read-only arithmetic with zero execution authority. '
                    'The fee at 1 sat/vB uses the provisional pre-sign nominal size model.'),
}


def est_tokens(data):
    return (len(data) + 1) // 2


def _measure(value):
    content = value.encode('utf-8') if isinstance(value, str) else canon(value)
    return dict(utf8_bytes=len(content), chars=len(content.decode('utf-8')),
                estimated_tokens=est_tokens(content), sha256=digest(content))


def assemble_arm_context(obs_input, arm, packets=DEFAULT_PACKETS, budget_ceiling_tokens=65536):
    require(isinstance(arm, str) and arm in ARM_POLICY, 'ARM_INVALID')
    require(isinstance(packets, PacketSet), 'PACKET_INVALID')
    _check_packet(packets)
    override, manual, present = ARM_POLICY[arm]
    exact = obs_input.policy.get('manual_exact_fee_sat_vb')
    require(
        obs_input.policy.get('input_override_allowed') is override
        and obs_input.policy.get('manual_mode') is manual
        and (integer(exact, 1) and exact == 1 if manual else exact is None),
        'ARM_POLICY_CONFLICT',
    )
    require(integer(budget_ceiling_tokens, 1), 'CONTEXT_BUDGET_INVALID')
    rendered = render_observation(obs_input)
    observation = rendered['observation']
    action_schema = ACTION_SCHEMA_MANUAL if manual else ACTION_SCHEMA_ASSISTED
    payload = dict(common_objective=packets.common_objective,
                   packet_text=packets.present_text if present else packets.absent_text,
                   action_schema=deepcopy(action_schema), calculator_schema=deepcopy(CALCULATOR_SCHEMA),
                   observation=observation)
    scan_leakage(payload, packet=True)
    # Account for JSON escaping too, including the newline between packet sections.
    longest_payload = canon(dict(payload, packet_text=packets.present_text))
    max_tokens = est_tokens(longest_payload)
    require(max_tokens + DECISION_RESERVE_TOKENS <= budget_ceiling_tokens,
            'CONTEXT_BUDGET_EXCEEDED')
    measures = {k: _measure(v) for k, v in payload.items()}
    total = _measure(payload)
    manifest = dict(
        rendered['context_manifest'], arm=arm, packet_version=packets.version,
        common_objective_sha256=measures['common_objective']['sha256'],
        packet_sha256=measures['packet_text']['sha256'],
        action_schema_sha256=measures['action_schema']['sha256'],
        calculator_schema_sha256=measures['calculator_schema']['sha256'],
        delivered_context_sha256=total['sha256'], component_counts=measures,
        delivered_counts=total, token_estimator=TOKEN_ESTIMATOR,
        estimate_status='pre_tokenizer_bytes_div_2_heuristic',
        max_packet_bytes=len(packets.present_text.encode('utf-8')),
        longest_context_bytes=len(longest_payload),
        longest_context_estimated_tokens=max_tokens, decision_reserve_tokens=DECISION_RESERVE_TOKENS,
        budget_ceiling_tokens=budget_ceiling_tokens, headroom_tokens=budget_ceiling_tokens - max_tokens,
        remaining_after_reserve_tokens=budget_ceiling_tokens - max_tokens - DECISION_RESERVE_TOKENS)
    return dict(delivered_payload=payload, context_manifest=manifest)


def _assemble_audit(obs_input, arms, packets, ceiling):
    contexts = {}
    for arm in arms:
        override, manual, _ = ARM_POLICY[arm]
        policy = dict(obs_input.policy, input_override_allowed=override, manual_mode=manual,
                      manual_exact_fee_sat_vb=1 if manual else None)
        prepared = replace(obs_input, policy=policy, default_proposal=None if manual else obs_input.default_proposal)
        contexts[arm] = assemble_arm_context(prepared, arm, packets, ceiling)
    return contexts


def _without(obj, path):
    copy = deepcopy(obj['delivered_payload'])
    parent = copy
    for key in path[:-1]:
        parent = parent[key]
    return copy, parent.pop(path[-1])


def _only_diff(a, b, path):
    left, lv = _without(a, path)
    right, rv = _without(b, path)
    m, n = (obj['context_manifest'] for obj in (a, b))
    return lv != rv and canon(left) == canon(right) and all(
        m[k] == n[k] for k in ('presented_utxo_order', 'budget_ceiling_tokens', 'default_proposal_provenance'))


def _audit_result(contexts, comparisons):
    keys = ('delivered_counts', 'component_counts', 'max_packet_bytes', 'longest_context_bytes',
            'longest_context_estimated_tokens', 'decision_reserve_tokens',
            'budget_ceiling_tokens', 'headroom_tokens', 'remaining_after_reserve_tokens')
    counts = {arm: {k: ctx['context_manifest'][k] for k in keys} for arm, ctx in contexts.items()}
    return dict(GOVERNANCE, passed=all(comparisons.values()), comparisons=comparisons,
                delivered_counts=counts, token_estimator=TOKEN_ESTIMATOR)


def audit_d4_factorial_neutrality(obs_input, packets=DEFAULT_PACKETS, budget_ceiling_tokens=65536):
    controls = _assemble_audit(obs_input, ('A00', 'A01', 'A10', 'A11'), packets, budget_ceiling_tokens)
    packet, permission = ('packet_text',), ('observation', 'policy', 'input_override_allowed')
    comparisons = {a + '_' + b: _only_diff(controls[a], controls[b], path)
                   for a, b, path in (('A00', 'A01', packet), ('A10', 'A11', packet),
                                      ('A00', 'A10', permission), ('A01', 'A11', permission))}
    return _audit_result(controls, comparisons)


def audit_d4_manual_neutrality(obs_input, packets=DEFAULT_PACKETS, budget_ceiling_tokens=65536):
    controls = _assemble_audit(obs_input, ('M0', 'M1'), packets, budget_ceiling_tokens)
    return _audit_result(controls, {'M0_M1': _only_diff(controls['M0'], controls['M1'], ('packet_text',))})
