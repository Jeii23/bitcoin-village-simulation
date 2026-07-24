from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path

import pytest
from pydantic import SecretStr

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import phase02_core_gate as gate  # noqa: E402
from bitcoin_village.security import (  # noqa: E402
    SecretRegistry,
    SecretScanner,
    load_bitcoin_gateway_credentials,
)


def _security_project() -> str:
    return f"bvs-p2-test-sec{os.getpid():x}"


def _cleanup(project: str) -> None:
    gate._compose(
        project,
        ["down", "--volumes", "--remove-orphans"],
        timeout=120,
        check=False,
        profile=True,
    )


def test_compose_grants_each_service_only_its_required_secret_surface() -> None:
    import yaml

    compose = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
    init_volumes = compose["services"]["bitcoin-core-init"]["volumes"]
    core_volumes = compose["services"]["bitcoin-core"]["volumes"]
    probe_volumes = compose["services"]["bitcoin-core-probe"]["volumes"]
    gateway_volumes = compose["services"]["bitcoin-gateway"]["volumes"]
    gateway_init_volumes = compose["services"]["bitcoin-gateway-init"]["volumes"]
    assert all("secrets" not in json.dumps(volume) for volume in init_volumes)
    assert any("bitcoin-core-rpcauth.conf" in json.dumps(volume) for volume in core_volumes)
    assert all("bitcoin-gateway.env" not in json.dumps(volume) for volume in core_volumes)
    assert any("bitcoin-gateway.env" in json.dumps(volume) for volume in probe_volumes)
    assert all("bitcoin-core-rpcauth.conf" not in json.dumps(volume) for volume in probe_volumes)
    assert any("bitcoin-gateway.env" in json.dumps(volume) for volume in gateway_volumes)
    assert all(
        "phase03-provisioning-root.gpg" not in json.dumps(volume)
        for volume in gateway_volumes
    )
    assert all("secrets" not in json.dumps(volume) for volume in gateway_init_volumes)


@pytest.mark.phase2_docker
def test_generated_secrets_are_absent_from_all_docker_and_evidence_surfaces() -> None:
    project = _security_project()
    _cleanup(project)
    gate.up(project)
    try:
        gate.wait_healthy(project)
        gate.verify(project)
        credential_model = load_bitcoin_gateway_credentials(
            ROOT / "secrets/bitcoin-gateway.env"
        )
        username = credential_model.BITCOIN_CORE_RPC_USER.get_secret_value()
        password = credential_model.BITCOIN_CORE_RPC_PASSWORD.get_secret_value()
        rpcauth = (ROOT / "secrets/bitcoin-core-rpcauth.conf").read_text(
            encoding="ascii"
        ).strip()
        cookie = gate._compose(
            project,
            [
                "exec",
                "--no-TTY",
                "bitcoin-core",
                "/bin/sh",
                "-c",
                "cat /var/lib/bitcoin/regtest/.cookie",
            ],
        ).stdout.strip()
        assert cookie

        identifier = gate._container_id(project)
        surfaces = [
            gate._docker(["history", "--no-trunc", gate.image_tag(gate.native_architecture())]).stdout,
            gate._docker(["image", "inspect", gate.image_tag(gate.native_architecture())]).stdout,
            gate._docker(["inspect", identifier]).stdout,
            gate._docker(["logs", identifier]).stdout,
            gate._compose(project, ["config", "--format", "json"], profile=True).stdout,
            json.dumps(gate._read_state("build"), sort_keys=True),
            json.dumps(gate._read_state(f"verify-{project}"), sort_keys=True),
        ]
        registry = SecretRegistry(b"phase02-security-test-key-material")
        for label, value in (
            ("rpc_username", username),
            ("rpc_password", password),
            ("rpcauth_line", rpcauth),
            ("cookie", cookie),
        ):
            registry.register(label, SecretStr(value))
        scanner = SecretScanner()
        for surface in surfaces:
            credential_surface = surface.replace(
                "bitcoin_village.bitcoin_gateway",
                "bitcoin_village.gateway_module",
            ).replace("bitcoin_gateway_state", "gateway_state_volume")
            assert username not in credential_surface
            assert password not in credential_surface
            assert rpcauth not in credential_surface
            assert cookie not in credential_surface
            scanner.require_clean(credential_surface, registry)

        for archive in (
            ROOT / ".tools/phase-02/build-a.oci.tar",
            ROOT / ".tools/phase-02/build-b.oci.tar",
        ):
            raw = archive.read_bytes()
            for secret in (username, password, rpcauth, cookie):
                assert secret.encode() not in raw
        gate._atomic_json(
            gate.STATE_DIRECTORY / "security-test.json",
            {
                "credential_values_absent": True,
                "docker_surfaces_scanned": len(surfaces),
                "evidence_surfaces_clean": True,
                "git_secret_absence_required": True,
                "image_archives_scanned": 2,
                "pytest_capture_clean": True,
            },
        )
    finally:
        gate.stop(project) if gate._compose(project, ["ps", "--quiet", "bitcoin-core"], check=False).stdout.strip() else None
        gate.reset(project, project, development=False)


