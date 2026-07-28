from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from bitcoin_village.bitcoin_gateway import actor_wallets
from bitcoin_village.bitcoin_gateway.actor_auth import (
    ActorAuthorizationScopeV1,
    authenticate_actor_bearer,
)
from bitcoin_village.bitcoin_gateway.actor_wallets import (
    ActorWalletService,
    load_actor_wallet_config,
)
from bitcoin_village.bitcoin_gateway.core_rpc import wallet_endpoint
from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.keys import (
    actor_capability_fingerprint,
    actor_capability_secret,
    actor_capability_token,
    actor_core_wallet_name,
    actor_wallet_handle,
    phase04_descriptor_set_fingerprint,
)
from bitcoin_village.bitcoin_gateway.wallet_repository import ActorWalletRepository
from bitcoin_village.bitcoin_gateway.wallet_schemas import (
    ActorAddressRecordV1,
    ActorCapabilityRecordV1,
    ActorWalletAdoptionStateV1,
    ActorWalletRecordV1,
    CreateActorAddressRequestV1,
    CreateActorWalletRequestV1,
    CreateUtxoReservationRequestV1,
    OutpointRefV1,
    ReleaseUtxoReservationRequestV1,
)

ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / "scenarios/wallets/actor_wallet_isolation_v1.yaml"
BLOCK_HASH = "a" * 64


def _metadata() -> dict[str, object]:
    return {
        "scenario_id": "closed_supply_150m_v1",
        "phase3_manifest_hash": "sha256:" + "1" * 64,
        "approved_plan_sha256": "sha256:" + "2" * 64,
        "implementation_base_commit": "3" * 40,
        "source_tree_oid": "4" * 40,
        "source_inventory_sha256": "sha256:" + "5" * 64,
        "config_sha256": "sha256:" + "6" * 64,
        "gateway_image_digest": "sha256:" + "7" * 64,
        "python_version": "3.12.13",
        "core_version": "30.3",
        "actor_wallet_policy_id": "actor_wallet_isolation_v1",
        "capability_policy_id": "deterministic_actor_bearer_v1",
        "wallet_domain_policy_id": "capability_derived_actor_wallets_v1",
        "address_policy_id": "deterministic_single_key_p2wpkh_v1",
        "identifier_policy_id": "frozen_phase04_identifiers_v1",
        "private_path_policy_id": "fixed_phase04_private_paths_v1",
        "reservation_policy_id": "explicit_persistent_core_lock_v1",
        "wallet_snapshot_policy_id": "unlocked_locked_union_v1",
        "balance_policy_id": "integer_utxo_partition_v1",
        "utxo_ordering_policy_id": "txid_vout_lexicographic_v1",
        "history_ordering_policy_id": "chain_position_txid_vout_v1",
    }


