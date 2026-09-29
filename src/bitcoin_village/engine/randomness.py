"""phase05-hmac-sha256-v2: execution authority and experimental draws."""

from __future__ import annotations

import base64
import os
import stat
from collections.abc import Callable, Sequence

from bitcoin_village.domain import event_schemas as s
from bitcoin_village.persistence.canonical import (
    Phase05Error, canonical_json, clear, content_hash, content_identifier,
    domain_bytes, hmac256, lp, raw_digest, sha256, u16, u32, u64,
)
from bitcoin_village.security.secret_scan import SecretRegistry, SecretScanner

POLICY = "phase05-hmac-sha256-v2"
SEMANTIC_SLOTS = (("engine", 0),) + tuple(("actor", n) for n in range(15))


def matched_scenario_id(value: s.MatchedScenarioInputV1) -> str:
    return content_identifier("matched_scenario_sha256:", "bvs-phase05-matched-scenario-id-v1", value)


def exogenous_context_id(value: s.ExogenousRandomnessContextV1) -> str:
    return content_identifier("exogenous_context_sha256:", "bvs-phase05-exogenous-context-id-v1", value)


def treatment_id(value: s.TreatmentIdentityInputV1) -> str:
    return content_identifier("treatment_sha256:", "bvs-phase05-treatment-id-v1", value)


def treatment_context_id(value: s.TreatmentRandomnessContextV1) -> str:
    return content_identifier("treatment_context_sha256:", "bvs-phase05-treatment-context-id-v1", value)


def run_id(value: s.SimulationRunInputV1) -> str:
    return "run_sha256:" + sha256(domain_bytes("bvs-phase05-run-id-v1") + raw_digest(content_hash(value), "sha256:"))[7:]


def prehistory_source_id(kind: str, source_sha256: str) -> str:
    if kind not in ("phase3_bootstrap_checkpoint", "phase4_actor_wallet_adoption"):
        raise Phase05Error("prehistory_boundary_invalid")
    return "prehistory_sha256:" + sha256(domain_bytes("bvs-phase05-prehistory-source-v1") + lp(kind.encode("ascii")) + raw_digest(source_sha256, "sha256:"))[7:]


def seed_commitment(seed: bytearray) -> str:
    if type(seed) is not bytearray or len(seed) != 32:
        raise Phase05Error("experimental_context_invalid")
    return sha256(domain_bytes("bvs-phase05-master-seed-commitment-v1") + seed)


def read_seed(fd: int) -> bytearray:
    """Read one operator-owned anonymous descriptor; never discover a seed path."""
    seed = bytearray()
    try:
        metadata = os.fstat(fd)
        anonymous = stat.S_ISFIFO(metadata.st_mode) or (stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 0)
        if not anonymous or metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) != 0o600:
            raise Phase05Error("secret_material_forbidden")
        while len(seed) < 33:
            chunk = os.read(fd, 33-len(seed))
            if not chunk:
                break
            seed.extend(chunk)
        if len(seed) != 32:
            raise Phase05Error("experimental_context_invalid")
        return seed
    except BaseException:
        clear(seed)
        raise Phase05Error("secret_material_forbidden") from None


class _BufferRegistry(SecretRegistry):
    """Use the Phase 1 scanner with scoped mutable material, without retaining plaintext strings."""

    __slots__ = ("_buffers",)

    def __init__(self, buffers: Sequence[bytearray]):
        # A public scope key is sufficient here; fingerprints are never exported.
        super().__init__(b"phase05-private-scan-scope-v1")
        self._buffers = buffers

    def _registered_items(self):
        values = list(super()._registered_items())
        for index, buffer in enumerate(self._buffers):
            if any(buffer):
                values.append((f"phase05_material_{index}", buffer.hex()))
                values.append((f"phase05_encoded_{index}", base64.b64encode(buffer).decode("ascii")))
                try:
                    text = buffer.decode("utf-8")
                except UnicodeError:
                    continue
                if text:
                    values.append((f"phase05_raw_{index}", text))
        return tuple(values)


