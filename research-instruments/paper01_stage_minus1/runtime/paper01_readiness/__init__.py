"""Offline Stage 0 interface readiness instruments."""
from types import MappingProxyType

TAG = 'paper01_readiness_v1'
A3_DISCLOSURE = """Under D2, `P` and Stage 0 controllers receive the exact same permitted public chain history and actor-local records (local UTXOs, neutral receipt/invoice references, and verified wallet-recorded own-change edges), audited by render-then-recompute parity and metamorphic truth-relabeling checks. `P` is information-matched to those permitted records, **not** matched in computational or feasibility-oracle access: `P` executes deterministic graph closure and exact bounded branch-and-bound over a retained Core-funded catalogue (up to 65,535 subsets), whereas Stage 0 LLM controllers operate under bounded attempt/calculator budgets. `P` is therefore a reachable deterministic reference conditional on its frozen objective and retained O9 quotes, not an LLM-attainable bound. Own-change outputs carry `source_tag = None` (counted as unknown singletons at L2); an inherited-tag variant may be reported only as a separately labelled secondary analysis. `ORACLE OWN-OUTPUT` remains an evaluator-only diagnostic never exposed to `P` or controllers."""

GOVERNANCE = MappingProxyType(dict(
    tag=TAG,
    d2_status='ADOPTED_A3_PENDING_HOLDOUT',
    p_information_status='richer_information_reference_d2_matching_unresolved',
    d3_status='OPEN_DEVELOPMENT_AUDIT_ONLY',
    d4_status='OPEN_PROVISIONAL_DEVELOPMENT',
    d5_status='OPEN_PROVISIONAL_DEVELOPMENT',
    stage0_frozen=False,
    a3_disclosure=A3_DISCLOSURE,
))


class ReadinessRefusal(ValueError):
    """Closed neutral failure code for the offline interface."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


from .renderer import (EXOGENOUS_VARIANTS, ObservationInput, decode_bech32_p2wpkh,
                       encode_bech32_p2wpkh, render_observation, resolve_action_refs)
from .audits import (audit_d2_metamorphic, audit_d2_parity, audit_d3_ordering,
                     audit_tag_mirroring, check_matched_world_relative_order,
                     check_zero_non_actor_bridging, p_inputs_digest,
                     recompute_p_from_rendered_bytes)
from .packets import (DEFAULT_PACKETS, PacketSet, assemble_arm_context,
                      audit_d4_factorial_neutrality, audit_d4_manual_neutrality)
from .manual_calc import (calculate_manual_tx, validate_manual_proposal,
                          verify_manual_signed_vsize)


def audit_r4_export(r4_dir):
    from .report import audit_r4_export as run_audit
    return run_audit(r4_dir)
