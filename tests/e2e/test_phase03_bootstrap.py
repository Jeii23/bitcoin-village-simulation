from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT / "scripts"))

import phase03_gateway_gate as gate  # noqa: E402
import phase03_provisioning_secret as provisioning  # noqa: E402
from bitcoin_village.bitcoin_gateway.schemas import (  # noqa: E402
    BootstrapManifestEnvelopeV1,
)
from bitcoin_village.bitcoin_gateway.keys import deterministic_wallet_name  # noqa: E402


PHASE4_HANDOFF_FIXTURE = r"""
import base64
import hashlib
import http.client
import json
import sys
from decimal import Decimal
from urllib.parse import quote

from bitcoin_village.bitcoin_gateway.keys import (
    compressed_testnet_wif,
    derive_private_scalar,
    domain_roots,
    wallet_passphrase,
)
from bitcoin_village.bitcoin_gateway.core_rpc import btc_to_sats, wallet_endpoint
from bitcoin_village.bitcoin_gateway.state import BootstrapStateStore
from bitcoin_village.security import load_bitcoin_gateway_credentials

allowed = {
    "createwallet",
    "deriveaddresses",
    "getaddressinfo",
    "getblockchaininfo",
    "getdescriptorinfo",
    "getmempoolinfo",
    "getwalletinfo",
    "importdescriptors",
    "listunspent",
    "rescanblockchain",
    "walletlock",
    "walletpassphrase",
}
credentials = load_bitcoin_gateway_credentials(
    __import__("pathlib").Path("/run/secrets/bitcoin-gateway.env")
)
token = base64.b64encode(
    (
        credentials.BITCOIN_CORE_RPC_USER.get_secret_value()
        + ":"
        + credentials.BITCOIN_CORE_RPC_PASSWORD.get_secret_value()
    ).encode()
).decode()
counter = 0

def rpc(method, params, wallet=None):
    global counter
    assert method in allowed
    counter += 1
    request_id = "handoff-" + str(counter)
    body = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params,
        },
        separators=(",", ":"),
    ).encode()
    path = "/" if wallet is None else "/wallet/" + quote(wallet, safe="")
    connection = http.client.HTTPConnection("bitcoin-core", 18443, timeout=60)
    try:
        connection.request(
            "POST",
            path,
            body=body,
            headers={
                "Authorization": "Basic " + token,
                "Content-Type": "application/json",
                "Connection": "close",
            },
        )
        response = connection.getresponse()
        raw = response.read(8 * 1024 * 1024)
    finally:
        connection.close()
    value = json.loads(raw, parse_float=Decimal)
    if response.status != 200 or value.get("error") is not None:
        error = value.get("error")
        code = error.get("code") if isinstance(error, dict) else "invalid"
        if not isinstance(code, int):
            code = "invalid"
        raise RuntimeError("handoff_rpc_rejected_" + method + "_" + str(code))
    return value["result"]

root = bytearray(sys.stdin.buffer.read(33))
if len(root) != 32 or sys.stdin.buffer.read(1):
    raise RuntimeError("handoff_root_invalid")
store = BootstrapStateStore(__import__("pathlib").Path("/var/lib/bitcoin-gateway"))
manifest = store.read_manifest().manifest
actors = tuple(sorted({output.actor_identifier for output in manifest.actor_outputs}))
_technical, _government, actor_roots, _ordering = domain_roots(
    bytes(root),
    manifest.scenario_id,
    actors,
)
before_chain = rpc("getblockchaininfo", [])
before_mempool = rpc("getmempoolinfo", [])
wallets = {}
try:
    for actor in actors:
        actor_root = actor_roots[actor]
        wallet_name = "handoff_" + hashlib.sha256(
            (manifest.scenario_id + "\0" + actor).encode()
        ).hexdigest()[:24]
        passphrase = wallet_passphrase(actor_root, wallet_name)
        rpc(
            "createwallet",
            {
                "wallet_name": wallet_name,
                "disable_private_keys": False,
                "blank": True,
                "passphrase": passphrase,
                "avoid_reuse": False,
                "descriptors": True,
                "load_on_startup": False,
                "external_signer": False,
            },
        )
        rpc("walletpassphrase", [passphrase, 30], wallet_name)
        requests = []
        for split in ("split_40", "split_30", "split_20", "split_10"):
            scalar = derive_private_scalar(actor_root, split)
            wif = compressed_testnet_wif(scalar)
            info = rpc("getdescriptorinfo", ["wpkh(" + wif + ")"])
            requests.append(
                {
                    "desc": "wpkh(" + wif + ")#" + info["checksum"],
                    "timestamp": 0,
                    "active": False,
                    "internal": False,
                }
            )
            del scalar, wif, info
        try:
            imported = rpc("importdescriptors", [requests], wallet_name)
            if len(imported) != 4 or any(
                item.get("success") is not True for item in imported
            ):
                raise RuntimeError("handoff_import_rejected")
            rpc("rescanblockchain", [0, 102], wallet_name)
        finally:
            rpc("walletlock", [], wallet_name)
        observed = {
            (item["txid"], item["vout"], btc_to_sats(item["amount"]))
            for item in rpc("listunspent", [1, 9999999, []], wallet_name)
        }
        expected = {
            (manifest.distribution.txid, output.physical_vout, output.value_sats)
            for output in manifest.actor_outputs
            if output.actor_identifier == actor
        }
        if observed != expected or len(observed) != 4:
            raise RuntimeError("handoff_outpoint_mismatch")
        info = rpc("getwalletinfo", [], wallet_name)
        if info.get("unlocked_until", 0) != 0 or info.get("descriptors") is not True:
            raise RuntimeError("handoff_wallet_state_invalid")
        wallets[actor] = wallet_name

    first_actor, second_actor = actors[:2]
    first_address = next(
        output.address
        for output in manifest.actor_outputs
        if output.actor_identifier == first_actor
    )
    if rpc("getaddressinfo", [first_address], wallets[second_actor]).get("ismine") is True:
        raise RuntimeError("handoff_nonmatching_visibility")
    for identity in ("technical_mining_v1", "government_treasury_v1"):
        admin = wallet_endpoint(manifest.scenario_id, identity).internal_name
        if rpc("getaddressinfo", [first_address], admin).get("ismine") is True:
            raise RuntimeError("handoff_administrative_visibility")

    after_chain = rpc("getblockchaininfo", [])
    after_mempool = rpc("getmempoolinfo", [])
    if (
        before_chain["blocks"] != 102
        or after_chain["blocks"] != before_chain["blocks"]
        or after_chain["bestblockhash"] != before_chain["bestblockhash"]
        or before_mempool["size"] != 0
        or after_mempool["size"] != 0
    ):
        raise RuntimeError("handoff_chain_mutation")
    print(
        json.dumps(
            {
                "actor_wallets": len(wallets),
                "matching_outpoints": 4 * len(wallets),
                "administrative_denial": True,
                "nonmatching_denial": True,
                "chain_unchanged": True,
                "mempool_unchanged": True,
                "final_height": after_chain["blocks"],
            },
            sort_keys=True,
        )
    )
finally:
    for position in range(len(root)):
        root[position] = 0
    root.clear()
"""

