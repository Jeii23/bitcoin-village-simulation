from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT / "scripts"))

import phase03_gateway_gate as gate  # noqa: E402


def _docker_name(kind: str) -> str:
    return f"bvs-p3-test-{kind}-{os.getpid():x}"


def test_compose_has_exact_gateway_services_networks_volumes_and_mounts() -> None:
    compose = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
    services = compose["services"]
    assert set(services) == {
        "bitcoin-core-init",
        "bitcoin-core",
        "bitcoin-core-probe",
        "bitcoin-gateway-init",
        "bitcoin-gateway",
        "bitcoin-gateway-adoption",
    }
    assert set(compose["networks"]) == {"bitcoin_rpc", "gateway_api"}
    assert set(compose["volumes"]) == {
        "bitcoin_core_data",
        "bitcoin_gateway_state",
    }
    assert all(network["internal"] is True for network in compose["networks"].values())

    core = services["bitcoin-core"]
    core_init = services["bitcoin-core-init"]
    gateway = services["bitcoin-gateway"]
    adoption = services["bitcoin-gateway-adoption"]
    gateway_init = services["bitcoin-gateway-init"]
    assert set(core["networks"]) == {"bitcoin_rpc"}
    core_health = json.dumps(core["healthcheck"], sort_keys=True)
    assert "getnetworkinfo" in core_health
    assert "getblockchaininfo" in core_health
    assert "getindexinfo txindex" in core_health
    assert "listwallets" not in core_health
    assert "/usr/local/libexec/healthcheck.sh" not in core_health
    assert set(gateway["networks"]) == {"bitcoin_rpc", "gateway_api"}
    assert gateway_init["network_mode"] == "none"
    assert core_init["network_mode"] == "none"
    assert core_init["entrypoint"] == ["/bin/sh", "-eu", "-c"]
    assert (
        core_init["environment"]["BVS_CORE_MOCKTIME_TARGET"]
        == "${BVS_CORE_MOCKTIME_TARGET:-}"
    )
    core_init_command = json.dumps(core_init["command"])
    assert "phase03_mocktime_decrease_forbidden" in core_init_command
    assert ".bvs-mocktime.phase03-new" in core_init_command
    assert all("ports" not in service for service in services.values())
    assert gateway["read_only"] is True
    assert gateway["cap_drop"] == ["ALL"]
    assert gateway["security_opt"] == ["no-new-privileges:true"]
    assert gateway["user"].startswith("${BVS_UID")
    assert any(
        item.startswith("/run/secrets:") and "mode=0700" in item
        for item in gateway["tmpfs"]
    )

    gateway_mounts = json.dumps(gateway["volumes"], sort_keys=True)
    core_mounts = json.dumps(core["volumes"], sort_keys=True)
    assert "bitcoin-gateway.env" in gateway_mounts
    assert "bitcoin-core-rpcauth.conf" not in gateway_mounts
    assert "phase03-provisioning-root.gpg" not in gateway_mounts
    assert "bitcoin-core-rpcauth.conf" in core_mounts
    assert "bitcoin-gateway.env" not in core_mounts
    adoption_mounts = json.dumps(adoption["volumes"], sort_keys=True)
    assert adoption["profiles"] == ["phase4-adoption"]
    assert set(adoption["networks"]) == {"bitcoin_rpc"}
    assert "gateway_api" not in adoption["networks"]
    assert "/run/phase-04-private" in adoption_mounts
    assert "/run/phase-04-private" not in gateway_mounts
    assert "/run/phase-04-private" not in core_mounts


@pytest.mark.phase3_docker
def test_frozen_inputs_reproducible_image_and_rendered_compose_contract() -> None:
    architecture = gate.native_architecture()
    base = gate.verify_python_base()
    wheels = gate.verify_wheels(architecture)
    build = gate._read_state("build")
    assert base["offline_verified"] is True
    assert {item["platform"] for item in base["platforms"]} == {
        "linux/amd64",
        "linux/arm64/v8",
    }
    assert wheels["offline_verified"] is True
    assert build["python_version"] == "3.12.13"
    assert build["reproducible"] is True
    assert build["network"] == "none"
    assert build["build_a"]["manifest_digest"] == build["build_b"]["manifest_digest"]
    assert build["build_a"]["config_digest"] == build["build_b"]["config_digest"]
    assert build["build_a"]["layer_digests"] == build["build_b"]["layer_digests"]

    rendered = gate.render(_docker_name("render"))
    assert rendered["host_ports"] is False
    assert rendered["core_networks"] == ["bitcoin_rpc"]
    assert rendered["gateway_networks"] == ["bitcoin_rpc", "gateway_api"]
    assert rendered["gateway_read_only"] is True

    image = gate._json_output(
        gate._docker(["image", "inspect", gate.gateway_image_tag(architecture)]),
        "gateway_image_inspect_invalid",
    )
    assert isinstance(image, list) and len(image) == 1
    assert image[0]["Config"]["User"] in {"10001", "10001:10001"}
    assert image[0]["Config"]["Labels"]["org.opencontainers.image.version"] == "3.12.13"
    assert not image[0]["Config"].get("ExposedPorts")


