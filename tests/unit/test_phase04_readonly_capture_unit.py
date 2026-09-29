"""Focused contract tests for the validation-only Phase 4 observer."""

from __future__ import annotations

import importlib.util
import hashlib
import json
import os
import sqlite3
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

from bitcoin_village.bitcoin_gateway.wallet_repository import ActorWalletRepository


SCRIPT = Path(__file__).resolve().parents[2] / "scripts/phase04_readonly_capture.py"
SPEC = importlib.util.spec_from_file_location("phase04_readonly_capture", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
capture = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(capture)
REAL_SIDECAR_STATE = capture._sidecar_state


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    path = tmp_path / "actor-wallets-v1.sqlite3"
    writer = sqlite3.connect(path, isolation_level=None)
    writer.execute("PRAGMA journal_mode=WAL")
    writer.execute("PRAGMA wal_autocheckpoint=0")
    ActorWalletRepository._create_schema(writer)
    columns = [row[1] for row in writer.execute("PRAGMA table_info(actor_wallet_meta)")]
    values = {name: "identity" for name in columns}
    values.update(singleton=1, schema_version="actor-wallet-repository-v1",
                  adoption_state="ADOPTED", next_repository_sequence=2,
                  terminal_fingerprint="rt_sha256:" + "a" * 64)
    writer.execute(
        "INSERT INTO actor_wallet_meta VALUES (" + ",".join("?" for _ in columns) + ")",
        [values[name] for name in columns],
    )
    for ordinal in range(15):
        writer.execute("INSERT INTO actor_principals VALUES (?,?,?,?)",
                       (ordinal, f"actor_{ordinal}", f"fingerprint_{ordinal}", "ADOPTED"))
    writer.execute("INSERT INTO actor_wallets VALUES (?,?,?,?,?,?)",
                   (0, 0, "handle", "p4w_" + "a" * 32, "ACTIVE", "fingerprint"))
    writer.execute("INSERT INTO actor_addresses VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (0, 0, "bootstrap", "bootstrap", 0, "address_handle", "bcrt1qexample",
                    "0014" + "a" * 40, "descriptor-private-canary", 0, 0, None, None, None))
    writer.execute("INSERT INTO actor_bootstrap_outpoints VALUES (?,?,?,?,?,?,?,?)",
                   (0, 0, "address_handle", "a" * 64, 0, 1_000_000,
                    "0014" + "a" * 40, 0))
    writer.execute("INSERT INTO actor_wallet_operations VALUES (?,?,?,?,?,?,?,?,?,?)",
                   ("operation", 0, 0, "create_reservation", "idem", "request",
                    "result", "COMMITTED", 1, "result-private-canary"))
    writer.execute("INSERT INTO utxo_reservations VALUES (?,?,?,?,?,?,?,?)",
                   ("reservation", 0, 0, "operation", "idem", "input", "ACTIVE", 1))
    writer.execute("INSERT INTO reserved_outpoints VALUES (?,?,?,?,?,?,?,?,?)",
                   ("reservation", 0, "a" * 64, 0, 1_000_000, "bcrt1qexample",
                    "0014" + "a" * 40, 1, 1))
    writer.execute("INSERT INTO actor_wallet_audit VALUES (?,?,?,?)",
                   (1, "audit", None, "payload-private-canary"))
    os.chmod(path, 0o600)
    for suffix in ("-wal", "-shm"):
        os.chmod(str(path) + suffix, 0o600)
    monkeypatch.setattr(capture, "DB", path)
    # A host-side writable WAL reader may update SQLite's shared-memory reader
    # marks. The actual observer is tested with a read-only Docker mount below.
    monkeypatch.setattr(capture, "_sidecar_state", lambda: {
        "": "fixture", "-wal": "fixture", "-shm": "fixture",
    })
    try:
        yield writer, path
    finally:
        writer.close()


def _summary() -> dict[str, object]:
    return capture.observe_repository()[0]


