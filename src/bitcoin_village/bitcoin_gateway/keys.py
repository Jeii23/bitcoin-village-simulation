"""Deterministic, domain-separated Phase 3 key and output ordering policy."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from dataclasses import dataclass
from typing import Iterable

from bitcoin_village.bitcoin_gateway.schemas import SPLIT_LABELS

SECP256K1_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
SECP256K1_FIELD = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
SECP256K1_GENERATOR = (
    0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
    0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
)


class SecretBuffer:
    """Mutable bounded secret material with a deliberately opaque representation."""

    __slots__ = ("_value",)

    def __init__(self, value: bytes) -> None:
        if not isinstance(value, bytes) or len(value) != 32:
            raise ValueError("secret_buffer_invalid")
        self._value = bytearray(value)

    def copy_bytes(self) -> bytes:
        if len(self._value) != 32:
            raise ValueError("secret_buffer_cleared")
        return bytes(self._value)

    def clear(self) -> None:
        for index in range(len(self._value)):
            self._value[index] = 0
        self._value.clear()

    def __repr__(self) -> str:
        return "SecretBuffer(<redacted>)"

    __str__ = __repr__


@dataclass(frozen=True, slots=True)
class LogicalActorSlot:
    actor_identifier: str
    actor_index: int
    split_label: str
    split_index: int
    logical_slot_index: int
    value_sats: int


def _hmac(key: bytes, label: str, *coordinates: str) -> bytes:
    message = bytearray(label.encode("ascii"))
    for coordinate in coordinates:
        message.extend(b"\x00")
        message.extend(coordinate.encode("ascii"))
    return hmac.new(key, bytes(message), hashlib.sha256).digest()


def domain_roots(
    provisioning_root: bytes, scenario_id: str, actors: Iterable[str]
) -> tuple[bytes, bytes, dict[str, bytes], bytes]:
    if len(provisioning_root) != 32:
        raise ValueError("provisioning_root_invalid")
    technical = _hmac(
        provisioning_root, "bvs-phase03-technical-root-v1", scenario_id
    )
    government = _hmac(
        provisioning_root, "bvs-phase03-government-root-v1", scenario_id
    )
    actor_roots = {
        actor: _hmac(
            provisioning_root,
            "bvs-phase03-actor-root-v1",
            scenario_id,
            actor,
        )
        for actor in actors
    }
    ordering = _hmac(
        provisioning_root,
        "bvs-phase03-actor-output-order-root-v1",
        scenario_id,
    )
    values = [technical, government, ordering, *actor_roots.values()]
    if len(values) != len(set(values)):
        raise ValueError("key_domain_collision")
    return technical, government, actor_roots, ordering


def derive_private_scalar(domain_root: bytes, purpose: str, index: int = 0) -> bytes:
    if len(domain_root) != 32 or not purpose or not 0 <= index <= 0xFFFFFFFF:
        raise ValueError("key_coordinate_invalid")
    for counter in range(0x100000000):
        message = (
            b"bvs-phase03-p2wpkh-key-v1"
            + b"\x00"
            + purpose.encode("ascii")
            + b"\x00"
            + index.to_bytes(4, "big")
            + counter.to_bytes(4, "big")
        )
        candidate = hmac.new(domain_root, message, hashlib.sha256).digest()
        numeric = int.from_bytes(candidate, "big")
        if 1 <= numeric < SECP256K1_ORDER:
            return candidate
    raise ValueError("key_rejection_exhausted")


def _base58_encode(raw: bytes) -> str:
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    numeric = int.from_bytes(raw, "big")
    output = ""
    while numeric:
        numeric, remainder = divmod(numeric, 58)
        output = alphabet[remainder] + output
    zeroes = len(raw) - len(raw.lstrip(b"\x00"))
    return "1" * zeroes + (output or "")


def compressed_testnet_wif(private_scalar: bytes) -> str:
    if len(private_scalar) != 32:
        raise ValueError("private_scalar_invalid")
    numeric = int.from_bytes(private_scalar, "big")
    if not 1 <= numeric < SECP256K1_ORDER:
        raise ValueError("private_scalar_invalid")
    payload = b"\xef" + private_scalar + b"\x01"
    checksum = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    return _base58_encode(payload + checksum)


def _point_add(
    first: tuple[int, int] | None,
    second: tuple[int, int] | None,
) -> tuple[int, int] | None:
    if first is None:
        return second
    if second is None:
        return first
    x1, y1 = first
    x2, y2 = second
    if x1 == x2 and (y1 + y2) % SECP256K1_FIELD == 0:
        return None
    if first == second:
        slope = (3 * x1 * x1) * pow(2 * y1, -1, SECP256K1_FIELD)
    else:
        slope = (y2 - y1) * pow(x2 - x1, -1, SECP256K1_FIELD)
    slope %= SECP256K1_FIELD
    x3 = (slope * slope - x1 - x2) % SECP256K1_FIELD
    y3 = (slope * (x1 - x3) - y1) % SECP256K1_FIELD
    return x3, y3


def compressed_public_key(private_scalar: bytes) -> str:
    if len(private_scalar) != 32:
        raise ValueError("private_scalar_invalid")
    numeric = int.from_bytes(private_scalar, "big")
    if not 1 <= numeric < SECP256K1_ORDER:
        raise ValueError("private_scalar_invalid")
    result: tuple[int, int] | None = None
    addend: tuple[int, int] | None = SECP256K1_GENERATOR
    remaining = numeric
    while remaining:
        if remaining & 1:
            result = _point_add(result, addend)
        addend = _point_add(addend, addend)
        remaining >>= 1
    if result is None:
        raise ValueError("private_scalar_invalid")
    x_coordinate, y_coordinate = result
    prefix = "02" if y_coordinate % 2 == 0 else "03"
    return prefix + f"{x_coordinate:064x}"


def wallet_passphrase(domain_root: bytes, identity_id: str) -> str:
    raw = _hmac(
        domain_root,
        "bvs-phase03-wallet-passphrase-v1",
        identity_id,
    )
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def deterministic_wallet_name(scenario_id: str, identity_id: str) -> str:
    raw = (
        b"bvs-phase03-wallet-name-v1"
        + b"\x00"
        + scenario_id.encode("ascii")
        + b"\x00"
        + identity_id.encode("ascii")
    )
    return "w_" + hashlib.sha256(raw).hexdigest()[:24]


def split_balance(balance_sats: int) -> tuple[int, int, int, int]:
    if not isinstance(balance_sats, int) or isinstance(balance_sats, bool) or balance_sats <= 0:
        raise ValueError("balance_invalid")
    split_40 = balance_sats * 40 // 100
    split_30 = balance_sats * 30 // 100
    split_20 = balance_sats * 20 // 100
    split_10 = balance_sats - split_40 - split_30 - split_20
    return split_40, split_30, split_20, split_10


def logical_actor_slots(
    allocations: Iterable[tuple[str, int]],
) -> tuple[LogicalActorSlot, ...]:
    output: list[LogicalActorSlot] = []
    for actor_index, (actor, balance) in enumerate(allocations):
        for split_index, (label, value) in enumerate(
            zip(SPLIT_LABELS, split_balance(balance), strict=True)
        ):
            output.append(
                LogicalActorSlot(
                    actor_identifier=actor,
                    actor_index=actor_index,
                    split_label=label,
                    split_index=split_index,
                    logical_slot_index=4 * actor_index + split_index,
                    value_sats=value,
                )
            )
    if len(output) != 60:
        raise ValueError("actor_slot_count_invalid")
    return tuple(output)


def permute_actor_slots(
    ordering_root: bytes,
    scenario_id: str,
    slots: Iterable[LogicalActorSlot],
) -> tuple[LogicalActorSlot, ...]:
    if len(ordering_root) != 32:
        raise ValueError("ordering_root_invalid")
    keyed: list[tuple[bytes, int, LogicalActorSlot]] = []
    for slot in slots:
        key = _hmac(
            ordering_root,
            "bvs-phase03-output-order-v1",
            scenario_id,
            slot.actor_identifier,
            slot.split_label,
        )
        keyed.append((key, slot.logical_slot_index, slot))
    keyed.sort(key=lambda item: (item[0], item[1]))
    ordered = tuple(item[2] for item in keyed)
    if {slot.logical_slot_index for slot in ordered} != set(range(60)):
        raise ValueError("actor_slot_bijection_invalid")
    return ordered


def fingerprint_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def fingerprint_script(script_hex: str) -> str:
    try:
        raw = bytes.fromhex(script_hex)
    except ValueError:
        raise ValueError("script_invalid") from None
    return hashlib.sha256(raw).hexdigest()


def _phase04_ascii(value: str) -> bytes:
    if not isinstance(value, str) or not value:
        raise ValueError("phase04_ascii_invalid")
    try:
        return value.encode("ascii", errors="strict")
    except UnicodeEncodeError:
        raise ValueError("phase04_ascii_invalid") from None


def _phase04_u16(value: int) -> bytes:
    if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 0xFFFF:
        raise ValueError("phase04_integer_invalid")
    return value.to_bytes(2, "big")


def _phase04_u32(value: int) -> bytes:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or not 0 <= value <= 0xFFFFFFFF
    ):
        raise ValueError("phase04_integer_invalid")
    return value.to_bytes(4, "big")


def _phase04_u64(value: int) -> bytes:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or not 0 <= value <= 0xFFFFFFFFFFFFFFFF
    ):
        raise ValueError("phase04_integer_invalid")
    return value.to_bytes(8, "big")


def _phase04_validate_json(value: object) -> None:
    if value is None or isinstance(value, (str, bool)):
        if isinstance(value, str):
            _phase04_ascii(value)
        return
    if isinstance(value, int) and not isinstance(value, bool):
        return
    if isinstance(value, list):
        for item in value:
            _phase04_validate_json(item)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError("phase04_canonical_json_invalid")
            _phase04_ascii(key)
            _phase04_validate_json(item)
        return
    raise ValueError("phase04_canonical_json_invalid")


def phase04_canonical_json(value: object) -> bytes:
    """Return the sole Phase 4 canonical JSON byte representation."""

    _phase04_validate_json(value)
    return json.dumps(
        value,
        ensure_ascii=True,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def phase04_outpoint(txid: str, vout: int) -> bytes:
    if (
        not isinstance(txid, str)
        or len(txid) != 64
        or txid != txid.lower()
        or any(character not in "0123456789abcdef" for character in txid)
    ):
        raise ValueError("phase04_outpoint_invalid")
    return bytes.fromhex(txid) + _phase04_u32(vout)


def phase04_ordered_outpoint_vector(
    outpoints: Iterable[tuple[str, int]],
) -> bytes:
    coordinates = tuple(outpoints)
    if not 1 <= len(coordinates) <= 64:
        raise ValueError("phase04_outpoint_vector_invalid")
    return _phase04_u16(len(coordinates)) + b"".join(
        phase04_outpoint(txid, vout) for txid, vout in coordinates
    )


def actor_capability_secret(actor_root: bytes, scenario_id: str) -> bytes:
    if not isinstance(actor_root, bytes) or len(actor_root) != 32:
        raise ValueError("actor_capability_root_invalid")
    return hmac.new(
        actor_root,
        b"bvs-phase04-actor-capability-v1"
        + b"\x00"
        + _phase04_ascii(scenario_id),
        hashlib.sha256,
    ).digest()


def actor_capability_token(capability_secret: bytes) -> str:
    if not isinstance(capability_secret, bytes) or len(capability_secret) != 32:
        raise ValueError("actor_capability_secret_invalid")
    token = "bvs4_" + base64.urlsafe_b64encode(capability_secret).rstrip(b"=").decode(
        "ascii"
    )
    if len(token) != 48:
        raise ValueError("actor_capability_token_invalid")
    return token


def actor_capability_fingerprint(capability_secret: bytes) -> str:
    if not isinstance(capability_secret, bytes) or len(capability_secret) != 32:
        raise ValueError("actor_capability_secret_invalid")
    return "cf_sha256:" + hashlib.sha256(
        b"bvs-phase04-capability-fingerprint-v1"
        + b"\x00"
        + capability_secret
    ).hexdigest()


def actor_wallet_root(capability_secret: bytes, wallet_ordinal: int) -> bytes:
    if not isinstance(capability_secret, bytes) or len(capability_secret) != 32:
        raise ValueError("actor_capability_secret_invalid")
    return hmac.new(
        capability_secret,
        b"bvs-phase04-wallet-root-v1" + b"\x00" + _phase04_u32(wallet_ordinal),
        hashlib.sha256,
    ).digest()


def actor_wallet_passphrase(wallet_root: bytes) -> str:
    if not isinstance(wallet_root, bytes) or len(wallet_root) != 32:
        raise ValueError("actor_wallet_root_invalid")
    raw = hmac.new(
        wallet_root,
        b"bvs-phase04-wallet-passphrase-v1",
        hashlib.sha256,
    ).digest()
    value = base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
    if len(value) != 43:
        raise ValueError("actor_wallet_passphrase_invalid")
    return value


def actor_core_wallet_name(capability_secret: bytes, wallet_ordinal: int) -> str:
    if not isinstance(capability_secret, bytes) or len(capability_secret) != 32:
        raise ValueError("actor_capability_secret_invalid")
    digest = hmac.new(
        capability_secret,
        b"bvs-phase04-core-wallet-name-v1"
        + b"\x00"
        + _phase04_u32(wallet_ordinal),
        hashlib.sha256,
    ).hexdigest()
    return "p4w_" + digest[:32]


def actor_wallet_handle(capability_secret: bytes, wallet_ordinal: int) -> str:
    if not isinstance(capability_secret, bytes) or len(capability_secret) != 32:
        raise ValueError("actor_capability_secret_invalid")
    digest = hmac.new(
        capability_secret,
        b"bvs-phase04-wallet-handle-v1"
        + b"\x00"
        + _phase04_u32(wallet_ordinal),
        hashlib.sha256,
    ).hexdigest()
    return "aw_" + digest[:24]


def actor_address_handle(
    wallet_root: bytes,
    branch: str,
    address_index: int,
) -> str:
    if not isinstance(wallet_root, bytes) or len(wallet_root) != 32:
        raise ValueError("actor_wallet_root_invalid")
    if branch not in {"bootstrap", "receive", "change"}:
        raise ValueError("actor_address_branch_invalid")
    digest = hmac.new(
        wallet_root,
        b"bvs-phase04-address-handle-v1"
        + b"\x00"
        + branch.encode("ascii")
        + b"\x00"
        + _phase04_u32(address_index),
        hashlib.sha256,
    ).hexdigest()
    return "aa_" + digest[:24]


def derive_phase04_private_scalar(
    wallet_root: bytes,
    branch: str,
    address_index: int,
) -> bytes:
    if not isinstance(wallet_root, bytes) or len(wallet_root) != 32:
        raise ValueError("actor_wallet_root_invalid")
    if branch not in {"receive", "change"}:
        raise ValueError("actor_address_branch_invalid")
    for rejection_counter in range(0x100000000):
        candidate = hmac.new(
            wallet_root,
            b"bvs-phase04-p2wpkh-key-v1"
            + b"\x00"
            + branch.encode("ascii")
            + b"\x00"
            + _phase04_u32(address_index)
            + _phase04_u32(rejection_counter),
            hashlib.sha256,
        ).digest()
        if 1 <= int.from_bytes(candidate, "big") < SECP256K1_ORDER:
            return candidate
    raise ValueError("key_rejection_exhausted")


def phase04_operation_identity(
    capability_secret: bytes,
    operation_kind: str,
    wallet_ordinal: int,
    idempotency_key: str,
    operation_input: dict[str, object],
) -> tuple[str, bytes, str]:
    if not isinstance(capability_secret, bytes) or len(capability_secret) != 32:
        raise ValueError("actor_capability_secret_invalid")
    if operation_kind not in {
        "create_wallet",
        "create_address",
        "create_reservation",
        "release_reservation",
    }:
        raise ValueError("operation_kind_invalid")
    request_digest = hashlib.sha256(phase04_canonical_json(operation_input)).digest()
    operation_digest = hmac.new(
        capability_secret,
        b"bvs-phase04-actor-wallet-operation-v1"
        + b"\x00"
        + operation_kind.encode("ascii")
        + b"\x00"
        + _phase04_u32(wallet_ordinal)
        + b"\x00"
        + _phase04_ascii(idempotency_key)
        + b"\x00"
        + request_digest,
        hashlib.sha256,
    ).digest()
    return (
        "ao_" + operation_digest.hex(),
        operation_digest,
        "sha256:" + request_digest.hex(),
    )


def phase04_reservation_identity(
    wallet_root: bytes,
    operation_digest: bytes,
    outpoints: Iterable[tuple[str, int]],
) -> tuple[str, str]:
    if (
        not isinstance(wallet_root, bytes)
        or len(wallet_root) != 32
        or not isinstance(operation_digest, bytes)
        or len(operation_digest) != 32
    ):
        raise ValueError("reservation_identity_invalid")
    vector_digest = hashlib.sha256(
        phase04_ordered_outpoint_vector(outpoints)
    ).hexdigest()
    handle = hmac.new(
        wallet_root,
        b"bvs-phase04-reservation-handle-v1"
        + b"\x00"
        + operation_digest,
        hashlib.sha256,
    ).hexdigest()
    return "ar_" + handle[:32], "sha256:" + vector_digest


def phase04_descriptor_set_fingerprint(
    ordered_descriptor_records: list[dict[str, object]],
) -> str:
    digest = hashlib.sha256(
        b"bvs-phase04-public-descriptor-set-v1"
        + b"\x00"
        + phase04_canonical_json(ordered_descriptor_records)
    ).hexdigest()
    return "ds_sha256:" + digest


def phase04_repository_terminal_fingerprint(
    repository_snapshot: dict[str, object],
) -> str:
    digest = hashlib.sha256(
        b"bvs-phase04-wallet-repository-terminal-v1"
        + b"\x00"
        + phase04_canonical_json(repository_snapshot)
    ).hexdigest()
    return "rt_sha256:" + digest


def phase04_audit_identity(
    sequence: int,
    previous_audit_digest: bytes,
    safe_audit_payload: dict[str, object],
) -> tuple[str, str]:
    if not isinstance(previous_audit_digest, bytes) or len(previous_audit_digest) != 32:
        raise ValueError("audit_previous_digest_invalid")
    digest = hashlib.sha256(
        b"bvs-phase04-actor-wallet-audit-event-v1"
        + b"\x00"
        + _phase04_u64(sequence)
        + b"\x00"
        + previous_audit_digest
        + b"\x00"
        + phase04_canonical_json(safe_audit_payload)
    ).digest()
    return "ae_" + digest.hex(), "sha256:" + digest.hex()


__all__ = [
    "LogicalActorSlot",
    "SECP256K1_ORDER",
    "SecretBuffer",
    "compressed_testnet_wif",
    "compressed_public_key",
    "derive_private_scalar",
    "derive_phase04_private_scalar",
    "deterministic_wallet_name",
    "domain_roots",
    "fingerprint_script",
    "fingerprint_text",
    "logical_actor_slots",
    "permute_actor_slots",
    "actor_address_handle",
    "actor_capability_fingerprint",
    "actor_capability_secret",
    "actor_capability_token",
    "actor_core_wallet_name",
    "actor_wallet_handle",
    "actor_wallet_passphrase",
    "actor_wallet_root",
    "phase04_audit_identity",
    "phase04_canonical_json",
    "phase04_descriptor_set_fingerprint",
    "phase04_operation_identity",
    "phase04_ordered_outpoint_vector",
    "phase04_outpoint",
    "phase04_repository_terminal_fingerprint",
    "phase04_reservation_identity",
    "split_balance",
    "wallet_passphrase",
]
