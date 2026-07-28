"""Container entry point and local-only Phase 3 administrative commands."""

from __future__ import annotations

import argparse
import base64
import ctypes
import json
import os
import resource
import stat
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Mapping, Sequence

from pydantic import ValidationError

from bitcoin_village.bitcoin_gateway.actor_adoption import (
    read_actor_adoption_manifest,
    run_actor_adoption,
)
from bitcoin_village.bitcoin_gateway.actor_api import ActorGatewayApplication
from bitcoin_village.bitcoin_gateway.actor_wallets import (
    ActorWalletService,
    actor_wallet_config_sha256,
    load_actor_wallet_config,
)
from bitcoin_village.bitcoin_gateway.api import API_HOST, API_PORT, GatewayApplication, serve
from bitcoin_village.bitcoin_gateway.auth import mint_bootstrap_authority
from bitcoin_village.bitcoin_gateway.bootstrap import (
    RuntimeIdentityInputs,
    recover_bootstrap_manifest,
    restart_mock_time_target,
    run_bootstrap,
    runtime_python_is_exact,
    verify_sealed_checkpoint,
)
from bitcoin_village.bitcoin_gateway.config import bootstrap_id, load_bootstrap_config
from bitcoin_village.bitcoin_gateway.core_rpc import CoreRpcClient
from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.manifest import checkpoint_view
from bitcoin_village.bitcoin_gateway.schemas import (
    PythonBaseIdentityV1,
    SourceIdentityV1,
)
from bitcoin_village.bitcoin_gateway.state import BootstrapStateStore
from bitcoin_village.bitcoin_gateway.wallet_repository import (
    ActorWalletRepository,
    PHASE04_ADOPTION_MANIFEST,
    PHASE04_CAPABILITY_BUNDLE,
    PHASE04_DATABASE,
    PHASE04_POLICY,
)

STATE_ROOT = Path("/var/lib/bitcoin-gateway")
CREDENTIALS = Path("/run/secrets/bitcoin-gateway.env")
SCENARIO = Path("/opt/bitcoin-village/scenarios/bootstrap/closed_supply_150m_v1.yaml")
PRIVATE_EXPORT = STATE_ROOT / "export" / "bootstrap-manifest.json"


def _harden_secret_process() -> None:
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.prctl(4, 0, 0, 0, 0) != 0:
            raise OSError(ctypes.get_errno(), "prctl")
    except (OSError, ValueError):
        raise GatewayError("provisioning_secret_invalid") from None


def _read_provisioning_root() -> bytearray:
    try:
        metadata = os.fstat(sys.stdin.fileno())
    except OSError:
        raise GatewayError("provisioning_secret_invalid") from None
    if sys.stdin.isatty() or not stat.S_ISFIFO(metadata.st_mode):
        raise GatewayError("provisioning_secret_invalid")
    _harden_secret_process()
    descriptor = sys.stdin.buffer
    raw = descriptor.read(33)
    if len(raw) != 32 or descriptor.read(1):
        raise GatewayError("provisioning_secret_invalid")
    return bytearray(raw)


def _runtime_from_environment(environment: Mapping[str, str]) -> RuntimeIdentityInputs:
    required = (
        "BVS_IMPLEMENTATION_BASE_COMMIT",
        "BVS_SOURCE_TREE_OID",
        "BVS_SOURCE_INVENTORY_SHA256",
        "BVS_GATEWAY_IMAGE_DIGEST",
        "BVS_PYTHON_BASE_IDENTITY_B64",
        "BVS_COMPOSE_SHA256",
        "BVS_BITCOIN_CONFIG_SHA256",
        "BVS_PHASE2_EVIDENCE_SHA256",
        "BVS_GATEWAY_REQUIREMENTS_SHA256",
    )
    if any(not environment.get(name) for name in required):
        raise GatewayError("core_protocol_invalid")
    try:
        python_raw = base64.b64decode(
            environment["BVS_PYTHON_BASE_IDENTITY_B64"],
            validate=True,
        )
        python_base = PythonBaseIdentityV1.model_validate_json(python_raw)
        source = SourceIdentityV1(
            implementation_base_commit=environment["BVS_IMPLEMENTATION_BASE_COMMIT"],
            source_tree_oid=environment["BVS_SOURCE_TREE_OID"],
            source_inventory_sha256=environment["BVS_SOURCE_INVENTORY_SHA256"],
        )
        return RuntimeIdentityInputs(
            source_identity=source,
            python_base=python_base,
            gateway_image_digest=environment["BVS_GATEWAY_IMAGE_DIGEST"],
            compose_sha256=environment["BVS_COMPOSE_SHA256"],
            bitcoin_config_sha256=environment["BVS_BITCOIN_CONFIG_SHA256"],
            phase2_evidence_sha256=environment["BVS_PHASE2_EVIDENCE_SHA256"],
            gateway_requirements_sha256=environment[
                "BVS_GATEWAY_REQUIREMENTS_SHA256"
            ],
        )
    except (KeyError, ValueError, ValidationError):
        raise GatewayError("core_protocol_invalid") from None


