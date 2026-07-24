"""Owner-only atomic Phase 3 journal, audit, manifest, and recovery state."""

from __future__ import annotations

import hashlib
import json
import os
import stat
from pathlib import Path
from typing import Iterable

from pydantic import ValidationError

from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.schemas import (
    BootstrapJournalEntryV1,
    BootstrapManifestEnvelopeV1,
    BootstrapStateV1,
)


def canonical_json(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")


def _atomic_write(path: Path, payload: bytes) -> None:
    temporary = path.with_name(f".{path.name}.part")
    try:
        temporary.unlink(missing_ok=True)
        descriptor = os.open(
            temporary,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_CLOEXEC", 0),
            0o600,
        )
        try:
            with os.fdopen(descriptor, "wb", closefd=False) as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(descriptor)
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise GatewayError("recovery_ambiguous") from None


class BootstrapStateStore:
    JOURNAL = "bootstrap-journal.json"
    AUDIT = "gateway-audit.json"
    MANIFEST = "bootstrap-manifest.json"
    RAW_TRANSACTION = "bootstrap-transaction.hex"
    QUARANTINE_DIRECTORY = "quarantine"

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self._require_root()

    def _require_root(self) -> None:
        try:
            metadata = os.lstat(self.root)
        except FileNotFoundError:
            try:
                self.root.mkdir(mode=0o700, parents=True)
                metadata = os.lstat(self.root)
            except OSError:
                raise GatewayError("recovery_ambiguous") from None
        except OSError:
            raise GatewayError("recovery_ambiguous") from None
        if (
            not stat.S_ISDIR(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or metadata.st_uid != os.geteuid()
            or stat.S_IMODE(metadata.st_mode) != 0o700
        ):
            raise GatewayError("recovery_ambiguous")

    def _path(self, name: str) -> Path:
        if name not in {self.JOURNAL, self.AUDIT, self.MANIFEST, self.RAW_TRANSACTION}:
            raise GatewayError("recovery_ambiguous")
        return self.root / name

    def journal(self) -> tuple[BootstrapJournalEntryV1, ...]:
        path = self._path(self.JOURNAL)
        if not path.exists():
            return ()
        try:
            metadata = os.lstat(path)
            if (
                not stat.S_ISREG(metadata.st_mode)
                or stat.S_ISLNK(metadata.st_mode)
                or metadata.st_uid != os.geteuid()
                or stat.S_IMODE(metadata.st_mode) != 0o600
                or metadata.st_nlink != 1
                or metadata.st_size > 4 * 1024 * 1024
            ):
                raise GatewayError("recovery_ambiguous")
            parsed = json.loads(path.read_bytes())
            if not isinstance(parsed, list):
                raise GatewayError("recovery_ambiguous")
            hydrated: list[dict[str, object]] = []
            for item in parsed:
                if not isinstance(item, dict):
                    raise GatewayError("recovery_ambiguous")
                hydrated.append(
                    {
                        **item,
                        "prior_state": BootstrapStateV1(item.get("prior_state")),
                        "current_state": BootstrapStateV1(item.get("current_state")),
                    }
                )
            entries = tuple(
                BootstrapJournalEntryV1.model_validate(item) for item in hydrated
            )
        except GatewayError:
            raise
        except (OSError, ValueError, json.JSONDecodeError, ValidationError):
            raise GatewayError("recovery_ambiguous") from None
        self.verify_journal(entries)
        return entries

    @staticmethod
    def verify_journal(entries: Iterable[BootstrapJournalEntryV1]) -> None:
        previous: str | None = None
        prior_state = BootstrapStateV1.EMPTY
        operation_ids: set[str] = set()
        for sequence, entry in enumerate(entries):
            if (
                entry.sequence != sequence
                or entry.previous_hash != previous
                or entry.prior_state != prior_state
                or entry.operation_id in operation_ids
            ):
                raise GatewayError("recovery_ambiguous")
            unhashed = entry.model_dump(mode="json")
            unhashed.pop("current_hash")
            computed = "sha256:" + hashlib.sha256(canonical_json(unhashed)).hexdigest()
            if computed != entry.current_hash:
                raise GatewayError("recovery_ambiguous")
            operation_ids.add(entry.operation_id)
            previous = entry.current_hash
            prior_state = entry.current_state

    def current_state(self) -> BootstrapStateV1:
        entries = self.journal()
        return entries[-1].current_state if entries else BootstrapStateV1.EMPTY

    def append_transition(
        self,
        *,
        operation_id: str,
        operation_name: str,
        expected_prior_state: BootstrapStateV1,
        current_state: BootstrapStateV1,
        public_evidence: dict[str, str | int | bool],
    ) -> BootstrapJournalEntryV1:
        entries = list(self.journal())
        actual = entries[-1].current_state if entries else BootstrapStateV1.EMPTY
        if actual != expected_prior_state:
            raise GatewayError(
                "bootstrap_state_conflict",
                operation_id=operation_id,
                state=actual.value,
            )
        previous = entries[-1].current_hash if entries else None
        unhashed = {
            "schema_version": "bootstrap-journal-entry-v1",
            "sequence": len(entries),
            "prior_state": actual,
            "current_state": current_state,
            "operation_id": operation_id,
            "operation_name": operation_name,
            "public_evidence": public_evidence,
            "previous_hash": previous,
        }
        current_hash = "sha256:" + hashlib.sha256(canonical_json(unhashed)).hexdigest()
        entry = BootstrapJournalEntryV1.model_validate(
            {**unhashed, "current_hash": current_hash}
        )
        entries.append(entry)
        _atomic_write(
            self._path(self.JOURNAL),
            canonical_json([item.model_dump(mode="json") for item in entries]) + b"\n",
        )
        return entry

    def write_audit(self, events: list[dict[str, object]]) -> None:
        _atomic_write(self._path(self.AUDIT), canonical_json(events) + b"\n")

    def write_manifest(self, envelope: BootstrapManifestEnvelopeV1) -> bytes:
        payload = canonical_json(envelope.model_dump(mode="json")) + b"\n"
        _atomic_write(self._path(self.MANIFEST), payload)
        return payload

    def read_manifest(self) -> BootstrapManifestEnvelopeV1:
        path = self._path(self.MANIFEST)
        try:
            metadata = os.lstat(path)
            if (
                not stat.S_ISREG(metadata.st_mode)
                or stat.S_ISLNK(metadata.st_mode)
                or metadata.st_uid != os.geteuid()
                or stat.S_IMODE(metadata.st_mode) != 0o600
                or metadata.st_nlink != 1
                or metadata.st_size > 16 * 1024 * 1024
            ):
                raise GatewayError("manifest_invalid")
            return BootstrapManifestEnvelopeV1.model_validate_json(path.read_bytes())
        except FileNotFoundError:
            raise GatewayError("manifest_missing") from None
        except GatewayError:
            raise
        except (OSError, ValidationError):
            raise GatewayError("manifest_invalid") from None

    def quarantine_invalid_manifest(self) -> Path:
        path = self._path(self.MANIFEST)
        try:
            metadata = os.lstat(path)
            if (
                not stat.S_ISREG(metadata.st_mode)
                or stat.S_ISLNK(metadata.st_mode)
                or metadata.st_uid != os.geteuid()
                or stat.S_IMODE(metadata.st_mode) != 0o600
                or metadata.st_nlink != 1
                or metadata.st_size > 16 * 1024 * 1024
            ):
                raise GatewayError("manifest_invalid")
            payload = path.read_bytes()
            quarantine = self.root / self.QUARANTINE_DIRECTORY
            if not quarantine.exists():
                quarantine.mkdir(mode=0o700)
            quarantine_metadata = os.lstat(quarantine)
            if (
                not stat.S_ISDIR(quarantine_metadata.st_mode)
                or stat.S_ISLNK(quarantine_metadata.st_mode)
                or quarantine_metadata.st_uid != os.geteuid()
                or stat.S_IMODE(quarantine_metadata.st_mode) != 0o700
            ):
                raise GatewayError("manifest_invalid")
            digest = hashlib.sha256(payload).hexdigest()
            destination = quarantine / f"bootstrap-manifest.{digest}.invalid"
            if destination.exists():
                existing = os.lstat(destination)
                if (
                    not stat.S_ISREG(existing.st_mode)
                    or stat.S_ISLNK(existing.st_mode)
                    or existing.st_uid != os.geteuid()
                    or stat.S_IMODE(existing.st_mode) != 0o600
                    or existing.st_nlink != 1
                    or destination.read_bytes() != payload
                ):
                    raise GatewayError("manifest_invalid")
                return destination
            _atomic_write(destination, payload)
            return destination
        except GatewayError:
            raise
        except OSError:
            raise GatewayError("manifest_invalid") from None

    def write_raw_transaction(self, raw_hex: str) -> None:
        if not raw_hex or len(raw_hex) > 2 * 1024 * 1024:
            raise GatewayError("bootstrap_structure_mismatch")
        try:
            bytes.fromhex(raw_hex)
        except ValueError:
            raise GatewayError("bootstrap_structure_mismatch") from None
        _atomic_write(self._path(self.RAW_TRANSACTION), raw_hex.encode("ascii") + b"\n")

    def read_raw_transaction(self) -> str:
        try:
            value = self._path(self.RAW_TRANSACTION).read_text(encoding="ascii").strip()
            bytes.fromhex(value)
            return value
        except (OSError, UnicodeError, ValueError):
            raise GatewayError("recovery_ambiguous") from None


__all__ = ["BootstrapStateStore", "canonical_json"]