@pytest.fixture
def checkpointed_repository(repository, monkeypatch: pytest.MonkeyPatch) -> Path:
    writer, path = repository
    writer.close()
    assert not Path(str(path) + "-wal").exists()
    assert not Path(str(path) + "-shm").exists()
    monkeypatch.setattr(capture, "_sidecar_state", REAL_SIDECAR_STATE)
    return path


def test_clean_main_only_wal_commits_every_row_without_creating_sidecars(
        checkpointed_repository: Path):
    path = checkpointed_repository
    first = capture.canonical(_summary())
    second = capture.canonical(_summary())
    assert first == second
    summary = json.loads(first)
    assert {name: value["rows"] for name, value in summary["tables"].items()} == {
        "actor_wallet_meta": 1, "actor_principals": 15, "actor_wallets": 1,
        "actor_addresses": 1, "actor_bootstrap_outpoints": 1,
        "utxo_reservations": 1, "reserved_outpoints": 1,
        "actor_wallet_operations": 1, "actor_wallet_audit": 1,
    }
    physical_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    assert physical_hash.encode() not in first
    assert b"_db_sha256" not in first
    assert not Path(str(path) + "-wal").exists()
    assert not Path(str(path) + "-shm").exists()
    writer = sqlite3.connect(path)
    writer.execute("UPDATE actor_wallet_audit SET safe_audit_payload=?",
                   ("changed-after-first-capture",))
    writer.commit()
    writer.close()
    assert _summary()["repository_commitment"] != summary["repository_commitment"]


@pytest.mark.parametrize("suffix,size", [("-wal", 32), ("-shm", 32768)])
def test_main_only_mixed_sidecar_state_fails(checkpointed_repository: Path,
                                             suffix: str, size: int):
    sidecar = Path(str(checkpointed_repository) + suffix)
    sidecar.write_bytes(b"x" * size)
    sidecar.chmod(0o600)
    with pytest.raises(capture.CaptureError, match="sqlite_sidecar_unavailable"):
        _summary()


def test_missing_database_fails(checkpointed_repository: Path):
    checkpointed_repository.unlink()
    with pytest.raises(capture.CaptureError, match="sqlite_sidecar_unavailable"):
        _summary()


def test_main_only_persisted_wal_header_is_required(checkpointed_repository: Path):
    with checkpointed_repository.open("r+b") as handle:
        handle.seek(18)
        handle.write(b"\x01\x01")
    with pytest.raises(capture.CaptureError, match="sqlite_journal_mode_invalid"):
        _summary()


def test_main_only_db_change_during_observation_fails(checkpointed_repository: Path,
                                                      monkeypatch: pytest.MonkeyPatch):
    original = capture._table_commitment
    changed = False

    def change_main_file(name, columns, rows):
        nonlocal changed
        if not changed:
            changed = True
            with checkpointed_repository.open("ab") as handle:
                handle.write(b"physical-mutation")
        return original(name, columns, rows)

    monkeypatch.setattr(capture, "_table_commitment", change_main_file)
    with pytest.raises(capture.CaptureError, match="sqlite_sidecar_changed"):
        _summary()
    assert changed


@pytest.mark.parametrize("suffix,size", [("-wal", 32), ("-shm", 32768)])
def test_sidecar_appearing_during_immutable_observation_fails(
        checkpointed_repository: Path, monkeypatch: pytest.MonkeyPatch,
        suffix: str, size: int):
    original = capture._table_commitment
    sidecar = Path(str(checkpointed_repository) + suffix)

    def create_sidecar(name, columns, rows):
        if not sidecar.exists():
            sidecar.write_bytes(b"x" * size)
            sidecar.chmod(0o600)
        return original(name, columns, rows)

    monkeypatch.setattr(capture, "_table_commitment", create_sidecar)
    with pytest.raises(capture.CaptureError):
        _summary()
    assert sidecar.exists()