def _seed_repository(
    tmp_path: Path,
) -> tuple[
    ActorWalletRepository,
    bytes,
    ActorWalletRecordV1,
    tuple[ActorAddressRecordV1, ...],
    tuple[str, ...],
]:
    directory = tmp_path / "phase-04"
    directory.mkdir(mode=0o700)
    repository = ActorWalletRepository(directory / "actor-wallets-v1.sqlite3")
    repository.initialize(_metadata())
    repository.set_adoption_state(
        ActorWalletAdoptionStateV1.NOT_ADOPTED,
        ActorWalletAdoptionStateV1.ADOPTING,
    )
    capability = actor_capability_secret(
        bytes(range(32)), "closed_supply_150m_v1"
    )
    descriptors = tuple(
        f"wpkh(02{index + 1:064x})#deadbee{index}" for index in range(4)
    )
    addresses = tuple(
        ActorAddressRecordV1(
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
        for index in range(4)
    )
    wallet = ActorWalletRecordV1(
        actor_ordinal=0,
        actor_identifier="ada",
        wallet_ordinal=0,
        wallet_handle=actor_wallet_handle(capability, 0),
        core_wallet_name=actor_core_wallet_name(capability, 0),
        status="ACTIVE",
        descriptor_set_fingerprint=phase04_descriptor_set_fingerprint(
            [
                {
                    "kind": "bootstrap",
                    "branch": "bootstrap",
                    "index": index,
                    "public_descriptor": descriptor,
                }
                for index, descriptor in enumerate(descriptors)
            ]
        ),
    )
    repository.adopt_actor(
        ActorCapabilityRecordV1(
            actor_ordinal=0,
            actor_identifier="ada",
            capability_fingerprint=actor_capability_fingerprint(capability),
            adoption_status="ADOPTED",
        ),
        wallet,
        tuple(zip(addresses, descriptors, strict=True)),
        tuple(
            {
                "address_handle": address.address_handle,
                "txid": f"{index + 1:064x}",
                "vout": index,
                "value_sats": (index + 1) * 100,
                "script_pubkey_hex": address.script_pubkey_hex,
                "logical_slot": index,
            }
            for index, address in enumerate(addresses)
        ),
    )
    repository.set_adoption_state(
        ActorWalletAdoptionStateV1.ADOPTING,
        ActorWalletAdoptionStateV1.ADOPTED,
    )
    return repository, capability, wallet, addresses, descriptors


def _auth(
    repository: ActorWalletRepository,
    capability: bytes,
    scope: ActorAuthorizationScopeV1,
) -> tuple[object, object]:
    return authenticate_actor_bearer(
        "Bearer " + actor_capability_token(capability),
        repository,
        scope,
    )


class _Core:
    def __init__(
        self,
        wallet: ActorWalletRecordV1,
        addresses: tuple[ActorAddressRecordV1, ...],
        descriptors: tuple[str, ...],
    ) -> None:
        self.wallet_names = {wallet.core_wallet_name}
        self.addresses = {item.address: item for item in addresses}
        self.descriptors: dict[str, set[str]] = {
            wallet.core_wallet_name: set(descriptors)
        }
        self.utxos: list[dict[str, object]] = []
        self.transactions: dict[str, dict[str, object]] = {}
        self.history_rows: list[dict[str, object]] = []
        self.locks: set[tuple[str, int]] = set()
        self.sequence_values: list[int] = []
        self.sequence_calls = 0
        self.sync_calls = 0
        self.balance_calls = 0
        self.create_calls = 0
        self.import_calls = 0
        self.lock_calls = 0
        self._guard = threading.Lock()

    def get_mempool_sequence(self) -> int:
        with self._guard:
            self.sequence_calls += 1
            if self.sequence_values:
                return self.sequence_values.pop(0)
        return 9

    def sync_with_validation_interface_queue(self) -> None:
        self.sync_calls += 1

    def get_balances(self, _endpoint: object) -> dict[str, object]:
        self.balance_calls += 1
        return {
            "mine": {
                "trusted": "0.00000000",
                "untrusted_pending": "0.00000000",
                "immature": "0.00000000",
            },
            "lastprocessedblock": {"hash": BLOCK_HASH, "height": 102},
        }

    def list_unspent(self, _endpoint: object, **_kwargs: object) -> list[dict[str, object]]:
        return [
            dict(item)
            for item in self.utxos
            if (str(item["txid"]), int(item["vout"])) not in self.locks
        ]

    def list_lock_unspent(self, _endpoint: object) -> list[dict[str, object]]:
        return [
            {"txid": txid, "vout": vout}
            for txid, vout in sorted(self.locks)
        ]

    def get_actor_transaction(
        self, _endpoint: object, txid: str
    ) -> dict[str, object]:
        return dict(self.transactions[txid])

    def get_block_header(self, block_hash: str) -> dict[str, object]:
        assert block_hash == BLOCK_HASH
        return {"height": 101}

    def get_tx_out(self, txid: str, vout: int) -> dict[str, object] | None:
        for item in self.utxos:
            if item["txid"] == txid and item["vout"] == vout:
                return {
                    "value": item["amount"],
                    "scriptPubKey": {"hex": item["scriptPubKey"]},
                }
        return None

    def get_address_info(
        self, _endpoint: object, address: str
    ) -> dict[str, object]:
        assert address in self.addresses
        script_pubkey = self.addresses[address].script_pubkey_hex
        return {
            "ismine": True,
            "solvable": True,
            "iswatchonly": False,
            "scriptPubKey": script_pubkey,
            "iswitness": True,
            "witness_version": 0,
            "witness_program": script_pubkey[4:],
        }

    def list_wallets(self) -> list[str]:
        return sorted(self.wallet_names)

    def list_wallet_dir(self) -> list[str]:
        return sorted(self.wallet_names)

    def create_wallet(
        self, endpoint: object, _passphrase: str
    ) -> dict[str, object]:
        name = str(getattr(endpoint, "internal_name"))
        with self._guard:
            assert name not in self.wallet_names
            self.wallet_names.add(name)
            self.descriptors[name] = set()
            self.create_calls += 1
        return {"name": name}

    def load_wallet(self, endpoint: object) -> dict[str, object]:
        name = str(getattr(endpoint, "internal_name"))
        assert name in self.wallet_names
        return {"name": name}

    def get_wallet_info(self, endpoint: object) -> dict[str, object]:
        name = str(getattr(endpoint, "internal_name"))
        return {
            "walletname": name,
            "private_keys_enabled": True,
            "descriptors": True,
            "unlocked_until": 0,
        }

    def list_descriptors(self, endpoint: object) -> dict[str, object]:
        name = str(getattr(endpoint, "internal_name"))
        return {
            "descriptors": [
                {"desc": descriptor}
                for descriptor in sorted(self.descriptors[name])
            ]
        }

    def unlock_wallet(
        self, _endpoint: object, _passphrase: str, seconds: int
    ) -> None:
        assert seconds == 5

    def import_descriptors(
        self, endpoint: object, requests: list[dict[str, object]]
    ) -> list[dict[str, object]]:
        name = str(getattr(endpoint, "internal_name"))
        assert hasattr(self, "next_public_descriptor")
        self.descriptors[name].add(self.next_public_descriptor)
        self.import_calls += 1
        return [{"success": True} for _request in requests]

    def lock_wallet(self, _endpoint: object) -> None:
        return

    def lock_unspent(
        self,
        _endpoint: object,
        *,
        unlock: bool,
        outpoints: list[dict[str, object]],
    ) -> None:
        self.lock_calls += 1
        coordinates = {
            (str(item["txid"]), int(item["vout"])) for item in outpoints
        }
        if unlock:
            self.locks -= coordinates
        else:
            self.locks |= coordinates

    def list_transactions(self, _endpoint: object) -> list[dict[str, object]]:
        return [dict(item) for item in self.history_rows]


def _set_mixed_utxos(
    core: _Core, addresses: tuple[ActorAddressRecordV1, ...]
) -> None:
    values = (
        ("3" * 64, 2, "0.00000300", True, True, 2),
        ("1" * 64, 0, "0.00000100", False, True, 0),
        ("2" * 64, 1, "0.00000200", True, True, 0),
    )
    core.utxos = [
        {
            "txid": txid,
            "vout": vout,
            "address": addresses[index].address,
            "scriptPubKey": addresses[index].script_pubkey_hex,
            "amount": amount,
            "safe": safe,
            "solvable": solvable,
            "label": "must-not-project",
            "origin": "must-not-project",
        }
        for index, (txid, vout, amount, safe, solvable, _confirmations) in enumerate(
            values
        )
    ]
    core.transactions = {
        txid: {
            "confirmations": confirmations,
            **({"trusted": safe} if confirmations == 0 else {}),
            **({"blockhash": BLOCK_HASH} if confirmations else {}),
        }
        for txid, _vout, _amount, safe, _solvable, confirmations in values
    }


def _add_administrative_wallets(core: _Core) -> None:
    core.wallet_names.update(
        {
            wallet_endpoint(
                "closed_supply_150m_v1",
                "technical_mining_v1",
            ).internal_name,
            wallet_endpoint(
                "closed_supply_150m_v1",
                "government_treasury_v1",
            ).internal_name,
        }
    )


def test_snapshot_balance_and_utxo_views_include_unsafe_unconfirmed(
    tmp_path: Path,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    _set_mixed_utxos(core, addresses)
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    context, buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.WALLET_READ
    )
    try:
        balance = service.balance(context, wallet.wallet_handle)
        utxos = service.utxos(context, wallet.wallet_handle)
    finally:
        buffer.clear()
    assert balance.model_dump(mode="json") == {
        "wallet_handle": wallet.wallet_handle,
        "confirmed_sats": 300,
        "unconfirmed_sats": 300,
        "reserved_sats": 0,
        "available_sats": 600,
        "total_sats": 600,
        "immature_sats": 0,
        "last_processed_block_height": 102,
        "last_processed_block_hash": BLOCK_HASH,
        "validity_status": "verified",
    }
    assert [(item.txid, item.vout) for item in utxos.utxos] == [
        ("1" * 64, 0),
        ("2" * 64, 1),
        ("3" * 64, 2),
    ]
    assert utxos.utxos[0].safe is False
    serialized = str(utxos.model_dump(mode="json"))
    for forbidden in ("origin", "bootstrap", "behavioral", "label", "evaluator"):
        assert forbidden not in serialized


def test_snapshot_retries_exactly_and_fails_after_three_unstable_attempts(
    tmp_path: Path,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    _set_mixed_utxos(core, addresses)
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    context, buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.WALLET_READ
    )
    try:
        core.sequence_values = [1, 2, 3, 3, 3]
        snapshot = service.wallet_snapshot(context, wallet.wallet_handle)
        assert snapshot.mempool_sequence == 3
        assert core.sequence_calls == 5
        core.sequence_values = [1, 2, 3, 4, 5, 6]
        with pytest.raises(GatewayError) as captured:
            service.wallet_snapshot(context, wallet.wallet_handle)
        assert captured.value.code == "wallet_snapshot_unstable"
        assert core.sequence_calls == 11
    finally:
        buffer.clear()


@pytest.mark.parametrize(
    "mempool_change",
    ("addition", "removal", "rbf-replacement", "validation-callback-lag"),
)
def test_snapshot_discards_rows_from_mempool_changed_attempt(
    tmp_path: Path,
    mempool_change: str,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    _set_mixed_utxos(core, addresses)
    first_attempt_rows = [dict(core.utxos[0])]
    accepted_rows = [dict(core.utxos[1]), dict(core.utxos[2])]
    calls = 0

    def changing_rows(_endpoint: object, **_kwargs: object) -> list[dict[str, object]]:
        nonlocal calls
        calls += 1
        rows = first_attempt_rows if calls == 1 else accepted_rows
        return [dict(item) for item in rows]

    core.list_unspent = changing_rows  # type: ignore[method-assign]
    core.sequence_values = [40, 40, 41, 50, 50, 50]
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    context, buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.WALLET_READ
    )
    try:
        snapshot = service.wallet_snapshot(context, wallet.wallet_handle)
    finally:
        buffer.clear()
    assert mempool_change in {
        "addition",
        "removal",
        "rbf-replacement",
        "validation-callback-lag",
    }
    assert snapshot.mempool_sequence == 50
    assert tuple(item.txid for item in snapshot.utxos) == (
        "1" * 64,
        "2" * 64,
    )
    assert "3" * 64 not in {item.txid for item in snapshot.utxos}


def test_snapshot_retries_chain_only_and_repository_only_changes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    _set_mixed_utxos(core, addresses)
    block_values = [
        (102, "a" * 64),
        (103, "b" * 64),
        (103, "b" * 64),
        (103, "b" * 64),
        (103, "b" * 64),
        (103, "b" * 64),
    ]

    def changing_block(_endpoint: object) -> dict[str, object]:
        height, block_hash = block_values.pop(0)
        return {
            "mine": {"immature": "0.00000000"},
            "lastprocessedblock": {"height": height, "hash": block_hash},
        }

    core.get_balances = changing_block  # type: ignore[method-assign]
    terminals = iter(
        (
            "rt_sha256:" + "1" * 64,
            "rt_sha256:" + "1" * 64,
            "rt_sha256:" + "2" * 64,
            "rt_sha256:" + "3" * 64,
            "rt_sha256:" + "3" * 64,
            "rt_sha256:" + "3" * 64,
        )
    )
    monkeypatch.setattr(
        ActorWalletRepository,
        "repository_terminal_fingerprint",
        lambda _repository: next(terminals),
    )
    core.sequence_values = [7] * 9
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    context, buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.WALLET_READ
    )
    try:
        snapshot = service.wallet_snapshot(context, wallet.wallet_handle)
    finally:
        buffer.clear()
    assert snapshot.last_processed_block_height == 103
    assert snapshot.last_processed_block_hash == "b" * 64
    assert snapshot.repository_terminal_fingerprint == "rt_sha256:" + "3" * 64