class Randomness:
    """Bounded key owner. Exogenous HMAC inputs have no execution identifiers."""

    __slots__ = ("_seed", "_identity_key", "_exogenous_key", "_treatment_key", "_closed", "_run_id", "_exo_id", "_treatment_id", "_epoch", "registry")

    def __init__(self, seed: bytearray, *, execution_id: str,
                 matched: s.MatchedScenarioInputV1,
                 exogenous: s.ExogenousRandomnessContextV1,
                 treatment: s.TreatmentIdentityInputV1,
                 treatment_context: s.TreatmentRandomnessContextV1):
        self._seed = bytearray()
        self._identity_key = bytearray()
        self._exogenous_key = bytearray()
        self._treatment_key = bytearray()
        self._closed = False
        try:
            if type(seed) is not bytearray or len(seed) != 32:
                raise Phase05Error("experimental_context_invalid")
            self._seed.extend(seed)
            if seed_commitment(seed) != exogenous.master_seed_commitment or matched_scenario_id(matched) != exogenous.matched_scenario_id:
                raise Phase05Error("experimental_context_invalid")
            self._run_id = execution_id
            self._exo_id = exogenous_context_id(exogenous)
            self._treatment_id = treatment_context_id(treatment_context)
            self._epoch = matched.scenario.epoch_time_us
            if treatment_context.exogenous_randomness_context_id != self._exo_id or treatment_context.treatment_id != treatment_id(treatment):
                raise Phase05Error("experimental_context_invalid")
            self._identity_key = hmac256(self._seed, domain_bytes("bvs-phase05-run-identity-key-v1") + raw_digest(execution_id, "run_sha256:"))
            self._exogenous_key = hmac256(self._seed, domain_bytes("bvs-phase05-exogenous-randomness-key-v1") + raw_digest(self._exo_id, "exogenous_context_sha256:"))
            self._treatment_key = hmac256(self._seed, domain_bytes("bvs-phase05-treatment-randomness-key-v1") + raw_digest(self._treatment_id, "treatment_context_sha256:"))
            self.registry = _BufferRegistry((self._seed, self._identity_key, self._exogenous_key, self._treatment_key))
        except BaseException:
            self.close()
            raise Phase05Error("experimental_context_invalid") from None
        finally:
            if type(seed) is bytearray:
                clear(seed)

    def __repr__(self):
        return "Randomness(closed=" + str(self._closed) + ")"

    def __enter__(self):
        self._require_open()
        return self

    def __exit__(self, *_):
        self.close()

    def __reduce__(self):
        raise Phase05Error("secret_material_forbidden")

    def close(self):
        for buffer in (self._seed, self._identity_key, self._exogenous_key, self._treatment_key):
            clear(buffer)
        self._closed = True

    def _require_open(self):
        if self._closed:
            raise Phase05Error("experimental_context_invalid")

    def assert_safe(self, value: object) -> None:
        self._require_open()
        if not SecretScanner().scan(value, self.registry).clean:
            raise Phase05Error("secret_material_forbidden")

    def verify_run(self, run: s.SimulationRunV1) -> None:
        """Bind live key ownership to the complete validated execution before mutation."""
        self._require_open()
        if (self._run_id != run.run_id
            or seed_commitment(self._seed) != run.run_input.master_seed_commitment
            or self._exo_id != exogenous_context_id(run.exogenous_context)
            or self._treatment_id != treatment_context_id(run.treatment_context)
            or self._epoch != run.run_input.epoch_time_us):
            raise Phase05Error("experimental_context_invalid")

    def principal(self, kind: str, ordinal: int) -> s.PrincipalV1:
        self._require_open()
        if type(ordinal) is not int or (kind, ordinal) not in SEMANTIC_SLOTS:
            raise Phase05Error("experimental_context_invalid")
        output = hmac256(self._identity_key, domain_bytes("bvs-phase05-principal-v1") + lp(kind.encode("ascii")) + u16(ordinal))
        try:
            return s.make(s.PrincipalV1, run_id=self._run_id, principal_id="principal_hmac256:" + output.hex(), principal_kind=kind, principal_ordinal=ordinal)
        finally:
            clear(output)

    def principals(self) -> tuple[s.PrincipalV1, ...]:
        return tuple(sorted((self.principal(*slot) for slot in SEMANTIC_SLOTS), key=lambda p: p.principal_id))

    def wallet_container_ref(self, principal: s.PrincipalV1, wallet_ordinal: int) -> str:
        self._require_open()
        if principal != self.principal(principal.principal_kind, principal.principal_ordinal) or principal.principal_kind != "actor":
            raise Phase05Error("source_owner_mismatch")
        message = domain_bytes("bvs-phase05-wallet-container-ref-v1") + raw_digest(principal.principal_id, "principal_hmac256:") + u16(wallet_ordinal)
        output = hmac256(self._identity_key, message)
        try:
            return "wallet_container_hmac256:" + output.hex()
        finally:
            clear(output)

    def _clock_bytes(self, c) -> bytes:
        if c.simulation_time_us < self._epoch or c.day != (c.simulation_time_us-self._epoch)//86_400_000_000 or c.phase_ordinal != 5:
            raise Phase05Error("randomness_coordinate_invalid")
        return u64(c.simulation_time_us) + u32(c.day) + u16(c.phase_ordinal) + u32(c.round) + u64(c.tick)

    def exogenous(self, coordinates: s.ExogenousRandomCoordinatesV1) -> s.DeterministicRandomDrawV1:
        self._require_open()
        if type(coordinates) is not s.ExogenousRandomCoordinatesV1:
            raise Phase05Error("randomness_coordinate_invalid")
        c = s.ExogenousRandomCoordinatesV1.model_validate(coordinates.model_dump())
        domain = "phase05_principal_rank_v1"
        message = domain_bytes("bvs-phase05-exogenous-random-draw-v1") + lp(domain.encode("ascii")) + self._clock_bytes(c) + u32(c.schedule_slot) + lp(c.entity_kind.encode("ascii")) + u16(c.entity_ordinal) + u32(c.draw_index)
        output = hmac256(self._exogenous_key, message)
        try:
            return s.make(s.DeterministicRandomDrawV1, randomness_class="exogenous", randomness_context_id=self._exo_id, domain=domain, coordinates=c, output_hex=output.hex())
        finally:
            clear(output)

    def treatment(self, coordinates: s.TreatmentRandomCoordinatesV1) -> s.DeterministicRandomDrawV1:
        self._require_open()
        if type(coordinates) is not s.TreatmentRandomCoordinatesV1:
            raise Phase05Error("randomness_coordinate_invalid")
        c = s.TreatmentRandomCoordinatesV1.model_validate(coordinates.model_dump())
        domain = "phase05_synthetic_occurrence_v1"
        message = domain_bytes("bvs-phase05-treatment-random-draw-v1") + lp(domain.encode("ascii")) + self._clock_bytes(c) + lp(c.entity_id.encode("utf-8")) + lp(c.decision_id.encode("utf-8")) + u32(c.draw_index)
        output = hmac256(self._treatment_key, message)
        try:
            return s.make(s.DeterministicRandomDrawV1, randomness_class="treatment_specific", randomness_context_id=self._treatment_id, domain=domain, coordinates=c, output_hex=output.hex())
        finally:
            clear(output)


