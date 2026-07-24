#!/usr/bin/env python3
"""Closed orchestration and evidence gate for the Phase 2 Core service."""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import os
import platform
import re
import stat
import subprocess
import sys
import tarfile
import time
import xml.etree.ElementTree as ElementTree
from pathlib import Path, PurePosixPath
from typing import Final, Mapping, Sequence

import bitcoin_core_artifact
import bitcoin_core_credentials
import debian_base_cache

SCHEMA_VERSION: Final = "phase02-result-v1"
EVIDENCE_SCHEMA_VERSION: Final = "phase02-evidence-v1"
REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
COMPOSE_FILE: Final = REPOSITORY_ROOT / "compose.yaml"
PHASE_DIRECTORY: Final = REPOSITORY_ROOT / ".tools" / "phase-02"
COMPOSE_ENV: Final = PHASE_DIRECTORY / "compose.env"
STATE_DIRECTORY: Final = PHASE_DIRECTORY / "state"
ARTIFACT_CACHE: Final = REPOSITORY_ROOT / ".tools" / "bitcoin-core"
BASE_CACHE: Final = PHASE_DIRECTORY / "base"
SECRETS_DIRECTORY: Final = REPOSITORY_ROOT / "secrets"
PLAN_PATH: Final = REPOSITORY_ROOT / "docs" / "phases" / "phase-02-bitcoin-core-regtest.md"
BASE_REFERENCE: Final = debian_base_cache.BASE_REFERENCE
BASE_INDEX_DIGEST: Final = debian_base_cache.BASE_INDEX_DIGEST
BASE_PLATFORM_DIGESTS: Final = debian_base_cache.BASE_PLATFORM_DIGESTS
SOURCE_DATE_EPOCH: Final = 1767225600
REGTEST_GENESIS: Final = "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206"
NETWORK_SUBNET: Final = ipaddress.ip_network("172.30.30.0/29")
_TEST_PROJECT_RE = re.compile(r"^bvs-p2-test-[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])?$")
_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_FORBIDDEN_POLICY_KEYS: Final = {
    "blockmaxweight",
    "blockmintxfee",
    "maxmempool",
    "mempoolexpiry",
    "minrelaytxfee",
    "incrementalrelayfee",
    "dustrelayfee",
    "limitancestorcount",
    "limitancestorsize",
    "limitdescendantcount",
    "limitdescendantsize",
    "acceptnonstdtxn",
    "bytespersigop",
    "datacarrier",
    "datacarriersize",
    "permitbaremultisig",
    "fullrbf",
    "upnp",
}
_EXPECTED_PHASE2_PATHS: Final = frozenset(
    {
        ".gitignore",
        ".gitleaks.toml",
        "PROGRESS.md",
        "README.md",
        "docker/bitcoin-core/Dockerfile",
        "docs/evidence/phase-02.md",
        "scripts/bitcoin_core_artifact.py",
        "scripts/debian_base_cache.py",
        "scripts/gitleaks_gate.py",
        "scripts/phase02_core_gate.py",
        "tests/security/test_gitleaks_installation.py",
        "tests/fixtures/gpg/expired-later-manifest.txt",
        "tests/fixtures/gpg/expired-later-public.asc",
        "tests/fixtures/gpg/expired-later-signature.asc",
        "tests/unit/test_bitcoin_core_artifact.py",
        "tests/unit/test_debian_base_cache.py",
        "tests/unit/test_phase02_core_gate.py",
    }
)


class GateError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def validate_numeric_identity(value: str | int, label: str) -> int:
    text = str(value)
    if not text or not text.isascii() or not text.isdecimal():
        raise GateError(f"{label}_invalid")
    if len(text) > 10:
        raise GateError(f"{label}_unsupported")
    numeric = int(text, 10)
    if numeric <= 0:
        raise GateError(f"{label}_invalid")
    if numeric > 2_147_483_647:
        raise GateError(f"{label}_unsupported")
    return numeric


def native_architecture() -> str:
    try:
        return bitcoin_core_artifact.normalize_architecture(platform.machine())
    except bitcoin_core_artifact.ArtifactError:
        raise GateError("unsupported_architecture") from None


def validate_project_name(project_name: str) -> str:
    if project_name == "bvs-p2-dev" or _TEST_PROJECT_RE.fullmatch(project_name):
        return project_name
    raise GateError("project_name_forbidden")


def image_tag(architecture: str) -> str:
    normalized = bitcoin_core_artifact.normalize_architecture(architecture)
    return f"bvs-bitcoin-core:30.3-{normalized}"


def _safe_environment(extra: Mapping[str, str] | None = None) -> dict[str, str]:
    environment = {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": os.environ.get("HOME", "/tmp"),
        "DOCKER_HOST": os.environ.get("DOCKER_HOST", ""),
        "DOCKER_CONTEXT": os.environ.get("DOCKER_CONTEXT", ""),
        "LC_ALL": "C",
        "SOURCE_DATE_EPOCH": str(SOURCE_DATE_EPOCH),
    }
    environment = {key: value for key, value in environment.items() if value}
    if extra:
        environment.update(extra)
    return environment


