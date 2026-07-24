from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from bitcoin_village.bitcoin_gateway.bootstrap import restart_mock_time_target
from bitcoin_village.bitcoin_gateway.config import load_bootstrap_config
from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.schemas import BootstrapStateV1
from bitcoin_village.bitcoin_gateway.state import BootstrapStateStore


def _store(tmp_path: Path) -> BootstrapStateStore:
    root = tmp_path / "state"
    root.mkdir(mode=0o700)
    os.chmod(root, 0o700)
    return BootstrapStateStore(root)


def test_hash_chained_journal_is_atomic_and_state_bounded(tmp_path: Path) -> None:
    store = _store(tmp_path)
    first = store.append_transition(
        operation_id="op-root-000000000000000000000001",
        operation_name="accept_root",
        expected_prior_state=BootstrapStateV1.EMPTY,
        current_state=BootstrapStateV1.ROOT_READY,
        public_evidence={"root_length_bytes": 32},
    )
    second = store.append_transition(
        operation_id="op-wallets-0000000000000000001",
        operation_name="ensure_wallets",
        expected_prior_state=BootstrapStateV1.ROOT_READY,
        current_state=BootstrapStateV1.ADMIN_WALLETS_READY,
        public_evidence={
            "administrative_wallet_count": 2,
            "imported_public_slot_count": 3,
        },
    )
    assert second.previous_hash == first.current_hash
    assert store.current_state() == BootstrapStateV1.ADMIN_WALLETS_READY
    assert (store.root / store.JOURNAL).stat().st_mode & 0o777 == 0o600
    assert not (store.root / f".{store.JOURNAL}.part").exists()


def test_journal_rejects_secret_bearing_evidence_field(tmp_path: Path) -> None:
    store = _store(tmp_path)
    with pytest.raises(ValueError, match="private journal field"):
        store.append_transition(
            operation_id="op-root-000000000000000000000001",
            operation_name="accept_root",
            expected_prior_state=BootstrapStateV1.EMPTY,
            current_state=BootstrapStateV1.ROOT_READY,
            public_evidence={"imported_descriptor_count": 3},
        )


