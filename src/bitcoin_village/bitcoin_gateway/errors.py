"""Stable sanitized failures for the Bitcoin gateway boundary."""

from __future__ import annotations

from typing import Final

_MESSAGES: Final[dict[str, str]] = {
    "address_type_rejected": "A derived destination did not satisfy the address policy.",
    "address_limit_reached": "The deterministic address range is exhausted.",
    "actor_adoption_invalid": "Actor-wallet adoption state could not be verified.",
    "actor_adoption_required": "Actor-wallet adoption is not complete.",
    "adoption_state_conflict": "Actor-wallet adoption is in an incompatible state.",
    "authorization_denied": "The requested gateway operation is not authorized.",
    "bootstrap_fee_fixed_point_unavailable": "The bootstrap fee could not be fixed safely.",
    "bootstrap_input_mismatch": "The bootstrap input did not match the approved input.",
    "bootstrap_sealed": "The bootstrap checkpoint is sealed and read-only.",
    "bootstrap_state_conflict": "The bootstrap state does not match the requested operation.",
    "bootstrap_structure_mismatch": "The bootstrap transaction structure did not match.",
    "broadcast_conflict": "The expected transaction state could not be proven.",
    "coinbase_not_mature": "The approved coinbase input is not mature.",
    "confirmation_mismatch": "The bootstrap confirmation did not match.",
    "core_protocol_invalid": "Bitcoin Core returned an invalid protocol response.",
    "core_timeout": "Bitcoin Core did not respond within the approved timeout.",
    "core_unavailable": "Bitcoin Core is unavailable.",
    "core_version_mismatch": "The Bitcoin Core version does not match the approved baseline.",
    "descriptor_rejected": "A descriptor did not satisfy the approved policy.",
    "history_limit_exceeded": "The bounded wallet history cannot be returned completely.",
    "identifier_collision": "A deterministic identifier does not map uniquely.",
    "idempotency_conflict": "The idempotency key was used for different input.",
    "input_reserved": "A selected outpoint is already reserved.",
    "input_unavailable": "A selected outpoint is not currently available.",
    "manifest_chain_mismatch": "The private manifest does not match the active chain.",
    "manifest_invalid": "The private manifest is invalid.",
    "manifest_missing": "The private manifest is unavailable.",
    "maturity_sequence_mismatch": "The maturity block sequence does not match.",
    "mempool_rejected": "Bitcoin Core rejected the bootstrap transaction.",
    "phase2_baseline_mismatch": "The Phase 2 baseline does not match.",
    "provisioning_secret_invalid": "The provisioning boundary rejected its input.",
    "operation_reconciliation_required": "An interrupted wallet operation requires reconciliation.",
    "request_invalid": "The actor request did not match the closed schema.",
    "reservation_reconciliation_required": "Wallet locks require reconciliation.",
    "reservation_state_conflict": "The reservation is not in the required state.",
    "recovery_ambiguous": "The next recovery transition cannot be proven.",
    "reset_target_rejected": "The requested cleanup target is not permitted.",
    "route_not_found": "The requested gateway route does not exist.",
    "supply_mismatch": "The closed economic supply does not reconcile.",
    "txindex_not_ready": "The transaction index is not ready.",
    "utxo_mismatch": "An expected bootstrap output does not match.",
    "wallet_locked": "The administrative wallet lock state is unsafe.",
    "wallet_limit_reached": "The actor already owns the maximum number of wallets.",
    "wallet_repository_invalid": "The private actor-wallet repository is invalid.",
    "wallet_snapshot_unstable": "A stable wallet snapshot could not be obtained.",
    "wallet_state_mismatch": "The wallet state does not match the approved policy.",
    "wrong_chain": "Bitcoin Core is not on the approved chain.",
}


class GatewayError(RuntimeError):
    """Failure whose public representation contains only a stable code."""

    def __init__(
        self,
        code: str,
        *,
        retryable: bool = False,
        operation_id: str | None = None,
        state: str | None = None,
        details: dict[str, str | int | bool] | None = None,
    ) -> None:
        if code not in _MESSAGES:
            code = "core_protocol_invalid"
        self.code = code
        self.retryable = retryable
        self.operation_id = operation_id
        self.state = state
        self.details = dict(details or {})
        super().__init__(_MESSAGES[code])

    @property
    def public_message(self) -> str:
        return _MESSAGES[self.code]

    def __repr__(self) -> str:
        return f"{type(self).__name__}(code={self.code!r})"


def public_message(code: str) -> str:
    return _MESSAGES.get(code, _MESSAGES["core_protocol_invalid"])


__all__ = ["GatewayError", "public_message"]