def test_transient_wal_creation_during_immutable_observation_fails(
        checkpointed_repository: Path, monkeypatch: pytest.MonkeyPatch):
    original = capture._table_commitment
    created = False

    def create_then_remove(name, columns, rows):
        nonlocal created
        if not created:
            created = True
            wal = Path(str(checkpointed_repository) + "-wal")
            wal.write_bytes(b"x" * 32)
            wal.unlink()
        return original(name, columns, rows)

    monkeypatch.setattr(capture, "_table_commitment", create_then_remove)
    with pytest.raises(capture.CaptureError, match="sqlite_sidecar_changed"):
        _summary()
    assert created


def test_immutable_reader_cannot_hide_committed_change(checkpointed_repository: Path,
                                                       monkeypatch: pytest.MonkeyPatch):
    original = capture._table_commitment
    changed = False

    def commit_after_meta_read(name, columns, rows):
        nonlocal changed
        if name == "actor_wallet_audit" and not changed:
            changed = True
            writer = sqlite3.connect(checkpointed_repository)
            writer.execute("UPDATE actor_wallet_meta SET next_repository_sequence=3")
            writer.commit()
            writer.close()
        return original(name, columns, rows)

    monkeypatch.setattr(capture, "_table_commitment", commit_after_meta_read)
    with pytest.raises(capture.CaptureError, match="sqlite_sidecar_changed"):
        _summary()
    assert changed
    assert not Path(str(checkpointed_repository) + "-wal").exists()
    assert not Path(str(checkpointed_repository) + "-shm").exists()


def test_main_only_guard_spans_repository_core_repository_sequence(
        checkpointed_repository: Path, monkeypatch: pytest.MonkeyPatch):
    phase3_content = {"synthetic": True}
    phase3_manifest_hash = "sha256:" + hashlib.sha256(
        capture.canonical(phase3_content)).hexdigest()
    phase3 = {"manifest": phase3_content, "manifest_hash": phase3_manifest_hash}
    phase4_content = {
        "phase3_manifest_hash": phase3_manifest_hash,
        "gateway_image_digest": "sha256:" + "a" * 64,
        "source_tree_oid": "b" * 40, "scenario_id": "synthetic",
    }
    phase4 = {"manifest": phase4_content, "manifest_hash": "sha256:" +
              hashlib.sha256(capture.canonical(phase4_content)).hexdigest()}
    artifacts = {
        capture.PHASE3_MANIFEST: ("phase3-physical", phase3),
        capture.PHASE4_MANIFEST: ("phase4-physical", phase4),
    }
    monkeypatch.setattr(capture.os, "statvfs", lambda _: SimpleNamespace(f_flag=os.ST_RDONLY))
    monkeypatch.setattr(capture, "_artifact_json", lambda path, *_: artifacts[path])
    monkeypatch.setattr(capture, "file_commitment", lambda path, *_: (
        ("journal-physical" if path == capture.PHASE3_JOURNAL else artifacts[path][0]), b""))
    private = {"actor_wallet_meta": [{**phase4_content,
                "source_inventory_sha256": "synthetic", "implementation_base_commit": "synthetic"}]}
    calls = 0

    def repository_observation():
        nonlocal calls
        calls += 1
        if calls == 1:
            writer = sqlite3.connect(checkpointed_repository)
            writer.execute("UPDATE actor_wallet_meta SET next_repository_sequence=3")
            writer.commit()
            writer.close()
        return {"repository_commitment": "same-logical-result"}, private

    monkeypatch.setattr(capture, "observe_repository", repository_observation)
    monkeypatch.setattr(capture, "ReadonlyCore", lambda: object())
    monkeypatch.setattr(capture, "observe_core", lambda *_: {"core": "stable"})
    with pytest.raises(capture.CaptureError, match="repository_changed_during_capture"):
        capture.observe()
    assert calls == 3