def test_journal_rejects_wrong_prior_state_duplicate_and_tampering(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    store.append_transition(
        operation_id="op-root-000000000000000000000001",
        operation_name="accept_root",
        expected_prior_state=BootstrapStateV1.EMPTY,
        current_state=BootstrapStateV1.ROOT_READY,
        public_evidence={"root_length_bytes": 32},
    )
    with pytest.raises(GatewayError, match="bootstrap state"):
        store.append_transition(
            operation_id="op-wrong-00000000000000000000001",
            operation_name="wrong",
            expected_prior_state=BootstrapStateV1.EMPTY,
            current_state=BootstrapStateV1.ADMIN_WALLETS_READY,
            public_evidence={},
        )

    path = store.root / store.JOURNAL
    value = json.loads(path.read_text(encoding="utf-8"))
    value[0]["public_evidence"]["root_length_bytes"] = 31
    path.write_text(json.dumps(value), encoding="utf-8")
    os.chmod(path, 0o600)
    with pytest.raises(GatewayError, match="next recovery"):
        store.journal()


def test_state_root_rejects_group_readable_and_symlink_paths(tmp_path: Path) -> None:
    insecure = tmp_path / "insecure"
    insecure.mkdir(mode=0o755)
    os.chmod(insecure, 0o755)
    with pytest.raises(GatewayError):
        BootstrapStateStore(insecure)
    link = tmp_path / "link"
    link.symlink_to(insecure, target_is_directory=True)
    with pytest.raises(GatewayError):
        BootstrapStateStore(link)


def test_corrupt_manifest_is_preserved_in_owner_only_quarantine(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    manifest = store.root / store.MANIFEST
    payload = b'{"schema_version":"corrupt-test-canary"}\n'
    manifest.write_bytes(payload)
    os.chmod(manifest, 0o600)

    with pytest.raises(GatewayError, match="private manifest is invalid"):
        store.read_manifest()
    quarantined = store.quarantine_invalid_manifest()

    assert manifest.read_bytes() == payload
    assert quarantined.read_bytes() == payload
    assert quarantined.stat().st_mode & 0o777 == 0o600
    assert quarantined.parent.stat().st_mode & 0o777 == 0o700
    assert store.quarantine_invalid_manifest() == quarantined


def test_restart_mocktime_target_follows_only_the_validated_journal(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    config = load_bootstrap_config(
        Path(__file__).resolve().parents[2]
        / "scenarios/bootstrap/closed_supply_150m_v1.yaml"
    )
    assert restart_mock_time_target(store, config) == config.initial_mock_time
    transitions = (
        (
            BootstrapStateV1.EMPTY,
            BootstrapStateV1.ROOT_READY,
            "accept_provisioning_root",
        ),
        (
            BootstrapStateV1.ROOT_READY,
            BootstrapStateV1.ADMIN_WALLETS_READY,
            "ensure_admin_wallets",
        ),
        (
            BootstrapStateV1.ADMIN_WALLETS_READY,
            BootstrapStateV1.ACTOR_DESTINATIONS_READY,
            "derive_actor_destinations",
        ),
    )
    for sequence, (prior, current, operation) in enumerate(transitions):
        store.append_transition(
            operation_id=f"restart-setup-{sequence:03d}",
            operation_name=operation,
            expected_prior_state=prior,
            current_state=current,
            public_evidence={},
        )
    for height in range(1, 102):
        prior = (
            BootstrapStateV1.ACTOR_DESTINATIONS_READY
            if height == 1
            else BootstrapStateV1.MATURITY_IN_PROGRESS
        )
        current = (
            BootstrapStateV1.MATURITY_COMPLETE
            if height == 101
            else BootstrapStateV1.MATURITY_IN_PROGRESS
        )
        store.append_transition(
            operation_id=f"restart-block-{height:03d}",
            operation_name="generate_bootstrap_block",
            expected_prior_state=prior,
            current_state=current,
            public_evidence={
                "block_height": height,
                "block_hash": f"{height:064x}",
                "block_time": (
                    config.initial_mock_time
                    + config.block_interval_seconds * height
                ),
                "transaction_count": 1,
            },
        )
    assert restart_mock_time_target(store, config) == 1_767_286_200
    store.append_transition(
        operation_id="restart-broadcast-001",
        operation_name="broadcast_bootstrap_transaction",
        expected_prior_state=BootstrapStateV1.MATURITY_COMPLETE,
        current_state=BootstrapStateV1.DISTRIBUTION_IN_MEMPOOL,
        public_evidence={},
    )
    store.append_transition(
        operation_id="restart-block-102",
        operation_name="generate_bootstrap_block",
        expected_prior_state=BootstrapStateV1.DISTRIBUTION_IN_MEMPOOL,
        current_state=BootstrapStateV1.CONFIRMED,
        public_evidence={
            "block_height": 102,
            "block_hash": f"{102:064x}",
            "block_time": 1_767_286_800,
            "transaction_count": 2,
            "confirmation_count": 1,
        },
    )
    assert restart_mock_time_target(store, config) == 1_767_286_800


def test_restart_mocktime_target_rejects_semantic_journal_disagreement(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    config = load_bootstrap_config(
        Path(__file__).resolve().parents[2]
        / "scenarios/bootstrap/closed_supply_150m_v1.yaml"
    )
    store.append_transition(
        operation_id="restart-root-001",
        operation_name="accept_provisioning_root",
        expected_prior_state=BootstrapStateV1.EMPTY,
        current_state=BootstrapStateV1.ROOT_READY,
        public_evidence={},
    )
    store.append_transition(
        operation_id="restart-wallet-001",
        operation_name="ensure_admin_wallets",
        expected_prior_state=BootstrapStateV1.ROOT_READY,
        current_state=BootstrapStateV1.ADMIN_WALLETS_READY,
        public_evidence={},
    )
    store.append_transition(
        operation_id="restart-actors-001",
        operation_name="derive_actor_destinations",
        expected_prior_state=BootstrapStateV1.ADMIN_WALLETS_READY,
        current_state=BootstrapStateV1.ACTOR_DESTINATIONS_READY,
        public_evidence={},
    )
    store.append_transition(
        operation_id="restart-block-invalid",
        operation_name="generate_bootstrap_block",
        expected_prior_state=BootstrapStateV1.ACTOR_DESTINATIONS_READY,
        current_state=BootstrapStateV1.MATURITY_IN_PROGRESS,
        public_evidence={
            "block_height": 2,
            "block_hash": "1" * 64,
            "block_time": config.initial_mock_time + 600,
            "transaction_count": 1,
        },
    )
    with pytest.raises(GatewayError, match="next recovery"):
        restart_mock_time_target(store, config)
