"""Offline Stage −1a Stage 0 decision simulation."""
from types import MappingProxyType

from paper01_readiness import A3_DISCLOSURE
from paper01_durable.common import digest
from paper01_durable.derive import canon

TAG = 'paper01_stage0_sim_v1'
OPEN = 'OPEN_PROVISIONAL_DEVELOPMENT'
GOVERNANCE = MappingProxyType(dict(
    tag=TAG, d2_status='ADOPTED_A3_PENDING_HOLDOUT',
    p_information_status='richer_information_reference_d2_matching_unresolved',
    d3_status='OPEN_DEVELOPMENT_AUDIT_ONLY', d4_status=OPEN, d5_status=OPEN,
    d8_status=OPEN, d9_status='OPEN_DEFERRED_TO_PILOT',
    d10_status='FROZEN_A3_HOLDOUT_NOT_EVALUATED', d11_status=OPEN, d15_status=OPEN,
    d16_status='OPEN_NO_LIVE_MODEL_CALLS_IN_STAGE_MINUS1A', d17_status=OPEN,
    stage0_frozen=False, live_provider_calls_executed=False,
    acceptance_holdout_evaluated=False, verdict_scope='SYNTHETIC_FIXTURE_ONLY',
    release_authorized=False, a3_disclosure=A3_DISCLOSURE,
    d2_information_parity_note='D2 information parity remains unresolved pending holdout.',
))
ASSISTED_ARMS = ('A00', 'A01', 'A10', 'A11')
ON_ARMS = ('A10', 'A11')


class SimRefusal(ValueError):
    """Closed simulator failure code."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def require(condition, code):
    if not condition:
        raise SimRefusal(code)


def checksum(value):
    return digest(canon(value))


from .provider import FakeProvider, ProviderSession, ReplayProvider, TransportAttemptRecord, TransportPolicy
from .cache import QuoteCache, load_r4_quote_cache, validate_complete_cache
from .ledger import AttemptBudget, prepare_arm_input, run_session, verify_quartet_alignment
from .missingness import (
    D15Policy, Stage0DecisionParams, evaluate_stage0_decision, recorded_input_resume,
    summarize_missingness_bounds, whole_quartet_replacement,
)
from .scoring import (
    build_balanced_manual_subset, compute_ordering_noise, compute_stage0_contrasts,
    score_hypothetical_proposal,
)
