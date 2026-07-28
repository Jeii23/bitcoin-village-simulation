from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT / "scripts"))
sys.path.insert(0, os.fspath(ROOT / "tests/unit"))

import phase04_actor_wallet_gate as gate  # noqa: E402
import phase04_source_tree as source_tree  # noqa: E402
from bitcoin_village.bitcoin_gateway.keys import actor_capability_token  # noqa: E402
from bitcoin_village.bitcoin_gateway.wallet_repository import (  # noqa: E402
    PHASE04_ADOPTION_MANIFEST,
    PHASE04_ADOPTION_MANIFEST_TEMPORARY,
    PHASE04_CAPABILITY_BUNDLE,
    PHASE04_CAPABILITY_BUNDLE_TEMPORARY,
    PHASE04_DATABASE,
    PHASE04_DIRECTORY,
    PHASE04_POLICY,
)
from bitcoin_village.bitcoin_gateway.wallet_schemas import (  # noqa: E402
    ActorAddressListViewV1,
    ActorBalanceViewV1,
    ActorHistoryViewV1,
    ActorUtxoListViewV1,
    ActorWalletListViewV1,
    CreateActorAddressRequestV1,
    CreateActorWalletRequestV1,
    CreateUtxoReservationRequestV1,
    ReleaseUtxoReservationRequestV1,
    UtxoReservationListV1,
)
from test_actor_wallet_service import _seed_repository  # noqa: E402


def test_phase04_project_names_and_private_paths_are_closed() -> None:
    assert gate.validate_project_name("bvs-p4-dev") == "bvs-p4-dev"
    assert (
        gate.validate_project_name("bvs-p4-test-isolation-a1")
        == "bvs-p4-test-isolation-a1"
    )
    for candidate in (
        "",
        "bvs-p4-test-",
        "bvs-p4-prod",
        "bvs-p3-test-a",
        "../bvs-p4-test-a",
        "BVS-p4-test-a",
    ):
        with pytest.raises(gate.GateError, match="project_name_forbidden"):
            gate.validate_project_name(candidate)
    assert PHASE04_DIRECTORY == Path("/var/lib/bitcoin-gateway/phase-04")
    assert PHASE04_DATABASE == PHASE04_DIRECTORY / "actor-wallets-v1.sqlite3"
    assert PHASE04_ADOPTION_MANIFEST == (
        PHASE04_DIRECTORY / "actor-wallet-adoption-manifest-v1.json"
    )
    assert PHASE04_ADOPTION_MANIFEST_TEMPORARY.name.startswith(".")
    assert PHASE04_CAPABILITY_BUNDLE == Path(
        "/run/phase-04-private/actor-capability-bundle-v1.json"
    )
    assert PHASE04_CAPABILITY_BUNDLE_TEMPORARY.name.startswith(".")
    assert PHASE04_POLICY == Path(
        "/opt/bitcoin-village/scenarios/wallets/actor_wallet_isolation_v1.yaml"
    )


def test_compose_mounts_capability_output_only_into_stopped_adoption_profile() -> None:
    compose = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
    services = compose["services"]
    adoption = services["bitcoin-gateway-adoption"]
    assert adoption["profiles"] == ["phase4-adoption"]
    assert set(adoption["networks"]) == {"bitcoin_rpc"}
    assert "ports" not in adoption
    adoption_mounts = json.dumps(adoption["volumes"], sort_keys=True)
    assert "/run/phase-04-private" in adoption_mounts
    for name in ("bitcoin-core", "bitcoin-gateway"):
        serialized = json.dumps(services[name], sort_keys=True)
        assert "/run/phase-04-private" not in serialized
        assert "actor-capability-bundle" not in serialized
    complete = json.dumps(compose, sort_keys=True)
    assert "OPENROUTER_API_KEY" not in complete
    assert "/var/run/docker.sock" not in complete
    assert "\"ports\"" not in complete