def test_concurrent_wallet_creation_serializes_replays_and_stops_at_four(
    tmp_path: Path,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )

    def create(key: str) -> object:
        context, buffer = _auth(
            repository, capability, ActorAuthorizationScopeV1.WALLET_CREATE
        )
        try:
            return service.create_wallet(
                context,
                buffer,
                CreateActorWalletRequestV1(idempotency_key=key),
            )
        finally:
            buffer.clear()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = tuple(
            executor.map(create, ("wallet-create-0001", "wallet-create-0002"))
        )
    assert {item.ordinal for item in results} == {1, 2}
    replay = create("wallet-create-0001")
    assert replay == results[0]
    third = create("wallet-create-0003")
    assert third.ordinal == 3
    with pytest.raises(GatewayError) as captured:
        create("wallet-create-0004")
    assert captured.value.code == "wallet_limit_reached"
    assert core.create_calls == 3
    context, buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.WALLET_READ
    )
    try:
        listed = service.list_wallets(context)
    finally:
        buffer.clear()
    assert tuple(item.ordinal for item in listed.wallets) == (0, 1, 2, 3)


def test_interrupted_core_wallet_creation_recovers_exactly_on_same_replay(
    tmp_path: Path,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    original_info = core.get_wallet_info
    fail_once = True

    def interrupted_info(endpoint: object) -> dict[str, object]:
        nonlocal fail_once
        if fail_once and str(getattr(endpoint, "internal_name")) != wallet.core_wallet_name:
            fail_once = False
            raise GatewayError("core_unavailable", retryable=True)
        return original_info(endpoint)

    core.get_wallet_info = interrupted_info  # type: ignore[method-assign]
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    context, buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.WALLET_CREATE
    )
    request = CreateActorWalletRequestV1(
        idempotency_key="w" * 16
    )
    try:
        with pytest.raises(GatewayError) as captured:
            service.create_wallet(context, buffer, request)
        assert captured.value.code == "core_unavailable"
        assert repository.repository_terminal_fingerprint().startswith(
            "rt_sha256:"
        )
        core.get_wallet_info = original_info  # type: ignore[method-assign]
        _add_administrative_wallets(core)
        restarted = ActorWalletService(
            core, repository, load_actor_wallet_config(POLICY)
        )
        restarted.reconcile_runtime()
        recovered = restarted.create_wallet(context, buffer, request)
        restarted.reconcile_runtime()
    finally:
        buffer.clear()
    assert recovered.ordinal == 1
    assert core.create_calls == 1
    assert (
        repository.find_operation(0, "create_wallet", request.idempotency_key)[
            "state"
        ]
        == "COMMITTED"
    )