def verify_principal_mapping(run: s.SimulationRunV1, principals: Sequence[s.PrincipalV1], live: Randomness | None = None) -> None:
    if len(principals) != 16 or {(p.principal_kind, p.principal_ordinal) for p in principals} != set(SEMANTIC_SLOTS) or len({p.principal_id for p in principals}) != 16:
        raise Phase05Error("experimental_context_invalid")
    for principal in principals:
        if principal.run_id != run.run_id or (live is not None and principal != live.principal(principal.principal_kind, principal.principal_ordinal)):
            raise Phase05Error("experimental_context_invalid")


def principal_order(rank: s.SeededPrincipalRankV1, principal: s.PrincipalV1):
    if rank.principal_id != principal.principal_id or rank.run_id != principal.run_id:
        raise Phase05Error("experimental_context_invalid")
    c = rank.draw.coordinates
    if (c.entity_kind, c.entity_ordinal) != (principal.principal_kind, principal.principal_ordinal):
        raise Phase05Error("randomness_coordinate_invalid")
    return bytes.fromhex(rank.rank_output_hex), 0 if principal.principal_kind == "engine" else 1, principal.principal_ordinal


def bounded_integer(draw: Callable[[int], s.DeterministicRandomDrawV1], *, upper_bound: int,
                    first_index: int, last_index: int) -> tuple[int, tuple[s.DeterministicRandomDrawV1, ...]]:
    """Reserved-index rejection sampling. The reviewed process owns the bound/range."""
    if type(upper_bound) is not int or not 1 <= upper_bound <= (1 << 63)-1:
        raise Phase05Error("randomness_coordinate_invalid")
    if type(first_index) is not int or type(last_index) is not int or not 0 <= first_index <= last_index <= (1 << 32)-1:
        raise Phase05Error("randomness_index_exhausted")
    limit = (1 << 256) - ((1 << 256) % upper_bound)
    attempts = []
    for index in range(first_index, last_index+1):
        attempt = draw(index)
        if attempt.coordinates.draw_index != index:
            raise Phase05Error("randomness_coordinate_invalid")
        attempts.append(attempt)
        value = int(attempt.output_hex, 16)
        if value < limit:
            return value % upper_bound, tuple(attempts)
    raise Phase05Error("randomness_index_exhausted")