def test_canonical_output_and_row_order_are_deterministic(repository):
    first = capture.canonical(_summary())
    second = capture.canonical(_summary())
    assert first == second
    rows = [(1, "a"), (2, "b")]
    assert capture._table_commitment("actor_wallet_audit", ["one", "two"], rows) == (
        capture._table_commitment("actor_wallet_audit", ["one", "two"], list(reversed(rows)))
    )


def test_all_nine_tables_and_all_columns_are_committed(repository):
    writer, _ = repository
    summary = _summary()
    assert set(summary["tables"]) == set(capture.TABLES)
    for table in capture.TABLES:
        columns = [row[1] for row in writer.execute(f'PRAGMA table_info("{table}")')]
        row = writer.execute(f'SELECT * FROM "{table}" LIMIT 1').fetchone()
        assert row is not None
        baseline = capture._table_commitment(table, columns, [row])
        for index, value in enumerate(row):
            altered = list(row)
            altered[index] = (value + 1 if type(value) is int else "changed"
                              if value is None else str(value) + "-changed")
            assert capture._table_commitment(table, columns, [tuple(altered)]) != baseline
        assert capture._table_commitment(table, columns + ["new"], [(*row, None)]) != baseline


@pytest.mark.parametrize("table,column,value", [
    ("actor_principals", "capability_fingerprint", "changed-fingerprint"),
    ("actor_wallets", "descriptor_set_fingerprint", "changed-wallet-fingerprint"),
    ("actor_addresses", "public_descriptor", "changed-descriptor"),
    ("actor_bootstrap_outpoints", "value_sats", 1_000_001),
    ("actor_wallet_operations", "result_json", "changed-result"),
    ("utxo_reservations", "input_sha256", "changed-input"),
    ("reserved_outpoints", "value_sats", 1_000_001),
    ("actor_wallet_audit", "safe_audit_payload", "changed-audit"),
    ("actor_wallet_meta", "next_repository_sequence", 3),
])
def test_protected_row_mutation_changes_logical_commitment(repository, table, column, value):
    writer, _ = repository
    before = _summary()["repository_commitment"]
    writer.execute(f'UPDATE "{table}" SET "{column}"=? WHERE rowid=(SELECT rowid FROM "{table}" LIMIT 1)',
                   (value,))
    assert _summary()["repository_commitment"] != before


def test_schema_change_changes_commitment(repository):
    writer, _ = repository
    before = _summary()["repository_commitment"]
    writer.execute("ALTER TABLE actor_wallet_audit ADD COLUMN added_field TEXT")
    assert _summary()["repository_commitment"] != before


@pytest.mark.parametrize("table,state", [
    ("actor_wallet_operations", "PREPARING"),
    ("utxo_reservations", "PREPARING"),
    ("utxo_reservations", "RELEASING"),
])
def test_transitional_state_fails_without_reconciliation(repository, monkeypatch, table, state):
    writer, _ = repository
    from bitcoin_village.bitcoin_gateway.actor_wallets import ActorWalletService
    monkeypatch.setattr(ActorWalletService, "reconcile_runtime",
                        lambda self: pytest.fail("reconciliation was called"))
    writer.execute(f'UPDATE "{table}" SET state=?', (state,))
    with pytest.raises(capture.CaptureError, match="transitional_or_invalid_state"):
        _summary()


def test_mutating_rpc_is_unavailable():
    client = capture.ReadonlyCore.__new__(capture.ReadonlyCore)
    for method in ("lockunspent", "createwallet", "sendrawtransaction",
                   "walletcreatefundedpsbt", "generatetoaddress", "setmocktime"):
        with pytest.raises(capture.CaptureError, match="rpc_forbidden"):
            client.call(method)
    assert "lockunspent" not in capture.RPC_ALLOWLIST


def test_blob_and_decimal_canonicalization():
    first = capture._table_commitment("actor_wallet_audit", ["blob"], [(b"\x00\xff",)])
    assert first != capture._table_commitment("actor_wallet_audit", ["blob"], [(b"\x00\xfe",)])
    assert capture.btc_sats(Decimal("1.23456789")) == 123_456_789
    with pytest.raises(capture.CaptureError, match="core_amount_invalid"):
        capture.btc_sats(Decimal("0.000000001"))


