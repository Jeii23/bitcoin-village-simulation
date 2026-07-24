from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

import pytest

from bitcoin_village.bitcoin_gateway import api, service
from bitcoin_village.bitcoin_gateway.api import GatewayApplication
from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.schemas import (
    BootstrapCheckpointViewV1,
    BootstrapStateV1,
)


class _Store:
    def __init__(self, state: BootstrapStateV1) -> None:
        self.state = state

    def current_state(self) -> BootstrapStateV1:
        return self.state

    def read_manifest(self) -> object:
        return object()


def _view() -> BootstrapCheckpointViewV1:
    return BootstrapCheckpointViewV1(
        schema_version="bootstrap-checkpoint-view-v1",
        checkpoint_state="SEALED",
        scenario_id="closed_supply_150m_v1",
        bootstrap_policy_id="closed_supply_bootstrap_v1",
        geometry_id="four_split_40_30_20_10_v1",
        actor_provisioning_policy_id="deterministic_actor_roots_v1",
        actor_output_classification="direct_actor_economic_v1",
        economic_output_ordering_policy_id="actor_hmac_slot_permutation_v1",
        behavioral_measurement_start_height=103,
        behavioral_measurement_start_height_policy_id="after_last_bootstrap_confirmation_v1",
        bootstrap_history_visibility="government_full_chain_no_private_mapping_v1",
        bootstrap_transaction_classification="exclude_bootstrap_from_behavioral_metrics_v1",
        final_height=102,
        best_block_hash="1" * 64,
        manifest_hash="sha256:" + "2" * 64,
        total_economic_supply_sats=150_000_000,
        government_economic_sats=14_000_000,
        actor_economic_sats=136_000_000,
        validity_status="verified",
    )


def test_gateway_has_only_three_get_routes_and_no_mutating_proxy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(api, "read_core_readiness", lambda _client: object())
    monkeypatch.setattr(
        api,
        "verify_sealed_checkpoint",
        lambda _client, _store, envelope: envelope,
    )
    monkeypatch.setattr(api, "checkpoint_view", lambda _manifest: _view())
    application = GatewayApplication(object(), _Store(BootstrapStateV1.SEALED))

    for path, code in (
        ("/v1/health/live", "live"),
        ("/v1/health/ready", "ready"),
        ("/v1/bootstrap/checkpoint", "checkpoint_verified"),
    ):
        status, result = application.handle("GET", path)
        assert status == 200
        assert result["ok"] is True
        assert result["code"] == code

    for method, path in (
        ("POST", "/v1/bootstrap/checkpoint"),
        ("GET", "/rpc"),
        ("POST", "/v1/wallet"),
        ("GET", "/openapi.json"),
        ("GET", "/debug"),
    ):
        status, result = application.handle(method, path)
        assert status == 404
        assert result["code"] == "route_not_found"
        assert "rpc" not in json.dumps(result).casefold()


def test_unsealed_checkpoint_and_errors_contain_no_private_canaries() -> None:
    application = GatewayApplication(object(), _Store(BootstrapStateV1.EMPTY))
    status, result = application.handle("GET", "/v1/bootstrap/checkpoint")
    serialized = json.dumps(result, sort_keys=True)
    assert status == 503
    assert result["ok"] is False
    assert result["code"] == "manifest_missing"
    for canary in (
        "ada",
        "bcrt1qprivatecanary",
        "wallet-canary",
        "descriptor-canary",
        "txid:vout-canary",
    ):
        assert canary not in serialized


def test_administrative_process_boundary_never_emits_traceback(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    class _Parser:
        @staticmethod
        def parse_args(_arguments: object) -> Namespace:
            return Namespace(
                handler=lambda _namespace: (_ for _ in ()).throw(
                    ValueError("private-test-canary")
                )
            )

    monkeypatch.setattr(service, "build_parser", lambda: _Parser())
    assert service.main([]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "core_protocol_invalid\n"
    assert "private-test-canary" not in captured.err
    assert "Traceback" not in captured.err


def test_http_boundary_sanitizes_unexpected_internal_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        api,
        "read_core_readiness",
        lambda _client: (_ for _ in ()).throw(ValueError("private-test-canary")),
    )
    application = GatewayApplication(object(), _Store(BootstrapStateV1.EMPTY))
    status, result = application.handle("GET", "/v1/health/ready")
    assert status == 409
    assert result["code"] == "core_protocol_invalid"
    assert "private-test-canary" not in json.dumps(result)


def test_administrative_root_rejects_regular_file_stdin(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "provisioning-root"
    source.write_bytes(b"x" * 32)
    with source.open("r", encoding="ascii") as handle:
        monkeypatch.setattr(service.sys, "stdin", handle)
        with pytest.raises(GatewayError) as captured:
            service._read_provisioning_root()
        assert captured.value.code == "provisioning_secret_invalid"