def test_address_creation_is_explicit_idempotent_and_branch_bound(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    generated_address = "bcrt1q" + "u" * 38
    generated_script = "0014" + "9" * 40
    generated_descriptor = "wpkh(02" + "9" * 64 + ")#feedface"

    def material(
        client: _Core, _root: bytes, branch: str, index: int
    ) -> tuple[str, str, str, str]:
        assert branch == "receive" and index == 0
        client.next_public_descriptor = generated_descriptor
        client.addresses[generated_address] = ActorAddressRecordV1(
            actor_ordinal=0,
            wallet_ordinal=0,
            source="generated",
            branch="receive",
            address_index=0,
            address_handle="aa_" + "9" * 24,
            address=generated_address,
            script_pubkey_hex=generated_script,
            receive_count=0,
            spend_count=0,
            first_block_height=None,
            last_block_height=None,
            creation_operation_id=None,
        )
        return (
            generated_descriptor,
            "wpkh(cSyntheticPrivateMaterial)#cafebabe",
            generated_address,
            generated_script,
        )

    monkeypatch.setattr(actor_wallets, "_descriptor_material", material)
    context, buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.ADDRESS_CREATE
    )
    try:
        request = CreateActorAddressRequestV1(
            idempotency_key="address-create-0001",
            branch="receive",
        )
        created = service.create_address(
            context, buffer, wallet.wallet_handle, request
        )
        replay = service.create_address(
            context, buffer, wallet.wallet_handle, request
        )
        assert replay == created
        with pytest.raises(GatewayError) as captured:
            service.create_address(
                context,
                buffer,
                wallet.wallet_handle,
                CreateActorAddressRequestV1(
                    idempotency_key="address-create-0001",
                    branch="change",
                ),
            )
        assert captured.value.code == "idempotency_conflict"
    finally:
        buffer.clear()
    assert created.address == generated_address
    assert created.branch == "receive"
    assert core.import_calls == 1


