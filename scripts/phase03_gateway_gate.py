#!/usr/bin/env python3
"""Closed build, Compose, bootstrap, recovery, and evidence gate for Phase 3."""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import ipaddress
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path
from pathlib import PurePosixPath
from typing import Final, Mapping, Sequence

sys.dont_write_bytecode = True
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(_PROJECT_ROOT / "src"))

import bitcoin_core_artifact
import bitcoin_core_credentials
import gateway_dependency_artifact
import phase02_core_gate
import phase03_provisioning_secret

REPOSITORY_ROOT: Final = _PROJECT_ROOT
COMPOSE_FILE: Final = REPOSITORY_ROOT / "compose.yaml"
CANONICAL_SCENARIO: Final = Path(
    "scenarios/bootstrap/closed_supply_150m_v1.yaml"
)
PHASE_DIRECTORY: Final = Path(
    os.environ.get(
        "BVS_PHASE03_STATE_ROOT",
        os.fspath(REPOSITORY_ROOT / ".tools" / "phase-03"),
    )
)
STATE_DIRECTORY: Final = PHASE_DIRECTORY / "state"
SOURCE_INVENTORY: Final = STATE_DIRECTORY / "source-inventory.json"
COMPOSE_ENV: Final = PHASE_DIRECTORY / "compose.env"
DEFAULT_SECRETS_DIRECTORY: Final = Path(
    os.environ.get(
        "BVS_PHASE03_SECRETS_ROOT",
        os.fspath(REPOSITORY_ROOT / "secrets"),
    )
)
PYTHON_BASE_CACHE: Final = PHASE_DIRECTORY / "python-base"
WHEEL_CACHE: Final = PHASE_DIRECTORY / "wheels"
CORE_ARTIFACT_CACHE: Final = Path(
    os.environ.get(
        "BVS_PHASE03_CORE_ARTIFACT_ROOT",
        os.fspath(REPOSITORY_ROOT / ".tools" / "bitcoin-core"),
    )
)
CORE_BASE_CACHE: Final = Path(
    os.environ.get(
        "BVS_PHASE03_CORE_BASE_ROOT",
        os.fspath(REPOSITORY_ROOT / ".tools" / "phase-02" / "base"),
    )
)
SOURCE_DATE_EPOCH: Final = 1767225600
FINAL_BOOTSTRAP_MOCKTIME: Final = 1767286800
RPC_SUBNET: Final = ipaddress.ip_network("172.30.30.0/29")
API_SUBNET: Final = ipaddress.ip_network("172.30.31.0/29")
_TEST_PROJECT_RE = re.compile(r"^bvs-p3-test-[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])?$")
_TEST_SECRET_LABEL_RE = re.compile(
    r"^bvs-p3-test-root-[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])?$"
)
_OID_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")


class GateError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _safe_environment(
    extra: Mapping[str, str] | None = None,
) -> dict[str, str]:
    environment = {
        "PATH": os.environ.get("PATH", ""),
        "LANG": "C",
        "LC_ALL": "C",
        "DOCKER_HOST": os.environ.get("DOCKER_HOST", ""),
        "DOCKER_CONTEXT": os.environ.get("DOCKER_CONTEXT", ""),
        "SOURCE_DATE_EPOCH": str(SOURCE_DATE_EPOCH),
    }
    output = {key: value for key, value in environment.items() if value}
    if extra:
        output.update(extra)
    return output