RECOVERY_STAGE_FIXTURE = r"""
import json
import sys
from pathlib import Path

from bitcoin_village.bitcoin_gateway.auth import mint_bootstrap_authority
from bitcoin_village.bitcoin_gateway.bootstrap import (
    _broadcast_or_recover,
    _mature_coinbase,
    _transition,
    construct_distribution_transaction,
    derive_provisioning_material,
    ensure_admin_wallets,
    mine_maturity_sequence,
    verify_phase2_baseline,
)
from bitcoin_village.bitcoin_gateway.config import bootstrap_id, load_bootstrap_config
from bitcoin_village.bitcoin_gateway.core_rpc import CoreRpcClient, wallet_endpoint
from bitcoin_village.bitcoin_gateway.schemas import BootstrapStateV1
from bitcoin_village.bitcoin_gateway.state import BootstrapStateStore

mode = sys.argv[1]
assert mode in {
    "partial-admin",
    "prepared",
    "mempool",
    "confirmed",
    "conflict",
    "wrong-time",
}
root = bytearray(sys.stdin.buffer.read(33))
if len(root) != 32 or sys.stdin.buffer.read(1):
    raise RuntimeError("recovery_fixture_root_invalid")
config = load_bootstrap_config(
    Path("/opt/bitcoin-village/scenarios/bootstrap/closed_supply_150m_v1.yaml")
)
client = CoreRpcClient.from_credentials_file(
    Path("/run/secrets/bitcoin-gateway.env")
)
store = BootstrapStateStore(Path("/var/lib/bitcoin-gateway"))
authority = mint_bootstrap_authority(bootstrap_id(config))
material = None
try:
    verify_phase2_baseline(client, config, allow_expected_wallets=False)
    _transition(
        store,
        authority,
        config,
        operation_name="accept_provisioning_root",
        expected=BootstrapStateV1.EMPTY,
        current=BootstrapStateV1.ROOT_READY,
        evidence={"root_boundary_verified": True, "root_length_bytes": 32},
    )
    material = derive_provisioning_material(client, config, bytes(root))
    if mode == "partial-admin":
        technical = wallet_endpoint(config.scenario_id, "technical_mining_v1")
        client.create_wallet(technical, material.technical_passphrase)
        print(json.dumps({"state": "ROOT_READY", "wallet_subset": 1}))
        raise SystemExit(0)
    technical_wallet, government_wallet = ensure_admin_wallets(
        client,
        config,
        material,
    )
    if not technical_wallet.public_fingerprint or not government_wallet.public_fingerprint:
        raise RuntimeError("recovery_fixture_wallet_invalid")
    _transition(
        store,
        authority,
        config,
        operation_name="ensure_admin_wallets",
        expected=BootstrapStateV1.ROOT_READY,
        current=BootstrapStateV1.ADMIN_WALLETS_READY,
        evidence={
            "administrative_wallet_count": 2,
            "encrypted_wallet_count": 2,
            "imported_public_slot_count": 3,
        },
    )
    _transition(
        store,
        authority,
        config,
        operation_name="derive_actor_destinations",
        expected=BootstrapStateV1.ADMIN_WALLETS_READY,
        current=BootstrapStateV1.ACTOR_DESTINATIONS_READY,
        evidence={
            "destination_count": 60,
            "destination_set_fingerprint": material.destination_set_fingerprint,
            "unique_destination_count": 60,
        },
    )
    if mode == "wrong-time":
        client.set_mock_time(1767226201)
        client.generate_to_address(material.technical_mining.address_ref.address)
        print(json.dumps({"height": 1, "timestamp_offset": 1}))
        raise SystemExit(0)
    blocks = mine_maturity_sequence(
        client,
        store,
        authority,
        config,
        material.technical_mining.address_ref.address,
    )
    input_txid, input_vout = _mature_coinbase(
        client,
        blocks[0],
        material.technical_mining.address_ref.script_pub_key,
    )
    raw, decoded, fee_sats = construct_distribution_transaction(
        client,
        config,
        material,
        input_txid=input_txid,
        input_vout=input_vout,
    )
    store.write_raw_transaction(raw)
    if mode == "prepared":
        print(json.dumps({"height": 101, "state": "MATURITY_COMPLETE"}))
        raise SystemExit(0)
    if mode == "conflict":
        alternative = client.create_psbt(
            input_txid,
            input_vout,
            [(material.technical_change.address_ref.address, 4_999_999_000)],
        )
        technical = wallet_endpoint(config.scenario_id, "technical_mining_v1")
        client.unlock_wallet(technical, material.technical_passphrase)
        try:
            processed = client.wallet_process_psbt(technical, alternative)
        finally:
            client.lock_wallet(technical)
        finalized = client.finalize_psbt(processed["psbt"])
        alternative_raw = finalized.get("hex")
        if finalized.get("complete") is not True or not isinstance(
            alternative_raw, str
        ):
            raise RuntimeError("recovery_fixture_conflict_invalid")
        accepted = client.test_mempool_accept(alternative_raw)
        if accepted.get("allowed") is not True:
            raise RuntimeError("recovery_fixture_conflict_rejected")
        client.send_raw_transaction(alternative_raw)
        print(json.dumps({"height": 101, "conflicting_mempool_count": 1}))
        raise SystemExit(0)
    accepted = client.test_mempool_accept(raw)
    if accepted.get("allowed") is not True:
        raise RuntimeError("recovery_fixture_mempool_rejected")
    txid = client.send_raw_transaction(raw)
    if txid != decoded.get("txid"):
        raise RuntimeError("recovery_fixture_txid_mismatch")
    if mode == "mempool":
        print(json.dumps({"height": 101, "mempool_size": 1}))
        raise SystemExit(0)
    _broadcast_or_recover(
        client,
        store,
        authority,
        config,
        material,
        input_txid=input_txid,
        input_vout=input_vout,
    )
    client.set_mock_time(1767286800)
    generated = client.generate_to_address(
        material.technical_mining.address_ref.address
    )
    if not generated:
        raise RuntimeError("recovery_fixture_confirmation_failed")
    print(json.dumps({"height": 102, "state": "DISTRIBUTION_IN_MEMPOOL"}))
finally:
    if material is not None:
        material.clear()
    for position in range(len(root)):
        root[position] = 0
    root.clear()
"""


