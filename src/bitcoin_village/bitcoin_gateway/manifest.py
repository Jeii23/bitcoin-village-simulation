"""Canonical private manifest hashing and aggregate-only checkpoint projection."""

from __future__ import annotations

import hashlib

from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.schemas import (
    BootstrapCheckpointViewV1,
    BootstrapManifestContentV1,
    BootstrapManifestEnvelopeV1,
)
from bitcoin_village.bitcoin_gateway.state import canonical_json


def create_manifest_envelope(
    content: BootstrapManifestContentV1,
) -> BootstrapManifestEnvelopeV1:
    content_bytes = canonical_json(content.model_dump(mode="json"))
    manifest_hash = "sha256:" + hashlib.sha256(content_bytes).hexdigest()
    return BootstrapManifestEnvelopeV1(
        schema_version="bootstrap-manifest-envelope-v1",
        manifest=content,
        manifest_hash=manifest_hash,
    )


def verify_manifest_envelope(
    envelope: BootstrapManifestEnvelopeV1,
) -> BootstrapManifestEnvelopeV1:
    expected = "sha256:" + hashlib.sha256(
        canonical_json(envelope.manifest.model_dump(mode="json"))
    ).hexdigest()
    if expected != envelope.manifest_hash:
        raise GatewayError("manifest_invalid")
    return envelope


def checkpoint_view(
    envelope: BootstrapManifestEnvelopeV1,
) -> BootstrapCheckpointViewV1:
    verified = verify_manifest_envelope(envelope)
    manifest = verified.manifest
    return BootstrapCheckpointViewV1(
        schema_version="bootstrap-checkpoint-view-v1",
        checkpoint_state="SEALED",
        scenario_id=manifest.scenario_id,
        bootstrap_policy_id=manifest.bootstrap_policy_id,
        geometry_id=manifest.geometry_id,
        actor_provisioning_policy_id=manifest.actor_provisioning_policy_id,
        actor_output_classification=manifest.actor_output_classification,
        economic_output_ordering_policy_id=manifest.economic_output_ordering_policy_id,
        behavioral_measurement_start_height=manifest.behavioral_measurement_start_height,
        behavioral_measurement_start_height_policy_id=(
            manifest.behavioral_measurement_start_height_policy_id
        ),
        bootstrap_history_visibility=manifest.bootstrap_history_visibility,
        bootstrap_transaction_classification=(
            manifest.bootstrap_transaction_classification
        ),
        final_height=manifest.final_height,
        best_block_hash=manifest.best_block_hash,
        manifest_hash=verified.manifest_hash,
        total_economic_supply_sats=manifest.supply.total_economic_supply_sats,
        government_economic_sats=manifest.supply.government_economic_sats,
        actor_economic_sats=manifest.supply.actor_economic_sats,
        validity_status="verified",
    )


__all__ = [
    "checkpoint_view",
    "create_manifest_envelope",
    "verify_manifest_envelope",
]
