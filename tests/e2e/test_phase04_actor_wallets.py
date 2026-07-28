from __future__ import annotations

import hmac
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT / "scripts"))

import phase03_provisioning_secret as provisioning  # noqa: E402
import phase04_actor_wallet_gate as gate  # noqa: E402


def _passphrase_pipe(value: bytes) -> int:
    read_fd, write_fd = os.pipe()
    os.write(write_fd, value)
    os.close(write_fd)
    return read_fd


def _initialize_artifact(label: str, passphrase: bytes) -> Path:
    directory = gate.STATE_ROOT / "test-secrets" / label
    directory.mkdir(mode=0o700, parents=True)
    os.chmod(directory, 0o700)
    artifact = directory / "phase03-provisioning-root.gpg"
    original_directory = provisioning.SECRETS_DIRECTORY
    original_artifact = provisioning.ARTIFACT_PATH
    provisioning.SECRETS_DIRECTORY = directory
    provisioning.ARTIFACT_PATH = artifact
    descriptor = _passphrase_pipe(passphrase)
    try:
        provisioning.initialize_artifact(descriptor)
    finally:
        os.close(descriptor)
        provisioning.SECRETS_DIRECTORY = original_directory
        provisioning.ARTIFACT_PATH = original_artifact
    return artifact


def _with_passphrase(
    function: object,
    project: str,
    artifact: Path,
    passphrase: bytes,
) -> dict[str, object]:
    descriptor = _passphrase_pipe(passphrase)
    try:
        return function(
            project,
            passphrase_fd=descriptor,
            artifact=artifact,
        )
    finally:
        os.close(descriptor)


def _actor(
    project: str,
    token: str,
    method: str,
    path: str,
    body: dict[str, object] | None = None,
) -> dict[str, object]:
    status, payload = gate.actor_request(
        project,
        token=token,
        method=method,
        path=path,
        body=body,
    )
    if status != 200 or payload.get("ok") is not True:
        raise AssertionError("actor_request_expected_success")
    return dict(payload["data"])