def _dependencies() -> tuple[CoreRpcClient, BootstrapStateStore]:
    return (
        CoreRpcClient.from_credentials_file(CREDENTIALS),
        BootstrapStateStore(STATE_ROOT),
    )


def command_init_state(arguments: argparse.Namespace) -> int:
    if os.geteuid() != 0:
        raise GatewayError("authorization_denied")
    uid = int(arguments.uid)
    gid = int(arguments.gid)
    if not 0 < uid <= 2_147_483_647 or not 0 < gid <= 2_147_483_647:
        raise GatewayError("authorization_denied")
    STATE_ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chown(STATE_ROOT, uid, gid)
    os.chmod(STATE_ROOT, 0o700)
    return 0


def command_serve(_arguments: argparse.Namespace) -> int:
    if not runtime_python_is_exact():
        raise GatewayError("core_version_mismatch")
    client, store = _dependencies()
    actor_application = None
    if PHASE04_DATABASE.exists() or PHASE04_ADOPTION_MANIFEST.exists():
        config = load_actor_wallet_config(PHASE04_POLICY)
        repository = ActorWalletRepository(PHASE04_DATABASE)
        adoption = read_actor_adoption_manifest(PHASE04_ADOPTION_MANIFEST)
        if (
            adoption.manifest.config_sha256 != actor_wallet_config_sha256(config)
            or repository.adoption_state().value != "ADOPTED"
        ):
            raise GatewayError("actor_adoption_invalid")
        actor_service = ActorWalletService(client, repository, config)
        actor_service.reconcile_runtime()
        actor_application = ActorGatewayApplication(repository, actor_service)
    serve(GatewayApplication(client, store, actor_application))
    return 0