class FakeCore:
    def __init__(self, amounts: dict[str, int], balance: str = "1.00000000",
                 locked: bool = False):
        self.amounts = amounts
        self.balance = balance
        self.locked = locked
        self.calls: list[str] = []

    def call(self, method, params=None, wallet=None):
        assert method in capture.RPC_ALLOWLIST
        self.calls.append(method)
        if method == "getblockchaininfo":
            return {"chain": "regtest", "blocks": 102, "bestblockhash": "b" * 64}
        if method == "getmempoolinfo":
            return {"size": 0}
        if method == "listwallets":
            return self.names
        if method == "listwalletdir":
            return {"wallets": [{"name": name} for name in self.names]}
        if method == "getwalletinfo":
            return {"walletname": wallet, "descriptors": True,
                    "private_keys_enabled": True, "unlocked_until": 0, "format": "sqlite"}
        if method == "listdescriptors":
            return {"wallet_name": wallet, "descriptors": [{"desc": "wpkh(xpub-example)"}]}
        if method == "getbalances":
            return {"mine": {"trusted": Decimal(self.balance)}}
        if method == "listunspent":
            return self.unspent_by_wallet.get(wallet, [])
        if method == "listtransactions":
            return []
        if method == "listlockunspent":
            return [{"txid": "a" * 64, "vout": 0}] if self.locked and wallet == self.names[0] else []
        if method == "getaddressinfo":
            return {"address": params[0], "ismine": True, "desc": "wpkh(xpub-example)"}
        if method == "gettxout":
            return {"value": Decimal(self.amounts[params[0]]) / 100_000_000,
                    "confirmations": 1, "scriptPubKey": {"hex": "0014" + "a" * 40}}
        raise AssertionError(method)