def _pipe(value: bytes) -> int:
    read_fd, write_fd = os.pipe()
    try:
        os.write(write_fd, value)
    finally:
        os.close(write_fd)
    return read_fd


def _initialize_test_artifact(label: str, passphrase: bytes) -> Path:
    artifact = gate._test_artifact(label)
    artifact.parent.mkdir(mode=0o700, parents=True, exist_ok=False)
    os.chmod(artifact.parent, 0o700)
    original_artifact = provisioning.ARTIFACT_PATH
    original_directory = provisioning.SECRETS_DIRECTORY
    provisioning.ARTIFACT_PATH = artifact
    provisioning.SECRETS_DIRECTORY = artifact.parent
    descriptor = _pipe(passphrase)
    try:
        provisioning.initialize_artifact(descriptor)
    finally:
        os.close(descriptor)
        provisioning.ARTIFACT_PATH = original_artifact
        provisioning.SECRETS_DIRECTORY = original_directory
    return artifact


def _bootstrap(project: str, label: str, passphrase: bytes) -> dict[str, object]:
    descriptor = _pipe(passphrase)
    try:
        return gate.bootstrap(
            project,
            passphrase_fd=descriptor,
            test_provisioning_label=label,
        )
    finally:
        os.close(descriptor)


def _recover(
    project: str,
    label: str,
    passphrase: bytes,
) -> dict[str, object]:
    descriptor = _pipe(passphrase)
    try:
        return gate.recover_bootstrap(
            project,
            passphrase_fd=descriptor,
            expected_state="SEALED",
            test_provisioning_label=label,
        )
    finally:
        os.close(descriptor)