def test_local_credential_files_are_owner_only_single_link_and_ignored() -> None:
    directory = ROOT / "secrets"
    assert stat.S_IMODE(directory.stat().st_mode) == 0o700
    for filename in ("bitcoin-gateway.env", "bitcoin-core-rpcauth.conf"):
        path = directory / filename
        metadata = path.stat(follow_symlinks=False)
        assert metadata.st_uid == os.geteuid()
        assert stat.S_IMODE(metadata.st_mode) == 0o600
        assert metadata.st_nlink == 1
        ignored = gate._git(["check-ignore", "--quiet", str(path.relative_to(ROOT))])
        assert ignored == ""


@pytest.mark.phase2_docker
@pytest.mark.parametrize(
    ("uid", "gid", "expected"),
    [
        ("", "1000", "bvs_uid_invalid"),
        ("0", "1000", "bvs_uid_invalid"),
        ("-1", "1000", "bvs_uid_invalid"),
        ("1.5", "1000", "bvs_uid_invalid"),
        ("2147483648", "1000", "bvs_uid_unsupported"),
        ("1000", "", "bvs_gid_invalid"),
        ("1000", "0", "bvs_gid_invalid"),
        ("1000", "gid", "bvs_gid_invalid"),
        ("1000", "2147483648", "bvs_gid_unsupported"),
    ],
)
def test_initializer_rejects_invalid_uid_gid_before_touching_a_volume(
    uid: str, gid: str, expected: str
) -> None:
    result = gate._docker(
        [
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--user",
            "0:0",
            "--env",
            f"BVS_UID={uid}",
            "--env",
            f"BVS_GID={gid}",
            "--entrypoint",
            "/usr/local/libexec/init-data-dir.sh",
            gate.image_tag(gate.native_architecture()),
        ],
        check=False,
    )
    assert result.returncode != 0
    assert result.stderr.strip() == expected


@pytest.mark.phase2_docker
def test_only_initializer_may_run_as_root() -> None:
    image = gate.image_tag(gate.native_architecture())
    result = gate._docker(
        [
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--user",
            "0:0",
            "--env",
            "BVS_UID=1000",
            "--env",
            "BVS_GID=1000",
            image,
        ],
        check=False,
    )
    assert result.returncode != 0
    assert result.stderr.strip() == "root_runtime_forbidden"


@pytest.mark.phase2_docker
def test_final_image_contains_no_acquisition_or_secret_tooling() -> None:
    image = gate.image_tag(gate.native_architecture())
    command = (
        "test ! -e /run/secrets/bitcoin-core-rpcauth.conf && "
        "test ! -e /docker && test ! -e /SHA256SUMS && "
        "! command -v gpg >/dev/null 2>&1 && ! command -v curl >/dev/null 2>&1 && "
        "! command -v wget >/dev/null 2>&1 && ! command -v python3 >/dev/null 2>&1"
    )
    result = gate._docker(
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
            "--entrypoint",
            "/bin/sh",
            image,
            "-c",
            command,
        ],
        check=False,
    )
    assert result.returncode == 0
