from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT / "tests/unit"))

from bitcoin_village.bitcoin_gateway.actor_api import ActorGatewayApplication
from bitcoin_village.bitcoin_gateway.actor_wallets import (
    ActorWalletService,
    load_actor_wallet_config,
)
from bitcoin_village.bitcoin_gateway.api import GatewayApplication
from bitcoin_village.bitcoin_gateway.keys import actor_capability_token
from bitcoin_village.bitcoin_gateway.state import BootstrapStateStore
from test_actor_wallet_service import _Core, _seed_repository  # noqa: E402

POLICY = ROOT / "scenarios/wallets/actor_wallet_isolation_v1.yaml"


class _NoCore:
    def get_network_info(self) -> dict[str, object]:
        raise AssertionError("actor pre-adoption failure must not call Core")


def _request(
    application: GatewayApplication,
    method: str,
    path: str,
    token: str | None,
    body: dict[str, object] | None = None,
    *,
    duplicate: bool = False,
) -> tuple[int, dict[str, object]]:
    headers: dict[str, tuple[str, ...]] = {}
    if token is not None:
        values = ("Bearer " + token,)
        headers["authorization"] = values + values if duplicate else values
    if body is not None:
        headers["content-type"] = ("application/json",)
    raw = (
        b""
        if body is None
        else json.dumps(body, separators=(",", ":")).encode("ascii")
    )
    return application.handle(method, path, headers, raw)


def test_actor_routes_fail_closed_before_adoption(tmp_path: Path) -> None:
    application = GatewayApplication(
        _NoCore(),
        BootstrapStateStore(tmp_path / "gateway-state"),
    )
    status, payload = _request(
        application,
        "GET",
        "/v1/actor/wallets",
        "synthetic-never-authenticated",
    )
    assert status == 503
    assert payload["code"] == "actor_adoption_required"
    assert "synthetic-never-authenticated" not in str(payload)


def test_actor_gateway_authenticates_from_bearer_and_rejects_identity_fields(
    tmp_path: Path,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    service = ActorWalletService(
        core, repository, load_actor_wallet_config(POLICY)
    )
    application = GatewayApplication(
        core,
        BootstrapStateStore(tmp_path / "aggregate-state"),
        ActorGatewayApplication(repository, service),
    )
    token = actor_capability_token(capability)

    status, payload = _request(
        application, "GET", "/v1/actor/wallets", token
    )
    assert status == 200
    assert payload["code"] == "wallets_listed"
    data = payload["data"]
    assert data["wallets"][0]["wallet_handle"] == wallet.wallet_handle
    serialized = json.dumps(payload, sort_keys=True)
    assert token not in serialized
    assert wallet.core_wallet_name not in serialized
    assert "ada" not in serialized

    for supplied_token, duplicate in (
        (None, False),
        ("malformed", False),
        (token, True),
        ("bvs4_" + "A" * 43, False),
    ):
        denied_status, denied = _request(
            application,
            "GET",
            "/v1/actor/wallets",
            supplied_token,
            duplicate=duplicate,
        )
        assert denied_status == 401
        assert denied["code"] == "authorization_denied"
        assert denied["details"] == {}

    invalid_status, invalid = _request(
        application,
        "POST",
        "/v1/actor/wallets",
        token,
        {
            "idempotency_key": "wallet-create-0001",
            "actor_identifier": "ada",
        },
    )
    assert invalid_status == 400
    assert invalid["code"] == "request_invalid"

    query_status, query = _request(
        application,
        "GET",
        "/v1/actor/wallets?actor=ada",
        token,
    )
    assert query_status == 404
    assert query["code"] == "route_not_found"


def test_unknown_wallet_and_guessed_spend_secret_routes_share_closed_failures(
    tmp_path: Path,
) -> None:
    repository, capability, wallet, addresses, descriptors = _seed_repository(
        tmp_path
    )
    core = _Core(wallet, addresses, descriptors)
    application = GatewayApplication(
        core,
        BootstrapStateStore(tmp_path / "aggregate-state"),
        ActorGatewayApplication(
            repository,
            ActorWalletService(
                core, repository, load_actor_wallet_config(POLICY)
            ),
        ),
    )
    token = actor_capability_token(capability)
    status, payload = _request(
        application,
        "GET",
        "/v1/actor/wallets/aw_" + "f" * 24 + "/balance",
        token,
    )
    assert status == 401
    assert payload["code"] == "authorization_denied"

    for path in (
        f"/v1/actor/wallets/{wallet.wallet_handle}/spend",
        f"/v1/actor/wallets/{wallet.wallet_handle}/psbt",
        f"/v1/actor/wallets/{wallet.wallet_handle}/secrets",
        "/v1/actor/rpc",
    ):
        guessed_status, guessed = _request(
            application,
            "POST",
            path,
            token,
            {"idempotency_key": "guessed-route-0001"},
        )
        assert guessed_status == 404
        assert guessed["code"] == "route_not_found"