def _decrypt_test_root(label: str, passphrase: bytes) -> bytearray:
    descriptor = _pipe(passphrase)
    try:
        return gate._decrypt_root(descriptor, gate._test_artifact(label))
    finally:
        os.close(descriptor)


def _stage_recovery_state(
    project: str,
    mode: str,
    root: bytearray,
) -> dict[str, object]:
    try:
        result = gate._compose(
            project,
            [
                "exec",
                "--no-TTY",
                "bitcoin-gateway",
                "python",
                "-c",
                RECOVERY_STAGE_FIXTURE,
                mode,
            ],
            timeout=900,
            check=False,
            input_bytes=bytes(root),
        )
    finally:
        for index in range(len(root)):
            root[index] = 0
        root.clear()
    assert result.returncode == 0
    return json.loads(result.stdout)


def _private_manifest(project: str) -> tuple[bytes, BootstrapManifestEnvelopeV1]:
    record = gate.export_private_manifest(project)
    path = gate.PHASE_DIRECTORY / "private" / project / "bootstrap-manifest.json"
    raw = path.read_bytes()
    assert record["mode"] == "0600"
    assert record["stdout_disclosure"] is False
    return raw, BootstrapManifestEnvelopeV1.model_validate_json(raw)


def _assert_manifest_contract(envelope: BootstrapManifestEnvelopeV1) -> None:
    manifest = envelope.manifest
    assert manifest.final_height == 102
    assert manifest.behavioral_measurement_start_height == 103
    assert len(manifest.blocks) == 102
    assert [block.height for block in manifest.blocks] == list(range(1, 103))
    assert [
        block.block_time for block in manifest.blocks
    ] == [1_767_225_600 + 600 * height for height in range(1, 103)]
    assert all(block.transaction_count == 1 for block in manifest.blocks[:-1])
    assert manifest.blocks[-1].transaction_count == 2
    assert manifest.distribution.output_count == 62
    assert manifest.distribution.fee_sats == manifest.distribution.vsize
    assert len(manifest.actor_outputs) == 60
    assert len({output.address for output in manifest.actor_outputs}) == 60
    assert {output.physical_vout for output in manifest.actor_outputs} == set(
        range(1, 61)
    )
    assert sum(output.value_sats for output in manifest.actor_outputs) == 136_000_000
    assert len(manifest.utxos) == 62
    assert manifest.supply.government_economic_sats == 14_000_000
    assert manifest.supply.actor_economic_sats == 136_000_000
    assert manifest.supply.administrative_reserve_sats == 0
    assert manifest.supply.total_economic_supply_sats == 150_000_000
    assert (
        manifest.supply.excluded_technical_mature_sats
        + manifest.supply.excluded_technical_immature_sats
        + manifest.supply.excluded_technical_change_sats
        == 509_850_000_000
    )
    assert manifest.supply.bootstrap_fee_sats == manifest.distribution.fee_sats
    assert manifest.supply.excluded_technical_sats == 509_850_000_000
    assert manifest.supply.total_subsidy_issued_sats == 510_000_000_000


