"""Offline Stage 0 specification and scoped evaluation."""
from collections.abc import Mapping
from fractions import Fraction
from types import MappingProxyType

from paper01_durable.common import digest
from paper01_durable.derive import canon as _canon
from paper01_stage0_sim import A3_DISCLOSURE

TAG = 'paper01_stage0_bank_v1'
FRAME_R7 = TAG.encode() + b'\x00'
GOVERNANCE = MappingProxyType(dict(
    tag=TAG, bank_status='prospective_spec_registered_not_executed',
    d2_status='ADOPTED_A3_PENDING_HOLDOUT',
    p_information_status='richer_information_reference_d2_matching_unresolved',
    d10_status='FROZEN_A3_HOLDOUT_NOT_EVALUATED',
    live_core_executed=False, acceptance_holdout_evaluated=False,
    stage0_frozen=False, release_authorized=False, a3_disclosure=A3_DISCLOSURE,
))


class Stage0BankRefusal(ValueError):
    def __init__(self, code, detail=None):
        self.code = code
        super().__init__(code if detail is None else f'{code}: {detail}')


def require(cond, code, detail=None):
    if not cond:
        raise Stage0BankRefusal(code, detail)


def json_exact(obj):
    if isinstance(obj, Mapping):
        return {key: json_exact(value) for key, value in obj.items()}
    if isinstance(obj, (tuple, list)):
        return [json_exact(value) for value in obj]
    if isinstance(obj, Fraction):
        return str(obj)
    return obj


def canon(obj):
    return _canon(json_exact(obj))


def checksum(obj):
    return digest(canon(obj))

from .strata import (
    A3_VERBATIM_STRATA, A3_CONTROL_STRATA, A3_NON_CONTROL_STRATA, A3_STRATUM_TARGETS,
    R6_TO_A3_CROSSWALK, build_a3_manual_subset,
)
from .recipes import (
    OwnChangeHop, Stage0Recipe, STAGE0_BANK_SPEC, predict_prep_signings,
    register_prospective_bank, validate_recipe_registry,
)
from .preflight import AnalyticalP2WPKHFunder, materialize_recipe_offline, run_offline_preflight
from .d10_evaluator import evaluate_d10_acceptance
from .hardened_gates import evaluate_hardened_mechanical_gates, scan_stage0_bundle
from .audit_r4_d10 import audit_r4_against_a3_d10, verify_funder_against_r4_catalogues
from .synthetic_bank import build_passing_synthetic_holdout_report
