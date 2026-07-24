"""Safe deterministic audit hashing for typed gateway operations."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from bitcoin_village.bitcoin_gateway.schemas import BootstrapStateV1


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")


@dataclass(frozen=True, slots=True)
class GatewayAuditEventV1:
    schema_version: str
    audit_event_id: str
    operation_id: str
    operation_name: str
    authorization_scope: str
    prior_state: BootstrapStateV1
    resulting_state: BootstrapStateV1
    scenario_id: str
    bootstrap_id: str
    public_evidence: dict[str, str | int | bool]
    result_code: str
    retryable: bool
    previous_audit_hash: str | None
    current_audit_hash: str

    def as_dict(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "audit_event_id": self.audit_event_id,
            "operation_id": self.operation_id,
            "operation_name": self.operation_name,
            "authorization_scope": self.authorization_scope,
            "prior_state": self.prior_state.value,
            "resulting_state": self.resulting_state.value,
            "scenario_id": self.scenario_id,
            "bootstrap_id": self.bootstrap_id,
            "public_evidence": self.public_evidence,
            "result_code": self.result_code,
            "retryable": self.retryable,
            "previous_audit_hash": self.previous_audit_hash,
            "current_audit_hash": self.current_audit_hash,
        }


def create_audit_event(
    *,
    sequence: int,
    operation_id: str,
    operation_name: str,
    authorization_scope: str,
    prior_state: BootstrapStateV1,
    resulting_state: BootstrapStateV1,
    scenario_id: str,
    bootstrap_id: str,
    public_evidence: dict[str, str | int | bool],
    result_code: str,
    retryable: bool,
    previous_audit_hash: str | None,
) -> GatewayAuditEventV1:
    audit_event_id = hashlib.sha256(
        (bootstrap_id + "\x00audit\x00" + str(sequence) + "\x00" + operation_name).encode(
            "ascii"
        )
    ).hexdigest()[:32]
    content: dict[str, object] = {
        "schema_version": "gateway-audit-event-v1",
        "audit_event_id": audit_event_id,
        "operation_id": operation_id,
        "operation_name": operation_name,
        "authorization_scope": authorization_scope,
        "prior_state": prior_state.value,
        "resulting_state": resulting_state.value,
        "scenario_id": scenario_id,
        "bootstrap_id": bootstrap_id,
        "public_evidence": public_evidence,
        "result_code": result_code,
        "retryable": retryable,
        "previous_audit_hash": previous_audit_hash,
    }
    current = "sha256:" + hashlib.sha256(_canonical(content)).hexdigest()
    return GatewayAuditEventV1(
        schema_version="gateway-audit-event-v1",
        audit_event_id=audit_event_id,
        operation_id=operation_id,
        operation_name=operation_name,
        authorization_scope=authorization_scope,
        prior_state=prior_state,
        resulting_state=resulting_state,
        scenario_id=scenario_id,
        bootstrap_id=bootstrap_id,
        public_evidence=public_evidence,
        result_code=result_code,
        retryable=retryable,
        previous_audit_hash=previous_audit_hash,
        current_audit_hash=current,
    )


__all__ = ["GatewayAuditEventV1", "create_audit_event"]