@pytest.mark.phase3_docker
def test_liveness_is_core_independent_and_readiness_fails_safely_without_core() -> None:
    architecture = gate.native_architecture()
    image = gate.gateway_image_tag(architecture)
    network = _docker_name("live-net")
    container = _docker_name("live")
    gate._docker(
        [
            "network",
            "create",
            "--internal",
            "--subnet",
            "172.30.31.0/29",
            network,
        ]
    )
    try:
        gate._docker(
            [
                "run",
                "--detach",
                "--name",
                container,
                "--network",
                network,
                "--ip",
                "172.30.31.2",
                "--read-only",
                "--cap-drop",
                "ALL",
                "--security-opt",
                "no-new-privileges",
                "--user",
                f"{os.geteuid()}:{os.getegid()}",
                "--tmpfs",
                (
                    "/var/lib/bitcoin-gateway:rw,noexec,nosuid,nodev,"
                    f"uid={os.geteuid()},gid={os.getegid()},mode=0700"
                ),
                "--tmpfs",
                (
                    "/tmp:rw,noexec,nosuid,nodev,"
                    f"uid={os.geteuid()},gid={os.getegid()},mode=0700"
                ),
                "--tmpfs",
                (
                    "/run/secrets:rw,noexec,nosuid,nodev,"
                    f"uid={os.geteuid()},gid={os.getegid()},mode=0700"
                ),
                "--mount",
                (
                    "type=bind,source="
                    f"{gate.DEFAULT_SECRETS_DIRECTORY / 'bitcoin-gateway.env'},"
                    "target=/run/secrets/bitcoin-gateway.env,readonly"
                ),
                image,
                "serve",
            ]
        )
        live = gate._docker(
            [
                "exec",
                container,
                "python",
                "-c",
                    (
                        "import json,time,urllib.error,urllib.request;"
                        "r=None;"
                        "\nfor _ in range(50):\n"
                        " try:\n"
                        "  r=urllib.request.urlopen("
                        "'http://172.30.31.2:8080/v1/health/live',timeout=1);break\n"
                        " except urllib.error.URLError: time.sleep(.1)\n"
                        "assert r is not None;"
                        "v=json.load(r);"
                        "assert r.status==200 and v['code']=='live'"
                    ),
            ],
            check=False,
        )
        assert live.returncode == 0
        ready = gate._docker(
            [
                "exec",
                container,
                "python",
                "-c",
                (
                    "import urllib.error,urllib.request;"
                    "u='http://172.30.31.2:8080/v1/health/ready';"
                    "e=None;"
                    "\ntry: urllib.request.urlopen(u,timeout=5)\n"
                    "except urllib.error.HTTPError as x: e=x\n"
                    "assert e is not None and e.code==503;"
                    "b=e.read();"
                    "assert b'core_unavailable' in b and b'bitcoin-core' not in b"
                ),
            ],
            check=False,
        )
        assert ready.returncode == 0
    finally:
        gate._docker(["rm", "--force", container], check=False)
        gate._docker(["network", "rm", network], check=False)


@pytest.mark.phase3_docker
def test_disposable_reset_is_exact_and_preserves_unrelated_state() -> None:
    nonce = os.urandom(3).hex()
    project = f"bvs-p3-test-reset-{nonce}"
    sentinel_volume = f"bvs-p3-unrelated-volume-{nonce}"
    sentinel_network = f"bvs-p3-unrelated-network-{nonce}"
    image = gate.gateway_image_tag(gate.native_architecture())
    image_before = gate._docker(
        ["image", "inspect", "--format", "{{.Id}}", image]
    ).stdout
    secret_before = {
        path.name: (
            path.stat().st_mode & 0o777,
            path.stat().st_size,
            path.stat().st_ino,
            path.stat().st_mtime_ns,
        )
        for path in gate.DEFAULT_SECRETS_DIRECTORY.iterdir()
        if path.is_file()
    }
    gate._docker(["volume", "create", sentinel_volume])
    gate._docker(["network", "create", "--internal", sentinel_network])
    try:
        gate.up(project)
        gate.wait_ready(project)
        with pytest.raises(gate.GateError, match="reset_target_rejected"):
            gate.reset(project, project, development=False)
        gate.stop(project)
        reset = gate.reset(project, project, development=False)
        assert reset["secrets_untouched"] is True
        assert not any(gate._resources(project).values())
        assert gate._docker(
            ["volume", "inspect", sentinel_volume],
            check=False,
        ).returncode == 0
        assert gate._docker(
            ["network", "inspect", sentinel_network],
            check=False,
        ).returncode == 0
        assert (
            gate._docker(["image", "inspect", "--format", "{{.Id}}", image]).stdout
            == image_before
        )
        secret_after = {
            path.name: (
                path.stat().st_mode & 0o777,
                path.stat().st_size,
                path.stat().st_ino,
                path.stat().st_mtime_ns,
            )
            for path in gate.DEFAULT_SECRETS_DIRECTORY.iterdir()
            if path.is_file()
        }
        assert secret_after == secret_before
    finally:
        if gate._resources(project)["containers"]:
            for container_name in gate._resources(project)["containers"]:
                gate._docker(["stop", container_name], check=False)
        gate.reset(project, project, development=False)
        gate._docker(["network", "rm", sentinel_network], check=False)
        gate._docker(["volume", "rm", sentinel_volume], check=False)
