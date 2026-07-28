from __future__ import annotations

import json
from decimal import Decimal

import pytest

from bitcoin_village.bitcoin_gateway import core_rpc
from bitcoin_village.bitcoin_gateway.core_rpc import (
    CoreOperation,
    CoreRpcClient,
    _actor_wallet_endpoint_from_record,
    btc_to_sats,
    sats_to_btc_string,
    wallet_endpoint,
)
from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.wallet_schemas import ActorWalletRecordV1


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


def _actor_wallet_record() -> ActorWalletRecordV1:
    return ActorWalletRecordV1(
        actor_ordinal=0,
        actor_identifier="ada",
        wallet_ordinal=0,
        wallet_handle="aw_" + "1" * 24,
        core_wallet_name="p4w_" + "2" * 32,
        status="ACTIVE",
        descriptor_set_fingerprint="ds_sha256:" + "3" * 64,
    )


def test_actor_snapshot_wrappers_use_only_exact_closed_core_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[CoreOperation, object, object]] = []

    def fake_execute(
        self: CoreRpcClient,
        operation: CoreOperation,
        parameters: object,
        *,
        wallet: object = None,
    ) -> object:
        del self
        calls.append((operation, parameters, wallet))
        if operation is CoreOperation.SYNC_WITH_VALIDATION_INTERFACE_QUEUE:
            return None
        if operation is CoreOperation.GET_RAW_MEMPOOL:
            return {"txids": ["4" * 64], "mempool_sequence": 17}
        if operation is CoreOperation.LIST_UNSPENT:
            return []
        if operation is CoreOperation.GET_TRANSACTION:
            return {"confirmations": 0, "trusted": False}
        raise AssertionError(operation)

    monkeypatch.setattr(CoreRpcClient, "_execute", fake_execute)
    client = CoreRpcClient("Basic dGVzdDp0ZXN0")
    endpoint = _actor_wallet_endpoint_from_record(_actor_wallet_record())
    client.sync_with_validation_interface_queue()
    assert client.get_mempool_sequence() == 17
    assert client.list_unspent(
        endpoint,
        minimum_confirmations=0,
        addresses=[],
        include_unsafe=True,
    ) == []
    assert client.get_actor_transaction(endpoint, "5" * 64) == {
        "confirmations": 0,
        "trusted": False,
    }
    assert calls[0][:2] == (
        CoreOperation.SYNC_WITH_VALIDATION_INTERFACE_QUEUE,
        [],
    )
    assert calls[1][:2] == (
        CoreOperation.GET_RAW_MEMPOOL,
        [False, True],
    )
    assert calls[2][:2] == (
        CoreOperation.LIST_UNSPENT,
        [0, 9_999_999, [], True],
    )
    assert calls[3][:2] == (
        CoreOperation.GET_TRANSACTION,
        ["5" * 64, False, False],
    )
    assert calls[0][2] is None and calls[1][2] is None
    assert calls[2][2] == endpoint and calls[3][2] == endpoint


@pytest.mark.parametrize(
    "result",
    (
        {"txids": [], "mempool_sequence": -1},
        {"txids": [], "mempool_sequence": 2**64},
        {"txids": [], "mempool_sequence": True},
        {"txids": ["not-a-txid"], "mempool_sequence": 1},
        {"mempool_sequence": 1},
        {"txids": [], "mempool_sequence": 1, "extra": 0},
    ),
)
def test_mempool_sequence_rejects_every_malformed_shape(
    monkeypatch: pytest.MonkeyPatch,
    result: object,
) -> None:
    monkeypatch.setattr(
        CoreRpcClient,
        "_execute",
        lambda *_arguments, **_keywords: result,
    )
    with pytest.raises(GatewayError) as captured:
        CoreRpcClient("Basic dGVzdDp0ZXN0").get_mempool_sequence()
    assert captured.value.code == "core_protocol_invalid"