def _run(
    command: Sequence[str],
    *,
    timeout: int = 120,
    check: bool = True,
    environment: Mapping[str, str] | None = None,
    input_bytes: bytes | None = None,
) -> subprocess.CompletedProcess[bytes]:
    try:
        result = subprocess.run(
            list(command),
            cwd=REPOSITORY_ROOT,
            env=_safe_environment(environment),
            input=input_bytes,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        raise GateError("subprocess_failed") from None
    if check and result.returncode != 0:
        raise GateError("subprocess_rejected")
    return result


def _text(result: subprocess.CompletedProcess[bytes]) -> str:
    try:
        return result.stdout.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise GateError("subprocess_output_invalid") from None


def _stderr(result: subprocess.CompletedProcess[bytes]) -> str:
    try:
        return result.stderr.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return ""


def _docker(
    arguments: Sequence[str],
    *,
    timeout: int = 120,
    check: bool = True,
) -> subprocess.CompletedProcess[bytes]:
    return _run(["docker", *arguments], timeout=timeout, check=check)


def validate_project_name(value: str) -> str:
    if value == "bvs-p3-dev" or _TEST_PROJECT_RE.fullmatch(value):
        return value
    raise GateError("project_name_forbidden")


def native_architecture() -> str:
    try:
        return gateway_dependency_artifact.normalize_architecture(platform.machine())
    except gateway_dependency_artifact.DependencyArtifactError as error:
        raise GateError(error.code) from None


def gateway_image_tag(architecture: str) -> str:
    normalized = gateway_dependency_artifact.normalize_architecture(architecture)
    return f"bitcoin-village-gateway:phase03-{normalized}"


def core_image_tag(architecture: str) -> str:
    return phase02_core_gate.image_tag(
        bitcoin_core_artifact.normalize_architecture(architecture)
    )


def _compose(
    project_name: str,
    arguments: Sequence[str],
    *,
    timeout: int = 180,
    check: bool = True,
    profile: bool = False,
    input_bytes: bytes | None = None,
) -> subprocess.CompletedProcess[bytes]:
    project = validate_project_name(project_name)
    command = [
        "docker",
        "compose",
        "--env-file",
        os.fspath(COMPOSE_ENV),
        "--file",
        os.fspath(COMPOSE_FILE),
        "--project-name",
        project,
    ]
    if profile:
        command.extend(["--profile", "phase2-test"])
    command.extend(arguments)
    return _run(
        command,
        timeout=timeout,
        check=check,
        input_bytes=input_bytes,
    )


def _atomic_json(path: Path, value: object) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    payload = (
        json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
        + "\n"
    ).encode("utf-8")
    temporary = path.with_name(f".{path.name}.part")
    try:
        temporary.unlink(missing_ok=True)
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
        os.replace(temporary, path)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise GateError("state_write_failed") from None


def _read_state(name: str) -> dict[str, object]:
    try:
        value = json.loads(
            (STATE_DIRECTORY / f"{name}.json").read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _sha256_file(path: Path) -> str:
    try:
        return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        raise GateError("source_file_unavailable") from None


def record_source_identity(
    implementation_base: str,
    source_tree_oid: str,
    source_inventory_sha256: str,
) -> dict[str, object]:
    if (
        not _OID_RE.fullmatch(implementation_base)
        or not _OID_RE.fullmatch(source_tree_oid)
        or not _SHA256_RE.fullmatch(source_inventory_sha256)
    ):
        raise GateError("source_identity_invalid")
    inventory = _read_source_inventory(source_tree_oid, source_inventory_sha256)
    if inventory.get("source_tree_oid") != source_tree_oid:
        raise GateError("source_identity_invalid")
    value = {
        "implementation_base_commit": implementation_base,
        "source_tree_oid": source_tree_oid,
        "source_inventory_sha256": source_inventory_sha256,
    }
    _atomic_json(STATE_DIRECTORY / "source.json", value)
    return value


def _read_source_inventory(
    source_tree_oid: str,
    expected_digest: str,
) -> dict[str, object]:
    try:
        metadata = os.lstat(SOURCE_INVENTORY)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or metadata.st_uid != os.geteuid()
            or stat.S_IMODE(metadata.st_mode) != 0o600
            or metadata.st_nlink != 1
            or metadata.st_size > 16 * 1024 * 1024
        ):
            raise GateError("source_inventory_invalid")
        raw = SOURCE_INVENTORY.read_bytes()
        if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
            raise GateError("source_inventory_invalid")
        value = json.loads(raw[:-1])
        canonical = json.dumps(
            value,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    except GateError:
        raise
    except (OSError, json.JSONDecodeError):
        raise GateError("source_inventory_invalid") from None
    if (
        not isinstance(value, dict)
        or value.get("schema_version")
        not in {
            "phase03-source-inventory-v1",
            "phase04-source-inventory-v1",
        }
        or value.get("source_tree_oid") != source_tree_oid
        or "sha256:" + hashlib.sha256(canonical).hexdigest() != expected_digest
    ):
        raise GateError("source_inventory_invalid")
    return value


def verify_source_export() -> dict[str, object]:
    source = _read_state("source")
    tree_oid = source.get("source_tree_oid")
    digest = source.get("source_inventory_sha256")
    if not isinstance(tree_oid, str) or not isinstance(digest, str):
        raise GateError("source_identity_missing")
    inventory = _read_source_inventory(tree_oid, digest)
    entries = inventory.get("entries")
    if not isinstance(entries, list):
        raise GateError("source_inventory_invalid")
    expected: dict[str, tuple[str, int, str]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise GateError("source_inventory_invalid")
        path = entry.get("path")
        mode = entry.get("mode")
        length = entry.get("byte_length")
        sha256 = entry.get("sha256")
        if (
            not isinstance(path, str)
            or not isinstance(mode, str)
            or mode not in {"100644", "100755"}
            or not isinstance(length, int)
            or not isinstance(sha256, str)
            or not re.fullmatch(r"[0-9a-f]{64}", sha256)
            or path in expected
        ):
            raise GateError("source_inventory_invalid")
        expected[path] = (mode, length, sha256)
    observed: dict[str, tuple[str, int, str]] = {}
    for path in sorted(REPOSITORY_ROOT.rglob("*")):
        metadata = os.lstat(path)
        if stat.S_ISDIR(metadata.st_mode):
            continue
        if not stat.S_ISREG(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode):
            raise GateError("source_export_boundary_invalid")
        relative = path.relative_to(REPOSITORY_ROOT).as_posix()
        raw = path.read_bytes()
        observed[relative] = (
            "100755" if metadata.st_mode & 0o111 else "100644",
            len(raw),
            hashlib.sha256(raw).hexdigest(),
        )
    if observed != expected:
        raise GateError("source_export_inventory_mismatch")
    return {
        "source_tree_oid": tree_oid,
        "source_inventory_sha256": digest,
        "entry_count": len(expected),
        "export_equal": True,
    }


def _python_identity(metadata: Mapping[str, object]) -> dict[str, object]:
    platforms = metadata.get("platforms")
    if (
        metadata.get("locator") != gateway_dependency_artifact.PYTHON_LOCATOR
        or not isinstance(metadata.get("index_digest"), str)
        or not isinstance(platforms, list)
    ):
        raise GateError("python_base_identity_invalid")
    return {
        "locator": metadata["locator"],
        "index_digest": metadata["index_digest"],
        "platforms": platforms,
    }


def _core_restart_mocktime_target(project_name: str) -> int:
    project = validate_project_name(project_name)
    volume_name = f"{project}_bitcoin_gateway_state"
    inspection_result = _docker(["volume", "inspect", volume_name], check=False)
    if inspection_result.returncode != 0:
        listing = _docker(
            ["volume", "ls", "--quiet", "--filter", f"name={volume_name}"],
            check=False,
        )
        if listing.returncode != 0:
            raise GateError("gateway_state_volume_inspect_failed")
        if volume_name in _text(listing).splitlines():
            raise GateError("gateway_state_volume_inspect_failed")
        return SOURCE_DATE_EPOCH
    inspection = _json_output(
        inspection_result,
        "gateway_state_volume_inspect_failed",
    )
    if not isinstance(inspection, list) or len(inspection) != 1:
        raise GateError("gateway_state_volume_inspect_failed")
    volume = inspection[0]
    labels = volume.get("Labels") if isinstance(volume, dict) else None
    if (
        not isinstance(labels, dict)
        or volume.get("Name") != volume_name
        or labels.get("com.docker.compose.project") != project
        or labels.get("com.docker.compose.volume") != "bitcoin_gateway_state"
    ):
        raise GateError("gateway_state_volume_label_mismatch")
    uid = os.geteuid()
    gid = os.getegid()
    result = _docker(
        [
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--user",
            f"{uid}:{gid}",
            "--tmpfs",
            f"/tmp:rw,noexec,nosuid,nodev,uid={uid},gid={gid},mode=0700",
            "--mount",
            (
                f"type=volume,source={volume_name},"
                "target=/var/lib/bitcoin-gateway,readonly"
            ),
            "--entrypoint",
            "python",
            gateway_image_tag(native_architecture()),
            "-m",
            "bitcoin_village.bitcoin_gateway.service",
            "restart-mocktime-target",
        ],
        timeout=60,
        check=False,
    )
    if result.returncode != 0:
        raise GateError("restart_mocktime_target_invalid")
    value = _json_output(result, "restart_mocktime_target_invalid")
    if (
        not isinstance(value, dict)
        or value.get("schema_version")
        != "phase03-restart-mocktime-target-v1"
        or not isinstance(value.get("epoch"), int)
    ):
        raise GateError("restart_mocktime_target_invalid")
    epoch = value["epoch"]
    if (
        not SOURCE_DATE_EPOCH <= epoch <= FINAL_BOOTSTRAP_MOCKTIME
        or (epoch - SOURCE_DATE_EPOCH) % 600 != 0
    ):
        raise GateError("restart_mocktime_target_invalid")
    return epoch


def _compose_environment(
    architecture: str,
    *,
    core_mocktime_target: int,
    secrets_directory: Path = DEFAULT_SECRETS_DIRECTORY,
) -> dict[str, object]:
    normalized = gateway_dependency_artifact.normalize_architecture(architecture)
    source = _read_state("source")
    build = _read_state("build")
    required_source = {
        "implementation_base_commit",
        "source_tree_oid",
        "source_inventory_sha256",
    }
    if set(source) != required_source:
        raise GateError("source_identity_missing")
    gateway_digest = build.get("gateway_image_digest")
    python_identity = build.get("python_base")
    if (
        not isinstance(gateway_digest, str)
        or not _SHA256_RE.fullmatch(gateway_digest)
        or not isinstance(python_identity, dict)
    ):
        raise GateError("gateway_build_identity_missing")
    uid = os.geteuid()
    gid = os.getegid()
    if not 0 < uid <= 2_147_483_647 or not 0 < gid <= 2_147_483_647:
        raise GateError("runtime_identity_invalid")
    if (
        not isinstance(core_mocktime_target, int)
        or not SOURCE_DATE_EPOCH
        <= core_mocktime_target
        <= FINAL_BOOTSTRAP_MOCKTIME
        or (core_mocktime_target - SOURCE_DATE_EPOCH) % 600 != 0
    ):
        raise GateError("restart_mocktime_target_invalid")
    try:
        secret_metadata = os.lstat(secrets_directory)
    except OSError:
        raise GateError("credential_directory_invalid") from None
    if (
        not stat.S_ISDIR(secret_metadata.st_mode)
        or stat.S_ISLNK(secret_metadata.st_mode)
        or secret_metadata.st_uid != uid
        or stat.S_IMODE(secret_metadata.st_mode) != 0o700
    ):
        raise GateError("credential_directory_invalid")
    python_b64 = base64.b64encode(
        json.dumps(
            python_identity,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    ).decode("ascii")
    values = {
        "BVS_UID": str(uid),
        "BVS_GID": str(gid),
        "BVS_ARCH": normalized,
        "BVS_IMAGE": core_image_tag(normalized),
        "BVS_GATEWAY_IMAGE": gateway_image_tag(normalized),
        "BVS_CORE_MOCKTIME_TARGET": str(core_mocktime_target),
        "BVS_SECRETS_DIRECTORY": os.fspath(secrets_directory.resolve()),
        "BVS_IMPLEMENTATION_BASE_COMMIT": str(
            source["implementation_base_commit"]
        ),
        "BVS_SOURCE_TREE_OID": str(source["source_tree_oid"]),
        "BVS_SOURCE_INVENTORY_SHA256": str(
            source["source_inventory_sha256"]
        ),
        "BVS_GATEWAY_IMAGE_DIGEST": gateway_digest,
        "BVS_PYTHON_BASE_IDENTITY_B64": python_b64,
        "BVS_COMPOSE_SHA256": _sha256_file(COMPOSE_FILE),
        "BVS_BITCOIN_CONFIG_SHA256": _sha256_file(
            REPOSITORY_ROOT / "docker" / "bitcoin-core" / "bitcoin.conf"
        ),
        "BVS_PHASE2_EVIDENCE_SHA256": _sha256_file(
            REPOSITORY_ROOT / "docs" / "evidence" / "phase-02.md"
        ),
        "BVS_GATEWAY_REQUIREMENTS_SHA256": _sha256_file(
            REPOSITORY_ROOT / "requirements.gateway.lock"
        ),
        "BVS_PHASE04_APPROVED_PLAN_SHA256": _sha256_file(
            REPOSITORY_ROOT
            / "docs"
            / "phases"
            / "phase-04-actor-wallet-isolation.md"
        ),
        "BVS_PHASE04_PRIVATE_DIRECTORY": os.fspath(
            (
                REPOSITORY_ROOT
                / ".tools"
                / "phase-04"
                / "private"
                / "bvs-p4-test-phase3-compat"
            ).resolve()
        ),
    }
    payload = "".join(f"{key}={value}\n" for key, value in values.items()).encode(
        "ascii"
    )
    COMPOSE_ENV.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary = COMPOSE_ENV.with_name(".compose.env.part")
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
    os.replace(temporary, COMPOSE_ENV)
    return {
        "architecture": normalized,
        "uid": uid,
        "gid": gid,
        "core_image": values["BVS_IMAGE"],
        "gateway_image": values["BVS_GATEWAY_IMAGE"],
        "source_identity": source,
        "gateway_image_digest": gateway_digest,
        "core_mocktime_target": core_mocktime_target,
    }


def _json_output(result: subprocess.CompletedProcess[bytes], code: str) -> object:
    try:
        return json.loads(_text(result))
    except json.JSONDecodeError:
        raise GateError(code) from None


def _network_collisions() -> list[str]:
    identifiers = _text(_docker(["network", "ls", "--quiet"])).split()
    if not identifiers:
        return []
    networks = _json_output(
        _docker(["network", "inspect", *identifiers]),
        "network_inspect_invalid",
    )
    if not isinstance(networks, list):
        raise GateError("network_inspect_invalid")
    collisions: list[str] = []
    for network in networks:
        if not isinstance(network, dict):
            continue
        name = network.get("Name")
        ipam = network.get("IPAM")
        configurations = ipam.get("Config", []) if isinstance(ipam, dict) else []
        if not isinstance(configurations, list):
            continue
        for configuration in configurations:
            subnet = configuration.get("Subnet") if isinstance(configuration, dict) else None
            if not isinstance(subnet, str):
                continue
            try:
                candidate = ipaddress.ip_network(subnet, strict=False)
            except ValueError:
                continue
            if candidate.version == 4 and any(
                candidate.overlaps(required) for required in (RPC_SUBNET, API_SUBNET)
            ):
                collisions.append(str(name))
    return sorted(set(collisions))


def doctor() -> dict[str, object]:
    if not sys.platform.startswith("linux") or os.name != "posix":
        raise GateError("linux_posix_required")
    if sys.version_info[:2] != (3, 12):
        raise GateError("python_3_12_required")
    architecture = native_architecture()
    docker = _docker(["version", "--format", "{{json .}}"], check=False)
    if docker.returncode != 0:
        raise GateError("docker_daemon_unavailable")
    buildx = _docker(["buildx", "version"], check=False)
    compose = _docker(["compose", "version", "--short"], check=False)
    if buildx.returncode != 0 or compose.returncode != 0:
        raise GateError("docker_build_tooling_unavailable")
    collisions = _network_collisions()
    if collisions:
        raise GateError("docker_subnet_collision")
    value = {
        "platform": sys.platform,
        "kernel": platform.release(),
        "architecture": architecture,
        "host_python": platform.python_version(),
        "uid": os.geteuid(),
        "gid": os.getegid(),
        "buildx": _text(buildx).strip(),
        "compose": _text(compose).strip(),
        "rpc_subnet": str(RPC_SUBNET),
        "api_subnet": str(API_SUBNET),
        "subnets_available": True,
    }
    _atomic_json(STATE_DIRECTORY / "doctor.json", value)
    return value


def acquire_python_base() -> dict[str, object]:
    try:
        value = gateway_dependency_artifact.acquire_python_base(PYTHON_BASE_CACHE)
    except gateway_dependency_artifact.DependencyArtifactError as error:
        raise GateError(error.code) from None
    _atomic_json(STATE_DIRECTORY / "python-base.json", value)
    return value


def verify_python_base() -> dict[str, object]:
    try:
        return gateway_dependency_artifact.verify_python_base(PYTHON_BASE_CACHE)
    except gateway_dependency_artifact.DependencyArtifactError as error:
        raise GateError(error.code) from None


def acquire_wheels(architecture: str) -> dict[str, object]:
    try:
        return gateway_dependency_artifact.acquire_wheels(WHEEL_CACHE, architecture)
    except gateway_dependency_artifact.DependencyArtifactError as error:
        raise GateError(error.code) from None


def verify_wheels(architecture: str) -> dict[str, object]:
    try:
        return gateway_dependency_artifact.verify_wheels(WHEEL_CACHE, architecture)
    except gateway_dependency_artifact.DependencyArtifactError as error:
        raise GateError(error.code) from None


def republish_artifacts(
    architecture: str,
    destination: Path,
) -> dict[str, object]:
    normalized = gateway_dependency_artifact.normalize_architecture(architecture)
    base = verify_python_base()
    wheels = verify_wheels(normalized)
    if os.path.lexists(destination):
        raise GateError("artifact_context_exists")
    destination.mkdir(mode=0o700, parents=True)
    python_destination = destination / "python-base"
    wheels_root = destination / "wheels"
    wheel_destination = wheels_root / normalized
    shutil.copytree(PYTHON_BASE_CACHE, python_destination, symlinks=False)
    wheel_destination.mkdir(mode=0o700, parents=True)
    for record in wheels["wheels"]:
        assert isinstance(record, dict)
        filename = str(record["filename"])
        source = WHEEL_CACHE / normalized / filename
        target = wheel_destination / filename
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(descriptor, source.read_bytes())
        finally:
            os.close(descriptor)
    try:
        reproduced_base = gateway_dependency_artifact.verify_python_base(
            python_destination
        )
        reproduced_wheels = gateway_dependency_artifact.verify_wheels(
            wheels_root,
            normalized,
        )
    except gateway_dependency_artifact.DependencyArtifactError as error:
        raise GateError(error.code) from None
    if reproduced_base != base or reproduced_wheels != wheels:
        raise GateError("artifact_republication_mismatch")
    return {
        "python_base": reproduced_base,
        "wheels": reproduced_wheels,
        "python_context": os.fspath(python_destination.resolve()),
        "wheel_context": os.fspath(wheel_destination.resolve()),
    }


def _build_command(
    architecture: str,
    *,
    python_context: Path,
    wheel_context: Path,
    destination: Path,
) -> list[str]:
    normalized = gateway_dependency_artifact.normalize_architecture(architecture)
    base = gateway_dependency_artifact.verify_python_base(python_context)
    platform_name = "linux/amd64" if normalized == "amd64" else "linux/arm64/v8"
    platforms = [
        record
        for record in base["platforms"]
        if isinstance(record, dict) and record.get("platform") == platform_name
    ]
    if len(platforms) != 1:
        raise GateError("python_base_platform_missing")
    manifest_digest = str(platforms[0]["manifest_digest"])
    command = [
        "buildx",
        "build",
        "--platform",
        platform_name,
        "--network",
        "none",
        "--no-cache",
        "--provenance=false",
        "--sbom=false",
        "--build-context",
        (
            "bvs-pinned-python-base=oci-layout://"
            f"{python_context.resolve() / 'oci'}@{manifest_digest}"
        ),
        "--build-context",
        f"bvs-gateway-wheels={wheel_context.resolve()}",
        "--build-arg",
        f"SOURCE_DATE_EPOCH={SOURCE_DATE_EPOCH}",
        "--tag",
        gateway_image_tag(normalized),
        "--file",
        "docker/bitcoin-gateway/Dockerfile",
        "--output",
        f"type=oci,dest={destination},tar=true,rewrite-timestamp=true",
        ".",
    ]
    serialized = "\x00".join(command)
    if (
        "http://" in serialized
        or "https://" in serialized
        or "docker-image://" in serialized
        or "--pull" in command
        or command[command.index("--network") + 1] != "none"
    ):
        raise GateError("offline_build_command_invalid")
    return command


def _regular_tree_hashes(root: Path) -> dict[str, str]:
    if not root.is_dir() or root.is_symlink():
        raise GateError("gateway_image_payload_invalid")
    result: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        metadata = os.lstat(path)
        if stat.S_ISDIR(metadata.st_mode):
            continue
        if not stat.S_ISREG(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode):
            raise GateError("gateway_image_payload_invalid")
        relative = path.relative_to(root).as_posix()
        if relative in result:
            raise GateError("gateway_image_payload_invalid")
        result[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def _wheel_target_path(name: str) -> str:
    pure = PurePosixPath(name)
    if pure.is_absolute() or ".." in pure.parts or not pure.parts:
        raise GateError("gateway_wheel_member_invalid")
    if len(pure.parts) >= 3 and pure.parts[0].endswith(".data"):
        if pure.parts[1] not in {"purelib", "platlib"}:
            raise GateError("gateway_wheel_member_invalid")
        pure = PurePosixPath(*pure.parts[2:])
    if not pure.parts:
        raise GateError("gateway_wheel_member_invalid")
    return pure.as_posix()


def _verified_wheel_payload(wheel_context: Path) -> dict[str, str]:
    expected: dict[str, str] = {}
    wheel_paths = sorted(wheel_context.glob("*.whl"))
    if not wheel_paths:
        raise GateError("gateway_wheel_payload_invalid")
    for wheel in wheel_paths:
        try:
            with zipfile.ZipFile(wheel) as archive:
                for member in archive.infolist():
                    if member.is_dir():
                        continue
                    mode = member.external_attr >> 16
                    if stat.S_IFMT(mode) not in {0, stat.S_IFREG}:
                        raise GateError("gateway_wheel_member_invalid")
                    target = _wheel_target_path(member.filename)
                    raw = archive.read(member)
                    digest = hashlib.sha256(raw).hexdigest()
                    if target in expected and expected[target] != digest:
                        raise GateError("gateway_wheel_payload_collision")
                    expected[target] = digest
        except (OSError, zipfile.BadZipFile, KeyError):
            raise GateError("gateway_wheel_payload_invalid") from None
    return expected


def _container_archive_files(container: str, source: str) -> dict[str, bytes]:
    copied = _docker(
        ["cp", f"{container}:{source}", "-"],
        timeout=120,
        check=False,
    )
    if copied.returncode != 0 or not copied.stdout:
        raise GateError("gateway_image_payload_invalid")
    files: dict[str, bytes] = {}
    total = 0
    try:
        with tarfile.open(fileobj=io.BytesIO(copied.stdout), mode="r:*") as archive:
            for position, member in enumerate(archive.getmembers(), start=1):
                pure = PurePosixPath(member.name)
                parts = tuple(part for part in pure.parts if part != ".")
                if (
                    position > 16_384
                    or pure.is_absolute()
                    or ".." in parts
                    or not (member.isfile() or member.isdir())
                ):
                    raise GateError("gateway_image_payload_invalid")
                if member.isdir():
                    continue
                relative = PurePosixPath(*parts).as_posix()
                if not relative or relative in files or member.size > 32 * 1024 * 1024:
                    raise GateError("gateway_image_payload_invalid")
                extracted = archive.extractfile(member)
                if extracted is None:
                    raise GateError("gateway_image_payload_invalid")
                raw = extracted.read(member.size + 1)
                if len(raw) != member.size:
                    raise GateError("gateway_image_payload_invalid")
                total += len(raw)
                if total > 256 * 1024 * 1024:
                    raise GateError("gateway_image_payload_invalid")
                files[relative] = raw
    except GateError:
        raise
    except (tarfile.TarError, OSError):
        raise GateError("gateway_image_payload_invalid") from None
    return files


def _verify_image_payload(
    image: str,
    *,
    wheel_context: Path,
) -> dict[str, object]:
    container = ""
    try:
        created = _docker(
            ["create", "--entrypoint", "true", image],
            check=False,
        )
        container = _text(created).strip()
        if created.returncode != 0 or not re.fullmatch(r"[0-9a-f]{12,64}", container):
            raise GateError("gateway_image_payload_invalid")
        source_files = _container_archive_files(
            container,
            "/opt/bitcoin-village/src/bitcoin_village/.",
        )
        scenario_files = _container_archive_files(
            container,
            (
                "/opt/bitcoin-village/scenarios/bootstrap/"
                "closed_supply_150m_v1.yaml"
            ),
        )
        wallet_policy_files = _container_archive_files(
            container,
            (
                "/opt/bitcoin-village/scenarios/wallets/"
                "actor_wallet_isolation_v1.yaml"
            ),
        )
        requirement_files = _container_archive_files(
            container,
            "/opt/bitcoin-village/requirements.gateway.lock",
        )
        dependency_files = _container_archive_files(
            container,
            "/opt/bitcoin-village/site-packages/.",
        )
        source_expected = _regular_tree_hashes(
            REPOSITORY_ROOT / "src" / "bitcoin_village"
        )
        source_observed = {
            path: hashlib.sha256(raw).hexdigest()
            for path, raw in source_files.items()
        }
        if source_observed != source_expected:
            raise GateError("gateway_image_source_mismatch")
        for observed, expected in (
            (
                scenario_files,
                REPOSITORY_ROOT
                / "scenarios"
                / "bootstrap"
                / "closed_supply_150m_v1.yaml",
            ),
            (
                wallet_policy_files,
                REPOSITORY_ROOT
                / "scenarios"
                / "wallets"
                / "actor_wallet_isolation_v1.yaml",
            ),
            (
                requirement_files,
                REPOSITORY_ROOT / "requirements.gateway.lock",
            ),
        ):
            if len(observed) != 1 or next(iter(observed.values())) != expected.read_bytes():
                raise GateError("gateway_image_source_mismatch")

        wheel_expected = _verified_wheel_payload(wheel_context)
        installed = {
            path: hashlib.sha256(raw).hexdigest()
            for path, raw in dependency_files.items()
        }
        expected_paths = set(wheel_expected)
        observed_paths = set(installed)
        record_paths = {
            path for path in expected_paths if path.endswith(".dist-info/RECORD")
        }
        generated_paths = {
            path
            for path in observed_paths - expected_paths
            if path.endswith(".dist-info/INSTALLER")
            or path.endswith(".dist-info/REQUESTED")
        }
        if observed_paths != expected_paths | generated_paths:
            raise GateError("gateway_image_dependency_mismatch")
        for path, digest in wheel_expected.items():
            if path in record_paths:
                continue
            if installed.get(path) != digest:
                raise GateError("gateway_image_dependency_mismatch")
        for path in record_paths | generated_paths:
            if not installed.get(path):
                raise GateError("gateway_image_dependency_mismatch")
        return {
            "source_file_count": len(source_expected) + 3,
            "source_files_match_export": True,
            "dependency_file_count": len(installed),
            "dependency_files_match_verified_wheels": True,
            "unowned_dependency_file_count": 0,
        }
    finally:
        if container:
            _docker(["rm", "--force", container], check=False)


def build_offline(
    architecture: str,
    *,
    artifact_context_root: Path,
    output_root: Path,
) -> dict[str, object]:
    normalized = gateway_dependency_artifact.normalize_architecture(architecture)
    if any(
        os.path.lexists(REPOSITORY_ROOT / name)
        for name in (".git", ".tools", "secrets")
    ):
        raise GateError("source_export_boundary_invalid")
    export_verification = verify_source_export()
    artifacts = republish_artifacts(normalized, artifact_context_root)
    python_context = Path(str(artifacts["python_context"]))
    wheel_context = Path(str(artifacts["wheel_context"]))
    output_root.mkdir(mode=0o700, parents=True, exist_ok=True)
    first_path = output_root / "gateway-a.oci.tar"
    second_path = output_root / "gateway-b.oci.tar"
    first = _build_command(
        normalized,
        python_context=python_context,
        wheel_context=wheel_context,
        destination=first_path,
    )
    second = _build_command(
        normalized,
        python_context=python_context,
        wheel_context=wheel_context,
        destination=second_path,
    )
    _docker(first, timeout=1200)
    _docker(second, timeout=1200)
    try:
        first_identity = phase02_core_gate._oci_identity(first_path)
        second_identity = phase02_core_gate._oci_identity(second_path)
        phase02_core_gate.compare_build_identities(
            first_identity,
            second_identity,
        )
    except phase02_core_gate.GateError as error:
        raise GateError(error.code) from None
    loaded = _docker(["load", "--input", os.fspath(first_path)], timeout=300, check=False)
    if loaded.returncode != 0:
        raise GateError("gateway_oci_load_failed")
    tag = gateway_image_tag(normalized)
    inspection = _json_output(
        _docker(["image", "inspect", tag]),
        "gateway_image_inspect_invalid",
    )
    if not isinstance(inspection, list) or len(inspection) != 1:
        raise GateError("gateway_image_inspect_invalid")
    image = inspection[0]
    config = image.get("Config") if isinstance(image, dict) else None
    if (
        not isinstance(config, dict)
        or str(config.get("User")) not in {"10001", "10001:10001"}
        or not isinstance(config.get("Labels"), dict)
        or config["Labels"].get("org.opencontainers.image.version") != "3.12.13"
    ):
        raise GateError("gateway_image_contract_invalid")
    common = [
        "run",
        "--rm",
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,nodev,uid=10001,gid=10001,mode=0700",
        "--entrypoint",
    ]
    python_version = _docker([*common, "python", tag, "--version"], check=False)
    if (
        python_version.returncode != 0
        or (_text(python_version) + _stderr(python_version)).strip()
        != "Python 3.12.13"
    ):
        raise GateError("gateway_python_version_invalid")
    imports = _docker(
        [
            *common,
            "python",
            tag,
            "-c",
            (
                "import pydantic,yaml,bitcoin_village;"
                "import platform;"
                "assert platform.python_version()=='3.12.13'"
            ),
        ],
        check=False,
    )
    if imports.returncode != 0:
        raise GateError("gateway_package_import_invalid")
    payload = _verify_image_payload(
        tag,
        wheel_context=wheel_context,
    )
    for forbidden in (b".git", b"phase03-provisioning-root", b"bitcoin-gateway.env"):
        if forbidden in first_path.read_bytes() or forbidden in second_path.read_bytes():
            raise GateError("gateway_image_private_input")
    python_base = _python_identity(artifacts["python_base"])
    value = {
        "schema_version": "phase03-gateway-build-v1",
        "architecture": normalized,
        "source_date_epoch": SOURCE_DATE_EPOCH,
        "network": "none",
        "no_cache": True,
        "provenance": False,
        "sbom": False,
        "python_version": "3.12.13",
        "python_base": python_base,
        "wheels": artifacts["wheels"],
        "build_a": first_identity,
        "build_b": second_identity,
        "reproducible": True,
        "gateway_image_digest": first_identity["manifest_digest"],
        "gateway_image_tag": tag,
        "default_user": config.get("User"),
        "source_context_private_paths_absent": True,
        "artifact_contexts_republished": True,
        "source_export": export_verification,
        "image_payload": payload,
        "output_root": os.fspath(output_root.resolve()),
    }
    _atomic_json(STATE_DIRECTORY / "build.json", value)
    return value


def _validate_rendered_compose(value: dict[str, object]) -> dict[str, object]:
    services = value.get("services")
    networks = value.get("networks")
    volumes = value.get("volumes")
    base_services = {
        "bitcoin-core-init",
        "bitcoin-core",
        "bitcoin-core-probe",
        "bitcoin-gateway-init",
        "bitcoin-gateway",
    }
    if (
        not isinstance(services, dict)
        or frozenset(services)
        not in {
            frozenset(base_services),
            frozenset(base_services | {"bitcoin-gateway-adoption"}),
        }
        or not isinstance(networks, dict)
        or set(networks) != {"bitcoin_rpc", "gateway_api"}
        or not isinstance(volumes, dict)
        or set(volumes) != {"bitcoin_core_data", "bitcoin_gateway_state"}
    ):
        raise GateError("compose_topology_invalid")
    core = services["bitcoin-core"]
    gateway = services["bitcoin-gateway"]
    adoption = services.get("bitcoin-gateway-adoption")
    initializer = services["bitcoin-gateway-init"]
    core_initializer = services["bitcoin-core-init"]
    if not all(
        isinstance(item, dict)
        for item in (core, gateway, initializer, core_initializer)
    ) or adoption is not None and not isinstance(adoption, dict):
        raise GateError("compose_topology_invalid")
    assert isinstance(core, dict)
    assert isinstance(gateway, dict)
    assert isinstance(initializer, dict)
    assert isinstance(core_initializer, dict)
    core_init_environment = core_initializer.get("environment")
    core_init_command = json.dumps(
        core_initializer.get("command"),
        sort_keys=True,
    )
    core_health = json.dumps(core.get("healthcheck"), sort_keys=True)
    target = (
        core_init_environment.get("BVS_CORE_MOCKTIME_TARGET")
        if isinstance(core_init_environment, dict)
        else None
    )
    if (
        "ports" in core
        or "ports" in gateway
        or set(core.get("networks", {})) != {"bitcoin_rpc"}
        or set(gateway.get("networks", {})) != {"bitcoin_rpc", "gateway_api"}
        or "/run/phase-04-private"
        in json.dumps(gateway.get("volumes"), sort_keys=True)
        or initializer.get("network_mode") != "none"
        or str(gateway.get("user", "")).split(":", 1)[0] == "0"
        or gateway.get("read_only") is not True
        or gateway.get("cap_drop") != ["ALL"]
        or core_initializer.get("user") != "0:0"
        or core_initializer.get("network_mode") != "none"
        or core_initializer.get("entrypoint") != ["/bin/sh", "-eu", "-c"]
        or not isinstance(target, str)
        or not target.isdecimal()
        or not SOURCE_DATE_EPOCH <= int(target) <= FINAL_BOOTSTRAP_MOCKTIME
        or (int(target) - SOURCE_DATE_EPOCH) % 600 != 0
        or "phase03_mocktime_decrease_forbidden" not in core_init_command
        or "getblockchaininfo" not in core_health
        or "getindexinfo txindex" not in core_health
        or "getnetworkinfo" not in core_health
        or "listwallets" in core_health
        or "/usr/local/libexec/healthcheck.sh" in core_health
    ):
        raise GateError("compose_isolation_invalid")
    if adoption is not None and (
        "ports" in adoption
        or set(adoption.get("networks", {})) != {"bitcoin_rpc"}
        or adoption.get("profiles") != ["phase4-adoption"]
        or "/run/phase-04-private"
        not in json.dumps(adoption.get("volumes"), sort_keys=True)
    ):
        raise GateError("compose_isolation_invalid")
    serialized = json.dumps(value, sort_keys=True)
    if (
        "/var/run/docker.sock" in serialized
        or "OPENROUTER_API_KEY" in serialized
        or "phase03-provisioning-root.gpg" in serialized
    ):
        raise GateError("compose_secret_boundary_invalid")
    return {
        "services": sorted(services),
        "networks": sorted(networks),
        "volumes": sorted(volumes),
        "host_ports": False,
        "core_networks": ["bitcoin_rpc"],
        "gateway_networks": ["bitcoin_rpc", "gateway_api"],
        "gateway_user": gateway.get("user"),
        "gateway_read_only": True,
    }


def render(
    project_name: str,
    *,
    secrets_directory: Path = DEFAULT_SECRETS_DIRECTORY,
) -> dict[str, object]:
    project = validate_project_name(project_name)
    core_mocktime_target = _core_restart_mocktime_target(project)
    environment = _compose_environment(
        native_architecture(),
        core_mocktime_target=core_mocktime_target,
        secrets_directory=secrets_directory,
    )
    rendered = _json_output(
        _compose(project, ["config", "--format", "json"], profile=True),
        "compose_render_invalid",
    )
    if not isinstance(rendered, dict):
        raise GateError("compose_render_invalid")
    summary = _validate_rendered_compose(rendered)
    _compose(project, ["config", "--quiet"], profile=True)
    value = {"project_name": project, **environment, **summary}
    _atomic_json(STATE_DIRECTORY / "render.json", value)
    return value


def _require_credentials(secrets_directory: Path) -> None:
    try:
        bitcoin_core_credentials.verify_credentials(secrets_directory)
    except Exception:
        raise GateError("credential_set_invalid") from None


def up(
    project_name: str,
    *,
    secrets_directory: Path = DEFAULT_SECRETS_DIRECTORY,
) -> dict[str, object]:
    project = validate_project_name(project_name)
    _require_credentials(secrets_directory)
    render(project, secrets_directory=secrets_directory)
    _compose(project, ["up", "--detach", "bitcoin-gateway"], timeout=240)
    value = {"project_name": project, "started": True}
    _atomic_json(STATE_DIRECTORY / f"up-{project}.json", value)
    return value


def _container_id(project_name: str, service: str) -> str:
    if service not in {"bitcoin-core", "bitcoin-gateway"}:
        raise GateError("service_invalid")
    value = _text(
        _compose(project_name, ["ps", "--quiet", service], check=False)
    ).strip()
    if not re.fullmatch(r"[0-9a-f]{12,64}", value):
        raise GateError("container_missing")
    inspection = _json_output(
        _docker(["inspect", value]),
        "container_inspect_invalid",
    )
    if not isinstance(inspection, list) or len(inspection) != 1:
        raise GateError("container_inspect_invalid")
    container = inspection[0]
    config = container.get("Config") if isinstance(container, dict) else None
    labels = config.get("Labels") if isinstance(config, dict) else None
    if (
        not isinstance(labels, dict)
        or labels.get("com.docker.compose.project") != project_name
        or labels.get("com.docker.compose.service") != service
        or labels.get("com.docker.compose.oneoff") != "False"
    ):
        raise GateError("container_label_mismatch")
    return value


def wait_ready(project_name: str, timeout_seconds: int = 180) -> dict[str, object]:
    project = validate_project_name(project_name)
    identifiers = {
        service: _container_id(project, service)
        for service in ("bitcoin-core", "bitcoin-gateway")
    }
    deadline = time.monotonic() + timeout_seconds
    statuses: dict[str, str] = {}
    while time.monotonic() < deadline:
        statuses = {}
        for service, identifier in identifiers.items():
            result = _docker(
                ["inspect", "--format", "{{.State.Health.Status}}", identifier],
                check=False,
            )
            statuses[service] = _text(result).strip() if result.returncode == 0 else "missing"
        if all(status == "healthy" for status in statuses.values()):
            value = {
                "project_name": project,
                "statuses": statuses,
                "containers": {
                    service: identifier[:12]
                    for service, identifier in identifiers.items()
                },
            }
            _atomic_json(STATE_DIRECTORY / f"ready-{project}.json", value)
            return value
        if any(status == "missing" for status in statuses.values()):
            raise GateError("service_unhealthy")
        time.sleep(1)
    raise GateError("service_ready_timeout")


def verify_baseline(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    wait_ready(project)
    command = [
        "exec",
        "--no-TTY",
        "bitcoin-gateway",
        "python",
        "-c",
        (
            "from bitcoin_village.bitcoin_gateway.config import load_bootstrap_config;"
            "from bitcoin_village.bitcoin_gateway.core_rpc import CoreRpcClient;"
            "from bitcoin_village.bitcoin_gateway.bootstrap import verify_phase2_baseline;"
            "from pathlib import Path;"
            "c=load_bootstrap_config(Path('/opt/bitcoin-village/scenarios/bootstrap/closed_supply_150m_v1.yaml'));"
            "r=CoreRpcClient.from_credentials_file(Path('/run/secrets/bitcoin-gateway.env'));"
            "verify_phase2_baseline(r,c,allow_expected_wallets=False)"
        ),
    ]
    result = _compose(project, command, check=False)
    if result.returncode != 0:
        raise GateError("phase2_baseline_mismatch")
    value = {
        "project_name": project,
        "height": 0,
        "wallet_count": 0,
        "mempool_size": 0,
        "mock_time": 1767225600,
        "verified": True,
    }
    _atomic_json(STATE_DIRECTORY / f"baseline-{project}.json", value)
    return value


def _test_artifact(label: str) -> Path:
    if not _TEST_SECRET_LABEL_RE.fullmatch(label):
        raise GateError("test_provisioning_label_invalid")
    return PHASE_DIRECTORY / "test-secrets" / label / "phase03-provisioning-root.gpg"


def _provisioning_artifact(
    project_name: str,
    test_provisioning_label: str | None,
) -> Path:
    project = validate_project_name(project_name)
    if project == "bvs-p3-dev":
        if test_provisioning_label is not None:
            raise GateError("test_provisioning_forbidden")
        return DEFAULT_SECRETS_DIRECTORY / "phase03-provisioning-root.gpg"
    if test_provisioning_label is None:
        raise GateError("test_provisioning_required")
    return _test_artifact(test_provisioning_label)


def _validate_scenario(value: Path) -> None:
    if value != CANONICAL_SCENARIO:
        raise GateError("scenario_forbidden")


def _decrypt_root(passphrase_fd: int, artifact: Path) -> bytearray:
    original_artifact = phase03_provisioning_secret.ARTIFACT_PATH
    original_directory = phase03_provisioning_secret.SECRETS_DIRECTORY
    phase03_provisioning_secret.ARTIFACT_PATH = artifact
    phase03_provisioning_secret.SECRETS_DIRECTORY = artifact.parent
    try:
        return phase03_provisioning_secret.decrypt_artifact(passphrase_fd)
    except phase03_provisioning_secret.ProvisioningSecretError as error:
        raise GateError(error.code) from None
    finally:
        phase03_provisioning_secret.ARTIFACT_PATH = original_artifact
        phase03_provisioning_secret.SECRETS_DIRECTORY = original_directory


def bootstrap(
    project_name: str,
    *,
    passphrase_fd: int,
    test_provisioning_label: str | None = None,
    scenario: Path = CANONICAL_SCENARIO,
) -> dict[str, object]:
    project = validate_project_name(project_name)
    _validate_scenario(scenario)
    artifact = _provisioning_artifact(project, test_provisioning_label)
    root = _decrypt_root(passphrase_fd, artifact)
    try:
        result = _compose(
            project,
            [
                "exec",
                "--no-TTY",
                "bitcoin-gateway",
                "python",
                "-m",
                "bitcoin_village.bitcoin_gateway.service",
                "bootstrap",
            ],
            timeout=900,
            check=False,
            input_bytes=bytes(root),
        )
    finally:
        for index in range(len(root)):
            root[index] = 0
        root.clear()
    if result.returncode != 0:
        raise GateError(_stderr(result).strip() or "bootstrap_failed")
    value = _json_output(result, "bootstrap_result_invalid")
    if (
        not isinstance(value, dict)
        or value.get("status") != "sealed"
        or value.get("final_height") != 102
        or value.get("behavioral_measurement_start_height") != 103
    ):
        raise GateError("bootstrap_result_invalid")
    output = {"project_name": project, **value}
    _atomic_json(STATE_DIRECTORY / f"bootstrap-{project}.json", output)
    return output


def recover_bootstrap(
    project_name: str,
    *,
    passphrase_fd: int,
    expected_state: str,
    test_provisioning_label: str | None = None,
    scenario: Path = CANONICAL_SCENARIO,
) -> dict[str, object]:
    project = validate_project_name(project_name)
    _validate_scenario(scenario)
    if expected_state != "SEALED":
        raise GateError("recovery_state_forbidden")
    artifact = _provisioning_artifact(project, test_provisioning_label)
    root = _decrypt_root(passphrase_fd, artifact)
    try:
        result = _compose(
            project,
            [
                "exec",
                "--no-TTY",
                "bitcoin-gateway",
                "python",
                "-m",
                "bitcoin_village.bitcoin_gateway.service",
                "recover-bootstrap",
                "--expected-state",
                expected_state,
            ],
            timeout=900,
            check=False,
            input_bytes=bytes(root),
        )
    finally:
        for index in range(len(root)):
            root[index] = 0
        root.clear()
    if result.returncode != 0:
        raise GateError(_stderr(result).strip() or "recovery_failed")
    value = _json_output(result, "recovery_result_invalid")
    if (
        not isinstance(value, dict)
        or value.get("status") != "sealed"
        or value.get("recovery_mode") != "manifest"
        or value.get("final_height") != 102
    ):
        raise GateError("recovery_result_invalid")
    output = {"project_name": project, **value}
    _atomic_json(STATE_DIRECTORY / f"recovery-{project}.json", output)
    return output


def verify_checkpoint(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    result = _compose(
        project,
        [
            "exec",
            "--no-TTY",
            "bitcoin-gateway",
            "python",
            "-m",
            "bitcoin_village.bitcoin_gateway.service",
            "verify-checkpoint",
        ],
        check=False,
    )
    if result.returncode != 0:
        raise GateError("checkpoint_verification_failed")
    value = _json_output(result, "checkpoint_response_invalid")
    if not isinstance(value, dict) or set(value) != {
        "schema_version",
        "checkpoint_state",
        "scenario_id",
        "bootstrap_policy_id",
        "geometry_id",
        "actor_provisioning_policy_id",
        "actor_output_classification",
        "economic_output_ordering_policy_id",
        "behavioral_measurement_start_height",
        "behavioral_measurement_start_height_policy_id",
        "bootstrap_history_visibility",
        "bootstrap_transaction_classification",
        "final_height",
        "best_block_hash",
        "manifest_hash",
        "total_economic_supply_sats",
        "government_economic_sats",
        "actor_economic_sats",
        "validity_status",
    }:
        raise GateError("checkpoint_response_invalid")
    _atomic_json(STATE_DIRECTORY / f"checkpoint-{project}.json", value)
    return value


def export_private_manifest(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    result = _compose(
        project,
        [
            "exec",
            "--no-TTY",
            "bitcoin-gateway",
            "python",
            "-m",
            "bitcoin_village.bitcoin_gateway.service",
            "export-private-manifest",
        ],
        check=False,
    )
    if result.returncode != 0 or _text(result) or _stderr(result):
        raise GateError("private_manifest_export_failed")
    container = _container_id(project, "bitcoin-gateway")
    destination_directory = PHASE_DIRECTORY / "private" / project
    destination_directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    destination = destination_directory / "bootstrap-manifest.json"
    if os.path.lexists(destination):
        raise GateError("private_manifest_destination_exists")
    copied = _docker(
        [
            "cp",
            f"{container}:/var/lib/bitcoin-gateway/export/bootstrap-manifest.json",
            os.fspath(destination),
        ],
        check=False,
    )
    if copied.returncode != 0:
        raise GateError("private_manifest_export_failed")
    os.chmod(destination, 0o600)
    metadata = os.lstat(destination)
    if (
        not stat.S_ISREG(metadata.st_mode)
        or stat.S_IMODE(metadata.st_mode) != 0o600
        or metadata.st_nlink != 1
    ):
        raise GateError("private_manifest_export_failed")
    value = {
        "project_name": project,
        "path_class": "ignored-private-phase03",
        "mode": "0600",
        "sha256": "sha256:" + hashlib.sha256(destination.read_bytes()).hexdigest(),
        "stdout_disclosure": False,
    }
    _atomic_json(STATE_DIRECTORY / f"private-export-{project}.json", value)
    return value


def stop(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    core = _container_id(project, "bitcoin-core")
    gateway = _container_id(project, "bitcoin-gateway")
    _docker(["stop", "--time", "15", gateway], timeout=30)
    result = _docker(
        [
            "exec",
            core,
            "/usr/local/bin/bitcoin-cli",
            "-conf=/etc/bitcoin/bitcoin.conf",
            "-datadir=/var/lib/bitcoin",
            "stop",
        ],
        timeout=30,
        check=False,
    )
    if result.returncode != 0:
        raise GateError("core_stop_failed")
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        inspection = _docker(
            ["inspect", "--format", "{{.State.Running}}", core],
            check=False,
        )
        if inspection.returncode != 0 or _text(inspection).strip() == "false":
            break
        time.sleep(1)
    _compose(project, ["down", "--remove-orphans"], timeout=120)
    value = {
        "project_name": project,
        "gateway_stopped": True,
        "core_authenticated_stop": True,
        "volumes_preserved": True,
    }
    _atomic_json(STATE_DIRECTORY / f"stop-{project}.json", value)
    return value


def _resources(project_name: str) -> dict[str, list[str]]:
    project = validate_project_name(project_name)
    output: dict[str, list[str]] = {}
    for kind, plural in (
        ("container", "containers"),
        ("network", "networks"),
        ("volume", "volumes"),
    ):
        command = [kind, "ls"]
        if kind == "container":
            command.append("--all")
        command.extend(
            [
                "--filter",
                f"label=com.docker.compose.project={project}",
                "--format",
                "{{.Names}}" if kind == "container" else "{{.Name}}",
            ]
        )
        output[plural] = sorted(
            line
            for line in _text(_docker(command)).splitlines()
            if line
        )
    return output


def _verify_reset_resources(
    project_name: str,
    resources: Mapping[str, list[str]],
) -> None:
    expected_networks = {
        f"{project_name}_bitcoin_rpc",
        f"{project_name}_gateway_api",
    }
    expected_volumes = {
        f"{project_name}_bitcoin_core_data",
        f"{project_name}_bitcoin_gateway_state",
    }
    if (
        not set(resources.get("networks", [])) <= expected_networks
        or not set(resources.get("volumes", [])) <= expected_volumes
    ):
        raise GateError("reset_target_rejected")
    containers = resources.get("containers", [])
    if containers:
        inspected = _json_output(
            _docker(["inspect", *containers]),
            "reset_target_rejected",
        )
        if not isinstance(inspected, list) or len(inspected) != len(containers):
            raise GateError("reset_target_rejected")
        allowed_services = {
            "bitcoin-core-init",
            "bitcoin-core",
            "bitcoin-core-probe",
            "bitcoin-gateway-init",
            "bitcoin-gateway",
        }
        for record in inspected:
            config = record.get("Config") if isinstance(record, dict) else None
            labels = config.get("Labels") if isinstance(config, dict) else None
            state = record.get("State") if isinstance(record, dict) else None
            if (
                not isinstance(labels, dict)
                or labels.get("com.docker.compose.project") != project_name
                or labels.get("com.docker.compose.service") not in allowed_services
                or not isinstance(state, dict)
                or state.get("Running") is True
            ):
                raise GateError("reset_target_rejected")
    for kind, names in (
        ("network", resources.get("networks", [])),
        ("volume", resources.get("volumes", [])),
    ):
        if not names:
            continue
        inspected = _json_output(
            _docker([kind, "inspect", *names]),
            "reset_target_rejected",
        )
        if not isinstance(inspected, list) or len(inspected) != len(names):
            raise GateError("reset_target_rejected")
        for record in inspected:
            labels = record.get("Labels") if isinstance(record, dict) else None
            if (
                not isinstance(labels, dict)
                or labels.get("com.docker.compose.project") != project_name
            ):
                raise GateError("reset_target_rejected")


def reset(project_name: str, confirmation: str, *, development: bool) -> dict[str, object]:
    project = validate_project_name(project_name)
    if confirmation != project:
        raise GateError("reset_confirmation_mismatch")
    if development:
        if project != "bvs-p3-dev":
            raise GateError("development_reset_forbidden")
    elif not _TEST_PROJECT_RE.fullmatch(project):
        raise GateError("test_reset_forbidden")
    before = _resources(project)
    _verify_reset_resources(project, before)
    _compose(
        project,
        ["down", "--volumes", "--remove-orphans"],
        timeout=180,
        check=False,
    )
    after = _resources(project)
    if any(after.values()):
        raise GateError("project_reset_incomplete")
    value = {
        "project_name": project,
        "removed": before,
        "remaining": after,
        "secrets_untouched": True,
    }
    _atomic_json(STATE_DIRECTORY / f"reset-{project}.json", value)
    return value


def evidence(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    doctor_record = _read_state("doctor")
    source = _read_state("source")
    build = _read_state("build")
    render_record = _read_state("render")
    bootstrap_record = _read_state(f"bootstrap-{project}")
    checkpoint_record = _read_state(f"checkpoint-{project}")
    private_export = _read_state(f"private-export-{project}")
    if (
        doctor_record.get("subnets_available") is not True
        or set(source)
        != {
            "implementation_base_commit",
            "source_tree_oid",
            "source_inventory_sha256",
        }
        or build.get("reproducible") is not True
        or build.get("network") != "none"
        or build.get("python_version") != "3.12.13"
        or render_record.get("project_name") != project
        or bootstrap_record.get("project_name") != project
        or bootstrap_record.get("final_height") != 102
        or checkpoint_record.get("final_height") != 102
        or checkpoint_record.get("behavioral_measurement_start_height") != 103
        or checkpoint_record.get("total_economic_supply_sats") != 150_000_000
        or private_export.get("project_name") != project
        or private_export.get("mode") != "0600"
        or private_export.get("stdout_disclosure") is not False
    ):
        raise GateError("evidence_input_incomplete")
    architecture = str(build.get("architecture"))
    verified_base = verify_python_base()
    verified_wheels = verify_wheels(architecture)
    if (
        build.get("python_base") != _python_identity(verified_base)
        or build.get("wheels") != verified_wheels
    ):
        raise GateError("evidence_artifact_mismatch")
    value = {
        "schema_version": "phase03-sanitized-evidence-v1",
        "project_class": (
            "development" if project == "bvs-p3-dev" else "disposable-test"
        ),
        "source_identity": source,
        "build": {
            "architecture": architecture,
            "source_date_epoch": build.get("source_date_epoch"),
            "network": "none",
            "no_cache": build.get("no_cache"),
            "provenance": build.get("provenance"),
            "sbom": build.get("sbom"),
            "python_version": "3.12.13",
            "python_base": build.get("python_base"),
            "wheels": build.get("wheels"),
            "build_a": build.get("build_a"),
            "build_b": build.get("build_b"),
            "gateway_image_digest": build.get("gateway_image_digest"),
            "reproducible": True,
            "source_context_private_paths_absent": build.get(
                "source_context_private_paths_absent"
            ),
            "artifact_contexts_republished": build.get(
                "artifact_contexts_republished"
            ),
            "source_export": build.get("source_export"),
            "image_payload": build.get("image_payload"),
        },
        "topology": {
            "services": render_record.get("services"),
            "networks": render_record.get("networks"),
            "volumes": render_record.get("volumes"),
            "host_ports": render_record.get("host_ports"),
            "core_networks": render_record.get("core_networks"),
            "gateway_networks": render_record.get("gateway_networks"),
            "gateway_read_only": render_record.get("gateway_read_only"),
        },
        "bootstrap": {
            "status": bootstrap_record.get("status"),
            "manifest_hash": bootstrap_record.get("manifest_hash"),
            "final_height": bootstrap_record.get("final_height"),
            "behavioral_measurement_start_height": bootstrap_record.get(
                "behavioral_measurement_start_height"
            ),
        },
        "checkpoint": checkpoint_record,
        "private_manifest_export": {
            "path_class": private_export.get("path_class"),
            "mode": private_export.get("mode"),
            "sha256": private_export.get("sha256"),
            "stdout_disclosure": False,
        },
        "policies": {
            "actor_provisioning_policy_id": "deterministic_actor_roots_v1",
            "geometry_id": "four_split_40_30_20_10_v1",
            "economic_output_ordering_policy_id": (
                "actor_hmac_slot_permutation_v1"
            ),
            "actor_output_classification": "direct_actor_economic_v1",
            "provisioning_secret_boundary_policy_id": (
                "gpg_symmetric_aes256_s2k_v1"
            ),
        },
        "secret_material_disclosed": False,
    }
    _atomic_json(STATE_DIRECTORY / "final-gate.json", value)
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("doctor")
    subparsers.add_parser("acquire-base")
    subparsers.add_parser("verify-base-offline")
    for name in ("acquire-wheels", "verify-wheels"):
        command = subparsers.add_parser(name)
        command.add_argument("--architecture", required=True)
    source = subparsers.add_parser("record-source")
    source.add_argument("--implementation-base", required=True)
    source.add_argument("--source-tree-oid", required=True)
    source.add_argument("--source-inventory-sha256", required=True)
    build = subparsers.add_parser("build-offline")
    build.add_argument("--architecture", required=True)
    build.add_argument("--artifact-context-root", type=Path, required=True)
    build.add_argument("--output-root", type=Path, required=True)
    for name in (
        "render",
        "up",
        "wait-ready",
        "verify-baseline",
        "verify-checkpoint",
        "export-private-manifest",
        "evidence",
        "stop",
    ):
        command = subparsers.add_parser(name)
        command.add_argument("--project-name", required=True)
    bootstrap_parser = subparsers.add_parser("bootstrap")
    bootstrap_parser.add_argument("--project-name", required=True)
    bootstrap_parser.add_argument("--scenario", type=Path, required=True)
    bootstrap_parser.add_argument("--passphrase-fd", type=int, required=True)
    bootstrap_parser.add_argument("--test-provisioning-label")
    recovery_parser = subparsers.add_parser("recover-bootstrap")
    recovery_parser.add_argument("--project-name", required=True)
    recovery_parser.add_argument("--scenario", type=Path, required=True)
    recovery_parser.add_argument("--passphrase-fd", type=int, required=True)
    recovery_parser.add_argument("--expected-state", required=True)
    recovery_parser.add_argument("--test-provisioning-label")
    for name, development in (("reset-test", False), ("reset-dev", True)):
        command = subparsers.add_parser(name)
        command.add_argument("--project-name", required=True)
        command.add_argument("--confirm", required=True)
        command.set_defaults(development=development)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        if arguments.command == "doctor":
            value = doctor()
        elif arguments.command == "acquire-base":
            value = acquire_python_base()
        elif arguments.command == "verify-base-offline":
            value = verify_python_base()
        elif arguments.command == "acquire-wheels":
            value = acquire_wheels(arguments.architecture)
        elif arguments.command == "verify-wheels":
            value = verify_wheels(arguments.architecture)
        elif arguments.command == "record-source":
            value = record_source_identity(
                arguments.implementation_base,
                arguments.source_tree_oid,
                arguments.source_inventory_sha256,
            )
        elif arguments.command == "build-offline":
            value = build_offline(
                arguments.architecture,
                artifact_context_root=arguments.artifact_context_root,
                output_root=arguments.output_root,
            )
        elif arguments.command == "render":
            value = render(arguments.project_name)
        elif arguments.command == "up":
            value = up(arguments.project_name)
        elif arguments.command == "wait-ready":
            value = wait_ready(arguments.project_name)
        elif arguments.command == "verify-baseline":
            value = verify_baseline(arguments.project_name)
        elif arguments.command == "bootstrap":
            value = bootstrap(
                arguments.project_name,
                passphrase_fd=arguments.passphrase_fd,
                test_provisioning_label=arguments.test_provisioning_label,
                scenario=arguments.scenario,
            )
        elif arguments.command == "recover-bootstrap":
            value = recover_bootstrap(
                arguments.project_name,
                passphrase_fd=arguments.passphrase_fd,
                expected_state=arguments.expected_state,
                test_provisioning_label=arguments.test_provisioning_label,
                scenario=arguments.scenario,
            )
        elif arguments.command == "verify-checkpoint":
            value = verify_checkpoint(arguments.project_name)
        elif arguments.command == "export-private-manifest":
            value = export_private_manifest(arguments.project_name)
        elif arguments.command == "evidence":
            value = evidence(arguments.project_name)
        elif arguments.command == "stop":
            value = stop(arguments.project_name)
        else:
            value = reset(
                arguments.project_name,
                arguments.confirm,
                development=arguments.development,
            )
    except (
        GateError,
        gateway_dependency_artifact.DependencyArtifactError,
    ) as error:
        code = error.code if hasattr(error, "code") else "phase03_gate_failed"
        print(json.dumps({"status": "error", "code": code}, sort_keys=True))
        return 1
    print(json.dumps({"status": "ok", "result": value}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
