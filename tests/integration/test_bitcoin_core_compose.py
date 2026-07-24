from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import phase02_core_gate as gate  # noqa: E402


def _project_name() -> str:
    return f"bvs-p2-test-{os.getpid():x}"


def _force_cleanup(project: str) -> None:
    gate._compose(
        project,
        ["down", "--volumes", "--remove-orphans"],
        timeout=120,
        check=False,
        profile=True,
    )


@pytest.mark.phase2_docker
def test_verified_core_lifecycle_mocktime_authentication_and_exact_reset() -> None:
    project = _project_name()
    sentinel = f"bvs-p2-sentinel-{os.getpid():x}"
    _force_cleanup(project)
    gate._docker(
        [
            "volume",
            "create",
            "--label",
            "org.bitcoin-village.test=phase02-sentinel",
            sentinel,
        ]
    )
    try:
        gate.up(project)
        gate.wait_healthy(project)
        assert not gate._compose(
            project,
            ["ps", "--quiet", "bitcoin-gateway"],
            check=False,
            profile=True,
        ).stdout.strip()
        first = gate.verify(project)
        assert first["chain"] == "regtest"
        assert first["height"] == 0
        assert first["wallet_count"] == 0
        assert first["mempool_size"] == 0
        assert first["weight_limit"] == 4_000_000
        assert first["positive_auth"] == "probe_positive_ok"
        assert first["wrong_password"] == "probe_negative_rejected"
        assert first["unauthenticated"] == "probe_negative_rejected"
        assert first["wrong_source"] == "wrong_source_rejected"
        assert first["runtime_user"] == f"{os.geteuid()}:{os.getegid()}"
        assert first["read_only_root"] is True
        assert first["port_bindings"] == {}
        assert first["network_internal"] is True

        later = 1_767_229_200
        changed = gate.set_mocktime(project, later)
        assert changed["template_curtime"] == later
        with pytest.raises(gate.GateError, match="mocktime_rejected"):
            gate.set_mocktime(project, later - 1)
        unchanged = gate._rpc(project, "getblocktemplate", '{"rules":["segwit"]}')
        assert unchanged["curtime"] == later

        stopped = gate.stop(project)
        assert stopped["exit_code"] == 0
        assert stopped["volume_preserved"] is True

        gate.up(project)
        gate.wait_healthy(project)
        restarted = gate._rpc(project, "getblocktemplate", '{"rules":["segwit"]}')
        restarted_chain = gate._rpc(project, "getblockchaininfo")
        assert restarted["curtime"] == later
        assert restarted_chain["blocks"] == 0
        assert restarted_chain["bestblockhash"] == gate.REGTEST_GENESIS
        gate.stop(project)

        reset = gate.reset(project, project, development=False)
        assert all(not values for values in reset["remaining"].values())
        sentinel_inspect = gate._docker(["volume", "inspect", sentinel], check=False)
        assert sentinel_inspect.returncode == 0
        development_volume = gate._docker(
            ["volume", "inspect", "bvs-p2-dev_bitcoin_core_data"],
            check=False,
        )
        development_preserved = development_volume.returncode == 0
        if development_volume.returncode == 0:
            assert "bvs-p2-dev_bitcoin_core_data" in development_volume.stdout
        gate._atomic_json(
            gate.STATE_DIRECTORY / "lifecycle-test.json",
            {
                "authenticated_shutdown_exit": 0,
                "development_volume_preserved": development_preserved,
                "disposable_project": project,
                "disposable_reset": reset,
                "restart_chain_height": restarted_chain["blocks"],
                "restart_mocktime": restarted["curtime"],
                "unrelated_sentinel_preserved": True,
            },
        )
    finally:
        _force_cleanup(project)
        gate._docker(["volume", "rm", sentinel], check=False)


@pytest.mark.phase2_docker
def test_two_no_cache_oci_builds_have_identical_approved_content() -> None:
    state_path = ROOT / ".tools/phase-02/state/build.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["reproducible"] is True
    assert state["provenance"] is False
    assert state["sbom"] is False
    assert state["source_date_epoch"] == 1_767_225_600
    assert state["build_a"]["manifest_digest"] == state["build_b"]["manifest_digest"]
    assert state["build_a"]["config_digest"] == state["build_b"]["config_digest"]
    assert state["build_a"]["layer_digests"] == state["build_b"]["layer_digests"]
    assert state["base_image"]["index_digest"] == gate.BASE_INDEX_DIGEST
    assert state["base_image"]["platform_digest"] == gate.BASE_PLATFORM_DIGESTS["amd64"]


@pytest.mark.phase2_docker
def test_core_30_help_has_no_upnp_and_image_has_exact_binaries() -> None:
    tag = gate.image_tag(gate.native_architecture())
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
        "--env",
        "HOME=/tmp",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,nodev,uid=10001,gid=10001,mode=0700",
        "--entrypoint",
    ]
    help_text = gate._docker([*common, "bitcoind", tag, "-help"]).stdout
    assert "-upnp" not in help_text
    assert "-natpmp" in help_text
    bitcoind = gate._docker([*common, "bitcoind", tag, "--version"]).stdout.splitlines()[0]
    cli = gate._docker([*common, "bitcoin-cli", tag, "--version"]).stdout.splitlines()[0]
    assert bitcoind == "Bitcoin Core daemon version v30.3.0 bitcoind"
    assert cli == "Bitcoin Core RPC client version v30.3.0"