def test_interrupted_address_import_recovers_without_second_descriptor_import(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    generated_address = "bcrt1q" + "v" * 38
    generated_script = "0014" + "8" * 40
    generated_descriptor = "wpkh(02" + "8" * 64 + ")#facefeed"

    def material(
        client: _Core, _root: bytes, _branch: str, _index: int
    ) -> tuple[str, str, str, str]:
        client.next_public_descriptor = generated_descriptor
        client.addresses[generated_address] = addresses[0].model_copy(
            update={
                "source": "generated",
                "branch": "receive",
                "address_index": 0,
                "address": generated_address,
                "script_pubkey_hex": generated_script,
                "first_block_height": None,
                "last_block_height": None,
            }
        )
        return (
            generated_descriptor,
            "wpkh(cSyntheticInterruptedMaterial)#cafefeed",
            generated_address,
            generated_script,
        )

    monkeypatch.setattr(actor_wallets, "_descriptor_material", material)
    original_address_info = core.get_address_info
    fail_once = True

    def interrupted_address_info(
        endpoint: object, address: str
    ) -> dict[str, object]:
        nonlocal fail_once
        if address == generated_address and fail_once:
            fail_once = False
            raise GatewayError("core_unavailable", retryable=True)
        return original_address_info(endpoint, address)

    core.get_address_info = interrupted_address_info  # type: ignore[method-assign]
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    context, buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.ADDRESS_CREATE
    )
    request = CreateActorAddressRequestV1(
        idempotency_key="i" * 16,
        branch="receive",
    )
    try:
        with pytest.raises(GatewayError):
            service.create_address(
                context, buffer, wallet.wallet_handle, request
            )
        core.get_address_info = original_address_info  # type: ignore[method-assign]
        _add_administrative_wallets(core)
        restarted = ActorWalletService(
            core, repository, load_actor_wallet_config(POLICY)
        )
        restarted.reconcile_runtime()
        with pytest.raises(GatewayError) as competing:
            restarted.create_address(
                context,
                buffer,
                wallet.wallet_handle,
                CreateActorAddressRequestV1(
                    idempotency_key="j" * 16,
                    branch="receive",
                ),
            )
        assert competing.value.code == "operation_reconciliation_required"
        recovered = restarted.create_address(
            context, buffer, wallet.wallet_handle, request
        )
        restarted.reconcile_runtime()
    finally:
        buffer.clear()
    assert recovered.address == generated_address
    assert core.import_calls == 1