def test_public_actor_schemas_have_no_identity_origin_or_evaluator_fields() -> None:
    request_schemas = (
        CreateActorWalletRequestV1,
        CreateActorAddressRequestV1,
        CreateUtxoReservationRequestV1,
        ReleaseUtxoReservationRequestV1,
    )
    request_text = json.dumps(
        [model.model_json_schema() for model in request_schemas],
        sort_keys=True,
    )
    for forbidden in (
        "actor_identifier",
        "actor_ordinal",
        "wallet_ordinal",
        "core_wallet",
        "passphrase",
        "descriptor",
        "capability_scope",
        "private_key",
        "rpc_method",
    ):
        assert forbidden not in request_text

    response_schemas = (
        ActorWalletListViewV1,
        ActorAddressListViewV1,
        ActorBalanceViewV1,
        ActorUtxoListViewV1,
        ActorHistoryViewV1,
        UtxoReservationListV1,
    )
    response_text = json.dumps(
        [model.model_json_schema() for model in response_schemas],
        sort_keys=True,
    )
    for forbidden in (
        "actor_identifier",
        "core_wallet",
        "passphrase",
        "descriptor",
        "bootstrap",
        "behavioral",
        "\"origin\"",
        "evaluator",
        "recommend",
        "preferred",
    ):
        assert forbidden not in response_text


def test_raw_capability_is_absent_from_repository_bytes(tmp_path: Path) -> None:
    repository, capability, _wallet, _addresses, _descriptors = _seed_repository(
        tmp_path
    )
    token = actor_capability_token(capability).encode("ascii")
    repository.repository_terminal_fingerprint()
    surfaces = [
        path.read_bytes()
        for path in repository.directory.iterdir()
        if path.is_file()
    ]
    assert surfaces
    assert all(token not in surface for surface in surfaces)
    assert token.decode("ascii") not in repr(repository)


def test_actor_runtime_has_no_spend_secret_or_generic_core_backend() -> None:
    actor_files = (
        ROOT / "src/bitcoin_village/bitcoin_gateway/actor_api.py",
        ROOT / "src/bitcoin_village/bitcoin_gateway/actor_auth.py",
        ROOT / "src/bitcoin_village/bitcoin_gateway/actor_wallets.py",
        ROOT / "src/bitcoin_village/bitcoin_gateway/actor_adoption.py",
    )
    text = "\n".join(path.read_text(encoding="utf-8") for path in actor_files)
    for forbidden in (
        "create_psbt(",
        "wallet_process_psbt(",
        "finalize_psbt(",
        "test_mempool_accept(",
        "send_raw_transaction(",
        "generate_to_address(",
        "sendtoaddress",
        "walletcreatefundedpsbt",
        "dumpprivkey",
        "backupwallet",
        "getnewaddress",
        "getrawchangeaddress",
        "OpenRouter",
        "OPENROUTER",
    ):
        assert forbidden not in text
    core = (
        ROOT / "src/bitcoin_village/bitcoin_gateway/core_rpc.py"
    ).read_text(encoding="utf-8")
    assert "def call_rpc" not in core
    assert "def proxy" not in core
    assert "getrawmempool" in core
    assert "[False, True]" in core


def test_no_phase5_or_model_facing_implementation_and_source_commit_excludes_docs() -> None:
    production = ROOT / "src/bitcoin_village"
    for forbidden_path in (
        production / "events",
        production / "economy",
        production / "agents",
        production / "cognition",
        production / "government",
        production / "evaluator",
        production / "administrator",
    ):
        assert not forbidden_path.exists()
    for path in production.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "import openrouter" not in text.casefold()
        if "bitcoin_gateway/actor_" in path.as_posix():
            assert "openrouter" not in text.casefold()
    assert "docs/evidence/phase-04.md" not in source_tree.ALLOWED_CHANGED_PATHS
    assert all(
        not path.startswith("docs/") and path != "README.md"
        for path in source_tree.ALLOWED_CHANGED_PATHS
    )


def test_gate_keeps_capability_on_private_stdin_not_argv_or_environment() -> None:
    script = (ROOT / "scripts/phase04_actor_wallet_gate.py").read_text(
        encoding="utf-8"
    )
    assert '"token": token' in script
    assert "input_bytes=private_input" in script
    assert "Bearer \"+request[\"token\"]" in script
    assert "BVS_ACTOR_CAPABILITY" not in script
    assert "--env" not in gate._ACTOR_HTTP_SCRIPT
