from __future__ import annotations

import json
from decimal import Decimal

import pytest

from bitcoin_village.bitcoin_gateway import core_rpc
from bitcoin_village.bitcoin_gateway.core_rpc import (
    CoreOperation,
    CoreRpcClient,
    btc_to_sats,
    sats_to_btc_string,
    wallet_endpoint,
)
from bitcoin_village.bitcoin_gateway.errors import GatewayError


class _Response:
    status = 200

    def __init__(self, body: bytes) -> None:
        self._body = body

    def getheader(self, name: str) -> str | None:
        return str(len(self._body)) if name == "Content-Length" else None

    def read(self, maximum: int) -> bytes:
        return self._body[:maximum]


class _Connection:
    requests: list[tuple[str, str, bytes, dict[str, str]]] = []
    response_body = b""

    def __init__(self, host: str, port: int, timeout: float) -> None:
        assert (host, port, timeout) == (
            core_rpc.CORE_HOST,
            core_rpc.CORE_PORT,
            core_rpc.RPC_TIMEOUT_SECONDS,
        )

    def request(
        self, method: str, path: str, body: bytes, headers: dict[str, str]
    ) -> None:
        self.requests.append((method, path, body, headers))
        request = json.loads(body)
        self.response_body = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": request["id"],
                "result": {"version": 300300},
            }
        ).encode()

    def getresponse(self) -> _Response:
        return _Response(self.response_body)

    def close(self) -> None:
        return


def test_closed_operation_enum_matches_exact_phase3_allowlist() -> None:
    allowed = {operation.value for operation in CoreOperation}
    assert "walletcreatefundedpsbt" not in allowed
    assert "fundrawtransaction" not in allowed
    assert "sendtoaddress" not in allowed
    assert "dumpprivkey" not in allowed
    assert "sethdseed" not in allowed
    assert "createpsbt" in allowed
    assert "walletprocesspsbt" in allowed
    assert "sendrawtransaction" in allowed
    assert not hasattr(CoreRpcClient, "call_rpc")
    assert not hasattr(CoreRpcClient, "proxy")


def test_core_transport_uses_fixed_host_typed_method_and_encoded_wallet_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _Connection.requests.clear()
    monkeypatch.setattr(core_rpc.http.client, "HTTPConnection", _Connection)
    client = CoreRpcClient("Basic dGVzdDp0ZXN0")
    assert client.get_network_info() == {"version": 300300}
    method, path, body, headers = _Connection.requests[-1]
    assert method == "POST"
    assert path == "/"
    assert json.loads(body)["method"] == "getnetworkinfo"
    assert headers["Authorization"].startswith("Basic ")
    assert "dGVzdDp0ZXN0" not in repr(client)

    endpoint = wallet_endpoint("closed_supply_150m_v1", "technical_mining_v1")
    assert client.get_wallet_info(endpoint) == {"version": 300300}
    assert _Connection.requests[-1][1] == f"/wallet/{endpoint.internal_name}"
    assert json.loads(_Connection.requests[-1][2])["method"] == "getwalletinfo"


@pytest.mark.parametrize(
    ("sats", "btc"),
    [
        (0, "0.00000000"),
        (1, "0.00000001"),
        (150_000_000, "1.50000000"),
        (5_000_000_000, "50.00000000"),
    ],
)
def test_exact_satoshi_decimal_conversion(sats: int, btc: str) -> None:
    assert sats_to_btc_string(sats) == btc
    assert btc_to_sats(btc) == sats
    assert btc_to_sats(Decimal(btc)) == sats


@pytest.mark.parametrize(
    "value",
    [0.1, "-1", "0.000000001", "NaN", True, object()],
)
def test_satoshi_conversion_rejects_floats_precision_and_invalid_values(
    value: object,
) -> None:
    with pytest.raises(GatewayError):
        btc_to_sats(value)


def test_core_error_body_is_never_exposed(monkeypatch: pytest.MonkeyPatch) -> None:
    class FailingConnection(_Connection):
        def getresponse(self) -> _Response:
            response = _Response(b'{"private":"attacker-controlled-text"}')
            response.status = 500
            return response

    monkeypatch.setattr(core_rpc.http.client, "HTTPConnection", FailingConnection)
    client = CoreRpcClient("Basic dGVzdDp0ZXN0")
    with pytest.raises(GatewayError) as captured:
        client.get_network_info()
    assert captured.value.code == "core_unavailable"
    assert "attacker-controlled" not in str(captured.value)