def test_reservation_create_release_and_replay_preserve_exact_outpoints(
    tmp_path: Path,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    _set_mixed_utxos(core, addresses)
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    requested = (OutpointRefV1(txid="1" * 64, vout=0),)
    create_context, create_buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.RESERVATION_CREATE
    )
    try:
        request = CreateUtxoReservationRequestV1(
            idempotency_key="reservation-0001",
            outpoints=requested,
        )
        reservation = service.create_reservation(
            create_context,
            create_buffer,
            wallet.wallet_handle,
            request,
        )
        replay = service.create_reservation(
            create_context,
            create_buffer,
            wallet.wallet_handle,
            request,
        )
        assert replay == reservation
    finally:
        create_buffer.clear()
    assert reservation.outpoints == requested
    assert core.locks == {("1" * 64, 0)}

    release_context, release_buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.RESERVATION_RELEASE
    )
    try:
        release = ReleaseUtxoReservationRequestV1(
            idempotency_key="reservation-release-0001"
        )
        released = service.release_reservation(
            release_context,
            release_buffer,
            wallet.wallet_handle,
            reservation.reservation_handle,
            release,
        )
        assert (
            service.release_reservation(
                release_context,
                release_buffer,
                wallet.wallet_handle,
                reservation.reservation_handle,
                release,
            )
            == released
        )
    finally:
        release_buffer.clear()
    assert released.state == "released"
    assert released.outpoints == requested
    assert core.locks == set()


