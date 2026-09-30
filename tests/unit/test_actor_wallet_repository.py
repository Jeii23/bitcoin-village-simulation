from __future__ import annotations

import os
import sqlite3
import stat
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event, get_ident

import pytest

from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.keys import (
    actor_capability_fingerprint,
    actor_capability_secret,
    actor_core_wallet_name,
    actor_wallet_handle,
    phase04_descriptor_set_fingerprint,
    phase04_operation_identity,
)
from bitcoin_village.bitcoin_gateway.wallet_repository import (
    ActorWalletRepository,
    PHASE04_ADOPTION_MANIFEST,
    PHASE04_ADOPTION_MANIFEST_TEMPORARY,
    PHASE04_CAPABILITY_BUNDLE,
    PHASE04_CAPABILITY_BUNDLE_TEMPORARY,
    PHASE04_DATABASE,
    PHASE04_DIRECTORY,
    PHASE04_POLICY,
)
from bitcoin_village.bitcoin_gateway.wallet_schemas import (
    ActorAddressRecordV1,
    ActorCapabilityRecordV1,
    ActorWalletAdoptionStateV1,
    ActorWalletRecordV1,
)


def _metadata() -> dict[str, object]:
    names = (
        "scenario_id",
        "phase3_manifest_hash",
        "approved_plan_sha256",
        "implementation_base_commit",
        "source_tree_oid",
        "source_inventory_sha256",
        "config_sha256",
        "gateway_image_digest",
        "python_version",
        "core_version",
        "actor_wallet_policy_id",
        "capability_policy_id",
        "wallet_domain_policy_id",
        "address_policy_id",
        "identifier_policy_id",
        "private_path_policy_id",
        "reservation_policy_id",
        "wallet_snapshot_policy_id",
        "balance_policy_id",
        "utxo_ordering_policy_id",
        "history_ordering_policy_id",
    )
    return {name: f"value-{name}" for name in names}


def _repository(tmp_path: Path) -> ActorWalletRepository:
    root = tmp_path / "phase-04"
    root.mkdir(mode=0o700)
    repository = ActorWalletRepository(root / "actor-wallets-v1.sqlite3")
    repository.initialize(_metadata())
    return repository


def _adopt_ada(repository: ActorWalletRepository) -> tuple[bytes, ActorWalletRecordV1]:
    capability = actor_capability_secret(bytes(range(32)), "closed_supply_150m_v1")
    wallet = ActorWalletRecordV1(
        actor_ordinal=0,
        actor_identifier="ada",
        wallet_ordinal=0,
        wallet_handle=actor_wallet_handle(capability, 0),
        core_wallet_name=actor_core_wallet_name(capability, 0),
        status="ACTIVE",
        descriptor_set_fingerprint=phase04_descriptor_set_fingerprint([]),
    )
    pairs = []
    outpoints = []
    for index in range(4):
        address = ActorAddressRecordV1(
            actor_ordinal=0,
            wallet_ordinal=0,
            source="bootstrap",
            branch="bootstrap",
            address_index=index,
            address_handle="aa_" + f"{index + 1:024x}",
            address="bcrt1q" + chr(ord("q") + index) * 38,
            script_pubkey_hex="0014" + f"{index + 1:040x}",
            receive_count=1,
            spend_count=0,
            first_block_height=102,
            last_block_height=102,
            creation_operation_id=None,
        )
        pairs.append((address, f"wpkh(02{index + 1:064x})#deadbee{index}"))
        outpoints.append(
            {
                "address_handle": address.address_handle,
                "txid": f"{index + 1:064x}",
                "vout": index,
                "value_sats": (index + 1) * 100,
                "script_pubkey_hex": address.script_pubkey_hex,
                "logical_slot": index,
            }
        )
    repository.set_adoption_state(
        ActorWalletAdoptionStateV1.NOT_ADOPTED,
        ActorWalletAdoptionStateV1.ADOPTING,
    )
    repository.adopt_actor(
        ActorCapabilityRecordV1(
            actor_ordinal=0,
            actor_identifier="ada",
            capability_fingerprint=actor_capability_fingerprint(capability),
            adoption_status="ADOPTED",
        ),
        wallet,
        tuple(pairs),
        tuple(outpoints),
    )
    repository.set_adoption_state(
        ActorWalletAdoptionStateV1.ADOPTING,
        ActorWalletAdoptionStateV1.ADOPTED,
    )
    return capability, wallet


def test_exact_private_paths_are_frozen() -> None:
    assert PHASE04_DIRECTORY == Path("/var/lib/bitcoin-gateway/phase-04")
    assert PHASE04_DATABASE == PHASE04_DIRECTORY / "actor-wallets-v1.sqlite3"
    assert PHASE04_ADOPTION_MANIFEST == (
        PHASE04_DIRECTORY / "actor-wallet-adoption-manifest-v1.json"
    )
    assert PHASE04_ADOPTION_MANIFEST_TEMPORARY.name == (
        ".actor-wallet-adoption-manifest-v1.json.phase04-new"
    )
    assert PHASE04_CAPABILITY_BUNDLE == Path(
        "/run/phase-04-private/actor-capability-bundle-v1.json"
    )
    assert PHASE04_CAPABILITY_BUNDLE_TEMPORARY.name == (
        ".actor-capability-bundle-v1.json.phase04-new"
    )
    assert PHASE04_POLICY == Path(
        "/opt/bitcoin-village/scenarios/wallets/actor_wallet_isolation_v1.yaml"
    )


