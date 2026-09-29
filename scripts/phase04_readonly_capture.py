#!/usr/bin/env python3
"""Private, observational Phase 4 capture. No gateway service is instantiated.

The host sends this same file to the approved gateway image over stdin. The
container writes commitments into a separate private output mount; its stdout
and stderr never carry repository, wallet, or credential material.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import http.client
import json
import os
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tarfile
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import quote

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1] if __file__ != "<stdin>" else Path("/")
STATE_ROOT = Path("/var/lib/bitcoin-gateway")
DB = STATE_ROOT / "phase-04/actor-wallets-v1.sqlite3"
PHASE3_MANIFEST = STATE_ROOT / "bootstrap-manifest.json"
PHASE3_JOURNAL = STATE_ROOT / "bootstrap-journal.json"
PHASE4_MANIFEST = STATE_ROOT / "phase-04/actor-wallet-adoption-manifest-v1.json"
CREDENTIAL = Path("/run/secrets/bitcoin-gateway.env")
OBSERVATION = Path("/capture-output/observation.json")
TABLES = (
    "actor_wallet_meta",
    "actor_principals",
    "actor_wallets",
    "actor_addresses",
    "actor_bootstrap_outpoints",
    "utxo_reservations",
    "reserved_outpoints",
    "actor_wallet_operations",
    "actor_wallet_audit",
)
RPC_ALLOWLIST = frozenset({
    "getblockchaininfo", "getmempoolinfo", "listwallets", "listwalletdir",
    "getwalletinfo", "listdescriptors", "getbalances", "listunspent",
    "listlockunspent", "listtransactions", "getaddressinfo", "gettxout",
})
HISTORY_LIMIT = 100_000
SCHEMA_VERSION = "phase04-readonly-capture-v1"
PROJECT_RE = re.compile(r"(?:bvs-p4-dev|bvs-p4-test-[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])?)\Z")
WALLET_RE = re.compile(r"(?:w_[0-9a-f]{24}|p4w_[0-9a-f]{32})\Z")
HASH_RE = re.compile(r"sha256:[0-9a-f]{64}\Z")


class CaptureError(RuntimeError):
    """Fixed, non-sensitive capture rejection."""


def canonical(value: object) -> bytes:
    """The single ASCII JSON encoding for records and hash inputs."""
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def commitment(domain: str, value: object) -> str:
    return "sha256:" + hashlib.sha256(domain.encode("ascii") + b"\0" + canonical(value)).hexdigest()


def file_commitment(path: Path, limit: int) -> tuple[str, bytes]:
    try:
        metadata = path.lstat()
        if (not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1
                or metadata.st_uid != os.geteuid()
                or stat.S_IMODE(metadata.st_mode) != 0o600
                or not 0 < metadata.st_size <= limit):
            raise CaptureError("artifact_invalid")
        raw = path.read_bytes()
        if len(raw) != metadata.st_size:
            raise CaptureError("artifact_changed")
    except OSError:
        raise CaptureError("artifact_unavailable") from None
    return "sha256:" + hashlib.sha256(raw).hexdigest(), raw


def _sqlite_value(value: object) -> object:
    if value is None:
        return ["null"]
    if isinstance(value, bool):
        return ["boolean", value]
    if isinstance(value, bytes):
        return ["blob", value.hex()]
    if isinstance(value, int) and not isinstance(value, bool):
        return ["integer", value]
    if isinstance(value, str):
        return ["text", value]
    if isinstance(value, float):
        return ["real-hex", value.hex()]
    raise CaptureError("sqlite_type_invalid")


def _table_commitment(name: str, columns: list[str], rows: list[tuple[object, ...]]) -> str:
    encoded = [[_sqlite_value(value) for value in row] for row in rows]
    encoded.sort(key=canonical)
    return commitment("phase04-table-v1", {"name": name, "columns": columns, "rows": encoded})


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _sidecar_state() -> dict[str, tuple[int, int, int, int, int] | str]:
    """Accept an intact active WAL or a stable, clean main-only WAL database.

    The main-file digest is only a volatility guard, never a logical identity.
    """
    observed: dict[str, tuple[int, int, int, int, int] | str] = {}
    for suffix in ("", "-wal", "-shm"):
        path = Path(str(DB) + suffix)
        try:
            info = path.lstat()
        except FileNotFoundError:
            if suffix:
                continue
            raise CaptureError("sqlite_sidecar_unavailable") from None
        except OSError:
            raise CaptureError("sqlite_sidecar_unavailable") from None
        else:
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or info.st_uid != os.geteuid()
                    or stat.S_IMODE(info.st_mode) != 0o600):
                raise CaptureError("sqlite_sidecar_invalid")
            if suffix == "-wal" and info.st_size < 32:
                raise CaptureError("sqlite_wal_incomplete")
            if suffix == "-shm" and info.st_size < 32768:
                raise CaptureError("sqlite_shm_incomplete")
            observed[suffix] = _stat_identity(info)
    if set(observed) == {"", "-wal", "-shm"}:
        _validate_wal_structure()
    elif set(observed) == {""}:
        try:
            directory_before = DB.parent.lstat()
            if not stat.S_ISDIR(directory_before.st_mode):
                raise CaptureError("sqlite_sidecar_invalid")
            digest = hashlib.sha256()
            descriptor = os.open(DB, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            with os.fdopen(descriptor, "rb") as handle:
                if _stat_identity(os.fstat(handle.fileno())) != observed[""]:
                    raise CaptureError("sqlite_sidecar_changed")
                header = handle.read(100)
                # An immutable SQLite connection reports "delete" even when
                # the persisted database header says WAL. Inspect the header.
                if (len(header) != 100 or header[:16] != b"SQLite format 3\0"
                        or header[18:20] != b"\x02\x02"):
                    raise CaptureError("sqlite_journal_mode_invalid")
                digest.update(header)
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
                if _stat_identity(os.fstat(handle.fileno())) != observed[""]:
                    raise CaptureError("sqlite_sidecar_changed")
            if (_stat_identity(DB.lstat()) != observed[""]
                    or _stat_identity(DB.parent.lstat()) != _stat_identity(directory_before)):
                raise CaptureError("sqlite_sidecar_changed")
            for suffix in ("-wal", "-shm"):
                try:
                    Path(str(DB) + suffix).lstat()
                except FileNotFoundError:
                    continue
                raise CaptureError("sqlite_sidecar_changed")
            observed["_db_sha256"] = digest.hexdigest()
            observed["_directory"] = _stat_identity(directory_before)
        except OSError:
            raise CaptureError("sqlite_sidecar_unavailable") from None
    else:
        raise CaptureError("sqlite_sidecar_unavailable")
    return observed


def _wal_checksum(raw: bytes, byteorder: str, previous: tuple[int, int] = (0, 0)) -> tuple[int, int]:
    if len(raw) % 8:
        raise CaptureError("sqlite_wal_incomplete")
    first, second = previous
    for offset in range(0, len(raw), 8):
        left = int.from_bytes(raw[offset:offset + 4], byteorder)
        right = int.from_bytes(raw[offset + 4:offset + 8], byteorder)
        first = (first + left + second) & 0xFFFFFFFF
        second = (second + right + first) & 0xFFFFFFFF
    return first, second


def _validate_wal_structure() -> None:
    """Reject a torn or stale active WAL/index without changing either file.

    SQLite remains the authority for reading pages. This validation rejects
    cases where its recovery rules could silently stop before an intended
    committed frame. Trailing frames from a previous WAL reset are tolerated
    only when their salt differs from the current WAL generation.
    """
    try:
        db_header = DB.open("rb").read(20)
        wal = Path(str(DB) + "-wal").read_bytes()
        shm = Path(str(DB) + "-shm").read_bytes()
    except OSError:
        raise CaptureError("sqlite_sidecar_unavailable") from None
    if (len(db_header) != 20 or db_header[:16] != b"SQLite format 3\0"
            or len(wal) < 32 or len(shm) < 32768 or len(shm) % 32768
            or len(wal) > 256 * 1024 * 1024):
        raise CaptureError("sqlite_sidecar_invalid")
    magic = int.from_bytes(wal[:4], "big")
    if magic not in {0x377F0682, 0x377F0683}:
        raise CaptureError("sqlite_wal_invalid")
    order = "big" if magic == 0x377F0683 else "little"
    page_size = int.from_bytes(wal[8:12], "big")
    db_page_size = int.from_bytes(db_header[16:18], "big")
    db_page_size = 65536 if db_page_size == 1 else db_page_size
    if (int.from_bytes(wal[4:8], "big") != 3007000
            or page_size != db_page_size or page_size < 512
            or page_size > 65536 or page_size & (page_size - 1)
            or (len(wal) - 32) % (page_size + 24)
            or shm[:48] != shm[48:96]
            or int.from_bytes(shm[:4], sys.byteorder) != 3007000
            or shm[12] != 1 or shm[13] != (1 if order == "big" else 0)
            or int.from_bytes(shm[14:16], sys.byteorder)
            != (1 if page_size == 65536 else page_size)
            or shm[32:40] != wal[16:24]):
        raise CaptureError("sqlite_wal_invalid")
    state = _wal_checksum(wal[:24], order)
    if state != (int.from_bytes(wal[24:28], "big"),
                 int.from_bytes(wal[28:32], "big")):
        raise CaptureError("sqlite_wal_invalid")
    max_frame = int.from_bytes(shm[16:20], sys.byteorder)
    backfill = int.from_bytes(shm[96:100], sys.byteorder)
    available = (len(wal) - 32) // (page_size + 24)
    if max_frame > available or backfill > max_frame:
        raise CaptureError("sqlite_wal_incomplete")
    last_commit_size = 0
    for index in range(max_frame):
        start = 32 + index * (page_size + 24)
        frame = wal[start:start + page_size + 24]
        if (int.from_bytes(frame[:4], "big") == 0
                or frame[8:16] != wal[16:24]):
            raise CaptureError("sqlite_wal_invalid")
        state = _wal_checksum(frame[:8] + frame[24:], order, state)
        if state != (int.from_bytes(frame[16:20], "big"),
                     int.from_bytes(frame[20:24], "big")):
            raise CaptureError("sqlite_wal_invalid")
        last_commit_size = int.from_bytes(frame[4:8], "big")
    if (max_frame and last_commit_size == 0
            or max_frame < available and wal[32 + max_frame * (page_size + 24) + 8:
                                             32 + max_frame * (page_size + 24) + 16]
            == wal[16:24]
            or state != (int.from_bytes(shm[24:28], sys.byteorder),
                         int.from_bytes(shm[28:32], sys.byteorder))
            or (max_frame and last_commit_size
                != int.from_bytes(shm[20:24], sys.byteorder))):
        raise CaptureError("sqlite_wal_invalid")


def observe_repository() -> tuple[dict[str, object], dict[str, object]]:
    before = _sidecar_state()
    storage_keys = set(before)
    if storage_keys not in ({"", "-wal", "-shm"}, {"", "_db_sha256", "_directory"}):
        raise CaptureError("sqlite_sidecar_unavailable")
    active_wal = storage_keys == {"", "-wal", "-shm"}
    connection: sqlite3.Connection | None = None
    try:
        # Main-only WAL needs immutable=1 to avoid creating sidecars. The
        # physical guard independently verifies immutability before and after.
        uri = DB.as_uri() + ("?mode=ro" if active_wal else "?mode=ro&immutable=1")
        connection = sqlite3.connect(uri, uri=True,
                                     isolation_level=None, timeout=2)
        connection.execute("PRAGMA query_only=ON")
        connection.execute("BEGIN")
        mode = connection.execute("PRAGMA journal_mode").fetchone()
        if active_wal and (mode is None or mode[0].lower() != "wal"):
            raise CaptureError("sqlite_journal_mode_invalid")
        schema_rows = connection.execute(
            "SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name,tbl_name"
        ).fetchall()
        actual_tables = {row[1] for row in schema_rows if row[0] == "table"}
        if actual_tables != set(TABLES):
            raise CaptureError("sqlite_tables_invalid")
        table_records: dict[str, dict[str, object]] = {}
        private: dict[str, object] = {}
        definitions: dict[str, object] = {}
        for name in TABLES:
            # Names are compile-time constants; no caller-controlled SQL exists.
            column_rows = connection.execute(f'PRAGMA table_xinfo("{name}")').fetchall()
            if any(row[6] != 0 for row in column_rows):
                raise CaptureError("sqlite_hidden_column_invalid")
            columns = [row[1] for row in column_rows if row[6] == 0]
            if not columns or len(columns) != len(set(columns)):
                raise CaptureError("sqlite_columns_invalid")
            cursor = connection.execute(f'SELECT * FROM "{name}"')
            if [item[0] for item in cursor.description] != columns:
                raise CaptureError("sqlite_columns_invalid")
            rows = cursor.fetchall()
            definitions[name] = column_rows
            table_records[name] = {
                "rows": len(rows),
                "commitment": _table_commitment(name, columns, rows),
            }
            private[name] = [dict(zip(columns, row, strict=True)) for row in rows]
        schema_hash = commitment("phase04-schema-v1", {
            "sqlite_master": schema_rows, "table_xinfo": definitions,
        })
        meta = private["actor_wallet_meta"]
        principals = private["actor_principals"]
        operations = private["actor_wallet_operations"]
        reservations = private["utxo_reservations"]
        if (len(meta) != 1 or meta[0].get("schema_version") != "actor-wallet-repository-v1"
                or meta[0].get("adoption_state") != "ADOPTED"
                or len(principals) != 15
                or any(row.get("adoption_status") != "ADOPTED" for row in principals)
                or any(row.get("state") != "COMMITTED" for row in operations)
                or any(row.get("state") not in {"ACTIVE", "RELEASED"} for row in reservations)):
            raise CaptureError("transitional_or_invalid_state")
        summary = {
            "schema_commitment": schema_hash,
            "tables": table_records,
            "repository_commitment": commitment("phase04-repository-v1", {
                "schema": schema_hash, "tables": table_records,
            }),
            "adoption_state": "ADOPTED",
            "transitional_operation_count": 0,
            "transitional_reservation_count": 0,
        }
        connection.execute("COMMIT")
    except (sqlite3.Error, ValueError, TypeError):
        raise CaptureError("sqlite_observation_failed") from None
    finally:
        if connection is not None:
            connection.close()
    if before != _sidecar_state():
        raise CaptureError("sqlite_sidecar_changed")
    return summary, private


def btc_sats(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, (Decimal, int, str)):
        raise CaptureError("core_amount_invalid")
    try:
        amount = Decimal(str(value)) * 100_000_000
    except (InvalidOperation, ValueError):
        raise CaptureError("core_amount_invalid") from None
    if not amount.is_finite() or amount != amount.to_integral_value():
        raise CaptureError("core_amount_invalid")
    return int(amount)


def normalize_rpc(value: object) -> object:
    if isinstance(value, Decimal):
        return {"btc_sats": btc_sats(value)}
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, list):
        return [normalize_rpc(item) for item in value]
    if isinstance(value, dict) and all(isinstance(key, str) for key in value):
        return {key: normalize_rpc(item) for key, item in value.items()}
    raise CaptureError("core_response_invalid")


class ReadonlyCore:
    def __init__(self, credential: Path = CREDENTIAL, host: str = "bitcoin-core") -> None:
        _, raw = file_commitment(credential, 64 * 1024)
        try:
            fields = {}
            for line in raw.decode("utf-8").splitlines():
                if not line or line.startswith("#"):
                    continue
                name, separator, value = line.partition("=")
                if not separator or name in fields or not value:
                    raise CaptureError("credential_invalid")
                fields[name] = value
            if set(fields) != {"BITCOIN_CORE_RPC_USER", "BITCOIN_CORE_RPC_PASSWORD"}:
                raise CaptureError("credential_invalid")
            token = base64.b64encode((fields["BITCOIN_CORE_RPC_USER"] + ":"
                                      + fields["BITCOIN_CORE_RPC_PASSWORD"]).encode()).decode("ascii")
        except (UnicodeError, ValueError):
            raise CaptureError("credential_invalid") from None
        self._header = "Basic " + token
        self._host = host
        self._sequence = 0

    def call(self, method: str, params: list[object] | None = None,
             wallet: str | None = None) -> object:
        if method not in RPC_ALLOWLIST:
            raise CaptureError("rpc_forbidden")
        if wallet is not None and WALLET_RE.fullmatch(wallet) is None:
            raise CaptureError("wallet_name_invalid")
        self._sequence += 1
        request_id = f"readonly-{self._sequence}"
        body = canonical({"jsonrpc": "2.0", "id": request_id,
                          "method": method, "params": params or []})
        path = "/" if wallet is None else "/wallet/" + quote(wallet, safe="")
        connection = http.client.HTTPConnection(self._host, 18443, timeout=10)
        try:
            connection.request("POST", path, body=body, headers={
                "Authorization": self._header, "Content-Type": "application/json",
                "Accept": "application/json", "Connection": "close",
            })
            response = connection.getresponse()
            if response.status != 200:
                raise CaptureError("core_rpc_failed")
            raw = response.read(8 * 1024 * 1024 + 1)
            if len(raw) > 8 * 1024 * 1024:
                raise CaptureError("core_response_oversized")
            envelope = json.loads(raw, parse_float=Decimal)
            if (not isinstance(envelope, dict) or envelope.get("id") != request_id
                    or envelope.get("error") is not None or "result" not in envelope):
                raise CaptureError("core_rpc_failed")
            return envelope["result"]
        except (OSError, http.client.HTTPException, ValueError, UnicodeError):
            raise CaptureError("core_rpc_failed") from None
        finally:
            connection.close()


def _wallet_name(scenario: str, identity: str) -> str:
    raw = b"bvs-phase03-wallet-name-v1\0" + scenario.encode("ascii") + b"\0" + identity.encode("ascii")
    return "w_" + hashlib.sha256(raw).hexdigest()[:24]


def _sorted_commitment(domain: str, rows: list[object]) -> str:
    return commitment(domain, sorted(rows, key=canonical))


def _outpoint(item: dict[str, object]) -> tuple[str, int]:
    txid, vout = item.get("txid"), item.get("vout")
    if (not isinstance(txid, str) or re.fullmatch(r"[0-9a-f]{64}", txid) is None
            or type(vout) is not int or vout < 0):
        raise CaptureError("outpoint_invalid")
    return txid, vout


def _expected_locks(private: dict[str, object]) -> dict[str, set[tuple[str, int]]]:
    wallets = private["actor_wallets"]
    reservations = {row["reservation_handle"]: row for row in private["utxo_reservations"]}
    by_coordinate = {(row["actor_ordinal"], row["wallet_ordinal"]): row["core_wallet_name"]
                     for row in wallets}
    expected = {name: set() for name in by_coordinate.values()}
    for row in private["reserved_outpoints"]:
        reservation = reservations.get(row["reservation_handle"])
        if reservation is None:
            raise CaptureError("reservation_invalid")
        if reservation["state"] == "ACTIVE":
            name = by_coordinate.get((reservation["actor_ordinal"],
                                      reservation["wallet_ordinal"]))
            if name is None:
                raise CaptureError("reservation_invalid")
            expected[name].add(_outpoint(row))
    return expected


def observe_core(core: ReadonlyCore, private: dict[str, object],
                 phase3: dict[str, object]) -> dict[str, object]:
    manifest = phase3["manifest"]
    scenario = manifest["scenario_id"]
    info = core.call("getblockchaininfo")
    mempool = core.call("getmempoolinfo")
    if (not isinstance(info, dict) or info.get("chain") != "regtest"
            or info.get("blocks") != 102
            or info.get("bestblockhash") != manifest["best_block_hash"]
            or not isinstance(mempool, dict) or mempool.get("size") != 0):
        raise CaptureError("chain_mismatch")
    actor_names = [row["core_wallet_name"] for row in private["actor_wallets"]]
    admin_names = [_wallet_name(scenario, identity) for identity in
                   ("technical_mining_v1", "government_treasury_v1")]
    names = actor_names + admin_names
    if len(names) != len(set(names)) or len(actor_names) < 15:
        raise CaptureError("wallet_inventory_invalid")
    loaded = core.call("listwallets")
    on_disk = core.call("listwalletdir")
    if (not isinstance(loaded, list) or not isinstance(on_disk, dict)
            or not isinstance(on_disk.get("wallets"), list)):
        raise CaptureError("wallet_inventory_invalid")
    disk_names = [row.get("name") for row in on_disk["wallets"] if isinstance(row, dict)]
    if (len(disk_names) != len(on_disk["wallets"]) or len(loaded) != len(set(loaded))
            or len(disk_names) != len(set(disk_names))
            or set(loaded) != set(names) or set(disk_names) != set(names)):
        raise CaptureError("wallet_inventory_invalid")
    expected_locks = _expected_locks(private)
    wallet_by_coordinate = {
        (row["actor_ordinal"], row["wallet_ordinal"]): row["core_wallet_name"]
        for row in private["actor_wallets"]
    }
    bootstrap_rows = private["actor_bootstrap_outpoints"]
    if (len(bootstrap_rows) != 60
            or sum(row["value_sats"] for row in bootstrap_rows) != 136_000_000):
        raise CaptureError("bootstrap_outpoints_invalid")
    expected_bootstrap: dict[str, dict[tuple[str, int], dict[str, object]]] = {
        name: {} for name in names
    }
    for row in bootstrap_rows:
        name = wallet_by_coordinate.get((row["actor_ordinal"], row["wallet_ordinal"]))
        if name is None:
            raise CaptureError("bootstrap_outpoints_invalid")
        expected_bootstrap[name][_outpoint(row)] = row
    government_output = [row for row in manifest["utxos"]
                         if row["classification"] == "government_economic_v1"]
    supply = manifest["supply"]
    if (len(government_output) != 1
            or government_output[0]["value_sats"] != 14_000_000
            or supply.get("government_economic_sats") != 14_000_000
            or supply.get("actor_economic_sats") != 136_000_000
            or supply.get("temporary_test_economic_sats") != 0):
        raise CaptureError("economic_equation_invalid")
    expected_bootstrap[admin_names[1]][_outpoint(government_output[0])] = government_output[0]
    addresses: dict[str, list[str]] = {name: [] for name in names}
    for row in private["actor_addresses"]:
        name = next((wallet["core_wallet_name"] for wallet in private["actor_wallets"]
                     if (wallet["actor_ordinal"], wallet["wallet_ordinal"])
                     == (row["actor_ordinal"], row["wallet_ordinal"])), None)
        if name is None:
            raise CaptureError("address_owner_invalid")
        addresses[name].append(row["address"])
    addresses[admin_names[0]] += [manifest["technical_mining_destination"]["address"],
                                   manifest["technical_change_destination"]["address"]]
    addresses[admin_names[1]].append(manifest["government_destination"]["address"])
    wallet_records = []
    all_locks = []
    all_utxos = []
    for name in names:
        walletinfo = core.call("getwalletinfo", wallet=name)
        descriptors = core.call("listdescriptors", [False], wallet=name)
        balances = core.call("getbalances", wallet=name)
        unspent = core.call("listunspent", [0, 9_999_999, [], True], wallet=name)
        locks = core.call("listlockunspent", wallet=name)
        history = core.call("listtransactions", ["*", HISTORY_LIMIT, 0, False], wallet=name)
        if (not isinstance(walletinfo, dict) or walletinfo.get("walletname") != name
                or walletinfo.get("descriptors") is not True
                or walletinfo.get("private_keys_enabled") is not True
                or walletinfo.get("unlocked_until", 0) != 0
                or walletinfo.get("scanning", False) is not False
                or not isinstance(descriptors, dict) or not isinstance(balances, dict)
                or not isinstance(unspent, list) or not isinstance(locks, list)
                or not isinstance(history, list) or len(history) >= HISTORY_LIMIT):
            raise CaptureError("wallet_state_invalid")
        lock_set = {_outpoint(row) for row in locks if isinstance(row, dict)}
        if len(lock_set) != len(locks) or lock_set != expected_locks.get(name, set()):
            raise CaptureError("core_lock_mismatch")
        spendable = {_outpoint(row): row for row in unspent if isinstance(row, dict)}
        if len(spendable) != len(unspent) or set(spendable) & lock_set:
            raise CaptureError("wallet_utxo_invalid")
        for outpoint, expected in expected_bootstrap[name].items():
            if outpoint not in spendable and outpoint not in lock_set:
                raise CaptureError("bootstrap_outpoint_missing_from_wallet")
            if outpoint in spendable:
                current = spendable[outpoint]
                if (btc_sats(current.get("amount")) != expected["value_sats"]
                        or current.get("scriptPubKey")
                        != (expected.get("script_pubkey_hex")
                            or expected.get("script_pub_key"))):
                    raise CaptureError("bootstrap_outpoint_wallet_mismatch")
        address_info = []
        for address in sorted(set(addresses[name])):
            result = core.call("getaddressinfo", [address], wallet=name)
            if (not isinstance(result, dict) or result.get("address") != address
                    or result.get("ismine") is not True):
                raise CaptureError("address_owner_invalid")
            address_info.append(normalize_rpc(result))
        for row in unspent:
            if not isinstance(row, dict):
                raise CaptureError("wallet_state_invalid")
            all_utxos.append({"wallet": name, "utxo": normalize_rpc(row)})
        for txid, vout in lock_set:
            current = core.call("gettxout", [txid, vout, True])
            if current is None:
                raise CaptureError("locked_outpoint_spent")
            all_utxos.append({"wallet": name, "locked_outpoint": [txid, vout],
                              "txout": normalize_rpc(current)})
        all_locks.append({"wallet": name, "outpoints": sorted(lock_set)})
        stable_walletinfo = {key: value for key, value in walletinfo.items()
                             if key not in {"unlocked_until", "scanning"}}
        descriptor_state = normalize_rpc(descriptors)
        if isinstance(descriptor_state.get("descriptors"), list):
            descriptor_state["descriptors"] = sorted(descriptor_state["descriptors"],
                                                     key=canonical)
        wallet_records.append({
            "wallet_identity_commitment": commitment("phase04-wallet-name-v1", name),
            "state_commitment": commitment("phase04-wallet-state-v1", {
                "walletinfo": normalize_rpc(stable_walletinfo),
                "descriptors": descriptor_state,
                "balances": normalize_rpc(balances),
                "unspent": sorted((normalize_rpc(item) for item in unspent), key=canonical),
                "locks": sorted(lock_set),
                "history": sorted((normalize_rpc(item) for item in history), key=canonical),
                "address_info": address_info,
            }),
        })
    wallet_records.sort(key=lambda item: item["wallet_identity_commitment"])
    economic = []
    for row in manifest["utxos"]:
        if row["classification"] not in {"government_economic_v1", "direct_actor_economic_v1"}:
            continue
        current = core.call("gettxout", [row["txid"], row["vout"], True])
        script = current.get("scriptPubKey") if isinstance(current, dict) else None
        if (not isinstance(current, dict) or not isinstance(script, dict)
                or btc_sats(current.get("value")) != row["value_sats"]
                or script.get("hex") != row["script_pub_key"]
                or current.get("confirmations") != 1):
            raise CaptureError("economic_output_mismatch")
        economic.append({"expected": row, "live": normalize_rpc(current)})
    if (len(economic) != 61
            or sum(row["expected"]["value_sats"] for row in economic) != 150_000_000
            or manifest["supply"]["total_economic_supply_sats"] != 150_000_000):
        raise CaptureError("economic_equation_invalid")
    return {
        "chain_height": 102, "best_block_hash": info["bestblockhash"],
        "mempool_size": 0, "economic_output_count": 61,
        "economic_sats": 150_000_000,
        "chain_commitment": commitment("phase04-chain-v1", {
            "height": info["blocks"], "bestblockhash": info["bestblockhash"],
            "mempool_size": mempool["size"],
        }),
        "economic_output_commitment": _sorted_commitment("phase04-economic-v1", economic),
        "wallet_count": len(names),
        "wallet_set_commitment": _sorted_commitment("phase04-wallet-set-v1", names),
        "wallets": wallet_records,
        "complete_utxo_commitment": _sorted_commitment("phase04-utxos-v1", all_utxos),
        "persistent_lock_commitment": _sorted_commitment("phase04-locks-v1", all_locks),
    }


def _artifact_json(path: Path, limit: int, envelope_kind: str) -> tuple[str, dict[str, object]]:
    digest, raw = file_commitment(path, limit)
    try:
        value = json.loads(raw)
        if not isinstance(value, dict) or value.get("schema_version") != envelope_kind:
            raise CaptureError("artifact_invalid")
    except (UnicodeError, ValueError):
        raise CaptureError("artifact_invalid") from None
    return digest, value


def observe() -> dict[str, object]:
    if (not os.statvfs(STATE_ROOT).f_flag & os.ST_RDONLY
            or not os.statvfs(CREDENTIAL).f_flag & os.ST_RDONLY
            or not os.statvfs(Path("/")).f_flag & os.ST_RDONLY):
        raise CaptureError("readonly_boundary_missing")
    phase3_hash, phase3 = _artifact_json(PHASE3_MANIFEST, 16 * 1024 * 1024,
                                          "bootstrap-manifest-envelope-v1")
    journal_hash, _ = file_commitment(PHASE3_JOURNAL, 4 * 1024 * 1024)
    phase4_hash, phase4 = _artifact_json(PHASE4_MANIFEST, 1024 * 1024,
                                          "actor-wallet-adoption-manifest-envelope-v1")
    # Phase 3/4 envelope hashes use original no-domain canonicalization.
    for envelope in (phase3, phase4):
        content = envelope.get("manifest")
        declared = envelope.get("manifest_hash")
        if (not isinstance(content, dict) or not isinstance(declared, str)
                or declared != "sha256:" + hashlib.sha256(canonical(content)).hexdigest()):
            raise CaptureError("artifact_invalid")
    storage_before = _sidecar_state()
    repo_a, private_a = observe_repository()
    meta = private_a["actor_wallet_meta"][0]
    adopted = phase4["manifest"]
    if (meta["phase3_manifest_hash"] != phase3["manifest_hash"]
            or adopted.get("phase3_manifest_hash") != phase3["manifest_hash"]
            or adopted.get("gateway_image_digest") != meta["gateway_image_digest"]
            or adopted.get("source_tree_oid") != meta["source_tree_oid"]
            or adopted.get("scenario_id") != meta["scenario_id"]):
        raise CaptureError("artifact_repository_mismatch")
    sidecars_before_core = _sidecar_state()
    client = ReadonlyCore()
    core_a = observe_core(client, private_a, phase3)
    repo_b, private_b = observe_repository()
    core_b = observe_core(client, private_b, phase3)
    repo_c, _ = observe_repository()
    phase3_after, _ = file_commitment(PHASE3_MANIFEST, 16 * 1024 * 1024)
    journal_after, _ = file_commitment(PHASE3_JOURNAL, 4 * 1024 * 1024)
    phase4_after, _ = file_commitment(PHASE4_MANIFEST, 1024 * 1024)
    storage_after = _sidecar_state()
    if (repo_a != repo_b or repo_b != repo_c or core_a != core_b
            or storage_before != storage_after
            or sidecars_before_core != storage_after
            or (phase3_hash, journal_hash, phase4_hash)
            != (phase3_after, journal_after, phase4_after)):
        raise CaptureError("repository_changed_during_capture")
    return {
        "schema_version": SCHEMA_VERSION,
        "image_digest": meta["gateway_image_digest"],
        "source_tree_oid": meta["source_tree_oid"],
        "source_inventory_sha256": meta["source_inventory_sha256"],
        "implementation_base_commit": meta["implementation_base_commit"],
        "phase3": {"checkpoint_commitment": phase3_hash,
                   "journal_commitment": journal_hash},
        "phase4": {"adoption_manifest_commitment": phase4_hash, **repo_a},
        "core": core_a,
    }


def _write_private(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        raise CaptureError("output_exists")
    temporary = path.with_name("." + path.name + ".capture-new")
    descriptor = -1
    published = False
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                             | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            descriptor = -1
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temporary, path, follow_symlinks=False)
        published = True
        temporary.unlink()
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except OSError:
        if published:
            path.unlink(missing_ok=True)
        raise CaptureError("output_write_failed") from None
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)


def _docker(arguments: list[str], *, input_bytes: bytes | None = None,
            timeout: int = 600) -> bytes:
    try:
        result = subprocess.run(["docker", *arguments], input=input_bytes,
                                capture_output=True, timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        raise CaptureError("docker_unavailable") from None
    if result.returncode != 0:
        raise CaptureError("docker_rejected")
    if arguments and arguments[0] == "run" and (result.stdout or result.stderr):
        raise CaptureError("observer_output_invalid")
    return result.stdout


def _docker_json(arguments: list[str]) -> object:
    try:
        return json.loads(_docker(arguments))
    except (UnicodeError, ValueError):
        raise CaptureError("docker_response_invalid") from None


def _approved_image_config(expected_manifest: str) -> str:
    archive = ROOT / ".tools/phase-04/build-output/gateway-a.oci.tar"
    try:
        with tarfile.open(archive, "r") as bundle:
            index = json.load(bundle.extractfile("index.json"))
            manifests = index["manifests"]
            if len(manifests) != 1 or manifests[0]["digest"] != expected_manifest:
                raise CaptureError("approved_image_mismatch")
            manifest_raw = bundle.extractfile(
                "blobs/sha256/" + expected_manifest.removeprefix("sha256:")
            ).read()
            if "sha256:" + hashlib.sha256(manifest_raw).hexdigest() != expected_manifest:
                raise CaptureError("approved_image_mismatch")
            config_hash = json.loads(manifest_raw)["config"]["digest"]
            config_raw = bundle.extractfile(
                "blobs/sha256/" + config_hash.removeprefix("sha256:")
            ).read()
            if "sha256:" + hashlib.sha256(config_raw).hexdigest() != config_hash:
                raise CaptureError("approved_image_mismatch")
            return config_hash
    except (OSError, KeyError, TypeError, ValueError, tarfile.TarError,
            AttributeError):
        raise CaptureError("approved_image_unavailable") from None


def _private_path(path: Path, mode: int, is_directory: bool) -> None:
    try:
        info = path.lstat()
    except OSError:
        raise CaptureError("private_path_unavailable") from None
    if (info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != mode
            or not (stat.S_ISDIR(info.st_mode) if is_directory else stat.S_ISREG(info.st_mode))
            or (not is_directory and info.st_nlink != 1)):
        raise CaptureError("private_path_invalid")


def _require_ignored_output(output: Path) -> None:
    """A private capture inside any Git worktree must match its ignore rules."""
    try:
        repository = subprocess.run(
            ["git", "-C", os.fspath(output.parent), "rev-parse", "--show-toplevel"],
            capture_output=True, timeout=10, check=False,
        )
        if repository.returncode == 0:
            ignored = subprocess.run(
                ["git", "-C", os.fspath(output.parent), "check-ignore", "--no-index",
                 "--quiet", "--", os.fspath(output)],
                capture_output=True, timeout=10, check=False,
            )
            if ignored.returncode != 0:
                raise CaptureError("output_not_ignored")
        elif repository.returncode != 128:
            raise CaptureError("output_git_state_unknown")
    except (OSError, subprocess.SubprocessError):
        raise CaptureError("output_git_state_unknown") from None


def host_capture(project: str, output: Path) -> None:
    if PROJECT_RE.fullmatch(project) is None or not output.is_absolute():
        raise CaptureError("arguments_invalid")
    output = output.resolve(strict=False)
    _private_path(output.parent, 0o700, True)
    _require_ignored_output(output)
    if output.exists() or output.is_symlink():
        raise CaptureError("output_exists")
    private_root = ROOT / ".tools/phase-04/private"
    _private_path(private_root, 0o700, True)
    private_project = private_root / project
    _private_path(private_project, 0o700, True)
    bundle = private_project / "actor-capability-bundle-v1.json"
    _private_path(bundle, 0o600, False)
    bundle_hash, bundle_raw = file_commitment(bundle, 64 * 1024)
    try:
        bundle_data = json.loads(bundle_raw)
        if (bundle_data.get("schema_version") != "actor-capability-bundle-v1"
                or len(bundle_data.get("actors", [])) != 15):
            raise CaptureError("capability_bundle_invalid")
    except (ValueError, TypeError, AttributeError):
        raise CaptureError("capability_bundle_invalid") from None
    credential = ROOT / "secrets/bitcoin-gateway.env"
    _private_path(credential, 0o600, False)
    build_path = ROOT / ".tools/phase-04/state/build.json"
    try:
        build = json.loads(build_path.read_bytes())
        expected_image = build["gateway_image_digest"]
        if HASH_RE.fullmatch(expected_image) is None:
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError):
        raise CaptureError("approved_image_missing") from None
    tag = "bitcoin-village-gateway:phase04-" + (
        "amd64" if os.uname().machine in {"x86_64", "amd64"} else "arm64"
        if os.uname().machine in {"aarch64", "arm64"} else "invalid")
    image = _docker_json(["image", "inspect", tag])
    approved_config = _approved_image_config(expected_image)
    if (not isinstance(image, list) or len(image) != 1
            or image[0].get("Id") not in {expected_image, approved_config}
            or image[0].get("Config", {}).get("Labels", {}).get(
                "org.bitcoin-village.component") != "bitcoin-gateway-actor-wallets"):
        raise CaptureError("approved_image_mismatch")
    volume = project + "_bitcoin_gateway_state"
    network = project + "_bitcoin_rpc"
    for kind, name, label in (
        ("volume", volume, "bitcoin_gateway_state"),
        ("network", network, "bitcoin_rpc"),
    ):
        inspected = _docker_json([kind, "inspect", name])
        if (not isinstance(inspected, list) or len(inspected) != 1
                or inspected[0].get("Labels", {}).get("com.docker.compose.project") != project
                or inspected[0].get("Labels", {}).get("com.docker.compose." + kind) != label
                or (kind == "network" and inspected[0].get("Internal") is not True)):
            raise CaptureError("docker_project_mismatch")
    source = Path(__file__).read_bytes()
    staging = Path(tempfile.mkdtemp(prefix=".phase04-observer-", dir=output.parent))
    os.chmod(staging, 0o700)
    try:
        _docker(["run", "--rm", "--interactive", "--read-only",
                 "--user", f"{os.geteuid()}:{os.getegid()}",
                 "--cap-drop=ALL", "--security-opt=no-new-privileges",
                 "--pids-limit=32", "--network", network,
                 "--mount", f"type=volume,src={volume},dst={STATE_ROOT},readonly",
                 "--mount", f"type=bind,src={credential},dst={CREDENTIAL},readonly",
                 "--mount", f"type=bind,src={staging},dst=/capture-output",
                 "--entrypoint", "python", tag, "-", "observe"],
                input_bytes=source)
        observed_path = staging / "observation.json"
        _private_path(observed_path, 0o600, False)
        try:
            observed = json.loads(observed_path.read_bytes())
            if (observed.get("schema_version") != SCHEMA_VERSION
                    or observed.get("image_digest") != expected_image):
                raise CaptureError("observer_result_invalid")
        except (OSError, ValueError, TypeError, AttributeError):
            raise CaptureError("observer_result_invalid") from None
        record = {"project_identity_commitment": commitment("phase04-project-v1", project),
                  **observed,
                  "phase4": {**observed["phase4"],
                             "capability_bundle_commitment": bundle_hash}}
        if file_commitment(bundle, 64 * 1024)[0] != bundle_hash:
            raise CaptureError("capability_bundle_changed")
        _write_private(output, canonical(record) + b"\n")
    finally:
        shutil.rmtree(staging)


def main() -> int:
    class SafeArgumentParser(argparse.ArgumentParser):
        def error(self, message: str) -> None:
            raise CaptureError("arguments_invalid")

    parser = SafeArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("capture", "observe"))
    parser.add_argument("--project-name")
    parser.add_argument("--output", type=Path)
    try:
        args = parser.parse_args()
        if args.command == "observe":
            if args.project_name is not None or args.output is not None:
                raise CaptureError("arguments_invalid")
            _write_private(OBSERVATION, canonical(observe()) + b"\n")
        else:
            if args.project_name is None or args.output is None:
                raise CaptureError("arguments_invalid")
            host_capture(args.project_name, args.output)
    except Exception:
        # Never serialize an exception: Core/SQLite errors can contain secrets.
        print("phase04_readonly_capture_failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
