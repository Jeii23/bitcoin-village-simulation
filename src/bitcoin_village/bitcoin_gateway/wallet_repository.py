"""Private deterministic SQLite repository for Phase 4 actor wallets."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import stat
from contextlib import contextmanager
from pathlib import Path
from typing import Final, Iterable, Iterator, Mapping, Sequence

from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.keys import (
    phase04_audit_identity,
    phase04_canonical_json,
    phase04_repository_terminal_fingerprint,
)
from bitcoin_village.bitcoin_gateway.wallet_schemas import (
    ActorAddressRecordV1,
    ActorCapabilityRecordV1,
    ActorWalletAdoptionStateV1,
    ActorWalletRecordV1,
    OutpointRefV1,
    UtxoReservationStateV1,
)

PHASE04_DIRECTORY: Final = Path("/var/lib/bitcoin-gateway/phase-04")
PHASE04_DATABASE: Final = PHASE04_DIRECTORY / "actor-wallets-v1.sqlite3"
PHASE04_ADOPTION_MANIFEST: Final = (
    PHASE04_DIRECTORY / "actor-wallet-adoption-manifest-v1.json"
)
PHASE04_ADOPTION_MANIFEST_TEMPORARY: Final = (
    PHASE04_DIRECTORY / ".actor-wallet-adoption-manifest-v1.json.phase04-new"
)
PHASE04_CAPABILITY_BUNDLE: Final = Path(
    "/run/phase-04-private/actor-capability-bundle-v1.json"
)
PHASE04_CAPABILITY_BUNDLE_TEMPORARY: Final = Path(
    "/run/phase-04-private/.actor-capability-bundle-v1.json.phase04-new"
)
PHASE04_POLICY: Final = Path(
    "/opt/bitcoin-village/scenarios/wallets/actor_wallet_isolation_v1.yaml"
)

_SCHEMA_VERSION: Final = "actor-wallet-repository-v1"
_OPERATION_KINDS: Final = {
    "create_wallet",
    "create_address",
    "create_reservation",
    "release_reservation",
}


def _repository_error() -> GatewayError:
    return GatewayError("wallet_repository_invalid")


def _sha256(payload: bytes) -> str:
    return "sha256:" + hashlib.sha256(payload).hexdigest()


class ActorWalletRepository:
    """SQLite repository whose stable identity is independent of SQLite bytes."""

    __slots__ = ("database_path", "directory")

    def __init__(self, database_path: Path = PHASE04_DATABASE) -> None:
        self.database_path = Path(database_path)
        self.directory = self.database_path.parent
        self._require_private_directory()

    def _require_private_directory(self) -> None:
        previous_umask = os.umask(0o077)
        try:
            try:
                self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            except OSError:
                raise _repository_error() from None
        finally:
            os.umask(previous_umask)
        try:
            metadata = os.lstat(self.directory)
        except OSError:
            raise _repository_error() from None
        if (
            not stat.S_ISDIR(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or metadata.st_uid != os.geteuid()
            or stat.S_IMODE(metadata.st_mode) != 0o700
        ):
            raise _repository_error()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        previous_umask = os.umask(0o077)
        try:
            connection = sqlite3.connect(
                self.database_path,
                timeout=30.0,
                isolation_level=None,
                check_same_thread=False,
            )
        except sqlite3.Error:
            raise _repository_error() from None
        finally:
            os.umask(previous_umask)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA synchronous=FULL")
            connection.execute("PRAGMA busy_timeout=30000")
            yield connection
            has_repository = connection.execute(
                """
                SELECT 1 FROM sqlite_master
                WHERE type='table' AND name='actor_wallet_meta'
                """
            ).fetchone()
            if has_repository is not None:
                self._require_stored_terminal(connection)
        except GatewayError:
            raise
        except sqlite3.Error:
            raise _repository_error() from None
        finally:
            connection.close()
        self._verify_database_modes()

    def _verify_database_modes(self) -> None:
        for path in (
            self.database_path,
            self.database_path.with_name(self.database_path.name + "-wal"),
            self.database_path.with_name(self.database_path.name + "-shm"),
        ):
            try:
                metadata = os.lstat(path)
            except FileNotFoundError:
                continue
            except OSError:
                raise _repository_error() from None
            if (
                not stat.S_ISREG(metadata.st_mode)
                or stat.S_ISLNK(metadata.st_mode)
                or metadata.st_uid != os.geteuid()
                or stat.S_IMODE(metadata.st_mode) != 0o600
                or metadata.st_nlink != 1
            ):
                raise _repository_error()

    @staticmethod
    def _create_schema(connection: sqlite3.Connection) -> None:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS actor_wallet_meta (
                singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                schema_version TEXT NOT NULL,
                scenario_id TEXT NOT NULL,
                phase3_manifest_hash TEXT NOT NULL,
                approved_plan_sha256 TEXT NOT NULL,
                implementation_base_commit TEXT NOT NULL,
                source_tree_oid TEXT NOT NULL,
                source_inventory_sha256 TEXT NOT NULL,
                config_sha256 TEXT NOT NULL,
                gateway_image_digest TEXT NOT NULL,
                python_version TEXT NOT NULL,
                core_version TEXT NOT NULL,
                actor_wallet_policy_id TEXT NOT NULL,
                capability_policy_id TEXT NOT NULL,
                wallet_domain_policy_id TEXT NOT NULL,
                address_policy_id TEXT NOT NULL,
                identifier_policy_id TEXT NOT NULL,
                private_path_policy_id TEXT NOT NULL,
                reservation_policy_id TEXT NOT NULL,
                wallet_snapshot_policy_id TEXT NOT NULL,
                balance_policy_id TEXT NOT NULL,
                utxo_ordering_policy_id TEXT NOT NULL,
                history_ordering_policy_id TEXT NOT NULL,
                adoption_state TEXT NOT NULL,
                next_repository_sequence INTEGER NOT NULL CHECK (
                    next_repository_sequence >= 1
                ),
                terminal_fingerprint TEXT NOT NULL
            ) STRICT;

            CREATE TABLE IF NOT EXISTS actor_principals (
                actor_ordinal INTEGER PRIMARY KEY CHECK (actor_ordinal BETWEEN 0 AND 14),
                actor_identifier TEXT NOT NULL UNIQUE,
                capability_fingerprint TEXT NOT NULL UNIQUE,
                adoption_status TEXT NOT NULL CHECK (
                    adoption_status IN ('ADOPTED', 'DISABLED')
                )
            ) STRICT;

            CREATE TABLE IF NOT EXISTS actor_wallets (
                actor_ordinal INTEGER NOT NULL,
                wallet_ordinal INTEGER NOT NULL CHECK (wallet_ordinal BETWEEN 0 AND 3),
                wallet_handle TEXT NOT NULL UNIQUE,
                core_wallet_name TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL CHECK (status = 'ACTIVE'),
                descriptor_set_fingerprint TEXT NOT NULL,
                PRIMARY KEY (actor_ordinal, wallet_ordinal),
                FOREIGN KEY (actor_ordinal) REFERENCES actor_principals(actor_ordinal)
            ) STRICT;

            CREATE TABLE IF NOT EXISTS actor_addresses (
                actor_ordinal INTEGER NOT NULL,
                wallet_ordinal INTEGER NOT NULL,
                source TEXT NOT NULL CHECK (source IN ('bootstrap', 'generated')),
                branch TEXT NOT NULL CHECK (
                    branch IN ('bootstrap', 'receive', 'change')
                ),
                address_index INTEGER NOT NULL CHECK (
                    address_index BETWEEN 0 AND 4294967295
                ),
                address_handle TEXT NOT NULL UNIQUE,
                address TEXT NOT NULL UNIQUE,
                script_pubkey_hex TEXT NOT NULL UNIQUE,
                public_descriptor TEXT NOT NULL,
                receive_count INTEGER NOT NULL CHECK (receive_count >= 0),
                spend_count INTEGER NOT NULL CHECK (spend_count >= 0),
                first_block_height INTEGER,
                last_block_height INTEGER,
                creation_operation_id TEXT,
                PRIMARY KEY (
                    actor_ordinal, wallet_ordinal, source, branch, address_index
                ),
                FOREIGN KEY (actor_ordinal, wallet_ordinal)
                    REFERENCES actor_wallets(actor_ordinal, wallet_ordinal)
            ) STRICT;

            CREATE TABLE IF NOT EXISTS actor_bootstrap_outpoints (
                actor_ordinal INTEGER NOT NULL,
                wallet_ordinal INTEGER NOT NULL CHECK (wallet_ordinal = 0),
                address_handle TEXT NOT NULL,
                txid TEXT NOT NULL,
                vout INTEGER NOT NULL CHECK (vout BETWEEN 0 AND 4294967295),
                value_sats INTEGER NOT NULL CHECK (value_sats > 0),
                script_pubkey_hex TEXT NOT NULL,
                logical_slot INTEGER NOT NULL CHECK (logical_slot BETWEEN 0 AND 59),
                PRIMARY KEY (txid, vout),
                UNIQUE (actor_ordinal, logical_slot),
                FOREIGN KEY (actor_ordinal, wallet_ordinal)
                    REFERENCES actor_wallets(actor_ordinal, wallet_ordinal),
                FOREIGN KEY (address_handle) REFERENCES actor_addresses(address_handle)
            ) STRICT;

            CREATE TABLE IF NOT EXISTS actor_wallet_operations (
                operation_id TEXT PRIMARY KEY,
                actor_ordinal INTEGER NOT NULL,
                wallet_ordinal INTEGER NOT NULL CHECK (wallet_ordinal BETWEEN 0 AND 3),
                operation_kind TEXT NOT NULL CHECK (
                    operation_kind IN (
                        'create_wallet',
                        'create_address',
                        'create_reservation',
                        'release_reservation'
                    )
                ),
                idempotency_key TEXT NOT NULL,
                request_sha256 TEXT NOT NULL,
                result_sha256 TEXT,
                state TEXT NOT NULL CHECK (state IN ('PREPARING', 'COMMITTED')),
                repository_sequence INTEGER,
                result_json TEXT,
                UNIQUE (actor_ordinal, operation_kind, idempotency_key),
                FOREIGN KEY (actor_ordinal) REFERENCES actor_principals(actor_ordinal)
            ) STRICT;

            CREATE TABLE IF NOT EXISTS utxo_reservations (
                reservation_handle TEXT PRIMARY KEY,
                actor_ordinal INTEGER NOT NULL,
                wallet_ordinal INTEGER NOT NULL,
                operation_id TEXT NOT NULL UNIQUE,
                idempotency_key TEXT NOT NULL,
                input_sha256 TEXT NOT NULL,
                state TEXT NOT NULL CHECK (
                    state IN ('PREPARING', 'ACTIVE', 'RELEASING', 'RELEASED')
                ),
                repository_sequence INTEGER,
                FOREIGN KEY (actor_ordinal, wallet_ordinal)
                    REFERENCES actor_wallets(actor_ordinal, wallet_ordinal),
                FOREIGN KEY (operation_id) REFERENCES actor_wallet_operations(operation_id)
            ) STRICT;

            CREATE TABLE IF NOT EXISTS reserved_outpoints (
                reservation_handle TEXT NOT NULL,
                caller_position INTEGER NOT NULL CHECK (
                    caller_position BETWEEN 0 AND 63
                ),
                txid TEXT NOT NULL,
                vout INTEGER NOT NULL CHECK (vout BETWEEN 0 AND 4294967295),
                value_sats INTEGER NOT NULL CHECK (value_sats > 0),
                address TEXT NOT NULL,
                script_pubkey_hex TEXT NOT NULL,
                safe INTEGER NOT NULL CHECK (safe IN (0, 1)),
                solvable INTEGER NOT NULL CHECK (solvable IN (0, 1)),
                PRIMARY KEY (reservation_handle, caller_position),
                UNIQUE (txid, vout),
                FOREIGN KEY (reservation_handle)
                    REFERENCES utxo_reservations(reservation_handle)
            ) STRICT;

            CREATE TABLE IF NOT EXISTS actor_wallet_audit (
                audit_sequence INTEGER PRIMARY KEY CHECK (audit_sequence >= 1),
                audit_event_id TEXT NOT NULL UNIQUE,
                previous_audit_digest TEXT,
                safe_audit_payload TEXT NOT NULL
            ) STRICT;
            """
        )

    def initialize(self, metadata: Mapping[str, object]) -> None:
        required = (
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
        if set(metadata) != set(required) or not all(
            isinstance(metadata[name], str) for name in required
        ):
            raise _repository_error()
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                self._create_schema(connection)
                row = connection.execute(
                    "SELECT * FROM actor_wallet_meta WHERE singleton=1"
                ).fetchone()
                if row is None:
                    columns = ", ".join(required)
                    placeholders = ", ".join("?" for _ in required)
                    connection.execute(
                        f"""
                        INSERT INTO actor_wallet_meta (
                            singleton, schema_version, {columns},
                            adoption_state, next_repository_sequence,
                            terminal_fingerprint
                        ) VALUES (
                            1, ?, {placeholders}, ?, 1, ?
                        )
                        """,
                        (
                            _SCHEMA_VERSION,
                            *(metadata[name] for name in required),
                            ActorWalletAdoptionStateV1.NOT_ADOPTED.value,
                            "rt_sha256:" + "0" * 64,
                        ),
                    )
                    self._update_terminal(connection)
                else:
                    if row["schema_version"] != _SCHEMA_VERSION or any(
                        row[name] != metadata[name] for name in required
                    ):
                        raise _repository_error()
                    self._require_stored_terminal(connection)
                connection.commit()
            except Exception:
                connection.rollback()
                raise

    def _meta(self, connection: sqlite3.Connection) -> sqlite3.Row:
        row = connection.execute(
            "SELECT * FROM actor_wallet_meta WHERE singleton=1"
        ).fetchone()
        if row is None or row["schema_version"] != _SCHEMA_VERSION:
            raise _repository_error()
        return row

    def adoption_state(self) -> ActorWalletAdoptionStateV1:
        with self._connect() as connection:
            try:
                return ActorWalletAdoptionStateV1(self._meta(connection)["adoption_state"])
            except ValueError:
                raise _repository_error() from None

    def set_adoption_state(
        self,
        expected: ActorWalletAdoptionStateV1,
        current: ActorWalletAdoptionStateV1,
    ) -> None:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                row = self._meta(connection)
                if row["adoption_state"] != expected.value:
                    raise GatewayError("adoption_state_conflict")
                connection.execute(
                    "UPDATE actor_wallet_meta SET adoption_state=? WHERE singleton=1",
                    (current.value,),
                )
                self._update_terminal(connection)
                connection.commit()
            except Exception:
                connection.rollback()
                raise

    def adopt_actor(
        self,
        principal: ActorCapabilityRecordV1,
        wallet: ActorWalletRecordV1,
        addresses: Sequence[
            tuple[ActorAddressRecordV1, str]
        ],
        outpoints: Sequence[Mapping[str, object]],
    ) -> None:
        if (
            principal.actor_ordinal != wallet.actor_ordinal
            or principal.actor_identifier != wallet.actor_identifier
            or wallet.wallet_ordinal != 0
            or len(addresses) != 4
            or len(outpoints) != 4
        ):
            raise _repository_error()
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                adoption_state = self._meta(connection)["adoption_state"]
                if adoption_state not in {"ADOPTING", "ADOPTED"}:
                    raise GatewayError("adoption_state_conflict")
                existing = connection.execute(
                    "SELECT * FROM actor_principals WHERE actor_ordinal=?",
                    (principal.actor_ordinal,),
                ).fetchone()
                if existing is not None:
                    if dict(existing) != principal.model_dump(mode="python"):
                        raise _repository_error()
                    self._verify_adopted_actor(
                        connection, principal, wallet, addresses, outpoints
                    )
                    connection.commit()
                    return
                if adoption_state != "ADOPTING":
                    raise GatewayError("adoption_state_conflict")
                principal_collision = connection.execute(
                    """
                    SELECT 1 FROM actor_principals
                    WHERE actor_identifier=? OR capability_fingerprint=?
                    LIMIT 1
                    """,
                    (
                        principal.actor_identifier,
                        principal.capability_fingerprint,
                    ),
                ).fetchone()
                wallet_collision = connection.execute(
                    """
                    SELECT 1 FROM actor_wallets
                    WHERE wallet_handle=? OR core_wallet_name=?
                    LIMIT 1
                    """,
                    (wallet.wallet_handle, wallet.core_wallet_name),
                ).fetchone()
                if principal_collision is not None or wallet_collision is not None:
                    raise GatewayError("identifier_collision")
                connection.execute(
                    """
                    INSERT INTO actor_principals (
                        actor_ordinal, actor_identifier,
                        capability_fingerprint, adoption_status
                    ) VALUES (?, ?, ?, ?)
                    """,
                    (
                        principal.actor_ordinal,
                        principal.actor_identifier,
                        principal.capability_fingerprint,
                        principal.adoption_status,
                    ),
                )
                connection.execute(
                    """
                    INSERT INTO actor_wallets (
                        actor_ordinal, wallet_ordinal, wallet_handle,
                        core_wallet_name, status, descriptor_set_fingerprint
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        wallet.actor_ordinal,
                        wallet.wallet_ordinal,
                        wallet.wallet_handle,
                        wallet.core_wallet_name,
                        wallet.status,
                        wallet.descriptor_set_fingerprint,
                    ),
                )
                for record, public_descriptor in addresses:
                    connection.execute(
                        """
                        INSERT INTO actor_addresses (
                            actor_ordinal, wallet_ordinal, source, branch,
                            address_index, address_handle, address,
                            script_pubkey_hex, public_descriptor,
                            receive_count, spend_count, first_block_height,
                            last_block_height, creation_operation_id
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            record.actor_ordinal,
                            record.wallet_ordinal,
                            record.source,
                            record.branch,
                            record.address_index,
                            record.address_handle,
                            record.address,
                            record.script_pubkey_hex,
                            public_descriptor,
                            record.receive_count,
                            record.spend_count,
                            record.first_block_height,
                            record.last_block_height,
                            record.creation_operation_id,
                        ),
                    )
                for item in outpoints:
                    connection.execute(
                        """
                        INSERT INTO actor_bootstrap_outpoints (
                            actor_ordinal, wallet_ordinal, address_handle,
                            txid, vout, value_sats, script_pubkey_hex,
                            logical_slot
                        ) VALUES (?, 0, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            principal.actor_ordinal,
                            item["address_handle"],
                            item["txid"],
                            item["vout"],
                            item["value_sats"],
                            item["script_pubkey_hex"],
                            item["logical_slot"],
                        ),
                    )
                self._update_terminal(connection)
                connection.commit()
            except Exception:
                connection.rollback()
                raise

    def _verify_adopted_actor(
        self,
        connection: sqlite3.Connection,
        principal: ActorCapabilityRecordV1,
        wallet: ActorWalletRecordV1,
        addresses: Sequence[tuple[ActorAddressRecordV1, str]],
        outpoints: Sequence[Mapping[str, object]],
    ) -> None:
        wallet_row = connection.execute(
            "SELECT * FROM actor_wallets WHERE actor_ordinal=? AND wallet_ordinal=0",
            (principal.actor_ordinal,),
        ).fetchone()
        expected_wallet = wallet.model_dump(mode="python")
        expected_wallet.pop("actor_identifier")
        if wallet_row is None or dict(wallet_row) != expected_wallet:
            raise _repository_error()
        address_rows = connection.execute(
            """
            SELECT actor_ordinal, wallet_ordinal, source, branch, address_index,
                   address_handle, address, script_pubkey_hex, public_descriptor,
                   receive_count, spend_count, first_block_height,
                   last_block_height, creation_operation_id
            FROM actor_addresses
            WHERE actor_ordinal=? AND wallet_ordinal=0
            ORDER BY address_index
            """,
            (principal.actor_ordinal,),
        ).fetchall()
        expected_addresses = []
        for record, descriptor in addresses:
            expected_addresses.append(
                {
                    **record.model_dump(mode="python"),
                    "public_descriptor": descriptor,
                }
            )
        if [dict(row) for row in address_rows] != expected_addresses:
            raise _repository_error()
        observed_outpoints = connection.execute(
            """
            SELECT address_handle, txid, vout, value_sats,
                   script_pubkey_hex, logical_slot
            FROM actor_bootstrap_outpoints
            WHERE actor_ordinal=?
            ORDER BY logical_slot
            """,
            (principal.actor_ordinal,),
        ).fetchall()
        expected_outpoints = [
            {
                "address_handle": item["address_handle"],
                "txid": item["txid"],
                "vout": item["vout"],
                "value_sats": item["value_sats"],
                "script_pubkey_hex": item["script_pubkey_hex"],
                "logical_slot": item["logical_slot"],
            }
            for item in outpoints
        ]
        if [dict(row) for row in observed_outpoints] != expected_outpoints:
            raise _repository_error()

    def principal_by_fingerprint(
        self, capability_fingerprint: str
    ) -> ActorCapabilityRecordV1 | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT actor_ordinal, actor_identifier,
                       capability_fingerprint, adoption_status
                FROM actor_principals
                WHERE capability_fingerprint=?
                """,
                (capability_fingerprint,),
            ).fetchone()
        return (
            None
            if row is None
            else ActorCapabilityRecordV1.model_validate(dict(row))
        )

    def principal_for_actor(
        self, actor_ordinal: int
    ) -> ActorCapabilityRecordV1 | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT actor_ordinal, actor_identifier,
                       capability_fingerprint, adoption_status
                FROM actor_principals
                WHERE actor_ordinal=?
                """,
                (actor_ordinal,),
            ).fetchone()
        return (
            None
            if row is None
            else ActorCapabilityRecordV1.model_validate(dict(row))
        )

    def list_capability_fingerprints(self) -> tuple[str, ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT capability_fingerprint
                FROM actor_principals
                ORDER BY actor_ordinal
                """
            ).fetchall()
        return tuple(str(row["capability_fingerprint"]) for row in rows)

    def wallet_for_actor(
        self, actor_ordinal: int, wallet_handle: str
    ) -> ActorWalletRecordV1 | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT p.actor_ordinal, p.actor_identifier,
                       w.wallet_ordinal, w.wallet_handle,
                       w.core_wallet_name, w.status,
                       w.descriptor_set_fingerprint
                FROM actor_wallets AS w
                JOIN actor_principals AS p USING(actor_ordinal)
                WHERE w.actor_ordinal=? AND w.wallet_handle=?
                """,
                (actor_ordinal, wallet_handle),
            ).fetchone()
        return None if row is None else ActorWalletRecordV1.model_validate(dict(row))

    def wallets_for_actor(self, actor_ordinal: int) -> tuple[ActorWalletRecordV1, ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT p.actor_ordinal, p.actor_identifier,
                       w.wallet_ordinal, w.wallet_handle,
                       w.core_wallet_name, w.status,
                       w.descriptor_set_fingerprint
                FROM actor_wallets AS w
                JOIN actor_principals AS p USING(actor_ordinal)
                WHERE w.actor_ordinal=?
                ORDER BY w.wallet_ordinal
                """,
                (actor_ordinal,),
            ).fetchall()
        return tuple(ActorWalletRecordV1.model_validate(dict(row)) for row in rows)

    def all_wallets(self) -> tuple[ActorWalletRecordV1, ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT p.actor_ordinal, p.actor_identifier,
                       w.wallet_ordinal, w.wallet_handle,
                       w.core_wallet_name, w.status,
                       w.descriptor_set_fingerprint
                FROM actor_wallets AS w
                JOIN actor_principals AS p USING(actor_ordinal)
                ORDER BY p.actor_ordinal, w.wallet_ordinal
                """
            ).fetchall()
        return tuple(ActorWalletRecordV1.model_validate(dict(row)) for row in rows)

    def addresses_for_wallet(
        self, actor_ordinal: int, wallet_ordinal: int
    ) -> tuple[tuple[ActorAddressRecordV1, str], ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT actor_ordinal, wallet_ordinal, source, branch,
                       address_index, address_handle, address,
                       script_pubkey_hex, receive_count, spend_count,
                       first_block_height, last_block_height,
                       creation_operation_id, public_descriptor
                FROM actor_addresses
                WHERE actor_ordinal=? AND wallet_ordinal=?
                ORDER BY
                    CASE source WHEN 'bootstrap' THEN 0 ELSE 1 END,
                    CASE branch
                        WHEN 'bootstrap' THEN 0
                        WHEN 'receive' THEN 1
                        ELSE 2
                    END,
                    address_index
                """,
                (actor_ordinal, wallet_ordinal),
            ).fetchall()
        output: list[tuple[ActorAddressRecordV1, str]] = []
        for row in rows:
            value = dict(row)
            descriptor = str(value.pop("public_descriptor"))
            output.append((ActorAddressRecordV1.model_validate(value), descriptor))
        return tuple(output)

    def bootstrap_outpoints_for_actor(
        self, actor_ordinal: int
    ) -> tuple[dict[str, object], ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT actor_ordinal, wallet_ordinal, address_handle,
                       txid, vout, value_sats, script_pubkey_hex,
                       logical_slot
                FROM actor_bootstrap_outpoints
                WHERE actor_ordinal=?
                ORDER BY logical_slot
                """,
                (actor_ordinal,),
            ).fetchall()
        return tuple(dict(row) for row in rows)

    def count_wallet_details(self, actor_ordinal: int) -> tuple[dict[str, int], ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT w.wallet_ordinal,
                       COUNT(DISTINCT a.address_handle) AS address_count,
                       COUNT(DISTINCT CASE
                           WHEN r.state='ACTIVE' THEN r.reservation_handle
                       END) AS active_reservation_count
                FROM actor_wallets AS w
                LEFT JOIN actor_addresses AS a
                    ON a.actor_ordinal=w.actor_ordinal
                   AND a.wallet_ordinal=w.wallet_ordinal
                LEFT JOIN utxo_reservations AS r
                    ON r.actor_ordinal=w.actor_ordinal
                   AND r.wallet_ordinal=w.wallet_ordinal
                WHERE w.actor_ordinal=?
                GROUP BY w.wallet_ordinal
                ORDER BY w.wallet_ordinal
                """,
                (actor_ordinal,),
            ).fetchall()
        return tuple(
            {
                "wallet_ordinal": int(row["wallet_ordinal"]),
                "address_count": int(row["address_count"]),
                "active_reservation_count": int(row["active_reservation_count"]),
            }
            for row in rows
        )

    def find_operation(
        self,
        actor_ordinal: int,
        operation_kind: str,
        idempotency_key: str,
    ) -> dict[str, object] | None:
        if operation_kind not in _OPERATION_KINDS:
            raise _repository_error()
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT * FROM actor_wallet_operations
                WHERE actor_ordinal=? AND operation_kind=? AND idempotency_key=?
                """,
                (actor_ordinal, operation_kind, idempotency_key),
            ).fetchone()
        return None if row is None else dict(row)

    def preparing_operations(
        self, operation_kind: str | None = None
    ) -> tuple[dict[str, object], ...]:
        if operation_kind is not None and operation_kind not in _OPERATION_KINDS:
            raise _repository_error()
        query = """
            SELECT * FROM actor_wallet_operations
            WHERE state='PREPARING'
        """
        parameters: tuple[object, ...] = ()
        if operation_kind is not None:
            query += " AND operation_kind=?"
            parameters = (operation_kind,)
        query += " ORDER BY actor_ordinal, wallet_ordinal, operation_id"
        with self._connect() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return tuple(dict(row) for row in rows)

    def operation_count(self) -> int:
        with self._connect() as connection:
            return int(
                connection.execute(
                    "SELECT COUNT(*) FROM actor_wallet_operations"
                ).fetchone()[0]
            )

    def begin_operation(
        self,
        *,
        operation_id: str,
        actor_ordinal: int,
        wallet_ordinal: int,
        operation_kind: str,
        idempotency_key: str,
        request_sha256: str,
    ) -> None:
        if operation_kind not in _OPERATION_KINDS:
            raise _repository_error()
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                existing = connection.execute(
                    """
                    SELECT operation_id, request_sha256, state
                    FROM actor_wallet_operations
                    WHERE actor_ordinal=? AND operation_kind=?
                      AND idempotency_key=?
                    """,
                    (actor_ordinal, operation_kind, idempotency_key),
                ).fetchone()
                if existing is not None:
                    if (
                        existing["operation_id"] != operation_id
                        or existing["request_sha256"] != request_sha256
                    ):
                        raise GatewayError("idempotency_conflict")
                    connection.commit()
                    return
                collision = connection.execute(
                    """
                    SELECT 1 FROM actor_wallet_operations
                    WHERE operation_id=? LIMIT 1
                    """,
                    (operation_id,),
                ).fetchone()
                if collision is not None:
                    raise GatewayError("identifier_collision")
                connection.execute(
                    """
                    INSERT INTO actor_wallet_operations (
                        operation_id, actor_ordinal, wallet_ordinal,
                        operation_kind, idempotency_key, request_sha256,
                        result_sha256, state, repository_sequence, result_json
                    ) VALUES (?, ?, ?, ?, ?, ?, NULL, 'PREPARING', NULL, NULL)
                    """,
                    (
                        operation_id,
                        actor_ordinal,
                        wallet_ordinal,
                        operation_kind,
                        idempotency_key,
                        request_sha256,
                    ),
                )
                self._update_terminal(connection)
                connection.commit()
            except Exception:
                connection.rollback()
                raise

    def _commit_operation(
        self,
        connection: sqlite3.Connection,
        *,
        operation_id: str,
        capability_fingerprint: str,
        wallet_handle: str | None,
        result_code: str,
        result_value: Mapping[str, object],
    ) -> int:
        operation = connection.execute(
            "SELECT * FROM actor_wallet_operations WHERE operation_id=?",
            (operation_id,),
        ).fetchone()
        if operation is None or operation["state"] != "PREPARING":
            raise _repository_error()
        meta = self._meta(connection)
        sequence = int(meta["next_repository_sequence"])
        if not 1 <= sequence <= 0xFFFFFFFFFFFFFFFF:
            raise _repository_error()
        canonical_result = dict(result_value)
        if "repository_sequence" in canonical_result:
            canonical_result["repository_sequence"] = sequence
        result_bytes = phase04_canonical_json(canonical_result)
        result_sha256 = _sha256(result_bytes)
        previous = connection.execute(
            """
            SELECT audit_event_id
            FROM actor_wallet_audit
            ORDER BY audit_sequence DESC
            LIMIT 1
            """
        ).fetchone()
        if previous is None:
            previous_raw = bytes(32)
            previous_identity: str | None = None
        else:
            try:
                previous_event_id = str(previous["audit_event_id"])
                previous_raw = bytes.fromhex(previous_event_id.removeprefix("ae_"))
                previous_identity = "sha256:" + previous_raw.hex()
            except (TypeError, ValueError):
                raise _repository_error() from None
        safe_payload: dict[str, object] = {
            "actor_capability_fingerprint": capability_fingerprint,
            "event_kind": str(operation["operation_kind"]),
            "operation_id": operation_id,
            "request_sha256": str(operation["request_sha256"]),
            "result_code": result_code,
            "result_sha256": result_sha256,
            "wallet_handle": wallet_handle,
        }
        audit_event_id, _current_digest = phase04_audit_identity(
            sequence,
            previous_raw,
            safe_payload,
        )
        connection.execute(
            """
            UPDATE actor_wallet_operations
            SET result_sha256=?, state='COMMITTED',
                repository_sequence=?, result_json=?
            WHERE operation_id=?
            """,
            (
                result_sha256,
                sequence,
                result_bytes.decode("ascii"),
                operation_id,
            ),
        )
        collision = connection.execute(
            """
            SELECT 1 FROM actor_wallet_audit
            WHERE audit_event_id=? LIMIT 1
            """,
            (audit_event_id,),
        ).fetchone()
        if collision is not None:
            raise GatewayError("identifier_collision")
        connection.execute(
            """
            INSERT INTO actor_wallet_audit (
                audit_sequence, audit_event_id,
                previous_audit_digest, safe_audit_payload
            ) VALUES (?, ?, ?, ?)
            """,
            (
                sequence,
                audit_event_id,
                previous_identity,
                phase04_canonical_json(safe_payload).decode("ascii"),
            ),
        )
        connection.execute(
            """
            UPDATE actor_wallet_meta
            SET next_repository_sequence=?
            WHERE singleton=1
            """,
            (sequence + 1,),
        )
        return sequence

    def commit_new_wallet(
        self,
        *,
        operation_id: str,
        capability_fingerprint: str,
        wallet: ActorWalletRecordV1,
        result_value: Mapping[str, object],
    ) -> int:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                collision = connection.execute(
                    """
                    SELECT 1 FROM actor_wallets
                    WHERE wallet_handle=? OR core_wallet_name=?
                    LIMIT 1
                    """,
                    (wallet.wallet_handle, wallet.core_wallet_name),
                ).fetchone()
                if collision is not None:
                    raise GatewayError("identifier_collision")
                connection.execute(
                    """
                    INSERT INTO actor_wallets (
                        actor_ordinal, wallet_ordinal, wallet_handle,
                        core_wallet_name, status, descriptor_set_fingerprint
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        wallet.actor_ordinal,
                        wallet.wallet_ordinal,
                        wallet.wallet_handle,
                        wallet.core_wallet_name,
                        wallet.status,
                        wallet.descriptor_set_fingerprint,
                    ),
                )
                sequence = self._commit_operation(
                    connection,
                    operation_id=operation_id,
                    capability_fingerprint=capability_fingerprint,
                    wallet_handle=wallet.wallet_handle,
                    result_code="wallet_created",
                    result_value=result_value,
                )
                self._update_terminal(connection)
                connection.commit()
                return sequence
            except Exception:
                connection.rollback()
                raise

    def next_address_index(
        self, actor_ordinal: int, wallet_ordinal: int, branch: str
    ) -> int:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT MAX(address_index) AS maximum
                FROM actor_addresses
                WHERE actor_ordinal=? AND wallet_ordinal=?
                  AND source='generated' AND branch=?
                """,
                (actor_ordinal, wallet_ordinal, branch),
            ).fetchone()
        maximum = None if row is None else row["maximum"]
        result = 0 if maximum is None else int(maximum) + 1
        if result > 0xFFFFFFFF:
            raise GatewayError("address_limit_reached")
        return result

    def commit_new_address(
        self,
        *,
        operation_id: str,
        capability_fingerprint: str,
        record: ActorAddressRecordV1,
        public_descriptor: str,
        descriptor_set_fingerprint: str,
        wallet_handle: str,
        result_value: Mapping[str, object],
    ) -> int:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                collision = connection.execute(
                    """
                    SELECT 1 FROM actor_addresses
                    WHERE address_handle=? OR address=? OR script_pubkey_hex=?
                    LIMIT 1
                    """,
                    (
                        record.address_handle,
                        record.address,
                        record.script_pubkey_hex,
                    ),
                ).fetchone()
                if collision is not None:
                    raise GatewayError("identifier_collision")
                connection.execute(
                    """
                    INSERT INTO actor_addresses (
                        actor_ordinal, wallet_ordinal, source, branch,
                        address_index, address_handle, address,
                        script_pubkey_hex, public_descriptor,
                        receive_count, spend_count, first_block_height,
                        last_block_height, creation_operation_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record.actor_ordinal,
                        record.wallet_ordinal,
                        record.source,
                        record.branch,
                        record.address_index,
                        record.address_handle,
                        record.address,
                        record.script_pubkey_hex,
                        public_descriptor,
                        record.receive_count,
                        record.spend_count,
                        record.first_block_height,
                        record.last_block_height,
                        record.creation_operation_id,
                    ),
                )
                connection.execute(
                    """
                    UPDATE actor_wallets
                    SET descriptor_set_fingerprint=?
                    WHERE actor_ordinal=? AND wallet_ordinal=?
                    """,
                    (
                        descriptor_set_fingerprint,
                        record.actor_ordinal,
                        record.wallet_ordinal,
                    ),
                )
                sequence = self._commit_operation(
                    connection,
                    operation_id=operation_id,
                    capability_fingerprint=capability_fingerprint,
                    wallet_handle=wallet_handle,
                    result_code="address_created",
                    result_value=result_value,
                )
                self._update_terminal(connection)
                connection.commit()
                return sequence
            except Exception:
                connection.rollback()
                raise

    def begin_reservation(
        self,
        *,
        operation_id: str,
        reservation_handle: str,
        actor_ordinal: int,
        wallet_ordinal: int,
        idempotency_key: str,
        input_sha256: str,
        outpoint_rows: Sequence[Mapping[str, object]],
    ) -> None:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                handle_collision = connection.execute(
                    """
                    SELECT 1 FROM utxo_reservations
                    WHERE reservation_handle=? LIMIT 1
                    """,
                    (reservation_handle,),
                ).fetchone()
                if handle_collision is not None:
                    raise GatewayError("identifier_collision")
                connection.execute(
                    """
                    INSERT INTO utxo_reservations (
                        reservation_handle, actor_ordinal, wallet_ordinal,
                        operation_id, idempotency_key, input_sha256,
                        state, repository_sequence
                    ) VALUES (?, ?, ?, ?, ?, ?, 'PREPARING', NULL)
                    """,
                    (
                        reservation_handle,
                        actor_ordinal,
                        wallet_ordinal,
                        operation_id,
                        idempotency_key,
                        input_sha256,
                    ),
                )
                for position, item in enumerate(outpoint_rows):
                    connection.execute(
                        """
                        INSERT INTO reserved_outpoints (
                            reservation_handle, caller_position, txid, vout,
                            value_sats, address, script_pubkey_hex, safe, solvable
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            reservation_handle,
                            position,
                            item["txid"],
                            item["vout"],
                            item["value_sats"],
                            item["address"],
                            item["script_pubkey_hex"],
                            int(bool(item["safe"])),
                            int(bool(item["solvable"])),
                        ),
                    )
                self._update_terminal(connection)
                connection.commit()
            except sqlite3.IntegrityError:
                connection.rollback()
                raise GatewayError("input_reserved") from None
            except Exception:
                connection.rollback()
                raise

    def activate_reservation(
        self,
        *,
        operation_id: str,
        reservation_handle: str,
        capability_fingerprint: str,
        wallet_handle: str,
        result_value: Mapping[str, object],
    ) -> int:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                row = connection.execute(
                    """
                    SELECT state FROM utxo_reservations
                    WHERE reservation_handle=? AND operation_id=?
                    """,
                    (reservation_handle, operation_id),
                ).fetchone()
                if row is None or row["state"] != "PREPARING":
                    raise _repository_error()
                sequence = self._commit_operation(
                    connection,
                    operation_id=operation_id,
                    capability_fingerprint=capability_fingerprint,
                    wallet_handle=wallet_handle,
                    result_code="reservation_active",
                    result_value=result_value,
                )
                connection.execute(
                    """
                    UPDATE utxo_reservations
                    SET state='ACTIVE', repository_sequence=?
                    WHERE reservation_handle=?
                    """,
                    (sequence, reservation_handle),
                )
                self._update_terminal(connection)
                connection.commit()
                return sequence
            except Exception:
                connection.rollback()
                raise

    def begin_release(
        self,
        reservation_handle: str,
        actor_ordinal: int,
        wallet_ordinal: int,
    ) -> tuple[OutpointRefV1, ...]:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                row = connection.execute(
                    """
                    SELECT state FROM utxo_reservations
                    WHERE reservation_handle=? AND actor_ordinal=?
                      AND wallet_ordinal=?
                    """,
                    (reservation_handle, actor_ordinal, wallet_ordinal),
                ).fetchone()
                if row is None:
                    raise GatewayError("authorization_denied")
                if row["state"] != "ACTIVE":
                    raise GatewayError("reservation_state_conflict")
                connection.execute(
                    """
                    UPDATE utxo_reservations SET state='RELEASING'
                    WHERE reservation_handle=?
                    """,
                    (reservation_handle,),
                )
                rows = connection.execute(
                    """
                    SELECT txid, vout FROM reserved_outpoints
                    WHERE reservation_handle=?
                    ORDER BY caller_position
                    """,
                    (reservation_handle,),
                ).fetchall()
                self._update_terminal(connection)
                connection.commit()
            except Exception:
                connection.rollback()
                raise
        return tuple(OutpointRefV1.model_validate(dict(item)) for item in rows)

    def finish_release(
        self,
        *,
        operation_id: str,
        reservation_handle: str,
        capability_fingerprint: str,
        wallet_handle: str,
        result_value: Mapping[str, object],
    ) -> int:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                row = connection.execute(
                    """
                    SELECT state FROM utxo_reservations
                    WHERE reservation_handle=?
                    """,
                    (reservation_handle,),
                ).fetchone()
                if row is None or row["state"] != "RELEASING":
                    raise _repository_error()
                sequence = self._commit_operation(
                    connection,
                    operation_id=operation_id,
                    capability_fingerprint=capability_fingerprint,
                    wallet_handle=wallet_handle,
                    result_code="reservation_released",
                    result_value=result_value,
                )
                connection.execute(
                    """
                    UPDATE utxo_reservations
                    SET state='RELEASED', repository_sequence=?
                    WHERE reservation_handle=?
                    """,
                    (sequence, reservation_handle),
                )
                connection.execute(
                    "DELETE FROM reserved_outpoints WHERE reservation_handle=?",
                    (reservation_handle,),
                )
                self._update_terminal(connection)
                connection.commit()
                return sequence
            except Exception:
                connection.rollback()
                raise

    def reservations_for_wallet(
        self,
        actor_ordinal: int,
        wallet_ordinal: int,
        *,
        include_released: bool = True,
    ) -> tuple[dict[str, object], ...]:
        query = """
            SELECT reservation_handle, actor_ordinal, wallet_ordinal,
                   operation_id, idempotency_key, input_sha256,
                   state, repository_sequence
            FROM utxo_reservations
            WHERE actor_ordinal=? AND wallet_ordinal=?
        """
        parameters: list[object] = [actor_ordinal, wallet_ordinal]
        if not include_released:
            query += " AND state != 'RELEASED'"
        query += " ORDER BY COALESCE(repository_sequence, 9223372036854775807), reservation_handle"
        with self._connect() as connection:
            rows = connection.execute(query, parameters).fetchall()
            output: list[dict[str, object]] = []
            for row in rows:
                outpoints = connection.execute(
                    """
                    SELECT caller_position, txid, vout, value_sats,
                           address, script_pubkey_hex, safe, solvable
                    FROM reserved_outpoints
                    WHERE reservation_handle=?
                    ORDER BY caller_position
                    """,
                    (row["reservation_handle"],),
                ).fetchall()
                output.append(
                    {
                        **dict(row),
                        "outpoints": tuple(
                            {
                                **dict(item),
                                "safe": bool(item["safe"]),
                                "solvable": bool(item["solvable"]),
                            }
                            for item in outpoints
                        ),
                    }
                )
        return tuple(output)

    def stable_active_reservations(
        self, actor_ordinal: int, wallet_ordinal: int
    ) -> tuple[dict[str, object], ...]:
        records = self.reservations_for_wallet(
            actor_ordinal, wallet_ordinal, include_released=False
        )
        if any(
            item["state"]
            in {
                UtxoReservationStateV1.PREPARING.value,
                UtxoReservationStateV1.RELEASING.value,
            }
            for item in records
        ):
            raise GatewayError("reservation_reconciliation_required")
        return tuple(
            item
            for item in records
            if item["state"] == UtxoReservationStateV1.ACTIVE.value
        )

    def repository_terminal_fingerprint(self) -> str:
        with self._connect() as connection:
            return self._require_stored_terminal(connection)

    def _require_stored_terminal(self, connection: sqlite3.Connection) -> str:
        owns_snapshot = not connection.in_transaction
        if owns_snapshot:
            connection.execute("BEGIN")
        try:
            stored = str(self._meta(connection)["terminal_fingerprint"])
            expected = phase04_repository_terminal_fingerprint(
                self._repository_snapshot(connection)
            )
            if stored != expected:
                raise _repository_error()
            if owns_snapshot:
                connection.commit()
            return stored
        except Exception:
            if owns_snapshot:
                connection.rollback()
            raise

    def _update_terminal(self, connection: sqlite3.Connection) -> str:
        fingerprint = phase04_repository_terminal_fingerprint(
            self._repository_snapshot(connection)
        )
        connection.execute(
            """
            UPDATE actor_wallet_meta SET terminal_fingerprint=?
            WHERE singleton=1
            """,
            (fingerprint,),
        )
        return fingerprint

    def _repository_snapshot(
        self, connection: sqlite3.Connection
    ) -> dict[str, object]:
        meta = dict(self._meta(connection))
        meta.pop("singleton")
        meta.pop("terminal_fingerprint")
        snapshot: dict[str, object] = {"actor_wallet_meta": meta}

        def rows(query: str) -> list[dict[str, object]]:
            return [dict(row) for row in connection.execute(query).fetchall()]

        snapshot["actor_principals"] = rows(
            """
            SELECT actor_ordinal, actor_identifier,
                   capability_fingerprint, adoption_status
            FROM actor_principals ORDER BY actor_ordinal
            """
        )
        snapshot["actor_wallets"] = rows(
            """
            SELECT actor_ordinal, wallet_ordinal, wallet_handle,
                   core_wallet_name, status, descriptor_set_fingerprint
            FROM actor_wallets ORDER BY actor_ordinal, wallet_ordinal
            """
        )
        address_rows = rows(
            """
            SELECT actor_ordinal, wallet_ordinal, source, branch,
                   address_index, address_handle, address,
                   script_pubkey_hex, receive_count, spend_count,
                   first_block_height, last_block_height,
                   creation_operation_id
            FROM actor_addresses
            ORDER BY actor_ordinal, wallet_ordinal,
                     CASE source WHEN 'bootstrap' THEN 0 ELSE 1 END,
                     CASE branch
                         WHEN 'bootstrap' THEN 0
                         WHEN 'receive' THEN 1
                         ELSE 2
                     END,
                     address_index
            """
        )
        snapshot["actor_addresses"] = address_rows
        snapshot["actor_bootstrap_outpoints"] = rows(
            """
            SELECT actor_ordinal, wallet_ordinal, address_handle,
                   txid, vout, value_sats, script_pubkey_hex,
                   logical_slot
            FROM actor_bootstrap_outpoints
            ORDER BY actor_ordinal, logical_slot
            """
        )
        reservations = rows(
            """
            SELECT reservation_handle, actor_ordinal, wallet_ordinal,
                   operation_id, idempotency_key, input_sha256,
                   state, repository_sequence
            FROM utxo_reservations
            ORDER BY COALESCE(repository_sequence, 9223372036854775807),
                     reservation_handle
            """
        )
        snapshot["utxo_reservations"] = reservations
        reserved = rows(
            """
            SELECT reservation_handle, caller_position, txid, vout,
                   value_sats, address, script_pubkey_hex, safe, solvable
            FROM reserved_outpoints
            ORDER BY reservation_handle, caller_position
            """
        )
        for item in reserved:
            item["safe"] = bool(item["safe"])
            item["solvable"] = bool(item["solvable"])
        snapshot["reserved_outpoints"] = reserved
        snapshot["actor_wallet_operations"] = rows(
            """
            SELECT operation_id, actor_ordinal, wallet_ordinal,
                   operation_kind, idempotency_key, request_sha256,
                   result_sha256, state, repository_sequence
            FROM actor_wallet_operations
            ORDER BY COALESCE(repository_sequence, 9223372036854775807),
                     operation_id
            """
        )
        audit_rows = rows(
            """
            SELECT audit_sequence, audit_event_id,
                   previous_audit_digest, safe_audit_payload
            FROM actor_wallet_audit ORDER BY audit_sequence
            """
        )
        for item in audit_rows:
            try:
                payload = json.loads(str(item.pop("safe_audit_payload")))
            except json.JSONDecodeError:
                raise _repository_error() from None
            item["safe_audit_payload"] = payload
        snapshot["actor_wallet_audit"] = audit_rows
        return snapshot

    def aggregate_counts(self) -> dict[str, int]:
        with self._connect() as connection:
            values = {
                "actor_count": int(
                    connection.execute(
                        "SELECT COUNT(*) FROM actor_principals"
                    ).fetchone()[0]
                ),
                "wallet_count": int(
                    connection.execute(
                        "SELECT COUNT(*) FROM actor_wallets"
                    ).fetchone()[0]
                ),
                "bootstrap_outpoint_count": int(
                    connection.execute(
                        "SELECT COUNT(*) FROM actor_bootstrap_outpoints"
                    ).fetchone()[0]
                ),
                "actor_sats": int(
                    connection.execute(
                        """
                        SELECT COALESCE(SUM(value_sats), 0)
                        FROM actor_bootstrap_outpoints
                        """
                    ).fetchone()[0]
                ),
            }
        return values

    def ensure_no_transitional_state(self) -> None:
        with self._connect() as connection:
            operation = connection.execute(
                """
                SELECT 1 FROM actor_wallet_operations
                WHERE state != 'COMMITTED' LIMIT 1
                """
            ).fetchone()
            reservation = connection.execute(
                """
                SELECT 1 FROM utxo_reservations
                WHERE state IN ('PREPARING', 'RELEASING') LIMIT 1
                """
            ).fetchone()
        if operation is not None or reservation is not None:
            raise GatewayError("reservation_reconciliation_required")


__all__ = [
    "ActorWalletRepository",
    "PHASE04_ADOPTION_MANIFEST",
    "PHASE04_ADOPTION_MANIFEST_TEMPORARY",
    "PHASE04_CAPABILITY_BUNDLE",
    "PHASE04_CAPABILITY_BUNDLE_TEMPORARY",
    "PHASE04_DATABASE",
    "PHASE04_DIRECTORY",
    "PHASE04_POLICY",
]
