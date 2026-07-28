"""Closed authenticated HTTP dispatch for Phase 4 actor-wallet routes."""

from __future__ import annotations

import re
from typing import Mapping
from urllib.parse import urlsplit

from pydantic import BaseModel, ValidationError

from bitcoin_village.bitcoin_gateway.actor_auth import (
    ActorAuthorizationScopeV1,
    authenticate_actor_bearer,
)
from bitcoin_village.bitcoin_gateway.actor_wallets import ActorWalletService
from bitcoin_village.bitcoin_gateway.errors import GatewayError, public_message
from bitcoin_village.bitcoin_gateway.keys import phase04_canonical_json
from bitcoin_village.bitcoin_gateway.wallet_repository import ActorWalletRepository
from bitcoin_village.bitcoin_gateway.wallet_schemas import (
    CreateActorAddressRequestV1,
    CreateActorWalletRequestV1,
    CreateUtxoReservationRequestV1,
    ReleaseUtxoReservationRequestV1,
)

_WALLET_HANDLE = r"(?P<wallet>aw_[0-9a-f]{24})"
_RESERVATION_HANDLE = r"(?P<reservation>ar_[0-9a-f]{32})"
_BALANCE_RE = re.compile(rf"^/v1/actor/wallets/{_WALLET_HANDLE}/balance$")
_UTXOS_RE = re.compile(rf"^/v1/actor/wallets/{_WALLET_HANDLE}/utxos$")
_HISTORY_RE = re.compile(rf"^/v1/actor/wallets/{_WALLET_HANDLE}/history$")
_ADDRESSES_RE = re.compile(rf"^/v1/actor/wallets/{_WALLET_HANDLE}/addresses$")
_RESERVATIONS_RE = re.compile(
    rf"^/v1/actor/wallets/{_WALLET_HANDLE}/reservations$"
)
_RELEASE_RE = re.compile(
    rf"^/v1/actor/wallets/{_WALLET_HANDLE}/reservations/"
    rf"{_RESERVATION_HANDLE}/release$"
)


def _success(code: str, model: BaseModel) -> tuple[int, dict[str, object]]:
    return (
        200,
        {
            "schema_version": "actor-gateway-response-v1",
            "ok": True,
            "code": code,
            "data": model.model_dump(mode="json"),
        },
    )


def _error(error: GatewayError) -> tuple[int, dict[str, object]]:
    if error.code == "authorization_denied":
        status = 401
    elif error.code == "route_not_found":
        status = 404
    elif error.retryable or error.code in {
        "actor_adoption_required",
        "core_timeout",
        "core_unavailable",
        "wallet_snapshot_unstable",
    }:
        status = 503
    elif error.code == "request_invalid":
        status = 400
    else:
        status = 409
    return (
        status,
        {
            "schema_version": "actor-gateway-error-v1",
            "ok": False,
            "code": error.code,
            "message": public_message(error.code),
            "retryable": error.retryable,
            "details": {},
        },
    )


def _request_model(model: type[BaseModel], raw: bytes) -> BaseModel:
    if not raw or len(raw) > 64 * 1024:
        raise GatewayError("request_invalid")
    try:
        return model.model_validate_json(raw)
    except (ValidationError, ValueError):
        raise GatewayError("request_invalid") from None


def _require_json_content_type(
    headers: Mapping[str, tuple[str, ...]],
) -> None:
    if headers.get("content-type", ()) != ("application/json",):
        raise GatewayError("request_invalid")


def _require_empty_body(raw: bytes) -> None:
    if raw:
        raise GatewayError("request_invalid")


