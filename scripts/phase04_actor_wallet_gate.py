#!/usr/bin/env python3
"""Closed source, build, adoption, actor-HTTP, and evidence gate for Phase 4."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import platform
import re
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Final, Mapping, Sequence

sys.dont_write_bytecode = True
REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(REPOSITORY_ROOT / "src"))

import phase03_gateway_gate as phase03

STATE_ROOT: Final = Path(
    os.environ.get(
        "BVS_PHASE04_STATE_ROOT",
        os.fspath(REPOSITORY_ROOT / ".tools" / "phase-04"),
    )
)
STATE_DIRECTORY: Final = STATE_ROOT / "state"
SOURCE_INVENTORY: Final = STATE_DIRECTORY / "source-inventory.json"
COMPOSE_ENV: Final = STATE_ROOT / "compose.env"
PRIVATE_ROOT: Final = STATE_ROOT / "private"
DEFAULT_SECRETS_DIRECTORY: Final = Path(
    os.environ.get(
        "BVS_PHASE04_SECRETS_ROOT",
        os.fspath(REPOSITORY_ROOT / "secrets"),
    )
)
ARTIFACT_ROOT: Final = Path(
    os.environ.get(
        "BVS_PHASE04_ARTIFACT_ROOT",
        os.fspath(REPOSITORY_ROOT / ".tools"),
    )
)
SOURCE_DATE_EPOCH: Final = 1_767_225_600
FINAL_BOOTSTRAP_MOCKTIME: Final = 1_767_286_800
_TEST_PROJECT_RE = re.compile(
    r"^bvs-p4-test-[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])?$"
)
_OID_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_ACTOR_HTTP_SCRIPT: Final = """
import json,sys,urllib.error,urllib.request
request=json.load(sys.stdin)
body=request.get("body")
raw=None if body is None else json.dumps(body,separators=(",",":")).encode("ascii")
headers={"Authorization":"Bearer "+request["token"]}
if raw is not None:
    headers["Content-Type"]="application/json"
value=urllib.request.Request(
    "http://172.30.31.2:8080"+request["path"],
    data=raw,
    headers=headers,
    method=request["method"],
)
try:
    response=urllib.request.urlopen(value,timeout=20)
except urllib.error.HTTPError as error:
    response=error
payload=json.loads(response.read(65537))
assert response.read(1)==b""
print(json.dumps({"status":response.status,"payload":payload},
                 ensure_ascii=True,separators=(",",":"),sort_keys=True))