def _exercise_project(
    project: str,
    artifact: Path,
    passphrase: bytes,
) -> dict[str, object]:
    gate.up(project)
    gate.wait_ready(project)
    bootstrap = _with_passphrase(
        gate.bootstrap, project, artifact, passphrase
    )
    before = gate._service_json(project, "verify-checkpoint")
    adoption = _with_passphrase(gate.adopt, project, artifact, passphrase)
    tokens = gate.capability_tokens(project)
    aggregate_sats = 0
    aggregate_outpoints: set[tuple[str, int]] = set()
    first_wallet = ""
    first_outpoint: dict[str, object] = {}
    actor_wallets: list[str] = []
    for ordinal, token in enumerate(tokens):
        wallets = _actor(project, token, "GET", "/v1/actor/wallets")
        if (
            len(wallets["wallets"]) != 1
            or wallets["wallets"][0]["ordinal"] != 0
            or wallets["wallets"][0]["default_wallet"] is not True
        ):
            raise AssertionError("initial_wallet_inventory_invalid")
        handle = str(wallets["wallets"][0]["wallet_handle"])
        actor_wallets.append(handle)
        balance = _actor(
            project,
            token,
            "GET",
            f"/v1/actor/wallets/{handle}/balance",
        )
        utxos = _actor(
            project,
            token,
            "GET",
            f"/v1/actor/wallets/{handle}/utxos",
        )
        history = _actor(
            project,
            token,
            "GET",
            f"/v1/actor/wallets/{handle}/history",
        )
        addresses = _actor(
            project,
            token,
            "GET",
            f"/v1/actor/wallets/{handle}/addresses",
        )
        if (
            balance["total_sats"]
            != balance["confirmed_sats"] + balance["unconfirmed_sats"]
            or balance["total_sats"]
            != balance["reserved_sats"] + balance["available_sats"]
            or balance["immature_sats"] != 0
            or len(utxos["utxos"]) != 4
            or len(addresses["addresses"]) != 4
            or len(history["entries"]) != 4
        ):
            raise AssertionError("initial_actor_view_invalid")
        serialized = json.dumps(
            {
                "balance": balance,
                "utxos": utxos,
                "history": history,
                "addresses": addresses,
            },
            sort_keys=True,
        )
        for forbidden in (
            "bootstrap",
            "behavioral",
            "\"origin\"",
            "evaluator",
            "descriptor",
            "actor_identifier",
            "wallet_name",
        ):
            if forbidden in serialized:
                raise AssertionError("actor_response_private_field")
        aggregate_sats += int(balance["total_sats"])
        for item in utxos["utxos"]:
            coordinate = (str(item["txid"]), int(item["vout"]))
            if coordinate in aggregate_outpoints:
                raise AssertionError("duplicate_actor_outpoint")
            aggregate_outpoints.add(coordinate)
        if ordinal == 0:
            first_wallet = handle
            first_outpoint = {
                "txid": utxos["utxos"][0]["txid"],
                "vout": utxos["utxos"][0]["vout"],
            }
    if aggregate_sats != 136_000_000 or len(aggregate_outpoints) != 60:
        raise AssertionError("actor_aggregate_invalid")
    denied_status, denied = gate.actor_request(
        project,
        token=tokens[1],
        method="GET",
        path=f"/v1/actor/wallets/{first_wallet}/balance",
    )
    if denied_status != 401 or denied.get("code") != "authorization_denied":
        raise AssertionError("cross_actor_denial_invalid")

    created = _actor(
        project,
        tokens[0],
        "POST",
        "/v1/actor/wallets",
        {"idempotency_key": "e2e-wallet-create-0001"},
    )
    replay = _actor(
        project,
        tokens[0],
        "POST",
        "/v1/actor/wallets",
        {"idempotency_key": "e2e-wallet-create-0001"},
    )
    if created != replay or created["ordinal"] != 1:
        raise AssertionError("wallet_create_replay_invalid")
    generated = _actor(
        project,
        tokens[0],
        "POST",
        f"/v1/actor/wallets/{created['wallet_handle']}/addresses",
        {
            "idempotency_key": "e2e-address-create-0001",
            "branch": "receive",
        },
    )
    if not str(generated["address"]).startswith("bcrt1q"):
        raise AssertionError("generated_address_type_invalid")
    for suffix in ("0002", "0003"):
        _actor(
            project,
            tokens[0],
            "POST",
            "/v1/actor/wallets",
            {"idempotency_key": f"e2e-wallet-create-{suffix}"},
        )
    limit_status, limit = gate.actor_request(
        project,
        token=tokens[0],
        method="POST",
        path="/v1/actor/wallets",
        body={"idempotency_key": "e2e-wallet-create-0004"},
    )
    if limit_status != 409 or limit.get("code") != "wallet_limit_reached":
        raise AssertionError("wallet_limit_invalid")

    reservation = _actor(
        project,
        tokens[0],
        "POST",
        f"/v1/actor/wallets/{first_wallet}/reservations",
        {
            "idempotency_key": "e2e-reservation-0001",
            "outpoints": [first_outpoint],
        },
    )
    gateway = gate._container_id(project, "bitcoin-gateway")
    restarted = gate._docker(["restart", gateway], timeout=60, check=False)
    if restarted.returncode != 0:
        raise AssertionError("gateway_restart_failed")
    gate.wait_ready(project)
    reservations = _actor(
        project,
        tokens[0],
        "GET",
        f"/v1/actor/wallets/{first_wallet}/reservations",
    )
    if (
        len(reservations["reservations"]) != 1
        or reservations["reservations"][0]["state"] != "active"
        or reservations["reservations"][0]["outpoints"] != [first_outpoint]
    ):
        raise AssertionError("persistent_reservation_invalid")
    released = _actor(
        project,
        tokens[0],
        "POST",
        (
            f"/v1/actor/wallets/{first_wallet}/reservations/"
            f"{reservation['reservation_handle']}/release"
        ),
        {"idempotency_key": "e2e-reservation-release-0001"},
    )
    if released["state"] != "released":
        raise AssertionError("reservation_release_invalid")
    after = gate.verify(project)
    if before != after["checkpoint"]:
        raise AssertionError("phase3_checkpoint_changed")
    evidence = gate.evidence(project)
    if (
        evidence.get("schema_version") != "phase04-gate-evidence-v1"
        or evidence.get("secret_material_disclosed") is not False
        or evidence.get("verification") != after
    ):
        raise AssertionError("phase04_gate_evidence_invalid")
    bundle_path = (
        gate.private_project_directory(project)
        / "actor-capability-bundle-v1.json"
    )
    bundle_bytes = gate._private_file(bundle_path, maximum=64 * 1024)
    return {
        "phase3_manifest_hash": bootstrap["manifest_hash"],
        "adoption_manifest_hash": after["adoption"]["manifest_hash"],
        "bundle_bytes": bundle_bytes,
        "actor_wallets": tuple(actor_wallets),
        "adoption": adoption,
        "aggregate_sats": aggregate_sats,
        "outpoint_count": len(aggregate_outpoints),
        "gate_evidence": evidence,
    }


@pytest.mark.phase4_docker
def test_phase04_same_root_adoption_wallet_operations_and_reproducibility() -> None:
    nonce = os.urandom(3).hex()
    projects = (
        f"bvs-p4-test-e2e-{nonce}-a",
        f"bvs-p4-test-e2e-{nonce}-b",
    )
    label = f"same-root-{nonce}"
    passphrase = b"phase-four-synthetic-same-root-unlock"
    artifact = _initialize_artifact(label, passphrase)
    results: list[dict[str, object]] = []
    try:
        for project in projects:
            results.append(_exercise_project(project, artifact, passphrase))
            gate.stop(project)
            gate.reset(project, project)
        if results[0]["phase3_manifest_hash"] != results[1][
            "phase3_manifest_hash"
        ]:
            raise AssertionError("phase3_same_root_reproducibility_failed")
        if results[0]["adoption_manifest_hash"] != results[1][
            "adoption_manifest_hash"
        ]:
            raise AssertionError("phase04_manifest_reproducibility_failed")
        if not hmac.compare_digest(
            results[0]["bundle_bytes"], results[1]["bundle_bytes"]
        ):
            raise AssertionError("capability_bundle_reproducibility_failed")
        if results[0]["actor_wallets"] != results[1]["actor_wallets"]:
            raise AssertionError("wallet_handle_reproducibility_failed")
        assert results[0]["aggregate_sats"] == 136_000_000
        assert results[0]["outpoint_count"] == 60
        assert all(
            result["gate_evidence"]["build"]["reproducible"] is True
            for result in results
        )
    finally:
        for project in projects:
            try:
                gate.stop(project)
            except gate.GateError:
                pass
            try:
                gate.reset(project, project)
            except gate.GateError:
                pass
        artifact.unlink(missing_ok=True)
        try:
            artifact.parent.rmdir()
        except OSError:
            pass