def core_fixture():
    actor_names = ["p4w_" + format(index, "032x") for index in range(15)]
    private = {"actor_wallets": [{"actor_ordinal": index, "wallet_ordinal": 0,
                                   "core_wallet_name": name}
                                  for index, name in enumerate(actor_names)],
               "actor_addresses": [], "actor_bootstrap_outpoints": [],
               "utxo_reservations": [], "reserved_outpoints": []}
    rows = []
    for index in range(61):
        rows.append({"txid": format(index + 1, "064x"), "vout": 0,
                     "value_sats": (14_000_000 if index == 0 else
                                    18_000_000 if index == 60 else 2_000_000),
                     "script_pub_key": "0014" + "a" * 40,
                     "classification": ("government_economic_v1" if index == 0
                                        else "direct_actor_economic_v1")})
    manifest = {"manifest": {
        "scenario_id": "closed_supply_150m_v1", "best_block_hash": "b" * 64,
        "technical_mining_destination": {"address": "bcrt1qtechnical"},
        "technical_change_destination": {"address": "bcrt1qchange"},
        "government_destination": {"address": "bcrt1qgovernment"},
        "utxos": rows, "supply": {"total_economic_supply_sats": 150_000_000,
                                   "government_economic_sats": 14_000_000,
                                   "actor_economic_sats": 136_000_000,
                                   "temporary_test_economic_sats": 0},
    }}
    fake = FakeCore({row["txid"]: row["value_sats"] for row in rows})
    fake.names = actor_names + [capture._wallet_name("closed_supply_150m_v1", name)
                                for name in ("technical_mining_v1", "government_treasury_v1")]
    fake.unspent_by_wallet = {name: [] for name in fake.names}
    for index, row in enumerate(rows):
        wallet = fake.names[-1] if index == 0 else actor_names[(index - 1) // 4]
        fake.unspent_by_wallet[wallet].append({
            "txid": row["txid"], "vout": 0,
            "amount": Decimal(row["value_sats"]) / 100_000_000,
            "scriptPubKey": row["script_pub_key"],
        })
        if index:
            private["actor_bootstrap_outpoints"].append({
                "actor_ordinal": (index - 1) // 4, "wallet_ordinal": 0,
                "txid": row["txid"], "vout": 0,
                "value_sats": row["value_sats"],
                "script_pubkey_hex": row["script_pub_key"],
            })
    return fake, private, manifest


def test_core_lock_mismatch_fails_observationally():
    fake, private, manifest = core_fixture()
    private["utxo_reservations"].append({"reservation_handle": "r", "state": "ACTIVE",
                                         "actor_ordinal": 0, "wallet_ordinal": 0})
    private["reserved_outpoints"].append({"reservation_handle": "r", "txid": "a" * 64,
                                           "vout": 0})
    with pytest.raises(capture.CaptureError, match="core_lock_mismatch"):
        capture.observe_core(fake, private, manifest)
    assert all(method in capture.RPC_ALLOWLIST for method in fake.calls)


def test_core_state_change_alters_normalized_commitment():
    fake, private, manifest = core_fixture()
    first = capture.observe_core(fake, private, manifest)
    fake.balance = "2.00000000"
    second = capture.observe_core(fake, private, manifest)
    assert first["wallets"] != second["wallets"]
    assert not ({"timestamp", "slot", "container_id", "hostname", "mtime"}
                & set(first))


def test_history_limit_fails_instead_of_hashing_truncated_history():
    fake, private, manifest = core_fixture()
    original = fake.call
    def truncated(method, params=None, wallet=None):
        if method == "listtransactions":
            return [{}] * capture.HISTORY_LIMIT
        return original(method, params, wallet)
    fake.call = truncated
    with pytest.raises(capture.CaptureError, match="wallet_state_invalid"):
        capture.observe_core(fake, private, manifest)


def test_observer_output_rejected_if_container_prints_private_text(monkeypatch, capsys):
    class Result:
        returncode = 0
        stdout = b"private-canary"
        stderr = b""
    monkeypatch.setattr(capture.subprocess, "run", lambda *args, **kwargs: Result())
    with pytest.raises(capture.CaptureError, match="observer_output_invalid"):
        capture._docker(["run", "--read-only"])
    assert "private-canary" not in str(capsys.readouterr())


def test_private_values_do_not_escape_errors_or_incomplete_output(tmp_path, capsys,
                                                                    monkeypatch):
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    output = private / "capture.json"
    monkeypatch.setattr(capture.os, "link", lambda *args, **kwargs: (_ for _ in ())
                        .throw(OSError("descriptor-private-canary")))
    with pytest.raises(capture.CaptureError, match="output_write_failed"):
        capture._write_private(output, b"result-private-canary")
    assert not output.exists()
    assert not list(private.iterdir())
    assert "private-canary" not in json.dumps(capsys.readouterr()._asdict())


def test_invalid_cli_argument_cannot_echo_private_value(monkeypatch, capsys):
    monkeypatch.setattr(capture.sys, "argv", ["capture.py", "capture", "--project-name",
                                           "private-canary", "--output", "/tmp/invalid"])
    assert capture.main() == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == "phase04_readonly_capture_failed\n"


def test_capture_cli_passes_project_and_private_output_without_slot_metadata(monkeypatch, tmp_path):
    calls = []
    output = tmp_path / "capture.json"
    monkeypatch.setattr(capture, "host_capture", lambda project, path: calls.append((project, path)))
    monkeypatch.setattr(capture.sys, "argv", ["capture.py", "capture", "--project-name",
                                           "bvs-p4-dev", "--output", str(output)])
    assert capture.main() == 0
    assert calls == [("bvs-p4-dev", output)]


def test_capture_output_inside_repository_must_be_ignored(tmp_path):
    with pytest.raises(capture.CaptureError, match="output_not_ignored"):
        capture._require_ignored_output(SCRIPT.parent / "unignored-capture.json")
    capture._require_ignored_output(tmp_path / "private-capture.json")