""".strip()


class GateError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _safe_environment(
    extra: Mapping[str, str] | None = None,
) -> dict[str, str]:
    base = {
        "PATH": os.environ.get("PATH", ""),
        "LANG": "C",
        "LC_ALL": "C",
        "DOCKER_HOST": os.environ.get("DOCKER_HOST", ""),
        "DOCKER_CONTEXT": os.environ.get("DOCKER_CONTEXT", ""),
        "SOURCE_DATE_EPOCH": str(SOURCE_DATE_EPOCH),
    }
    output = {name: value for name, value in base.items() if value}
    if extra:
        output.update(extra)
    return output


def _run(
    command: Sequence[str],
    *,
    timeout: int = 120,
    check: bool = True,
    input_bytes: bytes | None = None,
    cwd: Path = REPOSITORY_ROOT,
) -> subprocess.CompletedProcess[bytes]:
    try:
        result = subprocess.run(
            list(command),
            cwd=cwd,
            env=_safe_environment(),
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


def _docker(
    arguments: Sequence[str],
    *,
    timeout: int = 120,
    check: bool = True,
) -> subprocess.CompletedProcess[bytes]:
    return _run(["docker", *arguments], timeout=timeout, check=check)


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


def _json_result(
    result: subprocess.CompletedProcess[bytes],
    code: str,
) -> object:
    try:
        return json.loads(_text(result))
    except json.JSONDecodeError:
        raise GateError(code) from None


def _atomic_json(path: Path, value: object) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    raw = (
        json.dumps(
            value,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        )
        + "\n"
    ).encode("ascii")
    temporary = path.with_name(f".{path.name}.phase04-new")
    if os.path.lexists(temporary):
        raise GateError("state_temporary_exists")
    try:
        descriptor = os.open(
            temporary,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
        try:
            os.write(descriptor, raw)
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
            (STATE_DIRECTORY / f"{name}.json").read_text(encoding="ascii")
        )
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _sha256_file(path: Path) -> str:
    try:
        return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        raise GateError("source_file_unavailable") from None


def validate_project_name(value: str) -> str:
    if value == "bvs-p4-dev" or _TEST_PROJECT_RE.fullmatch(value):
        return value
    raise GateError("project_name_forbidden")


def gateway_image_tag(architecture: str) -> str:
    normalized = phase03.gateway_dependency_artifact.normalize_architecture(
        architecture
    )
    return f"bitcoin-village-gateway:phase04-{normalized}"


def _require_private_directory(path: Path) -> None:
    try:
        metadata = os.lstat(path)
    except OSError:
        raise GateError("private_directory_invalid") from None
    if (
        not stat.S_ISDIR(metadata.st_mode)
        or stat.S_ISLNK(metadata.st_mode)
        or metadata.st_uid != os.geteuid()
        or stat.S_IMODE(metadata.st_mode) != 0o700
    ):
        raise GateError("private_directory_invalid")


def private_project_directory(project_name: str) -> Path:
    project = validate_project_name(project_name)
    PRIVATE_ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(PRIVATE_ROOT, 0o700)
    _require_private_directory(PRIVATE_ROOT)
    directory = PRIVATE_ROOT / project
    directory.mkdir(mode=0o700, exist_ok=True)
    os.chmod(directory, 0o700)
    _require_private_directory(directory)
    return directory


def doctor() -> dict[str, object]:
    if os.name != "posix" or not sys.platform.startswith("linux"):
        raise GateError("linux_posix_required")
    if sys.version_info[:2] != (3, 12):
        raise GateError("python_3_12_required")
    docker = _docker(["version", "--format", "{{json .}}"], check=False)
    buildx = _docker(["buildx", "version"], check=False)
    compose = _docker(["compose", "version", "--short"], check=False)
    if any(result.returncode != 0 for result in (docker, buildx, compose)):
        raise GateError("docker_tooling_unavailable")
    result = {
        "schema_version": "phase04-doctor-v1",
        "platform": sys.platform,
        "kernel": platform.release(),
        "architecture": phase03.native_architecture(),
        "host_python": platform.python_version(),
        "uid": os.geteuid(),
        "gid": os.getegid(),
        "buildx": _text(buildx).strip(),
        "compose": _text(compose).strip(),
        "rpc_subnet": "172.30.30.0/29",
        "api_subnet": "172.30.31.0/29",
    }
    _atomic_json(STATE_DIRECTORY / "doctor.json", result)
    return result


def _read_inventory() -> tuple[dict[str, object], str]:
    try:
        metadata = os.lstat(SOURCE_INVENTORY)
        raw = SOURCE_INVENTORY.read_bytes()
        value = json.loads(raw)
    except (OSError, json.JSONDecodeError):
        raise GateError("source_inventory_invalid") from None
    if (
        not stat.S_ISREG(metadata.st_mode)
        or stat.S_ISLNK(metadata.st_mode)
        or metadata.st_uid != os.geteuid()
        or stat.S_IMODE(metadata.st_mode) != 0o600
        or metadata.st_nlink != 1
        or not raw.endswith(b"\n")
        or not isinstance(value, dict)
        or value.get("schema_version") != "phase04-source-inventory-v1"
    ):
        raise GateError("source_inventory_invalid")
    canonical = json.dumps(
        value,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")
    return value, "sha256:" + hashlib.sha256(canonical).hexdigest()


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
    inventory, observed_digest = _read_inventory()
    if (
        inventory.get("source_tree_oid") != source_tree_oid
        or observed_digest != source_inventory_sha256
    ):
        raise GateError("source_identity_invalid")
    value = {
        "implementation_base_commit": implementation_base,
        "source_tree_oid": source_tree_oid,
        "source_inventory_sha256": source_inventory_sha256,
    }
    _atomic_json(STATE_DIRECTORY / "source.json", value)
    return value


def _configure_phase03_build(source_root: Path) -> None:
    phase03.REPOSITORY_ROOT = source_root
    phase03.COMPOSE_FILE = source_root / "compose.yaml"
    phase03.PHASE_DIRECTORY = STATE_ROOT
    phase03.STATE_DIRECTORY = STATE_DIRECTORY
    phase03.SOURCE_INVENTORY = SOURCE_INVENTORY
    phase03.COMPOSE_ENV = COMPOSE_ENV
    phase03.PYTHON_BASE_CACHE = ARTIFACT_ROOT / "phase-03" / "python-base"
    phase03.WHEEL_CACHE = ARTIFACT_ROOT / "phase-03" / "wheels"
    phase03.CORE_ARTIFACT_CACHE = ARTIFACT_ROOT / "bitcoin-core"
    phase03.CORE_BASE_CACHE = ARTIFACT_ROOT / "phase-02" / "base"
    phase03.DEFAULT_SECRETS_DIRECTORY = DEFAULT_SECRETS_DIRECTORY
    phase03.gateway_image_tag = gateway_image_tag


def build_offline(source_root: Path) -> dict[str, object]:
    source_root = source_root.resolve()
    _configure_phase03_build(source_root)
    architecture = phase03.native_architecture()
    result = phase03.build_offline(
        architecture,
        artifact_context_root=STATE_ROOT / "build-artifacts",
        output_root=STATE_ROOT / "build-output",
    )
    image = _json_result(
        _docker(["image", "inspect", gateway_image_tag(architecture)]),
        "gateway_image_inspect_invalid",
    )
    if (
        not isinstance(image, list)
        or len(image) != 1
        or image[0].get("Config", {})
        .get("Labels", {})
        .get("org.bitcoin-village.component")
        != "bitcoin-gateway-actor-wallets"
    ):
        raise GateError("gateway_image_contract_invalid")
    value = {
        **result,
        "schema_version": "phase04-gateway-build-v1",
        "source_root": os.fspath(source_root),
    }
    _atomic_json(STATE_DIRECTORY / "build.json", value)
    return value


def _write_compose_environment(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    source = _read_state("source")
    build = _read_state("build")
    if set(source) != {
        "implementation_base_commit",
        "source_tree_oid",
        "source_inventory_sha256",
    }:
        raise GateError("source_identity_missing")
    image_digest = build.get("gateway_image_digest")
    python_base = build.get("python_base")
    if (
        not isinstance(image_digest, str)
        or not _SHA256_RE.fullmatch(image_digest)
        or not isinstance(python_base, dict)
    ):
        raise GateError("gateway_build_identity_missing")
    credentials = DEFAULT_SECRETS_DIRECTORY
    _require_private_directory(credentials)
    private = private_project_directory(project)
    mocktime = (
        FINAL_BOOTSTRAP_MOCKTIME
        if _read_state(f"bootstrap-{project}")
        else SOURCE_DATE_EPOCH
    )
    python_identity = base64.b64encode(
        json.dumps(
            python_base,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    ).decode("ascii")
    values = {
        "BVS_UID": str(os.geteuid()),
        "BVS_GID": str(os.getegid()),
        "BVS_ARCH": phase03.native_architecture(),
        "BVS_IMAGE": phase03.core_image_tag(phase03.native_architecture()),
        "BVS_GATEWAY_IMAGE": gateway_image_tag(phase03.native_architecture()),
        "BVS_CORE_MOCKTIME_TARGET": str(mocktime),
        "BVS_SECRETS_DIRECTORY": os.fspath(credentials.resolve()),
        "BVS_IMPLEMENTATION_BASE_COMMIT": str(
            source["implementation_base_commit"]
        ),
        "BVS_SOURCE_TREE_OID": str(source["source_tree_oid"]),
        "BVS_SOURCE_INVENTORY_SHA256": str(
            source["source_inventory_sha256"]
        ),
        "BVS_GATEWAY_IMAGE_DIGEST": image_digest,
        "BVS_PYTHON_BASE_IDENTITY_B64": python_identity,
        "BVS_COMPOSE_SHA256": _sha256_file(REPOSITORY_ROOT / "compose.yaml"),
        "BVS_BITCOIN_CONFIG_SHA256": _sha256_file(
            REPOSITORY_ROOT / "docker/bitcoin-core/bitcoin.conf"
        ),
        "BVS_PHASE2_EVIDENCE_SHA256": _sha256_file(
            REPOSITORY_ROOT / "docs/evidence/phase-02.md"
        ),
        "BVS_GATEWAY_REQUIREMENTS_SHA256": _sha256_file(
            REPOSITORY_ROOT / "requirements.gateway.lock"
        ),
        "BVS_PHASE04_APPROVED_PLAN_SHA256": _sha256_file(
            REPOSITORY_ROOT
            / "docs/phases/phase-04-actor-wallet-isolation.md"
        ),
        "BVS_PHASE04_PRIVATE_DIRECTORY": os.fspath(private.resolve()),
    }
    raw = "".join(f"{name}={value}\n" for name, value in values.items()).encode(
        "ascii"
    )
    COMPOSE_ENV.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary = COMPOSE_ENV.with_name(".compose.env.phase04-new")
    try:
        descriptor = os.open(
            temporary,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
        try:
            os.write(descriptor, raw)
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        os.replace(temporary, COMPOSE_ENV)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise GateError("compose_environment_write_failed") from None
    return {
        "project_name": project,
        "source_identity": source,
        "gateway_image_digest": image_digest,
        "core_mocktime_target": mocktime,
        "private_directory_valid": True,
    }


def _compose(
    project_name: str,
    arguments: Sequence[str],
    *,
    timeout: int = 240,
    check: bool = True,
    input_bytes: bytes | None = None,
    adoption_profile: bool = False,
) -> subprocess.CompletedProcess[bytes]:
    project = validate_project_name(project_name)
    command = [
        "docker",
        "compose",
        "--env-file",
        os.fspath(COMPOSE_ENV),
        "--file",
        os.fspath(REPOSITORY_ROOT / "compose.yaml"),
        "--project-name",
        project,
    ]
    if adoption_profile:
        command.extend(["--profile", "phase4-adoption"])
    command.extend(arguments)
    return _run(
        command,
        timeout=timeout,
        check=check,
        input_bytes=input_bytes,
    )


def render(project_name: str) -> dict[str, object]:
    environment = _write_compose_environment(project_name)
    rendered = _json_result(
        _compose(
            project_name,
            ["--profile", "phase2-test", "config", "--format", "json"],
            adoption_profile=True,
        ),
        "compose_render_invalid",
    )
    if not isinstance(rendered, dict):
        raise GateError("compose_render_invalid")
    summary = phase03._validate_rendered_compose(rendered)
    services = rendered["services"]
    adoption = services["bitcoin-gateway-adoption"]
    gateway = services["bitcoin-gateway"]
    core = services["bitcoin-core"]
    adoption_mounts = json.dumps(adoption.get("volumes"), sort_keys=True)
    if (
        "/run/phase-04-private" not in adoption_mounts
        or "/run/phase-04-private"
        in json.dumps(gateway.get("volumes"), sort_keys=True)
        or "/run/phase-04-private"
        in json.dumps(core.get("volumes"), sort_keys=True)
    ):
        raise GateError("compose_secret_boundary_invalid")
    value = {
        "schema_version": "phase04-compose-render-v1",
        **environment,
        **summary,
        "adoption_profile": "phase4-adoption",
        "adoption_networks": ["bitcoin_rpc"],
        "capability_mount_adoption_only": True,
    }
    _atomic_json(STATE_DIRECTORY / f"render-{project_name}.json", value)
    return value


def up(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    render(project)
    result = _compose(
        project,
        ["up", "--detach", "bitcoin-gateway"],
        timeout=300,
        check=False,
    )
    if result.returncode != 0:
        raise GateError(_stderr(result).strip() or "compose_up_failed")
    value = {"project_name": project, "started": True}
    _atomic_json(STATE_DIRECTORY / f"up-{project}.json", value)
    return value


def _container_id(project_name: str, service: str) -> str:
    if service not in {"bitcoin-core", "bitcoin-gateway"}:
        raise GateError("service_invalid")
    result = _compose(
        project_name, ["ps", "--quiet", service], check=False
    )
    identifier = _text(result).strip()
    if result.returncode != 0 or not re.fullmatch(r"[0-9a-f]{12,64}", identifier):
        raise GateError("container_missing")
    inspected = _json_result(
        _docker(["inspect", identifier]),
        "container_inspect_invalid",
    )
    if not isinstance(inspected, list) or len(inspected) != 1:
        raise GateError("container_inspect_invalid")
    labels = inspected[0].get("Config", {}).get("Labels", {})
    if (
        labels.get("com.docker.compose.project") != project_name
        or labels.get("com.docker.compose.service") != service
    ):
        raise GateError("container_label_mismatch")
    return identifier


def wait_ready(
    project_name: str, timeout_seconds: int = 240
) -> dict[str, object]:
    project = validate_project_name(project_name)
    identifiers = {
        service: _container_id(project, service)
        for service in ("bitcoin-core", "bitcoin-gateway")
    }
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        statuses = {
            service: _text(
                _docker(
                    [
                        "inspect",
                        "--format",
                        "{{.State.Health.Status}}",
                        identifier,
                    ],
                    check=False,
                )
            ).strip()
            for service, identifier in identifiers.items()
        }
        if all(value == "healthy" for value in statuses.values()):
            result = {
                "project_name": project,
                "statuses": statuses,
                "containers": {
                    name: identifier[:12]
                    for name, identifier in identifiers.items()
                },
            }
            _atomic_json(STATE_DIRECTORY / f"ready-{project}.json", result)
            return result
        time.sleep(1)
    raise GateError("service_ready_timeout")


def _decrypt_root(passphrase_fd: int, artifact: Path) -> bytearray:
    try:
        return phase03._decrypt_root(passphrase_fd, artifact)
    except phase03.GateError as error:
        raise GateError(error.code) from None


def bootstrap(
    project_name: str,
    *,
    passphrase_fd: int,
    artifact: Path,
) -> dict[str, object]:
    project = validate_project_name(project_name)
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
    value = _json_result(result, "bootstrap_result_invalid")
    if (
        not isinstance(value, dict)
        or value.get("status") != "sealed"
        or value.get("final_height") != 102
    ):
        raise GateError("bootstrap_result_invalid")
    output = {"project_name": project, **value}
    _atomic_json(STATE_DIRECTORY / f"bootstrap-{project}.json", output)
    return output


def adopt(
    project_name: str,
    *,
    passphrase_fd: int,
    artifact: Path,
) -> dict[str, object]:
    project = validate_project_name(project_name)
    render(project)
    stopped = _compose(
        project,
        ["stop", "bitcoin-gateway"],
        timeout=60,
        check=False,
    )
    if stopped.returncode != 0:
        raise GateError("gateway_stop_failed")
    root = _decrypt_root(passphrase_fd, artifact)
    try:
        result = _compose(
            project,
            [
                "run",
                "--rm",
                "--no-deps",
                "--no-TTY",
                "bitcoin-gateway-adoption",
            ],
            timeout=1800,
            check=False,
            input_bytes=bytes(root),
            adoption_profile=True,
        )
    finally:
        for index in range(len(root)):
            root[index] = 0
        root.clear()
    if result.returncode != 0:
        raise GateError(_stderr(result).strip() or "actor_adoption_failed")
    value = _json_result(result, "actor_adoption_result_invalid")
    if (
        not isinstance(value, dict)
        or value.get("status") != "adopted"
        or value.get("actor_count") != 15
        or value.get("wallet_count") != 15
        or value.get("bootstrap_outpoint_count") != 60
        or value.get("actor_sats") != 136_000_000
        or value.get("chain_unchanged") is not True
        or any(
            forbidden in json.dumps(value, sort_keys=True)
            for forbidden in (
                "capability_token",
                "actor_identifier",
                "address",
                "descriptor",
                "wallet_name",
            )
        )
    ):
        raise GateError("actor_adoption_result_invalid")
    bundle = private_project_directory(project) / "actor-capability-bundle-v1.json"
    _private_file(bundle, maximum=64 * 1024)
    started = _compose(
        project,
        ["up", "--detach", "bitcoin-gateway"],
        timeout=300,
        check=False,
    )
    if started.returncode != 0:
        raise GateError("gateway_restart_failed")
    wait_ready(project)
    output = {"project_name": project, **value, "capability_bundle_valid": True}
    _atomic_json(STATE_DIRECTORY / f"adoption-{project}.json", output)
    return output


def _private_file(path: Path, *, maximum: int) -> bytes:
    try:
        metadata = os.lstat(path)
        raw = path.read_bytes()
    except OSError:
        raise GateError("private_file_invalid") from None
    if (
        not stat.S_ISREG(metadata.st_mode)
        or stat.S_ISLNK(metadata.st_mode)
        or metadata.st_uid != os.geteuid()
        or stat.S_IMODE(metadata.st_mode) != 0o600
        or metadata.st_nlink != 1
        or not 0 < len(raw) <= maximum
    ):
        raise GateError("private_file_invalid")
    return raw


def capability_tokens(project_name: str) -> tuple[str, ...]:
    path = (
        private_project_directory(project_name)
        / "actor-capability-bundle-v1.json"
    )
    try:
        value = json.loads(_private_file(path, maximum=64 * 1024))
        actors = value["actors"]
        tokens = tuple(item["capability_token"] for item in actors)
    except (KeyError, TypeError, json.JSONDecodeError):
        raise GateError("capability_bundle_invalid") from None
    if (
        set(value) != {
            "schema_version",
            "scenario_id",
            "capability_policy_id",
            "actors",
        }
        or value["schema_version"] != "actor-capability-bundle-v1"
        or not isinstance(actors, list)
        or len(actors) != 15
        or len(set(tokens)) != 15
        or any(
            not isinstance(token, str)
            or re.fullmatch(r"bvs4_[A-Za-z0-9_-]{43}", token) is None
            for token in tokens
        )
    ):
        raise GateError("capability_bundle_invalid")
    return tokens


def actor_request(
    project_name: str,
    *,
    token: str,
    method: str,
    path: str,
    body: Mapping[str, object] | None = None,
) -> tuple[int, dict[str, object]]:
    project = validate_project_name(project_name)
    if (
        re.fullmatch(r"bvs4_[A-Za-z0-9_-]{43}", token) is None
        or method not in {"GET", "POST"}
        or not path.startswith("/v1/actor/")
        or "\n" in path
    ):
        raise GateError("actor_request_invalid")
    private_input = json.dumps(
        {
            "token": token,
            "method": method,
            "path": path,
            "body": None if body is None else dict(body),
        },
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")
    result = _compose(
        project,
        [
            "exec",
            "--no-TTY",
            "bitcoin-gateway",
            "python",
            "-c",
            _ACTOR_HTTP_SCRIPT,
        ],
        timeout=60,
        check=False,
        input_bytes=private_input,
    )
    if result.returncode != 0:
        raise GateError("actor_request_failed")
    value = _json_result(result, "actor_response_invalid")
    if (
        not isinstance(value, dict)
        or not isinstance(value.get("status"), int)
        or not isinstance(value.get("payload"), dict)
        or token in _text(result)
    ):
        raise GateError("actor_response_invalid")
    return int(value["status"]), dict(value["payload"])


def _service_json(project_name: str, command: str) -> dict[str, object]:
    result = _compose(
        project_name,
        [
            "exec",
            "--no-TTY",
            "bitcoin-gateway",
            "python",
            "-m",
            "bitcoin_village.bitcoin_gateway.service",
            command,
        ],
        timeout=300,
        check=False,
    )
    if result.returncode != 0:
        raise GateError(_stderr(result).strip() or "gateway_verify_failed")
    value = _json_result(result, "gateway_verify_invalid")
    if not isinstance(value, dict):
        raise GateError("gateway_verify_invalid")
    return value


def verify(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    adoption = _service_json(project, "verify-actor-adoption")
    checkpoint = _service_json(project, "verify-checkpoint")
    if (
        adoption.get("status") != "verified"
        or adoption.get("actor_count") != 15
        or adoption.get("wallet_count") < 15
        or adoption.get("bootstrap_outpoint_count") != 60
        or adoption.get("actor_sats") != 136_000_000
        or adoption.get("final_height") != 102
        or adoption.get("chain_unchanged") is not True
        or checkpoint.get("final_height") != 102
        or checkpoint.get("total_economic_supply_sats") != 150_000_000
    ):
        raise GateError("phase04_verification_failed")
    gateway = _container_id(project, "bitcoin-gateway")
    core = _container_id(project, "bitcoin-core")
    inspection = _json_result(
        _docker(["inspect", gateway, core]),
        "container_inspect_invalid",
    )
    serialized = json.dumps(inspection, sort_keys=True)
    if (
        "/run/phase-04-private" in serialized
        or "capability_token" in serialized
        or "OPENROUTER_API_KEY" in serialized
    ):
        raise GateError("runtime_secret_boundary_invalid")
    output = {
        "schema_version": "phase04-verification-v1",
        "project_name": project,
        "adoption": adoption,
        "checkpoint": checkpoint,
        "ordinary_runtime_has_no_capability_mount": True,
        "host_ports": False,
        "chain_unchanged": True,
        "mempool_size": 0,
    }
    _atomic_json(STATE_DIRECTORY / f"verify-{project}.json", output)
    return output


def stop(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    _write_compose_environment(project)
    result = _compose(project, ["stop"], timeout=120, check=False)
    if result.returncode != 0:
        raise GateError("compose_stop_failed")
    return {"project_name": project, "stopped": True, "volumes_preserved": True}


def _project_resources(project_name: str) -> dict[str, list[str]]:
    project = validate_project_name(project_name)
    output: dict[str, list[str]] = {}
    for kind, plural in (
        ("container", "containers"),
        ("network", "networks"),
        ("volume", "volumes"),
    ):
        arguments = [kind, "ls"]
        if kind == "container":
            arguments.append("--all")
        arguments.extend(
            [
                "--filter",
                f"label=com.docker.compose.project={project}",
                "--format",
                "{{.Names}}" if kind == "container" else "{{.Name}}",
            ]
        )
        result = _docker(arguments, check=False)
        if result.returncode != 0:
            raise GateError("reset_inspection_failed")
        output[plural] = sorted(
            line for line in _text(result).splitlines() if line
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
        not set(resources.get("networks", ())) <= expected_networks
        or not set(resources.get("volumes", ())) <= expected_volumes
    ):
        raise GateError("reset_target_rejected")
    containers = resources.get("containers", [])
    if containers:
        inspected = _json_result(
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
            "bitcoin-gateway-adoption",
        }
        for record in inspected:
            config = record.get("Config") if isinstance(record, dict) else None
            labels = config.get("Labels") if isinstance(config, dict) else None
            state = record.get("State") if isinstance(record, dict) else None
            if (
                not isinstance(labels, dict)
                or labels.get("com.docker.compose.project") != project_name
                or labels.get("com.docker.compose.service")
                not in allowed_services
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
        inspected = _json_result(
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


def _remove_test_private_directory(project_name: str) -> bool:
    directory = PRIVATE_ROOT / validate_project_name(project_name)
    if not directory.exists():
        return False
    _require_private_directory(directory)
    allowed = {
        "actor-capability-bundle-v1.json",
        ".actor-capability-bundle-v1.json.phase04-new",
    }
    try:
        members = tuple(directory.iterdir())
    except OSError:
        raise GateError("reset_target_rejected") from None
    if any(
        member.name not in allowed
        or member.is_symlink()
        or not member.is_file()
        for member in members
    ):
        raise GateError("reset_target_rejected")
    try:
        for member in members:
            member.unlink()
        directory.rmdir()
    except OSError:
        raise GateError("reset_failed") from None
    return True


def reset(project_name: str, confirmation: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    if project == "bvs-p4-dev" or confirmation != project:
        raise GateError("reset_target_rejected")
    _write_compose_environment(project)
    before = _project_resources(project)
    _verify_reset_resources(project, before)
    result = _compose(
        project,
        ["down", "--volumes", "--remove-orphans"],
        timeout=180,
        check=False,
        adoption_profile=True,
    )
    if result.returncode != 0:
        raise GateError("reset_failed")
    after = _project_resources(project)
    if any(after.values()):
        raise GateError("reset_failed")
    private_removed = _remove_test_private_directory(project)
    value = {
        "project_name": project,
        "reset": True,
        "label_verified": True,
        "removed": before,
        "remaining": after,
        "private_directory_removed": private_removed,
        "secrets_preserved": True,
        "images_preserved": True,
    }
    _atomic_json(STATE_DIRECTORY / f"reset-{project}.json", value)
    return value


def evidence(project_name: str) -> dict[str, object]:
    project = validate_project_name(project_name)
    verified = verify(project)
    source = _read_state("source")
    build = _read_state("build")
    adoption = _read_state(f"adoption-{project}")
    if not source or not build or not adoption:
        raise GateError("evidence_input_missing")
    return {
        "schema_version": "phase04-gate-evidence-v1",
        "project_name": project,
        "source_identity": source,
        "build": {
            "gateway_image_digest": build["gateway_image_digest"],
            "python_version": build["python_version"],
            "architecture": build["architecture"],
            "reproducible": build["reproducible"],
            "network": build["network"],
            "build_a": build["build_a"],
            "build_b": build["build_b"],
        },
        "adoption": adoption,
        "verification": verified,
        "secret_material_disclosed": False,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("doctor")
    source = subparsers.add_parser("record-source")
    source.add_argument("--implementation-base", required=True)
    source.add_argument("--source-tree-oid", required=True)
    source.add_argument("--source-inventory-sha256", required=True)
    build = subparsers.add_parser("build-offline")
    build.add_argument("--source-root", type=Path, required=True)
    for name in ("render", "up", "wait-ready", "verify", "stop", "evidence"):
        command = subparsers.add_parser(name)
        command.add_argument("--project-name", required=True)
    for name in ("bootstrap", "adopt"):
        command = subparsers.add_parser(name)
        command.add_argument("--project-name", required=True)
        command.add_argument("--passphrase-fd", type=int, required=True)
        command.add_argument("--artifact", type=Path, required=True)
    reset_parser = subparsers.add_parser("reset")
    reset_parser.add_argument("--project-name", required=True)
    reset_parser.add_argument("--confirmation", required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        if arguments.command == "doctor":
            value = doctor()
        elif arguments.command == "record-source":
            value = record_source_identity(
                arguments.implementation_base,
                arguments.source_tree_oid,
                arguments.source_inventory_sha256,
            )
        elif arguments.command == "build-offline":
            value = build_offline(arguments.source_root)
        elif arguments.command == "render":
            value = render(arguments.project_name)
        elif arguments.command == "up":
            value = up(arguments.project_name)
        elif arguments.command == "wait-ready":
            value = wait_ready(arguments.project_name)
        elif arguments.command == "bootstrap":
            value = bootstrap(
                arguments.project_name,
                passphrase_fd=arguments.passphrase_fd,
                artifact=arguments.artifact,
            )
        elif arguments.command == "adopt":
            value = adopt(
                arguments.project_name,
                passphrase_fd=arguments.passphrase_fd,
                artifact=arguments.artifact,
            )
        elif arguments.command == "verify":
            value = verify(arguments.project_name)
        elif arguments.command == "stop":
            value = stop(arguments.project_name)
        elif arguments.command == "reset":
            value = reset(arguments.project_name, arguments.confirmation)
        else:
            value = evidence(arguments.project_name)
        sys.stdout.write(
            json.dumps(
                value,
                ensure_ascii=True,
                separators=(",", ":"),
                sort_keys=True,
            )
            + "\n"
        )
        return 0
    except GateError as error:
        sys.stderr.write(error.code + "\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
