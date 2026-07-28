from __future__ import annotations

import hashlib
import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import phase02_core_gate as gate  # noqa: E402


@pytest.mark.parametrize("value", ["1", "1000", "2147483647", 1000])
def test_numeric_runtime_identity_accepts_supported_positive_decimal(value: object) -> None:
    assert gate.validate_numeric_identity(value, "bvs_uid") == int(value)


@pytest.mark.parametrize(
    ("value", "code"),
    [
        ("", "bvs_uid_invalid"),
        ("0", "bvs_uid_invalid"),
        (0, "bvs_uid_invalid"),
        ("-1", "bvs_uid_invalid"),
        ("+1", "bvs_uid_invalid"),
        ("1.0", "bvs_uid_invalid"),
        (" 1", "bvs_uid_invalid"),
        ("0x10", "bvs_uid_invalid"),
        ("2147483648", "bvs_uid_unsupported"),
        ("99999999999", "bvs_uid_unsupported"),
    ],
)
def test_numeric_runtime_identity_rejects_invalid_or_unsupported_values(
    value: object, code: str
) -> None:
    with pytest.raises(gate.GateError, match=code):
        gate.validate_numeric_identity(value, "bvs_uid")


def test_project_names_are_closed() -> None:
    assert gate.validate_project_name("bvs-p2-dev") == "bvs-p2-dev"
    assert gate.validate_project_name("bvs-p2-test-a1b2c3") == "bvs-p2-test-a1b2c3"
    for value in ("", "bvs-p2-test-", "bvs-p2-prod", "../bvs-p2-test-a", "BVS-p2-test-a"):
        with pytest.raises(gate.GateError, match="project_name_forbidden"):
            gate.validate_project_name(value)


def test_tracked_compose_preserves_phase2_and_adds_reviewed_gateway_surfaces() -> None:
    rendered = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
    assert set(rendered["services"]) == {
        "bitcoin-core-init",
        "bitcoin-core",
        "bitcoin-core-probe",
        "bitcoin-gateway-init",
        "bitcoin-gateway",
        "bitcoin-gateway-adoption",
    }
    assert set(rendered["networks"]) == {"bitcoin_rpc", "gateway_api"}
    assert set(rendered["volumes"]) == {
        "bitcoin_core_data",
        "bitcoin_gateway_state",
    }
    core = rendered["services"]["bitcoin-core"]
    probe = rendered["services"]["bitcoin-core-probe"]
    initializer = rendered["services"]["bitcoin-core-init"]
    assert "ports" not in core
    assert core["read_only"] is True
    assert core["cap_drop"] == ["ALL"]
    health = json.dumps(core["healthcheck"], sort_keys=True)
    assert "getblockchaininfo" in health
    assert "getindexinfo txindex" in health
    assert "listwallets" not in health
    assert probe["profiles"] == ["phase2-test"]
    assert initializer["network_mode"] == "none"
    assert initializer["user"] == "0:0"
    assert "simulator" not in rendered["services"]
    gateway = rendered["services"]["bitcoin-gateway"]
    adoption = rendered["services"]["bitcoin-gateway-adoption"]
    assert "ports" not in gateway
    assert gateway["read_only"] is True
    assert gateway["cap_drop"] == ["ALL"]
    assert set(gateway["networks"]) == {"bitcoin_rpc", "gateway_api"}
    assert adoption["profiles"] == ["phase4-adoption"]
    assert "ports" not in adoption
    assert set(adoption["networks"]) == {"bitcoin_rpc"}
    assert "gateway_api" not in adoption["networks"]