class ActorGatewayApplication:
    __slots__ = ("_repository", "_service")

    def __init__(
        self,
        repository: ActorWalletRepository,
        service: ActorWalletService,
    ) -> None:
        self._repository = repository
        self._service = service

    @staticmethod
    def _authorization_header(
        headers: Mapping[str, tuple[str, ...]],
    ) -> str:
        values = headers.get("authorization", ())
        if len(values) != 1:
            raise GatewayError("authorization_denied")
        return values[0]

    def _authenticate(
        self,
        headers: Mapping[str, tuple[str, ...]],
        scope: ActorAuthorizationScopeV1,
    ) -> tuple[object, object]:
        return authenticate_actor_bearer(
            self._authorization_header(headers),
            self._repository,
            scope,
        )

    def handle(
        self,
        method: str,
        raw_path: str,
        headers: Mapping[str, tuple[str, ...]],
        body: bytes,
    ) -> tuple[int, dict[str, object]]:
        secret_buffer = None
        try:
            parsed = urlsplit(raw_path)
            if (
                parsed.scheme
                or parsed.netloc
                or parsed.query
                or parsed.fragment
                or parsed.path != raw_path
            ):
                raise GatewayError("route_not_found")
            path = parsed.path
            if method == "GET" and path == "/v1/actor/wallets":
                context, secret_buffer = self._authenticate(
                    headers, ActorAuthorizationScopeV1.WALLET_READ
                )
                secret_buffer.clear()
                _require_empty_body(body)
                return _success("wallets_listed", self._service.list_wallets(context))
            if method == "POST" and path == "/v1/actor/wallets":
                context, secret_buffer = self._authenticate(
                    headers, ActorAuthorizationScopeV1.WALLET_CREATE
                )
                _require_json_content_type(headers)
                request = _request_model(CreateActorWalletRequestV1, body)
                return _success(
                    "wallet_created",
                    self._service.create_wallet(context, secret_buffer, request),
                )
            match = _BALANCE_RE.fullmatch(path)
            if method == "GET" and match:
                context, secret_buffer = self._authenticate(
                    headers, ActorAuthorizationScopeV1.WALLET_READ
                )
                secret_buffer.clear()
                _require_empty_body(body)
                return _success(
                    "balance_read",
                    self._service.balance(context, match.group("wallet")),
                )
            match = _UTXOS_RE.fullmatch(path)
            if method == "GET" and match:
                context, secret_buffer = self._authenticate(
                    headers, ActorAuthorizationScopeV1.WALLET_READ
                )
                secret_buffer.clear()
                _require_empty_body(body)
                return _success(
                    "utxos_listed",
                    self._service.utxos(context, match.group("wallet")),
                )
            match = _HISTORY_RE.fullmatch(path)
            if method == "GET" and match:
                context, secret_buffer = self._authenticate(
                    headers, ActorAuthorizationScopeV1.WALLET_READ
                )
                secret_buffer.clear()
                _require_empty_body(body)
                return _success(
                    "history_listed",
                    self._service.history(context, match.group("wallet")),
                )
            match = _ADDRESSES_RE.fullmatch(path)
            if method == "GET" and match:
                context, secret_buffer = self._authenticate(
                    headers, ActorAuthorizationScopeV1.ADDRESS_READ
                )
                secret_buffer.clear()
                _require_empty_body(body)
                return _success(
                    "addresses_listed",
                    self._service.list_addresses(context, match.group("wallet")),
                )
            if method == "POST" and match:
                context, secret_buffer = self._authenticate(
                    headers, ActorAuthorizationScopeV1.ADDRESS_CREATE
                )
                _require_json_content_type(headers)
                request = _request_model(CreateActorAddressRequestV1, body)
                return _success(
                    "address_created",
                    self._service.create_address(
                        context,
                        secret_buffer,
                        match.group("wallet"),
                        request,
                    ),
                )
            match = _RESERVATIONS_RE.fullmatch(path)
            if method == "GET" and match:
                context, secret_buffer = self._authenticate(
                    headers, ActorAuthorizationScopeV1.RESERVATION_READ
                )
                secret_buffer.clear()
                _require_empty_body(body)
                return _success(
                    "reservations_listed",
                    self._service.list_reservations(
                        context, match.group("wallet")
                    ),
                )
            if method == "POST" and match:
                context, secret_buffer = self._authenticate(
                    headers, ActorAuthorizationScopeV1.RESERVATION_CREATE
                )
                _require_json_content_type(headers)
                request = _request_model(CreateUtxoReservationRequestV1, body)
                return _success(
                    "reservation_created",
                    self._service.create_reservation(
                        context,
                        secret_buffer,
                        match.group("wallet"),
                        request,
                    ),
                )
            match = _RELEASE_RE.fullmatch(path)
            if method == "POST" and match:
                context, secret_buffer = self._authenticate(
                    headers, ActorAuthorizationScopeV1.RESERVATION_RELEASE
                )
                _require_json_content_type(headers)
                request = _request_model(ReleaseUtxoReservationRequestV1, body)
                return _success(
                    "reservation_released",
                    self._service.release_reservation(
                        context,
                        secret_buffer,
                        match.group("wallet"),
                        match.group("reservation"),
                        request,
                    ),
                )
            raise GatewayError("route_not_found")
        except GatewayError as error:
            return _error(error)
        except Exception:
            return _error(GatewayError("core_protocol_invalid"))
        finally:
            if secret_buffer is not None:
                secret_buffer.clear()


def actor_response_bytes(payload: Mapping[str, object]) -> bytes:
    raw = phase04_canonical_json(dict(payload))
    if len(raw) > 64 * 1024:
        raise GatewayError("core_protocol_invalid")
    return raw


__all__ = ["ActorGatewayApplication", "actor_response_bytes"]