def _phase4_handoff(project: str, root: bytearray) -> dict[str, object]:
    try:
        result = gate._compose(
            project,
            [
                "exec",
                "--no-TTY",
                "bitcoin-gateway",
                "python",
                "-c",
                PHASE4_HANDOFF_FIXTURE,
            ],
            timeout=900,
            check=False,
            input_bytes=bytes(root),
        )
    finally:
        for index in range(len(root)):
            root[index] = 0
        root.clear()
    assert result.returncode == 0
    value = json.loads(result.stdout)
    assert value == {
        "actor_wallets": 15,
        "administrative_denial": True,
        "chain_unchanged": True,
        "final_height": 102,
        "matching_outpoints": 60,
        "mempool_unchanged": True,
        "nonmatching_denial": True,
    }
    return value


def _running(project: str) -> bool:
    result = gate._compose(
        project,
        ["ps", "--quiet", "bitcoin-core"],
        check=False,
    )
    return bool(result.stdout.strip())


def _cleanup_project(project: str) -> None:
    resources = gate._resources(project)
    for container in resources["containers"]:
        running = gate._docker(
            ["inspect", "--format", "{{.State.Running}}", container],
            check=False,
        )
        if running.returncode == 0 and running.stdout.strip() == b"true":
            stopped = gate._docker(
                ["stop", "--time", "15", container],
                timeout=30,
                check=False,
            )
            assert stopped.returncode == 0
    gate.reset(project, project, development=False)


def _state_metadata(project: str) -> dict[str, object]:
    result = gate._compose(
        project,
        [
            "exec",
            "--no-TTY",
            "bitcoin-gateway",
            "python",
            "-c",
            (
                "import json,os,pathlib;"
                "r=pathlib.Path('/var/lib/bitcoin-gateway');"
                "n=('bootstrap-journal.json','gateway-audit.json',"
                "'bootstrap-manifest.json','bootstrap-transaction.hex');"
                "print(json.dumps({p:{'size':(r/p).stat().st_size,"
                "'mtime_ns':(r/p).stat().st_mtime_ns} for p in n if (r/p).exists()},"
                "sort_keys=True))"
            ),
        ],
        check=False,
    )
    assert result.returncode == 0
    return json.loads(result.stdout)


def _http_checkpoint(project: str) -> dict[str, object]:
    result = gate._compose(
        project,
        [
            "exec",
            "--no-TTY",
            "bitcoin-gateway",
            "python",
            "-c",
            (
                "import json,urllib.request;"
                "r=urllib.request.urlopen("
                "'http://172.30.31.2:8080/v1/bootstrap/checkpoint',timeout=30);"
                "print(json.dumps(json.load(r),sort_keys=True))"
            ),
        ],
        check=False,
    )
    assert result.returncode == 0
    return json.loads(result.stdout)


def _unlink_internal_manifest(project: str) -> None:
    result = gate._compose(
        project,
        [
            "exec",
            "--no-TTY",
            "bitcoin-gateway",
            "python",
            "-c",
            (
                "from pathlib import Path;"
                "Path('/var/lib/bitcoin-gateway/bootstrap-manifest.json').unlink()"
            ),
        ],
        check=False,
    )
    assert result.returncode == 0


def _corrupt_internal_manifest(project: str) -> None:
    result = gate._compose(
        project,
        [
            "exec",
            "--no-TTY",
            "bitcoin-gateway",
            "python",
            "-c",
            (
                "import os;"
                "from pathlib import Path;"
                "p=Path('/var/lib/bitcoin-gateway/bootstrap-manifest.json');"
                "p.write_bytes(b'{\"schema_version\":\"corrupt-test-canary\"}\\n');"
                "os.chmod(p,0o600)"
            ),
        ],
        check=False,
    )
    assert result.returncode == 0


def _mine_unexpected_block(project: str, destination: str) -> None:
    result = gate._compose(
        project,
        [
            "exec",
            "--no-TTY",
            "bitcoin-gateway",
            "python",
            "-c",
            (
                "import sys;"
                "from pathlib import Path;"
                "from bitcoin_village.bitcoin_gateway.core_rpc import CoreRpcClient;"
                "c=CoreRpcClient.from_credentials_file("
                "Path('/run/secrets/bitcoin-gateway.env'));"
                "a=sys.stdin.read();"
                "assert a.startswith('bcrt1q') and len(a)==44;"
                "c.set_mock_time(1767287400);"
                "c.generate_to_address(a)"
            ),
        ],
        check=False,
        input_bytes=destination.encode("ascii"),
    )
    assert result.returncode == 0