def command_adopt_actors(_arguments: argparse.Namespace) -> int:
    if not runtime_python_is_exact():
        raise GatewayError("core_version_mismatch")
    approved_plan_sha256 = os.environ.get("BVS_PHASE04_APPROVED_PLAN_SHA256", "")
    root = _read_provisioning_root()
    try:
        config = load_actor_wallet_config(PHASE04_POLICY)
        runtime = _runtime_from_environment(os.environ)
        client, store = _dependencies()
        result = run_actor_adoption(
            client=client,
            bootstrap_store=store,
            repository=ActorWalletRepository(PHASE04_DATABASE),
            config=config,
            provisioning_root=bytes(root),
            runtime=runtime,
            approved_plan_sha256=approved_plan_sha256,
            capability_bundle_path=PHASE04_CAPABILITY_BUNDLE,
            adoption_manifest_path=PHASE04_ADOPTION_MANIFEST,
        )
        sys.stdout.write(
            json.dumps(result, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
            + "\n"
        )
        return 0
    finally:
        for index in range(len(root)):
            root[index] = 0
        root.clear()


def command_verify_actor_adoption(_arguments: argparse.Namespace) -> int:
    config = load_actor_wallet_config(PHASE04_POLICY)
    client, _store = _dependencies()
    repository = ActorWalletRepository(PHASE04_DATABASE)
    adoption = read_actor_adoption_manifest(PHASE04_ADOPTION_MANIFEST)
    if (
        adoption.manifest.config_sha256 != actor_wallet_config_sha256(config)
        or repository.adoption_state().value != "ADOPTED"
    ):
        raise GatewayError("actor_adoption_invalid")
    ActorWalletService(client, repository, config).reconcile_runtime()
    result = {
        "schema_version": "phase04-actor-adoption-verification-v1",
        "status": "verified",
        "manifest_hash": adoption.manifest_hash,
        "actor_count": adoption.manifest.actor_count,
        "wallet_count": adoption.manifest.wallet_count,
        "bootstrap_outpoint_count": adoption.manifest.bootstrap_outpoint_count,
        "actor_sats": adoption.manifest.actor_sats,
        "final_height": adoption.manifest.final_height,
        "chain_unchanged": adoption.manifest.chain_unchanged,
    }
    sys.stdout.write(
        json.dumps(result, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
        + "\n"
    )
    return 0


def command_probe(_arguments: argparse.Namespace) -> int:
    request = urllib.request.Request(
        f"http://{API_HOST}:{API_PORT}/v1/health/ready",
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            raw = response.read(64 * 1024)
            value = json.loads(raw)
    except (OSError, urllib.error.URLError, json.JSONDecodeError):
        return 1
    return 0 if response.status == 200 and value.get("ok") is True else 1


def command_bootstrap(_arguments: argparse.Namespace) -> int:
    if not runtime_python_is_exact():
        raise GatewayError("core_version_mismatch")
    root = _read_provisioning_root()
    try:
        config = load_bootstrap_config(SCENARIO)
        runtime = _runtime_from_environment(os.environ)
        client, store = _dependencies()
        envelope = run_bootstrap(
            client=client,
            store=store,
            authority=mint_bootstrap_authority(bootstrap_id(config)),
            config=config,
            provisioning_root=bytes(root),
            runtime=runtime,
        )
        result = {
            "schema_version": "phase03-bootstrap-result-v1",
            "status": "sealed",
            "manifest_hash": envelope.manifest_hash,
            "final_height": envelope.manifest.final_height,
            "behavioral_measurement_start_height": (
                envelope.manifest.behavioral_measurement_start_height
            ),
        }
        sys.stdout.write(
            json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n"
        )
        return 0
    finally:
        for index in range(len(root)):
            root[index] = 0
        root.clear()


def command_recover_bootstrap(arguments: argparse.Namespace) -> int:
    if not runtime_python_is_exact():
        raise GatewayError("core_version_mismatch")
    if arguments.expected_state != "SEALED":
        raise GatewayError("recovery_ambiguous")
    root = _read_provisioning_root()
    try:
        config = load_bootstrap_config(SCENARIO)
        runtime = _runtime_from_environment(os.environ)
        client, store = _dependencies()
        envelope = recover_bootstrap_manifest(
            client=client,
            store=store,
            authority=mint_bootstrap_authority(bootstrap_id(config)),
            config=config,
            provisioning_root=bytes(root),
            runtime=runtime,
        )
        result = {
            "schema_version": "phase03-recovery-result-v1",
            "status": "sealed",
            "recovery_mode": "manifest",
            "manifest_hash": envelope.manifest_hash,
            "final_height": envelope.manifest.final_height,
        }
        sys.stdout.write(
            json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n"
        )
        return 0
    finally:
        for index in range(len(root)):
            root[index] = 0
        root.clear()


def command_verify_checkpoint(_arguments: argparse.Namespace) -> int:
    client, store = _dependencies()
    envelope = verify_sealed_checkpoint(client, store, store.read_manifest())
    view = checkpoint_view(envelope)
    sys.stdout.write(
        json.dumps(view.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        + "\n"
    )
    return 0


def command_restart_mocktime_target(_arguments: argparse.Namespace) -> int:
    if not runtime_python_is_exact():
        raise GatewayError("core_version_mismatch")
    config = load_bootstrap_config(SCENARIO)
    store = BootstrapStateStore(STATE_ROOT)
    result = {
        "schema_version": "phase03-restart-mocktime-target-v1",
        "epoch": restart_mock_time_target(store, config),
    }
    sys.stdout.write(
        json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n"
    )
    return 0


def command_export_private_manifest(_arguments: argparse.Namespace) -> int:
    client, store = _dependencies()
    envelope = verify_sealed_checkpoint(client, store, store.read_manifest())
    PRIVATE_EXPORT.parent.mkdir(mode=0o700, exist_ok=True)
    os.chmod(PRIVATE_EXPORT.parent, 0o700)
    payload = (
        json.dumps(
            envelope.model_dump(mode="json"),
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        )
        + "\n"
    ).encode("utf-8")
    temporary = PRIVATE_EXPORT.with_name(".bootstrap-manifest.part")
    descriptor = os.open(
        temporary,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600,
    )
    try:
        os.write(descriptor, payload)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    os.replace(temporary, PRIVATE_EXPORT)
    metadata = os.lstat(PRIVATE_EXPORT)
    if (
        not stat.S_ISREG(metadata.st_mode)
        or stat.S_IMODE(metadata.st_mode) != 0o600
        or metadata.st_nlink != 1
    ):
        raise GatewayError("manifest_invalid")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bitcoin-gateway")
    subparsers = parser.add_subparsers(dest="command", required=True)
    initialize = subparsers.add_parser("init-state")
    initialize.add_argument("--uid", required=True)
    initialize.add_argument("--gid", required=True)
    initialize.set_defaults(handler=command_init_state)
    for name, handler in (
        ("serve", command_serve),
        ("probe", command_probe),
        ("bootstrap", command_bootstrap),
        ("adopt-actors", command_adopt_actors),
        ("restart-mocktime-target", command_restart_mocktime_target),
        ("verify-checkpoint", command_verify_checkpoint),
        ("verify-actor-adoption", command_verify_actor_adoption),
        ("export-private-manifest", command_export_private_manifest),
    ):
        command = subparsers.add_parser(name)
        command.set_defaults(handler=handler)
    recovery = subparsers.add_parser("recover-bootstrap")
    recovery.add_argument("--expected-state", required=True)
    recovery.set_defaults(handler=command_recover_bootstrap)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    arguments = parser.parse_args(argv)
    try:
        return int(arguments.handler(arguments))
    except GatewayError as error:
        sys.stderr.write(error.code + "\n")
        return 1
    except Exception:
        sys.stderr.write("core_protocol_invalid\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