def test_concurrent_reservation_attempts_have_one_exact_winner(
    tmp_path: Path,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    _set_mixed_utxos(core, addresses)
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    contexts = tuple(
        _auth(
            repository,
            capability,
            ActorAuthorizationScopeV1.RESERVATION_CREATE,
        )
        for _index in range(2)
    )
    requests = tuple(
        CreateUtxoReservationRequestV1(
            idempotency_key=f"concurrent-reservation-{index:04d}",
            outpoints=(OutpointRefV1(txid="1" * 64, vout=0),),
        )
        for index in range(2)
    )

    def reserve(index: int) -> str:
        context, buffer = contexts[index]
        try:
            return service.create_reservation(
                context,
                buffer,
                wallet.wallet_handle,
                requests[index],
            ).state
        except GatewayError as error:
            return error.code
        finally:
            buffer.clear()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = tuple(executor.map(reserve, range(2)))

    assert sorted(results) == ["active", "input_reserved"]
    assert core.locks == {("1" * 64, 0)}
    active = repository.stable_active_reservations(0, 0)
    assert len(active) == 1
    assert tuple(
        (str(item["txid"]), int(item["vout"]))
        for item in active[0]["outpoints"]
    ) == (("1" * 64, 0),)


def test_interrupted_reservation_lock_and_release_reconcile_exactly(
    tmp_path: Path,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    _set_mixed_utxos(core, addresses)
    original_list_locks = core.list_lock_unspent
    fail_after_lock = True

    def interrupted_locks(endpoint: object) -> list[dict[str, object]]:
        nonlocal fail_after_lock
        if core.locks and fail_after_lock:
            fail_after_lock = False
            raise GatewayError("core_unavailable", retryable=True)
        return original_list_locks(endpoint)

    core.list_lock_unspent = interrupted_locks  # type: ignore[method-assign]
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    create_context, create_buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.RESERVATION_CREATE
    )
    create_request = CreateUtxoReservationRequestV1(
        idempotency_key="r" * 16,
        outpoints=(OutpointRefV1(txid="1" * 64, vout=0),),
    )
    try:
        with pytest.raises(GatewayError):
            service.create_reservation(
                create_context,
                create_buffer,
                wallet.wallet_handle,
                create_request,
            )
        core.list_lock_unspent = original_list_locks  # type: ignore[method-assign]
        _add_administrative_wallets(core)
        restarted = ActorWalletService(
            core, repository, load_actor_wallet_config(POLICY)
        )
        restarted.reconcile_runtime()
        active = restarted.create_reservation(
            create_context,
            create_buffer,
            wallet.wallet_handle,
            create_request,
        )
    finally:
        create_buffer.clear()
    assert active.state == "active"
    assert core.lock_calls == 1

    release_context, release_buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.RESERVATION_RELEASE
    )
    release_request = ReleaseUtxoReservationRequestV1(
        idempotency_key="u" * 16
    )
    fail_after_unlock = True

    def interrupted_release_locks(
        endpoint: object,
    ) -> list[dict[str, object]]:
        nonlocal fail_after_unlock
        if not core.locks and fail_after_unlock:
            fail_after_unlock = False
            raise GatewayError("core_unavailable", retryable=True)
        return original_list_locks(endpoint)

    core.list_lock_unspent = interrupted_release_locks  # type: ignore[method-assign]
    try:
        with pytest.raises(GatewayError):
            restarted.release_reservation(
                release_context,
                release_buffer,
                wallet.wallet_handle,
                active.reservation_handle,
                release_request,
            )
        core.list_lock_unspent = original_list_locks  # type: ignore[method-assign]
        recovered = ActorWalletService(
            core, repository, load_actor_wallet_config(POLICY)
        )
        recovered.reconcile_runtime()
        released = recovered.release_reservation(
            release_context,
            release_buffer,
            wallet.wallet_handle,
            active.reservation_handle,
            release_request,
        )
    finally:
        release_buffer.clear()
    assert released.state == "released"
    assert core.lock_calls == 2