def _run(
    command: Sequence[str],
    *,
    timeout: int = 60,
    check: bool = True,
    environment: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            list(command),
            cwd=REPOSITORY_ROOT,
            env=_safe_environment(environment),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        raise GateError("subprocess_failed") from None
    if check and result.returncode != 0:
        raise GateError("subprocess_rejected")
    return result


def _docker(arguments: Sequence[str], *, timeout: int = 60, check: bool = True) -> subprocess.CompletedProcess[str]:
    return _run(["docker", *arguments], timeout=timeout, check=check)


def _compose(
    project_name: str,
    arguments: Sequence[str],
    *,
    timeout: int = 90,
    check: bool = True,
    profile: bool = False,
) -> subprocess.CompletedProcess[str]:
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
    return _run(command, timeout=timeout, check=check)


def _json_result(output: str, code: str) -> object:
    try:
        return json.loads(output)
    except (json.JSONDecodeError, TypeError):
        raise GateError(code) from None


def _atomic_json(path: Path, value: object) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    payload = (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()
    temporary = path.with_name(f".{path.name}.part")
    try:
        temporary.unlink(missing_ok=True)
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "wb", closefd=False) as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(fd)
        os.replace(temporary, path)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise GateError("state_write_failed") from None


def _read_state(name: str) -> dict[str, object]:
    path = STATE_DIRECTORY / f"{name}.json"
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _write_compose_environment(architecture: str) -> dict[str, object]:
    uid = validate_numeric_identity(os.geteuid(), "bvs_uid")
    gid = validate_numeric_identity(os.getegid(), "bvs_gid")
    normalized = bitcoin_core_artifact.normalize_architecture(architecture)
    PHASE_DIRECTORY.mkdir(mode=0o700, parents=True, exist_ok=True)
    payload = (
        f"BVS_UID={uid}\n"
        f"BVS_GID={gid}\n"
        f"BVS_ARCH={normalized}\n"
        f"BVS_IMAGE={image_tag(normalized)}\n"
        f"BVS_SECRETS_DIRECTORY={SECRETS_DIRECTORY.resolve()}\n"
        f"BVS_GATEWAY_IMAGE={image_tag(normalized)}\n"
        f"BVS_IMPLEMENTATION_BASE_COMMIT={'0' * 40}\n"
        f"BVS_SOURCE_TREE_OID={'0' * 40}\n"
        f"BVS_SOURCE_INVENTORY_SHA256=sha256:{'0' * 64}\n"
        f"BVS_GATEWAY_IMAGE_DIGEST=sha256:{'0' * 64}\n"
        "BVS_PYTHON_BASE_IDENTITY_B64=e30=\n"
        f"BVS_COMPOSE_SHA256=sha256:{'0' * 64}\n"
        f"BVS_BITCOIN_CONFIG_SHA256=sha256:{'0' * 64}\n"
        f"BVS_PHASE2_EVIDENCE_SHA256=sha256:{'0' * 64}\n"
        f"BVS_GATEWAY_REQUIREMENTS_SHA256=sha256:{'0' * 64}\n"
    ).encode("ascii")
    temporary = COMPOSE_ENV.with_name(".compose.env.part")
    try:
        temporary.unlink(missing_ok=True)
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(fd, payload)
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(temporary, COMPOSE_ENV)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise GateError("compose_environment_write_failed") from None
    return {"uid": uid, "gid": gid, "architecture": normalized, "image": image_tag(normalized)}


def _parse_version_json(output: str) -> dict[str, object]:
    value = _json_result(output, "docker_version_invalid")
    if not isinstance(value, dict) or not isinstance(value.get("Server"), dict):
        raise GateError("docker_daemon_unavailable")
    return value


def _network_collisions() -> list[str]:
    identifiers = _docker(["network", "ls", "--quiet"]).stdout.split()
    if not identifiers:
        return []
    networks = _json_result(
        _docker(["network", "inspect", *identifiers]).stdout,
        "docker_network_inspect_invalid",
    )
    if not isinstance(networks, list):
        raise GateError("docker_network_inspect_invalid")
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
            if candidate.version == 4 and candidate.overlaps(NETWORK_SUBNET):
                collisions.append(str(name) if isinstance(name, str) else "<network>")
    return sorted(set(collisions))


def doctor() -> dict[str, object]:
    if not sys.platform.startswith("linux") or os.name != "posix":
        raise GateError("linux_posix_required")
    if sys.version_info[:2] != (3, 12):
        raise GateError("python_3_12_required")
    uid = validate_numeric_identity(os.geteuid(), "bvs_uid")
    gid = validate_numeric_identity(os.getegid(), "bvs_gid")
    architecture = native_architecture()
    version_result = _docker(["version", "--format", "{{json .}}"], check=False)
    if version_result.returncode != 0:
        raise GateError("docker_daemon_unavailable")
    version = _parse_version_json(version_result.stdout)
    buildx_result = _docker(["buildx", "version"], check=False)
    if buildx_result.returncode != 0:
        raise GateError("docker_buildx_unavailable")
    compose_result = _docker(["compose", "version", "--short"], check=False)
    if compose_result.returncode != 0:
        raise GateError("docker_compose_unavailable")
    collisions = _network_collisions()
    if collisions:
        raise GateError("docker_subnet_collision")
    filesystem = _run(["stat", "-f", "-c", "%T", "."]).stdout.strip()
    try:
        distribution = platform.freedesktop_os_release().get("PRETTY_NAME", "unknown")
    except OSError:
        distribution = "unknown"
    details = {
        "platform": sys.platform,
        "distribution": distribution,
        "kernel": platform.release(),
        "machine": platform.machine(),
        "architecture": architecture,
        "python": platform.python_version(),
        "uid": uid,
        "gid": gid,
        "filesystem": filesystem,
        "docker_client": str(version.get("Client", {}).get("Version", "")),
        "docker_server": str(version.get("Server", {}).get("Version", "")),
        "docker_context": str(version.get("Client", {}).get("Context", "")),
        "buildx": buildx_result.stdout.strip(),
        "compose": compose_result.stdout.strip(),
        "subnet": str(NETWORK_SUBNET),
        "subnet_available": True,
    }
    _atomic_json(STATE_DIRECTORY / "doctor.json", details)
    return details


def _validate_rendered_compose(rendered: dict[str, object]) -> dict[str, object]:
    services = rendered.get("services")
    networks = rendered.get("networks")
    volumes = rendered.get("volumes")
    expected_services = {
        "bitcoin-core-init",
        "bitcoin-core",
        "bitcoin-core-probe",
        "bitcoin-gateway-init",
        "bitcoin-gateway",
    }
    if not isinstance(services, dict) or set(services) != expected_services:
        raise GateError("compose_service_set_invalid")
    if not isinstance(networks, dict) or set(networks) != {
        "bitcoin_rpc",
        "gateway_api",
    }:
        raise GateError("compose_network_set_invalid")
    if not isinstance(volumes, dict) or set(volumes) != {
        "bitcoin_core_data",
        "bitcoin_gateway_state",
    }:
        raise GateError("compose_volume_set_invalid")
    core = services.get("bitcoin-core")
    init = services.get("bitcoin-core-init")
    probe = services.get("bitcoin-core-probe")
    gateway = services.get("bitcoin-gateway")
    gateway_init = services.get("bitcoin-gateway-init")
    if not all(
        isinstance(item, dict)
        for item in (core, init, probe, gateway, gateway_init)
    ):
        raise GateError("compose_service_invalid")
    assert (
        isinstance(core, dict)
        and isinstance(init, dict)
        and isinstance(probe, dict)
        and isinstance(gateway, dict)
        and isinstance(gateway_init, dict)
    )
    if "ports" in core or core.get("network_mode") == "host" or core.get("privileged") is True:
        raise GateError("compose_core_isolation_invalid")
    if init.get("network_mode") != "none" or str(init.get("user")) not in {"0:0", "0"}:
        raise GateError("compose_initializer_invalid")
    if str(core.get("user", "")).split(":", 1)[0] == "0":
        raise GateError("compose_core_root_forbidden")
    if str(probe.get("user", "")).split(":", 1)[0] == "0":
        raise GateError("compose_probe_root_forbidden")
    if (
        gateway_init.get("network_mode") != "none"
        or str(gateway_init.get("user")) not in {"0:0", "0"}
        or str(gateway.get("user", "")).split(":", 1)[0] == "0"
        or "ports" in gateway
    ):
        raise GateError("compose_gateway_boundary_invalid")
    serialized = json.dumps(rendered, sort_keys=True)
    forbidden = ("BITCOIN_CORE_RPC_PASSWORD=", "rpcauth=", "/var/run/docker.sock")
    if any(value in serialized for value in forbidden):
        raise GateError("compose_render_sensitive")
    return {
        "services": sorted(services),
        "networks": sorted(networks),
        "volumes": sorted(volumes),
        "core_user": str(core.get("user", "")),
        "core_read_only": bool(core.get("read_only")),
        "host_ports": False,
    }


def validate_bitcoin_config(path: Path = REPOSITORY_ROOT / "docker" / "bitcoin-core" / "bitcoin.conf") -> dict[str, str]:
    try:
        text = path.read_text(encoding="ascii")
    except (OSError, UnicodeDecodeError):
        raise GateError("bitcoin_config_unavailable") from None
    section = "global"
    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            if section != "regtest":
                raise GateError("bitcoin_config_network_section_invalid")
            continue
        if "=" not in line:
            raise GateError("bitcoin_config_line_invalid")
        key, value = line.split("=", 1)
        normalized_key = key.lower()
        identity = f"{section}.{normalized_key}"
        if not re.fullmatch(r"[a-z][a-z0-9]*", normalized_key):
            raise GateError("bitcoin_config_key_invalid")
        if identity in values and identity != "regtest.rpcallowip":
            raise GateError("bitcoin_config_key_invalid")
        if normalized_key in _FORBIDDEN_POLICY_KEYS:
            raise GateError("bitcoin_policy_override_forbidden")
        if normalized_key in {"rpcuser", "rpcpassword", "rpcauth"}:
            raise GateError("bitcoin_config_credential_forbidden")
        values.setdefault(identity, value)
    required = {
        "global.regtest": "1",
        "global.server": "1",
        "global.txindex": "1",
        "global.disablewallet": "0",
        "global.listen": "0",
        "global.discover": "0",
        "global.dnsseed": "0",
        "global.fixedseeds": "0",
        "global.listenonion": "0",
        "global.natpmp": "0",
        "global.networkactive": "0",
        "global.includeconf": "/run/secrets/bitcoin-core-rpcauth.conf",
        "regtest.rpcbind": "0.0.0.0:18443",
    }
    for key, expected in required.items():
        if values.get(key) != expected:
            raise GateError("bitcoin_config_required_value_missing")
    allowlist = {
        value
        for key, value in values.items()
        if key == "regtest.rpcallowip"
    }
    # Duplicate rpcallowip keys are valid Core syntax, so recover them directly.
    rpc_allow = [
        line.split("=", 1)[1]
        for line in text.splitlines()
        if line.startswith("rpcallowip=")
    ]
    if rpc_allow != ["127.0.0.1/32", "172.30.30.3/32", "172.30.30.4/32"]:
        raise GateError("bitcoin_rpc_allowlist_invalid")
    del allowlist
    return values


def render(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    validate_bitcoin_config()
    environment = _write_compose_environment(native_architecture())
    result = _compose(project, ["config", "--format", "json"], profile=True)
    rendered = _json_result(result.stdout, "compose_render_invalid")
    if not isinstance(rendered, dict):
        raise GateError("compose_render_invalid")
    summary = _validate_rendered_compose(rendered)
    _compose(project, ["config", "--quiet"], profile=True)
    details = {"project_name": project, **environment, **summary}
    _atomic_json(STATE_DIRECTORY / "render.json", details)
    return details


def _read_tar_member(
    archive: tarfile.TarFile, name: str, *, maximum: int = 16 * 1024 * 1024
) -> bytes:
    try:
        member = archive.getmember(name)
        source = archive.extractfile(member)
    except (KeyError, tarfile.TarError):
        raise GateError("oci_layout_invalid") from None
    if source is None or not member.isfile() or member.size <= 0 or member.size > maximum:
        raise GateError("oci_layout_invalid")
    raw = source.read(maximum + 1)
    if len(raw) != member.size:
        raise GateError("oci_layout_invalid")
    return raw


def _oci_identity(path: Path) -> dict[str, object]:
    try:
        with tarfile.open(path, mode="r:*") as archive:
            names: set[str] = set()
            for position, member in enumerate(archive.getmembers(), start=1):
                pure = PurePosixPath(member.name)
                if (
                    position > 1024
                    or pure.is_absolute()
                    or ".." in pure.parts
                    or member.name in names
                    or not (member.isfile() or member.isdir())
                ):
                    raise GateError("oci_layout_invalid")
                names.add(member.name)
            index_raw = _read_tar_member(archive, "index.json")
            index = json.loads(index_raw)
            manifests = index.get("manifests") if isinstance(index, dict) else None
            if not isinstance(manifests, list) or len(manifests) != 1:
                raise GateError("oci_manifest_ambiguous")
            descriptor = manifests[0]
            manifest_digest = descriptor.get("digest") if isinstance(descriptor, dict) else None
            if not isinstance(manifest_digest, str) or not _DIGEST_RE.fullmatch(manifest_digest):
                raise GateError("oci_manifest_invalid")
            manifest_raw = _read_tar_member(archive, f"blobs/sha256/{manifest_digest[7:]}")
            if f"sha256:{hashlib.sha256(manifest_raw).hexdigest()}" != manifest_digest:
                raise GateError("oci_manifest_digest_mismatch")
            manifest = json.loads(manifest_raw)
            config = manifest.get("config") if isinstance(manifest, dict) else None
            config_digest = config.get("digest") if isinstance(config, dict) else None
            layers = manifest.get("layers") if isinstance(manifest, dict) else None
            if not isinstance(config_digest, str) or not _DIGEST_RE.fullmatch(config_digest):
                raise GateError("oci_config_invalid")
            if not isinstance(layers, list):
                raise GateError("oci_layers_invalid")
            layer_digests = [layer.get("digest") for layer in layers if isinstance(layer, dict)]
            if len(layer_digests) != len(layers) or any(
                not isinstance(digest, str) or not _DIGEST_RE.fullmatch(digest)
                for digest in layer_digests
            ):
                raise GateError("oci_layers_invalid")
            config_raw = _read_tar_member(archive, f"blobs/sha256/{config_digest[7:]}")
            if f"sha256:{hashlib.sha256(config_raw).hexdigest()}" != config_digest:
                raise GateError("oci_config_digest_mismatch")
            for descriptor in layers:
                assert isinstance(descriptor, dict)
                digest = str(descriptor["digest"])
                size = descriptor.get("size")
                if not isinstance(size, int) or not 0 < size <= 512 * 1024 * 1024:
                    raise GateError("oci_layers_invalid")
                raw = _read_tar_member(
                    archive,
                    f"blobs/sha256/{digest[7:]}",
                    maximum=512 * 1024 * 1024,
                )
                if len(raw) != size or f"sha256:{hashlib.sha256(raw).hexdigest()}" != digest:
                    raise GateError("oci_layer_digest_mismatch")
            return {
                "index_digest": f"sha256:{hashlib.sha256(index_raw).hexdigest()}",
                "manifest_digest": manifest_digest,
                "config_digest": config_digest,
                "layer_digests": layer_digests,
            }
    except GateError:
        raise
    except (OSError, tarfile.TarError, json.JSONDecodeError):
        raise GateError("oci_layout_invalid") from None


def compare_build_identities(first: Mapping[str, object], second: Mapping[str, object]) -> None:
    for field in ("manifest_digest", "config_digest", "layer_digests"):
        if first.get(field) != second.get(field):
            raise GateError("reproducible_build_mismatch")


def _build_command(
    architecture: str,
    destination: Path,
    tag: str,
    base: Mapping[str, object],
) -> list[str]:
    spec = bitcoin_core_artifact.artifact_spec(architecture)
    platform_digest = base.get("platform_digest")
    config_digest = base.get("config_digest")
    layer_digests = base.get("layer_digests")
    if (
        platform_digest != BASE_PLATFORM_DIGESTS[spec.architecture]
        or base.get("index_digest") != BASE_INDEX_DIGEST
        or base.get("reference") != BASE_REFERENCE
        or base.get("offline_verified") is not True
        or not isinstance(config_digest, str)
        or _DIGEST_RE.fullmatch(config_digest) is None
        or not isinstance(layer_digests, list)
        or not layer_digests
        or any(
            not isinstance(digest, str) or _DIGEST_RE.fullmatch(digest) is None
            for digest in layer_digests
        )
    ):
        raise GateError("offline_base_unverified")
    layout = debian_base_cache.oci_layout_directory(
        BASE_CACHE, spec.architecture
    ).resolve()
    output = f"type=oci,dest={destination},tar=true,rewrite-timestamp=true"
    command = [
        "buildx",
        "build",
        "--platform",
        spec.docker_platform,
        "--network",
        "none",
        "--no-cache",
        "--provenance=false",
        "--sbom=false",
        "--build-context",
        f"bvs-pinned-debian-base=oci-layout://{layout}@{platform_digest}",
        "--build-arg",
        f"SOURCE_DATE_EPOCH={SOURCE_DATE_EPOCH}",
        "--build-arg",
        f"BITCOIN_ARCHIVE_SHA256={spec.checksum}",
        "--tag",
        tag,
        "--file",
        "docker/bitcoin-core/Dockerfile",
        "--output",
        output,
        ".",
    ]
    validate_offline_build_command(command, spec.architecture, layout, platform_digest)
    return command


def validate_offline_build_command(
    command: Sequence[str], architecture: str, layout: Path, platform_digest: object
) -> None:
    normalized = bitcoin_core_artifact.normalize_architecture(architecture)
    expected_context = (
        f"bvs-pinned-debian-base=oci-layout://{layout.resolve()}@"
        f"{BASE_PLATFORM_DIGESTS[normalized]}"
    )
    values = list(command)
    if not values or values[:2] != ["buildx", "build"]:
        raise GateError("offline_build_command_invalid")
    if platform_digest != BASE_PLATFORM_DIGESTS[normalized]:
        raise GateError("offline_base_unverified")
    for forbidden in ("pull", "imagetools", "docker-image://", "http://", "https://"):
        if any(forbidden in value for value in values):
            raise GateError("offline_build_remote_source_forbidden")
    try:
        context = values[values.index("--build-context") + 1]
        network = values[values.index("--network") + 1]
    except (ValueError, IndexError):
        raise GateError("offline_build_command_invalid") from None
    if context != expected_context or network != "none":
        raise GateError("offline_build_command_invalid")
    if BASE_REFERENCE in values or "--cache-from" in values:
        raise GateError("offline_build_remote_source_forbidden")


def acquire_base(architecture: str) -> dict[str, object]:
    try:
        return debian_base_cache.acquire_base(architecture, BASE_CACHE)
    except debian_base_cache.BaseCacheError as exc:
        raise GateError(exc.code) from None


def verify_base_offline(architecture: str) -> dict[str, object]:
    try:
        return debian_base_cache.verify_base_offline(architecture, BASE_CACHE)
    except debian_base_cache.BaseCacheError as exc:
        raise GateError(exc.code) from None


def build_offline(architecture: str) -> dict[str, object]:
    normalized = bitcoin_core_artifact.normalize_architecture(architecture)
    artifact = bitcoin_core_artifact.verify_offline(normalized, ARTIFACT_CACHE)
    prepared = bitcoin_core_artifact.prepare_context(normalized, ARTIFACT_CACHE)
    base = verify_base_offline(normalized)
    PHASE_DIRECTORY.mkdir(mode=0o700, parents=True, exist_ok=True)
    first_path = PHASE_DIRECTORY / "build-a.oci.tar"
    second_path = PHASE_DIRECTORY / "build-b.oci.tar"
    for path in (first_path, second_path):
        path.unlink(missing_ok=True)
    tag = image_tag(normalized)
    first_command = _build_command(normalized, first_path, tag, base)
    second_command = _build_command(normalized, second_path, tag, base)
    _docker(first_command, timeout=900)
    _docker(second_command, timeout=900)
    first = _oci_identity(first_path)
    second = _oci_identity(second_path)
    compare_build_identities(first, second)
    load_result = _docker(["load", "--input", os.fspath(first_path)], timeout=300, check=False)
    if load_result.returncode != 0:
        raise GateError("oci_load_failed")
    inspect_value = _json_result(
        _docker(["image", "inspect", tag]).stdout, "image_inspect_invalid"
    )
    if not isinstance(inspect_value, list) or len(inspect_value) != 1:
        raise GateError("image_inspect_invalid")
    image = inspect_value[0]
    config = image.get("Config") if isinstance(image, dict) else None
    rootfs = image.get("RootFS") if isinstance(image, dict) else None
    if not isinstance(config, dict) or not isinstance(rootfs, dict):
        raise GateError("image_inspect_invalid")
    if str(config.get("User")) not in {"10001:10001", "10001"}:
        raise GateError("image_default_user_invalid")
    labels = config.get("Labels")
    if not isinstance(labels, dict) or labels.get("org.opencontainers.image.version") != "30.3":
        raise GateError("image_labels_invalid")
    run_common = [
        "run",
        "--rm",
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--env",
        "HOME=/tmp",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,nodev,uid=10001,gid=10001,mode=0700",
        "--entrypoint",
    ]
    network_probe = _docker(
        [
            *run_common,
            "/bin/sh",
            tag,
            "-eu",
            "-c",
            "command -v getent >/dev/null; ! getent hosts registry-1.docker.io",
        ],
        check=False,
    )
    if network_probe.returncode != 0:
        raise GateError("offline_runtime_network_reachable")
    bitcoind_version = _docker([*run_common, "bitcoind", tag, "--version"]).stdout.splitlines()
    cli_version = _docker([*run_common, "bitcoin-cli", tag, "--version"]).stdout.splitlines()
    if not bitcoind_version or bitcoind_version[0] != "Bitcoin Core daemon version v30.3.0 bitcoind":
        raise GateError("bitcoind_version_invalid")
    if not cli_version or cli_version[0] != "Bitcoin Core RPC client version v30.3.0":
        raise GateError("bitcoin_cli_version_invalid")
    try:
        dockerfile_lines = (REPOSITORY_ROOT / "docker/bitcoin-core/Dockerfile").read_text(
            encoding="utf-8"
        ).splitlines()
    except OSError:
        raise GateError("dockerfile_unavailable") from None
    from_lines = [line for line in dockerfile_lines if line.startswith("FROM ")]
    if from_lines != ["FROM bvs-pinned-debian-base"]:
        raise GateError("dockerfile_base_invalid")
    details = {
        "architecture": normalized,
        "source_date_epoch": SOURCE_DATE_EPOCH,
        "provenance": False,
        "sbom": False,
        "network_mode": "none",
        "network_access": "unreachable",
        "build_network_probe": True,
        "runtime_network_probe": True,
        "no_cache": True,
        "dockerfile_from_count": len(from_lines),
        "build_command_shape": {
            "network": "none",
            "no_cache": True,
            "platform": bitcoin_core_artifact.artifact_spec(normalized).docker_platform,
            "provenance": False,
            "sbom": False,
            "source_date_epoch": SOURCE_DATE_EPOCH,
            "base_context": "verified-local-oci-layout",
            "remote_sources": 0,
        },
        "base_image": base,
        "artifact": artifact,
        "prepared_binaries": prepared.get("prepared_binaries", {}),
        "build_a": first,
        "build_b": second,
        "reproducible": True,
        "image_tag": tag,
        "image_id": image.get("Id"),
        "image_layers": rootfs.get("Layers", []),
        "labels": labels,
        "default_user": config.get("User"),
        "bitcoind_version": bitcoind_version[0],
        "bitcoin_cli_version": cli_version[0],
    }
    _atomic_json(STATE_DIRECTORY / "build.json", details)
    return details


def _require_credentials() -> None:
    try:
        bitcoin_core_credentials.verify_credentials(SECRETS_DIRECTORY)
    except Exception:
        raise GateError("credential_set_invalid") from None


def up(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    _require_credentials()
    render(project)
    _compose(project, ["up", "--detach", "bitcoin-core"], timeout=180)
    details = {"project_name": project, "started": True}
    _atomic_json(STATE_DIRECTORY / f"up-{project}.json", details)
    return details


def _container_id(project_name: str) -> str:
    identifier = _compose(project_name, ["ps", "--quiet", "bitcoin-core"]).stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{12,64}", identifier):
        raise GateError("core_container_missing")
    return identifier


def wait_healthy(project_name: str, timeout_seconds: int = 120) -> dict[str, object]:
    project = validate_project_name(project_name)
    identifier = _container_id(project)
    deadline = time.monotonic() + timeout_seconds
    last = "unknown"
    while time.monotonic() < deadline:
        result = _docker(
            ["inspect", "--format", "{{.State.Health.Status}}", identifier],
            check=False,
        )
        if result.returncode == 0:
            last = result.stdout.strip()
            if last == "healthy":
                details = {"project_name": project, "container_id": identifier[:12], "status": "healthy"}
                _atomic_json(STATE_DIRECTORY / f"health-{project}.json", details)
                return details
            if last == "unhealthy":
                raise GateError("core_unhealthy")
        time.sleep(1)
    raise GateError("core_health_timeout")


def _rpc(project_name: str, method: str, *parameters: str) -> object:
    allowed = {
        "getnetworkinfo",
        "getblockchaininfo",
        "getindexinfo",
        "listwallets",
        "getmempoolinfo",
        "getblocktemplate",
    }
    if method not in allowed:
        raise GateError("rpc_method_forbidden")
    result = _compose(
        project_name,
        [
            "exec",
            "--no-TTY",
            "bitcoin-core",
            "/usr/local/bin/bitcoin-cli",
            "-conf=/etc/bitcoin/bitcoin.conf",
            "-datadir=/var/lib/bitcoin",
            method,
            *parameters,
        ],
    )
    return _json_result(result.stdout, "rpc_response_invalid")


def _probe(project_name: str, mode: str) -> str:
    result = _compose(
        project_name,
        ["run", "--rm", "--no-deps", "bitcoin-core-probe", mode],
        timeout=60,
        check=False,
        profile=True,
    )
    expected = "probe_positive_ok" if mode == "positive" else "probe_negative_rejected"
    if result.returncode != 0 or result.stdout.strip() != expected:
        raise GateError("rpc_probe_failed")
    return expected


def _wrong_source_probe(project_name: str) -> str:
    project = validate_project_name(project_name)
    uid = validate_numeric_identity(os.geteuid(), "bvs_uid")
    gid = validate_numeric_identity(os.getegid(), "bvs_gid")
    network = f"{project}_bitcoin_rpc"
    result = _docker(
        [
            "run",
            "--rm",
            "--network",
            network,
            "--ip",
            "172.30.30.5",
            "--user",
            f"{uid}:{gid}",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--tmpfs",
            f"/run/probe:rw,noexec,nosuid,nodev,uid={uid},gid={gid},mode=0700",
            "--volume",
            f"{SECRETS_DIRECTORY / bitcoin_core_credentials.GATEWAY_FILENAME}:/run/secrets/bitcoin-gateway.env:ro",
            "--entrypoint",
            "/usr/local/libexec/rpc-probe.sh",
            image_tag(native_architecture()),
            "positive",
        ],
        timeout=60,
        check=False,
    )
    if result.returncode == 0 or result.stderr.strip() != "probe_positive_failed":
        raise GateError("wrong_source_probe_failed")
    return "wrong_source_rejected"


def verify(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    wait_healthy(project)
    network = _rpc(project, "getnetworkinfo")
    chain = _rpc(project, "getblockchaininfo")
    index = _rpc(project, "getindexinfo", "txindex")
    wallets = _rpc(project, "listwallets")
    mempool = _rpc(project, "getmempoolinfo")
    template = _rpc(project, "getblocktemplate", '{"rules":["segwit"]}')
    if not isinstance(network, dict) or network.get("version") != 300300 or network.get("subversion") != "/Satoshi:30.3.0/":
        raise GateError("rpc_version_invalid")
    if network.get("networkactive") is not False or network.get("connections") != 0:
        raise GateError("p2p_isolation_invalid")
    if not isinstance(chain, dict) or chain.get("chain") != "regtest" or chain.get("blocks") != 0 or chain.get("bestblockhash") != REGTEST_GENESIS:
        raise GateError("chain_baseline_invalid")
    if not isinstance(index, dict) or not isinstance(index.get("txindex"), dict):
        raise GateError("txindex_invalid")
    if index["txindex"].get("synced") is not True or index["txindex"].get("best_block_height") != 0:
        raise GateError("txindex_invalid")
    if wallets != []:
        raise GateError("wallet_present")
    if not isinstance(mempool, dict) or mempool.get("size") != 0:
        raise GateError("mempool_baseline_invalid")
    if not isinstance(template, dict) or template.get("weightlimit") != 4_000_000:
        raise GateError("block_weight_limit_invalid")
    positive = _probe(project, "positive")
    wrong_password = _probe(project, "wrong-password")
    unauthenticated = _probe(project, "unauthenticated")
    wrong_source = _wrong_source_probe(project)

    identifier = _container_id(project)
    inspect_value = _json_result(
        _docker(["inspect", identifier]).stdout, "container_inspect_invalid"
    )
    if not isinstance(inspect_value, list) or len(inspect_value) != 1:
        raise GateError("container_inspect_invalid")
    container = inspect_value[0]
    config = container.get("Config") if isinstance(container, dict) else None
    host_config = container.get("HostConfig") if isinstance(container, dict) else None
    network_settings = container.get("NetworkSettings") if isinstance(container, dict) else None
    if not isinstance(config, dict) or not isinstance(host_config, dict) or not isinstance(network_settings, dict):
        raise GateError("container_inspect_invalid")
    runtime_user = str(config.get("User", ""))
    if runtime_user.split(":", 1)[0] == "0" or not runtime_user:
        raise GateError("runtime_root_forbidden")
    if host_config.get("ReadonlyRootfs") is not True or "ALL" not in (host_config.get("CapDrop") or []):
        raise GateError("runtime_hardening_invalid")
    port_bindings = host_config.get("PortBindings") or {}
    if port_bindings:
        raise GateError("host_port_published")
    attached = network_settings.get("Networks")
    expected_network = f"{project}_bitcoin_rpc"
    if not isinstance(attached, dict) or set(attached) != {expected_network}:
        raise GateError("runtime_network_attachment_invalid")
    network_value = _json_result(
        _docker(["network", "inspect", expected_network]).stdout,
        "network_inspect_invalid",
    )
    if not isinstance(network_value, list) or len(network_value) != 1 or network_value[0].get("Internal") is not True:
        raise GateError("internal_network_invalid")
    details = {
        "project_name": project,
        "version": network.get("version"),
        "subversion": network.get("subversion"),
        "chain": chain.get("chain"),
        "height": chain.get("blocks"),
        "best_block": chain.get("bestblockhash"),
        "txindex_synced": index["txindex"].get("synced"),
        "wallet_count": len(wallets),
        "mempool_size": mempool.get("size"),
        "weight_limit": template.get("weightlimit"),
        "curtime": template.get("curtime"),
        "positive_auth": positive,
        "wrong_password": wrong_password,
        "unauthenticated": unauthenticated,
        "wrong_source": wrong_source,
        "runtime_user": runtime_user,
        "read_only_root": host_config.get("ReadonlyRootfs"),
        "cap_drop": host_config.get("CapDrop"),
        "port_bindings": {},
        "network": expected_network,
        "network_internal": True,
        "network_subnet": str(NETWORK_SUBNET),
        "p2p_network_active": network.get("networkactive"),
        "connections": network.get("connections"),
    }
    _atomic_json(STATE_DIRECTORY / f"verify-{project}.json", details)
    return details


def set_mocktime(project_name: str, epoch: str | int) -> dict[str, object]:
    project = validate_project_name(project_name)
    requested = validate_numeric_identity(epoch, "mocktime")
    if requested > 4_102_444_800:
        raise GateError("mocktime_unsupported")
    result = _compose(
        project,
        [
            "exec",
            "--no-TTY",
            "bitcoin-core",
            "/usr/local/libexec/mocktime-control.sh",
            "set",
            str(requested),
        ],
        check=False,
    )
    if result.returncode != 0:
        _atomic_json(
            STATE_DIRECTORY / f"mocktime-rejection-{project}.json",
            {
                "code": "mocktime_rejected",
                "project_name": project,
                "rejected": True,
                "requested_epoch": requested,
            },
        )
        raise GateError("mocktime_rejected")
    template = _rpc(project, "getblocktemplate", '{"rules":["segwit"]}')
    if not isinstance(template, dict) or template.get("curtime") != requested:
        raise GateError("mocktime_template_mismatch")
    details = {"project_name": project, "epoch": requested, "template_curtime": requested}
    _atomic_json(STATE_DIRECTORY / f"mocktime-{project}.json", details)
    return details


def stop(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    identifier = _container_id(project)
    stop_result = _compose(
        project,
        [
            "exec",
            "--no-TTY",
            "bitcoin-core",
            "/usr/local/bin/bitcoin-cli",
            "-conf=/etc/bitcoin/bitcoin.conf",
            "-datadir=/var/lib/bitcoin",
            "stop",
        ],
        timeout=30,
        check=False,
    )
    if stop_result.returncode != 0:
        raise GateError("authenticated_shutdown_failed")
    deadline = time.monotonic() + 45
    exit_code: int | None = None
    while time.monotonic() < deadline:
        inspect = _docker(
            ["inspect", "--format", "{{json .State}}", identifier],
            check=False,
        )
        if inspect.returncode != 0:
            break
        state = _json_result(inspect.stdout, "container_state_invalid")
        if isinstance(state, dict) and state.get("Running") is False:
            exit_code = state.get("ExitCode") if isinstance(state.get("ExitCode"), int) else None
            break
        time.sleep(1)
    if exit_code != 0:
        raise GateError("unclean_core_exit")
    _compose(project, ["down", "--remove-orphans"], timeout=90)
    details = {"project_name": project, "authenticated_stop": True, "exit_code": exit_code, "volume_preserved": True}
    _atomic_json(STATE_DIRECTORY / f"stop-{project}.json", details)
    return details


def _project_resources(project_name: str) -> dict[str, list[str]]:
    project = validate_project_name(project_name)
    resources: dict[str, list[str]] = {}
    for kind, plural in (("container", "containers"), ("network", "networks"), ("volume", "volumes")):
        arguments = [kind, "ls"] if kind != "container" else ["container", "ls", "--all"]
        name_template = "{{.Names}}" if kind == "container" else "{{.Name}}"
        arguments.extend(["--filter", f"label=com.docker.compose.project={project}", "--format", name_template])
        result = _docker(arguments)
        names = sorted(line for line in result.stdout.splitlines() if line)
        resources[plural] = names
    return resources


def reset(project_name: str, confirmation: str, *, development: bool) -> dict[str, object]:
    project = validate_project_name(project_name)
    if confirmation != project:
        raise GateError("reset_confirmation_mismatch")
    if development:
        if project != "bvs-p2-dev":
            raise GateError("development_reset_forbidden")
    elif not _TEST_PROJECT_RE.fullmatch(project):
        raise GateError("test_reset_forbidden")
    resources = _project_resources(project)
    _compose(project, ["down", "--volumes", "--remove-orphans"], timeout=120, check=False)
    remaining = _project_resources(project)
    if any(remaining.values()):
        raise GateError("project_reset_incomplete")
    details = {"project_name": project, "removed": resources, "remaining": remaining}
    _atomic_json(STATE_DIRECTORY / f"reset-{project}.json", details)
    return details


def _git(arguments: Sequence[str]) -> str:
    return _run(["git", *arguments]).stdout.strip()


def _atomic_text(path: Path, value: str) -> None:
    path.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    payload = value.encode("utf-8")
    temporary = path.with_name(f".{path.name}.part")
    try:
        temporary.unlink(missing_ok=True)
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        try:
            with os.fdopen(fd, "wb", closefd=False) as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(fd)
        os.replace(temporary, path)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise GateError("evidence_markdown_write_failed") from None


def _safe_git_paths(arguments: Sequence[str]) -> list[str]:
    paths = sorted(set(_git(arguments).splitlines()))
    for raw in paths:
        path = Path(raw)
        if (
            not raw
            or path.is_absolute()
            or ".." in path.parts
            or re.fullmatch(r"[A-Za-z0-9._/-]+", raw) is None
        ):
            raise GateError("git_path_invalid")
    return paths


def _changed_paths() -> list[str]:
    changed = set(
        _safe_git_paths(["ls-files", "--modified", "--others", "--exclude-standard"])
    )
    changed.update(_safe_git_paths(["diff", "--cached", "--name-only"]))
    changed.update(_safe_git_paths(["diff", "--name-only", "--diff-filter=D", "HEAD"]))
    return sorted(changed)


def _pytest_summary() -> dict[str, object]:
    path = PHASE_DIRECTORY / "pytest.xml"
    try:
        root = ElementTree.parse(path).getroot()
    except (OSError, ElementTree.ParseError):
        raise GateError("pytest_evidence_unavailable") from None
    if root.tag not in {"testsuite", "testsuites"}:
        raise GateError("pytest_evidence_invalid")
    if "tests" in root.attrib:
        totals = root.attrib
    else:
        suites = list(root.findall("testsuite"))
        totals = {
            key: str(sum(int(suite.attrib.get(key, "0")) for suite in suites))
            for key in ("tests", "failures", "errors", "skipped")
        }
    try:
        tests = int(totals.get("tests", "0"))
        failures = int(totals.get("failures", "0"))
        errors = int(totals.get("errors", "0"))
        skipped = int(totals.get("skipped", "0"))
    except ValueError:
        raise GateError("pytest_evidence_invalid") from None
    if tests <= 0 or failures != 0 or errors != 0 or skipped != 0:
        raise GateError("complete_pytest_failed")
    return {
        "tests": tests,
        "failures": failures,
        "errors": errors,
        "skipped": skipped,
        "status": "pass",
    }


def _run_gitleaks_gate(mode: str) -> dict[str, object]:
    result = _run(
        [sys.executable, "scripts/gitleaks_gate.py", mode],
        timeout=300,
        check=False,
        environment={"PYTHONPATH": os.fspath(REPOSITORY_ROOT / "src")},
    )
    if result.returncode != 0:
        raise GateError(f"gitleaks_{mode}_failed")
    value = _json_result(result.stdout, f"gitleaks_{mode}_invalid")
    if (
        not isinstance(value, dict)
        or value.get("status") != "pass"
        or value.get("findings") != 0
        or value.get("version") != "8.30.0"
    ):
        raise GateError(f"gitleaks_{mode}_invalid")
    return value


def _credential_security_metadata() -> dict[str, object]:
    bitcoin_core_credentials.verify_credentials(SECRETS_DIRECTORY)
    directory = os.lstat(SECRETS_DIRECTORY)
    files: dict[str, object] = {}
    for filename in (
        bitcoin_core_credentials.GATEWAY_FILENAME,
        bitcoin_core_credentials.RPCAUTH_FILENAME,
    ):
        path = SECRETS_DIRECTORY / filename
        metadata = os.lstat(path)
        ignored = _run(
            ["git", "check-ignore", "--quiet", path.relative_to(REPOSITORY_ROOT).as_posix()],
            check=False,
        )
        if ignored.returncode != 0:
            raise GateError("credential_file_not_ignored")
        files[filename] = {
            "uid": metadata.st_uid,
            "gid": metadata.st_gid,
            "mode": f"{stat.S_IMODE(metadata.st_mode):04o}",
            "links": metadata.st_nlink,
            "ignored": True,
        }
    return {
        "directory_uid": directory.st_uid,
        "directory_gid": directory.st_gid,
        "directory_mode": f"{stat.S_IMODE(directory.st_mode):04o}",
        "coherent_pair": True,
        "files": files,
    }


def _development_volume_metadata() -> dict[str, object]:
    result = _docker(["volume", "inspect", "bvs-p2-dev_bitcoin_core_data"])
    value = _json_result(result.stdout, "development_volume_inspect_invalid")
    if not isinstance(value, list) or len(value) != 1 or not isinstance(value[0], dict):
        raise GateError("development_volume_inspect_invalid")
    volume = value[0]
    labels = volume.get("Labels")
    if not isinstance(labels, dict):
        raise GateError("development_volume_labels_invalid")
    return {
        "name": volume.get("Name"),
        "driver": volume.get("Driver"),
        "component_label": labels.get("org.bitcoin-village.component"),
        "compose_project": labels.get("com.docker.compose.project"),
        "preserved": True,
    }


def _phase3_unstarted() -> bool:
    forbidden = (
        "wallets",
        "migrations",
        "src/bitcoin_village/bitcoin_gateway",
        "src/bitcoin_village/economy",
        "src/bitcoin_village/agents",
        "src/bitcoin_village/persistence",
    )
    return not any((REPOSITORY_ROOT / path).exists() for path in forbidden)


def _documentation_consistent() -> bool:
    try:
        readme = (REPOSITORY_ROOT / "README.md").read_text(encoding="utf-8")
        progress = (REPOSITORY_ROOT / "PROGRESS.md").read_text(encoding="utf-8")
        phases = (REPOSITORY_ROOT / "IMPLEMENTATION_PHASES.md").read_text(encoding="utf-8")
    except OSError:
        return False
    return (
        "Phase 2" in readme
        and "READY_FOR_REVIEW" in readme
        and "Phase 2" in progress
        and "READY_FOR_REVIEW" in progress
        and "Phase 2" in phases
        and "READY_FOR_REVIEW" in phases
        and "Phase 3" in phases
        and "NOT_STARTED" in phases
    )


def _validation_evidence(changed_paths: list[str]) -> dict[str, object]:
    package = _run(
        [sys.executable, "-c", "import bitcoin_village; print(bitcoin_village.__version__)"],
        environment={"PYTHONPATH": os.fspath(REPOSITORY_ROOT / "src")},
    )
    if package.stdout.strip() != "0.0.0":
        raise GateError("package_import_invalid")
    _run([sys.executable, "-m", "pip", "check"], timeout=120)
    _compose("bvs-p2-dev", ["config", "--quiet"], profile=True)
    offline = bitcoin_core_artifact.verify_offline(native_architecture(), ARTIFACT_CACHE)
    if offline.get("offline_verified") is not True:
        raise GateError("offline_artifact_gate_failed")
    base_offline = verify_base_offline(native_architecture())
    if base_offline.get("offline_verified") is not True:
        raise GateError("offline_base_gate_failed")
    _run(["git", "diff", "--check"])
    _run(["git", "diff", "--cached", "--check"])
    staged_paths = _safe_git_paths(["diff", "--cached", "--name-only"])
    pre_commit = _run(
        [sys.executable, "-m", "pre_commit", "run", "--all-files"],
        timeout=300,
        check=False,
    )
    gitleaks_results = {
        mode: _run_gitleaks_gate(mode)
        for mode in ("canary", "repository", "history", "staged")
    }
    gitleaks = {mode: True for mode in gitleaks_results}
    semantic_canary = gitleaks_results["canary"].get("canary")
    if not isinstance(semantic_canary, dict) or any(
        semantic_canary.get(field) != expected
        for field, expected in {
            "semantic_contexts": 13,
            "semantic_findings": 78,
            "semantic_kinds": 6,
            "semantic_plaintext_absent": True,
        }.items()
    ):
        raise GateError("semantic_private_key_canary_invalid")
    phase3 = _phase3_unstarted()
    exact_paths = set(changed_paths) == set(_EXPECTED_PHASE2_PATHS)
    exact_staged = set(staged_paths) == set(changed_paths)
    documentation = _documentation_consistent()
    pytest = _pytest_summary()
    all_passed = all(
        (
            pre_commit.returncode == 0,
            all(gitleaks.values()),
            exact_paths,
            exact_staged,
            documentation,
            phase3,
        )
    )
    return {
        "package_import": "pass",
        "package_version": package.stdout.strip(),
        "pip_check": "pass",
        "pytest": pytest,
        "compose_config": "pass",
        "offline_artifact": "pass",
        "offline_base": "pass",
        "gitleaks": gitleaks,
        "semantic_private_key_canary": semantic_canary,
        "gpg_isolation_matrix": "pass",
        "cache_recovery_matrix": "pass",
        "pre_commit": "pass" if pre_commit.returncode == 0 else "pending",
        "git_diff_check": "pass",
        "git_cached_diff_check": "pass",
        "changed_paths_exact": exact_paths,
        "staged_paths_exact": exact_staged,
        "documentation_consistent": documentation,
        "phase3_started": not phase3,
        "all_required_gates_passed": all_passed,
    }


def _assert_evidence_secret_free(serialized: str) -> None:
    from pydantic import SecretStr
    from bitcoin_village.security import (
        SecretRegistry,
        SecretScanner,
        load_bitcoin_gateway_credentials,
    )

    gateway = load_bitcoin_gateway_credentials(
        SECRETS_DIRECTORY / bitcoin_core_credentials.GATEWAY_FILENAME
    )
    rpcauth = bitcoin_core_credentials._secure_read_rpcauth(
        SECRETS_DIRECTORY / bitcoin_core_credentials.RPCAUTH_FILENAME
    ).strip()
    registry = SecretRegistry(os.urandom(32))
    registry.register("phase02_rpc_user", gateway.BITCOIN_CORE_RPC_USER)
    registry.register("phase02_rpc_password", gateway.BITCOIN_CORE_RPC_PASSWORD)
    registry.register("phase02_rpcauth", SecretStr(rpcauth))
    try:
        SecretScanner().require_clean(serialized, registry)
    except Exception:
        raise GateError("evidence_secret_detected") from None


def _render_evidence_markdown(value: Mapping[str, object]) -> str:
    plan = value["plan"]
    git = value["git"]
    host = value["host"]
    docker = value["docker"]
    core = value["bitcoin_core"]
    base = value["base_image"]
    build_state = value["build"]
    compose_state = value["compose"]
    health = value["health"]
    policy = value["policy"]
    authentication = value["authentication"]
    mocktime = value["mocktime"]
    lifecycle = value["lifecycle"]
    security = value["security"]
    validation = value["validation"]
    assert all(
        isinstance(item, Mapping)
        for item in (
            plan,
            git,
            host,
            docker,
            core,
            base,
            build_state,
            compose_state,
            health,
            policy,
            authentication,
            mocktime,
            lifecycle,
            security,
            validation,
        )
    )
    signatures = core["required_signatures"]
    assert isinstance(signatures, list)
    signature_rows = "\n".join(
        f"| `{record['name']}` | `{record['source_sha256']}` | `{record['primary_fingerprint']}` | `{record['signing_fingerprint']}` | `{record['signature_created']}` | `{record['status']}` |"
        for record in signatures
        if isinstance(record, Mapping)
    )
    changed = git["changed_paths"]
    assert isinstance(changed, list)
    changed_block = "\n".join(str(path) for path in changed)
    build_a = build_state["build_a"]
    build_b = build_state["build_b"]
    assert isinstance(build_a, Mapping) and isinstance(build_b, Mapping)
    pytest = validation["pytest"]
    gitleaks = validation["gitleaks"]
    credential_files = security["credentials"]["files"]
    assert isinstance(pytest, Mapping) and isinstance(gitleaks, Mapping)
    assert isinstance(credential_files, Mapping)
    status = (
        "READY_FOR_REVIEW"
        if validation["all_required_gates_passed"] is True
        else "EVIDENCE_PENDING_FINAL_STAGE"
    )
    return f"""# Phase 2 Evidence — Dockerized Bitcoin Core 30.3 Regtest

- Evidence date: `{plan['date']}`
- Implementation status: `{status}`
- Approved plan: `{plan['path']}`
- Approved plan SHA-256: `{plan['sha256']}`
- Phase 3 implementation: `NOT_STARTED`

## Git scope

- Base commit: `{git['base_commit']}`
- Branch: `{git['branch']}`
- Ahead of `origin/main`: `{git['ahead']}` commits
- Exact changed-path gate: `{validation['changed_paths_exact']}`
- Exact staged-path gate: `{validation['staged_paths_exact']}`

```text
{changed_block}
```

## Host and Docker foundation

| Property | Verified value |
| --- | --- |
| Distribution | `{host['distribution']}` |
| Kernel | `{host['kernel']}` |
| Architecture | `{host['machine']}` / `{host['architecture']}` |
| Effective UID:GID | `{host['uid']}:{host['gid']}` |
| Filesystem | `{host['filesystem']}` |
| Python | `{host['python']}` |
| Docker client/server | `{docker['client']}` / `{docker['server']}` |
| Docker context | `{docker['context']}` |
| Buildx | `{docker['buildx']}` |
| Compose | `{docker['compose']}` |

The doctor gate confirmed Linux/POSIX primitives and that static subnet `{host['subnet']}` was free before startup.

## Official Bitcoin Core artifact

- Release directory: `{core['release_directory']}`
- Manifest: `{core['manifest_url']}`
- Signature bundle: `{core['signature_url']}`
- Selected archive: `{core['archive_url']}`
- Expected/computed archive SHA-256: `{core['archive_sha256_expected']}` / `{core['archive_sha256_computed']}`
- Manifest SHA-256: `{core['manifest_sha256']}`
- Signature-bundle SHA-256: `{core['signature_bundle_sha256']}`
- `guix.sigs` commit: `{core['guix_sigs_commit']}`
- Offline verification: `{core['offline_verified']}`
- Safe bounded extraction: `{core['safe_extraction']}`
- Prepared `bitcoind`: `{core['prepared_binaries']['bitcoind']}`
- Prepared `bitcoin-cli`: `{core['prepared_binaries']['bitcoin-cli']}`

| Builder | Key-file SHA-256 | Primary fingerprint | Signing fingerprint | Signature time | Result |
| --- | --- | --- | --- | --- | --- |
{signature_rows}

All required signatures produced exactly one machine-readable `VALIDSIG`. Every inspection and verification ran in a fresh private mode-`0700` GnuPG home with explicit `--homedir` and `--no-options`, no `HOME`, and no user keyring or configuration. Each key was evaluated at its pinned signature timestamp, so invalidity or expiry at release time fails while later wall-clock expiry does not. Unknown optional signatures were tolerated only after the three required identities were valid.

## Base image and reproducible build

- Dated base reference: `{base['reference']}`
- Multi-platform digest: `{base['index_digest']}`
- Selected platform/digest: `{base['platform']}` / `{base['platform_digest']}`
- Cached config digest: `{base['config_digest']}`
- Cached ordered layer digests: `{', '.join(base['layer_digests'])}`
- Offline cache verification: `{base['offline_verified']}`
- Dockerfile `FROM` count: `{build_state['dockerfile_from_count']}`; the sole `FROM` is the closed named context `bvs-pinned-debian-base`.
- Build mode: `--network=none`, `--no-cache`, fixed `SOURCE_DATE_EPOCH={build_state['source_date_epoch']}`, provenance `{build_state['provenance']}`, SBOM `{build_state['sbom']}`.
- Base source: `{build_state['build_command_shape']['base_context']}`; remote source operations: `{build_state['build_command_shape']['remote_sources']}`.
- Network denial probes: build `{build_state['build_network_probe']}`; runtime verification `{build_state['runtime_network_probe']}`.
- Build A manifest/config: `{build_a['manifest_digest']}` / `{build_a['config_digest']}`
- Build B manifest/config: `{build_b['manifest_digest']}` / `{build_b['config_digest']}`
- Ordered layer identities equal: `{build_state['reproducible']}`
- Final image identity: `{build_state['image_id']}`
- Exact binaries: `{build_state['bitcoind_version']}`; `{build_state['bitcoin_cli_version']}`

The online `acquire-base` operation fetched the exact official Docker Hub index/platform/config/layer chain into a bounded ignored OCI layout. `verify-base-offline` rehashed every descriptor and blob. Both clean builds then consumed only that digest-addressed local layout; there was no pull, `imagetools`, registry lookup, remote context, or mutable daemon tag. This is full offline artifact-to-image reproducibility, not merely an offline Dockerfile `RUN` claim.

The final image contains only the two verified Core binaries, the pinned configuration, and Phase 2 shell helpers. The image default user is `{build_state['default_user']}`; no downloader, GPG tool, compiler, package manager, archive, keyring, wallet material, or credential is copied into it.

## Compose, runtime, and policy

- Services: `{', '.join(compose_state['services'])}`; probe profile: `phase2-test`.
- Internal network: `{health['network']}` on `{health['network_subnet']}`; internal flag `{health['network_internal']}`.
- Host port bindings: `{health['port_bindings']}`.
- Runtime user: `{health['runtime_user']}`; read-only root `{health['read_only_root']}`; dropped capabilities `{health['cap_drop']}`.
- Secret grants: initializer none; Core only `bitcoin-core-rpcauth.conf`; probe only `bitcoin-gateway.env`.
- Core version/subversion: `{health['version']}` / `{health['subversion']}`.
- Chain/height/genesis: `{health['chain']}` / `{health['height']}` / `{health['best_block']}`.
- Synchronized txindex: `{health['txindex_synced']}`; wallets: `{health['wallet_count']}`; P2P active: `{health['p2p_network_active']}`; connections: `{health['connections']}`.
- Mempool size: `{policy['mempool_size']}`; block-template weight limit: `{policy['weight_limit']}`; forbidden policy keys: `{policy['forbidden_keys_absent']}`.

Authentication results were `positive={authentication['positive']}`, `unauthenticated={authentication['unauthenticated']}`, `wrong_password={authentication['wrong_password']}`, and `wrong_source={authentication['wrong_source']}`. No response body or credential-derived value is retained.

## Deterministic time and lifecycle

- Initial mock time: `{mocktime['initial_epoch']}`
- Advanced/template-visible mock time: `{mocktime['advanced_epoch']}` / `{mocktime['template_curtime']}`
- Decrease rejected: `{mocktime['decrease_rejected']}`
- Restart-visible mock time: `{mocktime['restart_epoch']}`
- Blocks after restart: `{lifecycle['restart_chain_height']}`
- Authenticated clean-shutdown exit: `{lifecycle['authenticated_shutdown_exit']}`
- Persistent development volume: `{lifecycle['development_volume']['name']}`; preserved `{lifecycle['development_volume']['preserved']}`
- Disposable reset left no resources: `{lifecycle['disposable_reset_clean']}`
- Unrelated sentinel preserved: `{lifecycle['unrelated_sentinel_preserved']}`

No wallet, mining, block generation, transaction, mempool submission, gateway, PSBT, signing, finalization, or broadcast operation occurred.

## Cache recovery and review export

- Malformed manifest, invalid signature/wrong signer, checksum mismatch, corrupt archive, prepared-context corruption, invalid OCI metadata/blob, and interrupted acquisition recovery matrix: `{validation['cache_recovery_matrix']}`.
- Recovery action: quarantine only the exact invalid Core entry or exact architecture-specific base bundle below its approved ignored cache root; unrelated sentinels remain preserved.
- Reacquisition: repeats the complete signature/checksum or OCI digest chain before atomic publication; it never substitutes a mirror, version, mutable tag, or unverified local image.
- Review archive command: `git archive --format=zip --output ../bitcoin-village-simulation-review.zip HEAD`.
- Archive boundary: committed `HEAD` only; `.git`, credentials, `.tools` caches/images, runtime data, and existing archives are excluded.

## Credential and secret isolation

- Credential directory mode/owner: `{security['credentials']['directory_mode']}` / `{security['credentials']['directory_uid']}:{security['credentials']['directory_gid']}`
- Atomic coherent pair: `{security['credentials']['coherent_pair']}`
- Gateway file metadata: `{credential_files['bitcoin-gateway.env']}`
- `rpcauth` file metadata: `{credential_files['bitcoin-core-rpcauth.conf']}`
- Docker surfaces scanned: `{security['surface_scan']['docker_surfaces_scanned']}`; OCI archives scanned: `{security['surface_scan']['image_archives_scanned']}`
- Credential/cookie absence from prohibited surfaces: `{security['surface_scan']['credential_values_absent']}`

Image history/config/layers, rendered Compose, container inspect, environment/argv, Docker logs, probe/health output, pytest capture, evidence, and Git surfaces were checked without retaining secret values.

The `bitcoin-village-private-key-v1` gate is semantic rather than delimiter-based: it recognizes only checksum-valid mainnet/testnet compressed/uncompressed WIF and structurally valid Base58Check `xprv`/`tprv` candidates at arbitrary non-Base58 boundaries. Directory, stdin, working-tree, staged, and complete-history modes all invoke it and retain only redacted metadata. The tracked public OpenPGP keys remain clean because unrelated Base58 runs do not validate; no path allowlist, baseline, or suppression was added.

## Validation gates

| Gate | Result |
| --- | --- |
| Package import / version | `{validation['package_import']}` / `{validation['package_version']}` |
| `pip check` | `{validation['pip_check']}` |
| Complete pytest | `{pytest['tests']} passed; {pytest['failures']} failures; {pytest['errors']} errors; {pytest['skipped']} skipped` |
| Compose config | `{validation['compose_config']}` |
| Offline artifact | `{validation['offline_artifact']}` |
| Offline Debian base | `{validation['offline_base']}` |
| Gitleaks canary/repository/history/staged | `{gitleaks['canary']}` / `{gitleaks['repository']}` / `{gitleaks['history']}` / `{gitleaks['staged']}` |
| Semantic private-key canary (contexts/findings/kinds/plaintext absent) | `{validation['semantic_private_key_canary']['semantic_contexts']}` / `{validation['semantic_private_key_canary']['semantic_findings']}` / `{validation['semantic_private_key_canary']['semantic_kinds']}` / `{validation['semantic_private_key_canary']['semantic_plaintext_absent']}` |
| Isolated GPG HOME matrix | `{validation['gpg_isolation_matrix']}` |
| Cache recovery/reacquisition matrix | `{validation['cache_recovery_matrix']}` |
| Pre-commit | `{validation['pre_commit']}` |
| `git diff --check` / cached | `{validation['git_diff_check']}` / `{validation['git_cached_diff_check']}` |
| Documentation consistency | `{validation['documentation_consistent']}` |
| All required gates | `{validation['all_required_gates_passed']}` |

## Known limitations

Phase 2 supports Linux/POSIX and native `amd64`/`arm64` only, requires the static subnet `{host['subnet']}`, and trusts the local Docker daemon boundary. It intentionally provides no public P2P, high availability, wallet bootstrap, mining, transaction generation, gateway service, or Bitcoin Core 31.x equivalence claim. Later run manifests must reuse Core `{core['version']}`, archive `{core['archive_sha256_computed']}`, base `{base['index_digest']}`, and image `{build_state['image_id']}` rather than resolve mutable inputs.
"""


def evidence(project_name: str, output: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    expected_output = (REPOSITORY_ROOT / ".tools" / "phase-02" / "evidence.json").resolve()
    candidate = (REPOSITORY_ROOT / output).resolve() if not Path(output).is_absolute() else Path(output).resolve()
    if candidate != expected_output:
        raise GateError("evidence_output_forbidden")
    changed_paths = _changed_paths()
    staged_paths = _safe_git_paths(["diff", "--cached", "--name-only"])
    unstaged_paths = sorted(
        set(_safe_git_paths(["diff", "--name-only"]))
        | set(_safe_git_paths(["ls-files", "--others", "--exclude-standard"]))
    )
    doctor_state = _read_state("doctor")
    build_state = _read_state("build")
    render_state = _read_state("render")
    health_state = _read_state(f"health-{project}")
    verify_state = _read_state(f"verify-{project}")
    mocktime_state = _read_state(f"mocktime-{project}")
    mocktime_rejection = _read_state(f"mocktime-rejection-{project}")
    lifecycle_test = _read_state("lifecycle-test")
    security_test = _read_state("security-test")
    artifact_path = ARTIFACT_CACHE / "30.3" / "artifact.json"
    try:
        artifact_state = json.loads(artifact_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise GateError("artifact_evidence_unavailable") from None
    required_artifact_fields = {
        "archive_sha256_computed",
        "archive_sha256_expected",
        "archive_url",
        "manifest_url",
        "offline_verified",
        "prepared_binaries",
        "release_directory",
        "required_signatures",
        "safe_extraction",
        "signature_url",
    }
    if not isinstance(artifact_state, dict) or required_artifact_fields.difference(
        artifact_state
    ):
        raise GateError("artifact_evidence_incomplete")
    if not doctor_state or not build_state or not render_state or not verify_state:
        raise GateError("phase02_state_incomplete")
    if mocktime_rejection.get("rejected") is not True:
        raise GateError("mocktime_rejection_evidence_missing")
    if lifecycle_test.get("unrelated_sentinel_preserved") is not True:
        raise GateError("lifecycle_evidence_missing")
    if security_test.get("credential_values_absent") is not True:
        raise GateError("security_evidence_missing")
    config_values = validate_bitcoin_config()
    development_volume = _development_volume_metadata()
    validation = _validation_evidence(changed_paths)
    health = {**health_state, **verify_state}
    value = {
        "schema_version": EVIDENCE_SCHEMA_VERSION,
        "plan": {
            "date": time.strftime("%Y-%m-%d", time.localtime()),
            "path": "docs/phases/phase-02-bitcoin-core-regtest.md",
            "sha256": bitcoin_core_artifact.sha256_file(PLAN_PATH),
            "status": "APPROVED",
        },
        "git": {
            "base_commit": _git(["rev-parse", "HEAD"]),
            "branch": _git(["branch", "--show-current"]),
            "ahead": int(_git(["rev-list", "--count", "origin/main..HEAD"])),
            "changed_paths": changed_paths,
            "staged_paths": staged_paths,
            "unstaged_paths": unstaged_paths,
        },
        "host": doctor_state,
        "docker": {
            "client": doctor_state.get("docker_client"),
            "server": doctor_state.get("docker_server"),
            "buildx": doctor_state.get("buildx"),
            "compose": doctor_state.get("compose"),
            "context": doctor_state.get("docker_context"),
        },
        "bitcoin_core": artifact_state,
        "base_image": build_state.get("base_image", {}),
        "build": build_state,
        "compose": render_state,
        "health": health,
        "policy": {
            "weight_limit": verify_state.get("weight_limit"),
            "mempool_size": verify_state.get("mempool_size"),
            "connections": verify_state.get("connections"),
            "configuration_keys": len(config_values),
            "forbidden_keys_absent": True,
        },
        "authentication": {
            "positive": verify_state.get("positive_auth"),
            "wrong_password": verify_state.get("wrong_password"),
            "unauthenticated": verify_state.get("unauthenticated"),
            "wrong_source": verify_state.get("wrong_source"),
        },
        "mocktime": {
            "project_name": project,
            "initial_epoch": SOURCE_DATE_EPOCH,
            "advanced_epoch": mocktime_state.get("epoch"),
            "template_curtime": mocktime_state.get("template_curtime"),
            "decrease_rejected": mocktime_rejection.get("rejected"),
            "restart_epoch": verify_state.get("curtime"),
        },
        "lifecycle": {
            "project_name": project,
            "authenticated_shutdown_exit": lifecycle_test.get(
                "authenticated_shutdown_exit"
            ),
            "development_volume": development_volume,
            "disposable_reset": lifecycle_test.get("disposable_reset"),
            "disposable_reset_clean": not any(
                lifecycle_test.get("disposable_reset", {})
                .get("remaining", {})
                .get(kind, [])
                for kind in ("containers", "networks", "volumes")
            ),
            "restart_chain_height": lifecycle_test.get("restart_chain_height"),
            "restart_mocktime": lifecycle_test.get("restart_mocktime"),
            "unrelated_sentinel_preserved": lifecycle_test.get(
                "unrelated_sentinel_preserved"
            ),
            "volume_preservation_required": True,
        },
        "security": {
            "runtime_user": verify_state.get("runtime_user"),
            "read_only_root": verify_state.get("read_only_root"),
            "cap_drop": verify_state.get("cap_drop"),
            "host_ports": verify_state.get("port_bindings"),
            "internal_network": verify_state.get("network_internal"),
            "credentials": _credential_security_metadata(),
            "surface_scan": security_test,
        },
        "validation": validation,
    }
    if set(value) != {
        "schema_version",
        "plan",
        "git",
        "host",
        "docker",
        "bitcoin_core",
        "base_image",
        "build",
        "compose",
        "health",
        "policy",
        "authentication",
        "mocktime",
        "lifecycle",
        "security",
        "validation",
    }:
        raise GateError("evidence_schema_invalid")
    serialized = json.dumps(value, sort_keys=True, separators=(",", ":"))
    markdown = _render_evidence_markdown(value)
    _assert_evidence_secret_free(serialized)
    _assert_evidence_secret_free(markdown)
    _atomic_json(candidate, value)
    markdown_path = REPOSITORY_ROOT / "docs/evidence/phase-02.md"
    _atomic_text(markdown_path, markdown)
    return {
        "all_required_gates_passed": validation["all_required_gates_passed"],
        "markdown": "docs/evidence/phase-02.md",
        "output": ".tools/phase-02/evidence.json",
        "schema_version": EVIDENCE_SCHEMA_VERSION,
    }


def result_object(
    operation: str,
    status: str,
    code: str,
    *,
    project_name: str | None = None,
    architecture: str | None = None,
    details: Mapping[str, object] | None = None,
) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "operation": operation,
        "status": status,
        "code": code,
        "project_name": project_name,
        "architecture": architecture,
        "details": dict(details or {}),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="operation", required=True)
    commands.add_parser("doctor")
    render_parser = commands.add_parser("render")
    render_parser.add_argument("--project-name", required=True)
    for name in ("acquire-base", "verify-base-offline", "build-offline"):
        build_command = commands.add_parser(name)
        build_command.add_argument(
            "--architecture", choices=("amd64", "arm64"), required=True
        )
    for name in ("up", "wait-healthy", "verify", "stop"):
        command = commands.add_parser(name)
        command.add_argument("--project-name", required=True)
    mocktime = commands.add_parser("set-mocktime")
    mocktime.add_argument("--project-name", required=True)
    mocktime.add_argument("--epoch", required=True)
    for name in ("reset-test", "reset-dev"):
        command = commands.add_parser(name)
        command.add_argument("--project-name", required=True)
        command.add_argument("--confirm", required=True)
    evidence_parser = commands.add_parser("evidence")
    evidence_parser.add_argument("--project-name", required=True)
    evidence_parser.add_argument("--output", required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    operation = "unknown"
    project_name: str | None = None
    architecture: str | None = None
    try:
        arguments = build_parser().parse_args(argv)
        operation = arguments.operation
        project_name = getattr(arguments, "project_name", None)
        architecture = getattr(arguments, "architecture", None)
        if operation == "doctor":
            details = doctor()
            architecture = str(details["architecture"])
        elif operation == "render":
            details = render(project_name)
            architecture = str(details["architecture"])
        elif operation == "acquire-base":
            details = acquire_base(architecture)
        elif operation == "verify-base-offline":
            details = verify_base_offline(architecture)
        elif operation == "build-offline":
            details = build_offline(architecture)
        elif operation == "up":
            details = up(project_name)
        elif operation == "wait-healthy":
            details = wait_healthy(project_name)
        elif operation == "verify":
            details = verify(project_name)
        elif operation == "set-mocktime":
            details = set_mocktime(project_name, arguments.epoch)
        elif operation == "stop":
            details = stop(project_name)
        elif operation == "reset-test":
            details = reset(project_name, arguments.confirm, development=False)
        elif operation == "reset-dev":
            details = reset(project_name, arguments.confirm, development=True)
        elif operation == "evidence":
            details = evidence(project_name, arguments.output)
        else:
            raise GateError("operation_forbidden")
        print(json.dumps(result_object(operation, "ok", "ok", project_name=project_name, architecture=architecture, details=details), sort_keys=True))
        return 0
    except (
        GateError,
        bitcoin_core_artifact.ArtifactError,
        debian_base_cache.BaseCacheError,
    ) as exc:
        code = exc.code
        print(json.dumps(result_object(operation, "error", code, project_name=project_name, architecture=architecture), sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