def test_phase2_compose_environment_satisfies_all_phase3_interpolations(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    phase_directory = tmp_path / "phase-02"
    compose_environment = phase_directory / "compose.env"
    secrets_directory = tmp_path / "secrets"
    monkeypatch.setattr(gate, "PHASE_DIRECTORY", phase_directory)
    monkeypatch.setattr(gate, "COMPOSE_ENV", compose_environment)
    monkeypatch.setattr(gate, "SECRETS_DIRECTORY", secrets_directory)

    gate._write_compose_environment("amd64")

    assignments = dict(
        line.split("=", 1)
        for line in compose_environment.read_text(encoding="ascii").splitlines()
    )
    assert set(assignments) == {
        "BVS_UID",
        "BVS_GID",
        "BVS_ARCH",
        "BVS_IMAGE",
        "BVS_SECRETS_DIRECTORY",
        "BVS_GATEWAY_IMAGE",
        "BVS_IMPLEMENTATION_BASE_COMMIT",
        "BVS_SOURCE_TREE_OID",
        "BVS_SOURCE_INVENTORY_SHA256",
        "BVS_GATEWAY_IMAGE_DIGEST",
        "BVS_PYTHON_BASE_IDENTITY_B64",
        "BVS_COMPOSE_SHA256",
        "BVS_BITCOIN_CONFIG_SHA256",
        "BVS_PHASE2_EVIDENCE_SHA256",
        "BVS_GATEWAY_REQUIREMENTS_SHA256",
    }
    assert assignments["BVS_PHASE2_EVIDENCE_SHA256"] == "sha256:" + "0" * 64


def test_bitcoin_configuration_is_exact_and_has_no_policy_override() -> None:
    values = gate.validate_bitcoin_config()
    assert values["global.regtest"] == "1"
    assert values["global.networkactive"] == "0"
    assert values["regtest.rpcbind"] == "0.0.0.0:18443"
    text = (ROOT / "docker/bitcoin-core/bitcoin.conf").read_text(encoding="ascii")
    for forbidden in gate._FORBIDDEN_POLICY_KEYS:
        assert f"{forbidden}=" not in text
    assert "rpcuser=" not in text
    assert "rpcpassword=" not in text
    assert "rpcauth=" not in text


def test_bitcoin_configuration_rejects_policy_and_public_allowlist(
    tmp_path: Path,
) -> None:
    original = (ROOT / "docker/bitcoin-core/bitcoin.conf").read_text(encoding="ascii")
    policy = tmp_path / "policy.conf"
    policy.write_text(original + "maxmempool=10\n", encoding="ascii")
    with pytest.raises(gate.GateError, match="bitcoin_policy_override_forbidden"):
        gate.validate_bitcoin_config(policy)
    public = tmp_path / "public.conf"
    public.write_text(original.replace("172.30.30.4/32", "0.0.0.0/0"), encoding="ascii")
    with pytest.raises(gate.GateError, match="bitcoin_rpc_allowlist_invalid"):
        gate.validate_bitcoin_config(public)


def _oci_archive(path: Path, *, layer_seed: str = "layer") -> dict[str, object]:
    config_raw = json.dumps({"created": 1767225600}, sort_keys=True).encode()
    config_digest = f"sha256:{hashlib.sha256(config_raw).hexdigest()}"
    layer_raw = layer_seed.encode()
    layer_digest = f"sha256:{hashlib.sha256(layer_raw).hexdigest()}"
    manifest_raw = json.dumps(
        {
            "schemaVersion": 2,
            "config": {"digest": config_digest, "size": len(config_raw)},
            "layers": [{"digest": layer_digest, "size": len(layer_raw)}],
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    manifest_digest = f"sha256:{hashlib.sha256(manifest_raw).hexdigest()}"
    index_raw = json.dumps(
        {"schemaVersion": 2, "manifests": [{"digest": manifest_digest}]},
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    with tarfile.open(path, "w") as archive:
        for name, payload in (
            ("index.json", index_raw),
            (f"blobs/sha256/{manifest_digest[7:]}", manifest_raw),
            (f"blobs/sha256/{config_digest[7:]}", config_raw),
            (f"blobs/sha256/{layer_digest[7:]}", layer_raw),
        ):
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            archive.addfile(info, io.BytesIO(payload))
    return {
        "manifest_digest": manifest_digest,
        "config_digest": config_digest,
        "layer_digests": [layer_digest],
    }


def test_oci_identity_reads_manifest_config_and_ordered_layers(tmp_path: Path) -> None:
    archive = tmp_path / "image.oci.tar"
    expected = _oci_archive(archive)
    observed = gate._oci_identity(archive)
    for field in ("manifest_digest", "config_digest", "layer_digests"):
        assert observed[field] == expected[field]


def test_reproducibility_comparison_rejects_any_content_difference() -> None:
    baseline = {
        "manifest_digest": "sha256:" + "1" * 64,
        "config_digest": "sha256:" + "2" * 64,
        "layer_digests": ["sha256:" + "3" * 64],
    }
    gate.compare_build_identities(baseline, dict(baseline))
    for field, changed in (
        ("manifest_digest", "sha256:" + "4" * 64),
        ("config_digest", "sha256:" + "5" * 64),
        ("layer_digests", ["sha256:" + "6" * 64]),
    ):
        candidate = dict(baseline)
        candidate[field] = changed
        with pytest.raises(gate.GateError, match="reproducible_build_mismatch"):
            gate.compare_build_identities(baseline, candidate)


def test_doctor_fails_closed_when_daemon_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(gate.os, "geteuid", lambda: 1000)
    monkeypatch.setattr(gate.os, "getegid", lambda: 1000)
    monkeypatch.setattr(gate, "native_architecture", lambda: "amd64")

    def docker(arguments: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        assert arguments[:2] == ["version", "--format"]
        return subprocess.CompletedProcess(arguments, 1, "", "denied")

    monkeypatch.setattr(gate, "_docker", docker)
    with pytest.raises(gate.GateError, match="docker_daemon_unavailable"):
        gate.doctor()


def test_dockerfile_is_offline_pinned_nonroot_and_has_no_port_declaration() -> None:
    text = (ROOT / "docker/bitcoin-core/Dockerfile").read_text(encoding="utf-8")
    assert text.splitlines()[0] == "FROM bvs-pinned-debian-base"
    assert gate.BASE_REFERENCE not in [
        line.removeprefix("FROM ") for line in text.splitlines() if line.startswith("FROM ")
    ]
    assert "USER 10001:10001" in text
    assert "ARG SOURCE_DATE_EPOCH=1767225600" in text
    assert "! getent hosts registry-1.docker.io" in text
    assert "EXPOSE" not in text
    for forbidden in ("apt ", "apt-get", "curl ", "wget ", "ADD http", "git clone"):
        assert forbidden not in text


def test_offline_build_command_uses_only_verified_local_oci_context(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = tmp_path / "base"
    monkeypatch.setattr(gate, "BASE_CACHE", cache)
    base = {
        "reference": gate.BASE_REFERENCE,
        "index_digest": gate.BASE_INDEX_DIGEST,
        "platform_digest": gate.BASE_PLATFORM_DIGESTS["amd64"],
        "config_digest": "sha256:" + "a" * 64,
        "layer_digests": ["sha256:" + "b" * 64],
        "offline_verified": True,
    }
    destination = tmp_path / "result.oci.tar"

    command = gate._build_command("amd64", destination, "phase2:test", base)

    assert "pull" not in command
    assert "imagetools" not in command
    assert gate.BASE_REFERENCE not in command
    context = command[command.index("--build-context") + 1]
    assert context.startswith(
        f"bvs-pinned-debian-base=oci-layout://{cache.resolve()}/amd64/oci@sha256:"
    )
    assert command[command.index("--network") + 1] == "none"


@pytest.mark.parametrize(
    "mutation",
    [
        ["buildx", "imagetools", "inspect"],
        ["buildx", "build", "--pull"],
        [
            "buildx",
            "build",
            "--network",
            "none",
            "--build-context",
            "bvs-pinned-debian-base=docker-image://debian:latest",
        ],
        [
            "buildx",
            "build",
            "--network",
            "none",
            "--build-context",
            "bvs-pinned-debian-base=https://example.invalid/context",
        ],
    ],
)
def test_offline_build_command_rejects_remote_or_mutable_sources(
    tmp_path: Path, mutation: list[str]
) -> None:
    with pytest.raises(gate.GateError):
        gate.validate_offline_build_command(
            mutation,
            "amd64",
            tmp_path,
            gate.BASE_PLATFORM_DIGESTS["amd64"],
        )


def test_cli_separates_online_base_acquisition_from_offline_verification_and_build() -> None:
    parser = gate.build_parser()
    for operation in ("acquire-base", "verify-base-offline", "build-offline"):
        parsed = parser.parse_args([operation, "--architecture", "amd64"])
        assert parsed.operation == operation
    with pytest.raises(SystemExit):
        parser.parse_args(["build", "--architecture", "amd64"])