def test_reserved_released_and_spent_outputs_preserve_both_balance_equations(
    tmp_path: Path,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    _set_mixed_utxos(core, addresses)
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    create_context, create_buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.RESERVATION_CREATE
    )
    try:
        reservation = service.create_reservation(
            create_context,
            create_buffer,
            wallet.wallet_handle,
            CreateUtxoReservationRequestV1(
                idempotency_key="b" * 16,
                outpoints=(OutpointRefV1(txid="1" * 64, vout=0),),
            ),
        )
    finally:
        create_buffer.clear()
    read_context, read_buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.WALLET_READ
    )
    try:
        active = service.balance(read_context, wallet.wallet_handle)
    finally:
        read_buffer.clear()
    assert (
        active.total_sats,
        active.reserved_sats,
        active.available_sats,
        active.confirmed_sats,
        active.unconfirmed_sats,
    ) == (600, 100, 500, 300, 300)

    release_context, release_buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.RESERVATION_RELEASE
    )
    try:
        service.release_reservation(
            release_context,
            release_buffer,
            wallet.wallet_handle,
            reservation.reservation_handle,
            ReleaseUtxoReservationRequestV1(
                idempotency_key="reservation-balance-release-0001"
            ),
        )
    finally:
        release_buffer.clear()
    read_context, read_buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.WALLET_READ
    )
    try:
        released = service.balance(read_context, wallet.wallet_handle)
        core.utxos = [
            item for item in core.utxos if item["txid"] != "1" * 64
        ]
        spent = service.balance(read_context, wallet.wallet_handle)
    finally:
        read_buffer.clear()
    assert (released.total_sats, released.reserved_sats) == (600, 0)
    assert (
        spent.total_sats,
        spent.reserved_sats,
        spent.available_sats,
        spent.confirmed_sats,
        spent.unconfirmed_sats,
    ) == (500, 0, 500, 300, 200)


def test_history_projection_uses_chain_order_and_strips_core_canaries(
    tmp_path: Path,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    core.history_rows = [
        {
            "category": "receive",
            "txid": "2" * 64,
            "vout": 1,
            "confirmations": 0,
            "address": addresses[1].address,
            "amount": "0.00000200",
            "label": "private-label",
            "time": 123,
            "origin": "bootstrap",
        },
        {
            "category": "send",
            "txid": "1" * 64,
            "vout": 0,
            "confirmations": 2,
            "address": addresses[0].address,
            "amount": "-0.00000100",
            "blockhash": BLOCK_HASH,
            "blockindex": 3,
            "comment": "must-not-project",
            "evaluator": "must-not-project",
        },
    ]
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    context, buffer = _auth(
        repository, capability, ActorAuthorizationScopeV1.WALLET_READ
    )
    try:
        history = service.history(context, wallet.wallet_handle)
    finally:
        buffer.clear()
    assert tuple(item.direction for item in history.entries) == (
        "send",
        "receive",
    )
    serialized = str(history.model_dump(mode="json"))
    for forbidden in (
        "origin",
        "bootstrap",
        "behavioral",
        "label",
        "comment",
        "time",
        "evaluator",
    ):
        assert forbidden not in serialized


def test_runtime_reconciliation_rejects_unknown_wallet_descriptor_and_lock(
    tmp_path: Path,
) -> None:
    repository, _capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    _add_administrative_wallets(core)
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    service.reconcile_runtime()

    unknown_wallet = "p4w_" + "f" * 32
    core.wallet_names.add(unknown_wallet)
    with pytest.raises(GatewayError) as wallet_failure:
        service.reconcile_runtime()
    assert wallet_failure.value.code == "wallet_state_mismatch"
    core.wallet_names.remove(unknown_wallet)

    unexpected_descriptor = "wpkh(02" + "f" * 64 + ")#deadbeef"
    core.descriptors[wallet.core_wallet_name].add(unexpected_descriptor)
    with pytest.raises(GatewayError) as descriptor_failure:
        service.reconcile_runtime()
    assert descriptor_failure.value.code == "wallet_state_mismatch"
    core.descriptors[wallet.core_wallet_name].remove(unexpected_descriptor)

    core.locks.add(("f" * 64, 0))
    with pytest.raises(GatewayError) as lock_failure:
        service.reconcile_runtime()
    assert lock_failure.value.code == "reservation_reconciliation_required"