def _gateway_height(project: str) -> int:
    result = gate._compose(
        project,
        [
            "exec",
            "--no-TTY",
            "bitcoin-gateway",
            "python",
            "-c",
            (
                "from pathlib import Path;"
                "from bitcoin_village.bitcoin_gateway.core_rpc import CoreRpcClient;"
                "c=CoreRpcClient.from_credentials_file("
                "Path('/run/secrets/bitcoin-gateway.env'));"
                "print(c.get_block_count())"
            ),
        ],
        check=False,
    )
    if result.returncode != 0:
        return -1
    return int(result.stdout)


def _create_core_wallet(
    project: str,
    wallet_name: str,
    *,
    unencrypted_expected_shape: bool,
) -> None:
    assert wallet_name and "/" not in wallet_name
    core = gate._container_id(project, "bitcoin-core")
    arguments = [
        "exec",
        core,
        "/usr/local/bin/bitcoin-cli",
        "-conf=/etc/bitcoin/bitcoin.conf",
        "-datadir=/var/lib/bitcoin",
        "createwallet",
        wallet_name,
    ]
    if unencrypted_expected_shape:
        arguments.extend(
            ["false", "true", "", "false", "true", "true", "false"]
        )
    result = gate._docker(arguments, check=False)
    assert result.returncode == 0


@pytest.mark.phase3_docker
def test_phase03_bootstrap_is_exact_idempotent_reproducible_and_phase4_compatible() -> None:
    nonce = os.urandom(3).hex()
    first_project = f"bvs-p3-test-e2e-{nonce}-a"
    second_project = f"bvs-p3-test-e2e-{nonce}-b"
    label = f"bvs-p3-test-root-{nonce}"
    wrong_label = f"bvs-p3-test-root-{nonce}-wrong"
    passphrase = b"phase" + b"-three-e2e-synthetic-unlock"
    wrong_passphrase = b"phase" + b"-three-e2e-distinct-unlock"
    artifact = _initialize_test_artifact(label, passphrase)
    wrong_artifact = _initialize_test_artifact(wrong_label, wrong_passphrase)
    manifests: list[bytes] = []
    try:
        for project in (first_project, second_project):
            gate.up(project)
            gate.wait_ready(project)
            baseline = gate.verify_baseline(project)
            assert baseline == {
                "project_name": project,
                "height": 0,
                "wallet_count": 0,
                "mempool_size": 0,
                "mock_time": 1_767_225_600,
                "verified": True,
            }
            first_result = _bootstrap(project, label, passphrase)
            assert first_result["final_height"] == 102
            checkpoint = gate.verify_checkpoint(project)
            assert checkpoint["total_economic_supply_sats"] == 150_000_000
            assert checkpoint["actor_economic_sats"] == 136_000_000
            assert checkpoint["government_economic_sats"] == 14_000_000
            assert checkpoint["behavioral_measurement_start_height"] == 103
            raw, envelope = _private_manifest(project)
            _assert_manifest_contract(envelope)
            manifests.append(raw)

            before_repeat = _state_metadata(project)
            repeated_result = _bootstrap(project, label, passphrase)
            assert repeated_result["manifest_hash"] == first_result["manifest_hash"]
            assert gate.verify_checkpoint(project) == checkpoint
            assert _state_metadata(project) == before_repeat
            assert (
                gate.PHASE_DIRECTORY
                / "private"
                / project
                / "bootstrap-manifest.json"
            ).read_bytes() == raw
            http = _http_checkpoint(project)
            assert http["code"] == "checkpoint_verified"
            assert http["data"] == checkpoint
            serialized_http = json.dumps(http, sort_keys=True)
            for private_value in (
                envelope.manifest.actor_outputs[0].actor_identifier,
                envelope.manifest.actor_outputs[0].address,
                envelope.manifest.actor_outputs[0].script_pub_key,
                envelope.manifest.source_identity.source_tree_oid,
            ):
                assert private_value not in serialized_http

            if project == first_project:
                gate.stop(project)
                gate.up(project)
                gate.wait_ready(project)
                assert gate.verify_checkpoint(project) == checkpoint
                restarted = _bootstrap(project, label, passphrase)
                assert restarted["manifest_hash"] == first_result["manifest_hash"]
                _unlink_internal_manifest(project)
                with pytest.raises(gate.GateError, match="manifest_missing"):
                    _bootstrap(project, label, passphrase)
                with pytest.raises(gate.GateError):
                    _recover(project, wrong_label, wrong_passphrase)
                assert "bootstrap-manifest.json" not in _state_metadata(project)
                recovered = _recover(project, label, passphrase)
                assert recovered["manifest_hash"] == first_result["manifest_hash"]
                export_path = (
                    gate.PHASE_DIRECTORY
                    / "private"
                    / project
                    / "bootstrap-manifest.json"
                )
                export_path.unlink()
                recovered_raw, recovered_envelope = _private_manifest(project)
                assert recovered_raw == raw
                assert recovered_envelope == envelope
                evidence = gate.evidence(project)
                assert evidence["source_identity"]["source_tree_oid"]
                assert evidence["build"]["reproducible"] is True
                assert evidence["checkpoint"] == checkpoint
                assert evidence["secret_material_disclosed"] is False
                handoff = _phase4_handoff(
                    project,
                    _decrypt_test_root(label, passphrase),
                )
                assert handoff["matching_outpoints"] == 60
            else:
                _mine_unexpected_block(
                    project,
                    envelope.manifest.technical_mining_destination.address,
                )
                with pytest.raises(
                    gate.GateError,
                    match="checkpoint_verification_failed",
                ):
                    gate.verify_checkpoint(project)
                _corrupt_internal_manifest(project)
                with pytest.raises(gate.GateError, match="manifest_invalid"):
                    _recover(project, label, passphrase)
                quarantine = gate._compose(
                    project,
                    [
                        "exec",
                        "--no-TTY",
                        "bitcoin-gateway",
                        "python",
                        "-c",
                        (
                            "from pathlib import Path;"
                            "q=Path('/var/lib/bitcoin-gateway/quarantine');"
                            "assert len(tuple(q.glob('*.invalid')))==1"
                        ),
                    ],
                    check=False,
                )
                assert quarantine.returncode == 0
            gate.stop(project)

        assert manifests[0] == manifests[1]
    finally:
        for project in (first_project, second_project):
            _cleanup_project(project)
        artifact.unlink(missing_ok=True)
        wrong_artifact.unlink(missing_ok=True)
        try:
            artifact.parent.rmdir()
        except OSError:
            pass
        try:
            wrong_artifact.parent.rmdir()
        except OSError:
            pass