def test_repository_modes_schema_terminal_and_adoption_prefix(tmp_path: Path) -> None:
    repository = _repository(tmp_path)
    assert repository.adoption_state() is ActorWalletAdoptionStateV1.NOT_ADOPTED
    before = repository.repository_terminal_fingerprint()
    capability, wallet = _adopt_ada(repository)
    after = repository.repository_terminal_fingerprint()
    assert before != after
    assert repository.principal_by_fingerprint(
        actor_capability_fingerprint(capability)
    ).actor_identifier == "ada"
    assert repository.wallet_for_actor(0, wallet.wallet_handle) == wallet
    assert len(repository.addresses_for_wallet(0, 0)) == 4
    assert len(repository.bootstrap_outpoints_for_actor(0)) == 4
    database_mode = stat.S_IMODE(os.lstat(repository.database_path).st_mode)
    directory_mode = stat.S_IMODE(os.lstat(repository.directory).st_mode)
    assert database_mode == 0o600
    assert directory_mode == 0o700


def test_terminal_check_uses_one_snapshot_across_concurrent_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = _repository(tmp_path)
    original_terminal = repository.repository_terminal_fingerprint()
    original_snapshot = ActorWalletRepository._repository_snapshot
    terminal_read = Event()
    resume_reader = Event()
    reader_ident: int | None = None
    interrupted = False

    def snapshot_after_stored_terminal(
        self: ActorWalletRepository, connection: sqlite3.Connection
    ) -> dict[str, object]:
        nonlocal interrupted
        if get_ident() == reader_ident and not interrupted:
            interrupted = True
            terminal_read.set()
            assert resume_reader.wait(timeout=10)
        return original_snapshot(self, connection)

    def check_terminal() -> str:
        nonlocal reader_ident
        reader_ident = get_ident()
        return repository.repository_terminal_fingerprint()

    monkeypatch.setattr(
        ActorWalletRepository, "_repository_snapshot", snapshot_after_stored_terminal
    )
    with ThreadPoolExecutor(max_workers=1) as executor:
        reader = executor.submit(check_terminal)
        assert terminal_read.wait(timeout=10)
        try:
            repository.set_adoption_state(
                ActorWalletAdoptionStateV1.NOT_ADOPTED,
                ActorWalletAdoptionStateV1.ADOPTING,
            )
        finally:
            resume_reader.set()
        assert reader.result(timeout=10) == original_terminal

    assert repository.adoption_state() is ActorWalletAdoptionStateV1.ADOPTING
    assert repository.repository_terminal_fingerprint() != original_terminal


def test_operation_sequence_audit_and_exact_replay_do_not_allocate_twice(
    tmp_path: Path,
) -> None:
    repository = _repository(tmp_path)
    capability, _default = _adopt_ada(repository)
    operation_input = {
        "idempotency_key": "create-wallet-0001",
        "target_wallet_ordinal": 1,
    }
    operation_id, _digest, request_hash = phase04_operation_identity(
        capability,
        "create_wallet",
        1,
        "create-wallet-0001",
        operation_input,
    )
    repository.begin_operation(
        operation_id=operation_id,
        actor_ordinal=0,
        wallet_ordinal=1,
        operation_kind="create_wallet",
        idempotency_key="create-wallet-0001",
        request_sha256=request_hash,
    )
    new_wallet = ActorWalletRecordV1(
        actor_ordinal=0,
        actor_identifier="ada",
        wallet_ordinal=1,
        wallet_handle=actor_wallet_handle(capability, 1),
        core_wallet_name=actor_core_wallet_name(capability, 1),
        status="ACTIVE",
        descriptor_set_fingerprint=phase04_descriptor_set_fingerprint([]),
    )
    sequence = repository.commit_new_wallet(
        operation_id=operation_id,
        capability_fingerprint=actor_capability_fingerprint(capability),
        wallet=new_wallet,
        result_value={
            "wallet_handle": new_wallet.wallet_handle,
            "ordinal": 1,
            "default_wallet": False,
            "address_count": 0,
            "active_reservation_count": 0,
            "validity_status": "verified",
        },
    )
    assert sequence == 1
    replay = repository.find_operation(0, "create_wallet", "create-wallet-0001")
    assert replay["state"] == "COMMITTED"
    assert replay["repository_sequence"] == 1
    terminal = repository.repository_terminal_fingerprint()
    repository.begin_operation(
        operation_id=operation_id,
        actor_ordinal=0,
        wallet_ordinal=1,
        operation_kind="create_wallet",
        idempotency_key="create-wallet-0001",
        request_sha256=request_hash,
    )
    assert repository.repository_terminal_fingerprint() == terminal
    with pytest.raises(GatewayError) as captured:
        repository.begin_operation(
            operation_id="ao_" + "f" * 64,
            actor_ordinal=0,
            wallet_ordinal=1,
            operation_kind="create_wallet",
            idempotency_key="create-wallet-0001",
            request_sha256="sha256:" + "f" * 64,
        )
    assert captured.value.code == "idempotency_conflict"


def test_schema_identity_mismatch_and_terminal_corruption_fail_closed(
    tmp_path: Path,
) -> None:
    repository = _repository(tmp_path)
    changed = _metadata()
    changed["scenario_id"] = "changed"
    with pytest.raises(GatewayError) as mismatch:
        repository.initialize(changed)
    assert mismatch.value.code == "wallet_repository_invalid"
    connection = sqlite3.connect(repository.database_path)
    try:
        connection.execute(
            "UPDATE actor_wallet_meta SET scenario_id='tampered' WHERE singleton=1"
        )
        connection.commit()
    finally:
        connection.close()
    with pytest.raises(GatewayError) as corrupted:
        repository.repository_terminal_fingerprint()
    assert corrupted.value.code == "wallet_repository_invalid"