@pytest.mark.phase3_docker
def test_phase03_interrupted_maturity_recovers_after_core_restart() -> None:
    nonce = os.urandom(3).hex()
    project = f"bvs-p3-test-restart-{nonce}"
    label = f"bvs-p3-test-root-restart-{nonce}"
    passphrase = b"phase" + b"-three-restart-synthetic-unlock"
    artifact = _initialize_test_artifact(label, passphrase)
    try:
        gate.up(project)
        gate.wait_ready(project)
        gate.verify_baseline(project)
        with ThreadPoolExecutor(max_workers=1) as executor:
            pending = executor.submit(_bootstrap, project, label, passphrase)
            deadline = time.monotonic() + 120
            observed_height = -1
            while time.monotonic() < deadline:
                observed_height = _gateway_height(project)
                if 10 <= observed_height < 101:
                    break
                if pending.done():
                    break
                time.sleep(0.05)
            assert 10 <= observed_height < 101
            core = gate._container_id(project, "bitcoin-core")
            stopped = gate._docker(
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
            assert stopped.returncode == 0
            shutdown_deadline = time.monotonic() + 30
            while time.monotonic() < shutdown_deadline:
                running = gate._docker(
                    ["inspect", "--format", "{{.State.Running}}", core],
                    check=False,
                )
                if running.returncode == 0 and running.stdout.strip() == b"false":
                    break
                time.sleep(0.1)
            assert running.returncode == 0
            assert running.stdout.strip() == b"false"
            with pytest.raises(gate.GateError):
                pending.result(timeout=60)

        gate.up(project)
        gate.wait_ready(project)
        recovered = _bootstrap(project, label, passphrase)
        assert recovered["status"] == "sealed"
        assert recovered["final_height"] == 102
        checkpoint = gate.verify_checkpoint(project)
        assert checkpoint["final_height"] == 102
        _raw, envelope = _private_manifest(project)
        _assert_manifest_contract(envelope)
    finally:
        _cleanup_project(project)
        artifact.unlink(missing_ok=True)
        try:
            artifact.parent.rmdir()
        except OSError:
            pass


@pytest.mark.phase3_docker
def test_phase03_partial_admin_and_distribution_states_recover_exactly() -> None:
    nonce = os.urandom(3).hex()
    label = f"bvs-p3-test-root-states-{nonce}"
    passphrase = b"phase" + b"-three-states-synthetic-unlock"
    artifact = _initialize_test_artifact(label, passphrase)
    projects = [
        (f"bvs-p3-test-partial-{nonce}", "partial-admin"),
        (f"bvs-p3-test-prepared-{nonce}", "prepared"),
        (f"bvs-p3-test-mempool-{nonce}", "mempool"),
        (f"bvs-p3-test-confirmed-{nonce}", "confirmed"),
    ]
    manifests: list[bytes] = []
    try:
        for project, mode in projects:
            gate.up(project)
            gate.wait_ready(project)
            gate.verify_baseline(project)
            staged = _stage_recovery_state(
                project,
                mode,
                _decrypt_test_root(label, passphrase),
            )
            assert staged
            result = _bootstrap(project, label, passphrase)
            assert result["status"] == "sealed"
            assert result["final_height"] == 102
            checkpoint = gate.verify_checkpoint(project)
            assert checkpoint["final_height"] == 102
            raw, envelope = _private_manifest(project)
            _assert_manifest_contract(envelope)
            manifests.append(raw)
            gate.stop(project)
        assert all(raw == manifests[0] for raw in manifests)
    finally:
        for project, _mode in projects:
            _cleanup_project(project)
        artifact.unlink(missing_ok=True)
        try:
            artifact.parent.rmdir()
        except OSError:
            pass


@pytest.mark.phase3_docker
def test_phase03_conflicting_spend_and_timestamp_fail_closed() -> None:
    nonce = os.urandom(3).hex()
    label = f"bvs-p3-test-root-conflicts-{nonce}"
    passphrase = b"phase" + b"-three-conflicts-synthetic-unlock"
    artifact = _initialize_test_artifact(label, passphrase)
    projects = [
        (f"bvs-p3-test-conflict-{nonce}", "conflict", "broadcast_conflict"),
        (
            f"bvs-p3-test-time-{nonce}",
            "wrong-time",
            "maturity_sequence_mismatch",
        ),
    ]
    try:
        for project, mode, expected_code in projects:
            gate.up(project)
            gate.wait_ready(project)
            gate.verify_baseline(project)
            _stage_recovery_state(
                project,
                mode,
                _decrypt_test_root(label, passphrase),
            )
            with pytest.raises(gate.GateError, match=expected_code):
                _bootstrap(project, label, passphrase)
            assert "bootstrap-manifest.json" not in _state_metadata(project)
            gate.stop(project)
    finally:
        for project, _mode, _code in projects:
            _cleanup_project(project)
        artifact.unlink(missing_ok=True)
        try:
            artifact.parent.rmdir()
        except OSError:
            pass


@pytest.mark.phase3_docker
def test_phase03_extra_and_unencrypted_wallets_fail_before_mining() -> None:
    nonce = os.urandom(3).hex()
    label = f"bvs-p3-test-root-wallets-{nonce}"
    passphrase = b"phase" + b"-three-wallets-synthetic-unlock"
    artifact = _initialize_test_artifact(label, passphrase)
    extra_project = f"bvs-p3-test-extra-wallet-{nonce}"
    altered_project = f"bvs-p3-test-altered-wallet-{nonce}"
    try:
        gate.up(extra_project)
        gate.wait_ready(extra_project)
        gate.verify_baseline(extra_project)
        _create_core_wallet(
            extra_project,
            "unexpected_test_wallet",
            unencrypted_expected_shape=False,
        )
        with pytest.raises(gate.GateError, match="phase2_baseline_mismatch"):
            _bootstrap(extra_project, label, passphrase)
        assert _gateway_height(extra_project) == 0
        assert _state_metadata(extra_project) == {}
        gate.stop(extra_project)

        gate.up(altered_project)
        gate.wait_ready(altered_project)
        gate.verify_baseline(altered_project)
        expected_name = deterministic_wallet_name(
            "closed_supply_150m_v1",
            "technical_mining_v1",
        )
        _create_core_wallet(
            altered_project,
            expected_name,
            unencrypted_expected_shape=True,
        )
        with pytest.raises(gate.GateError):
            _bootstrap(altered_project, label, passphrase)
        assert _gateway_height(altered_project) == 0
        metadata = _state_metadata(altered_project)
        assert set(metadata) == {"bootstrap-journal.json", "gateway-audit.json"}
        gate.stop(altered_project)
    finally:
        for project in (extra_project, altered_project):
            _cleanup_project(project)
        artifact.unlink(missing_ok=True)
        try:
            artifact.parent.rmdir()
        except OSError:
            pass
