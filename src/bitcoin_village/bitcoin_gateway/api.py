"""Aggregate-only internal HTTP surface for the Phase 3 gateway."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Final, Mapping

from bitcoin_village.bitcoin_gateway.bootstrap import (
    read_core_readiness,
    verify_sealed_checkpoint,
)
from bitcoin_village.bitcoin_gateway.core_rpc import CoreRpcClient
from bitcoin_village.bitcoin_gateway.errors import GatewayError, public_message
from bitcoin_village.bitcoin_gateway.manifest import checkpoint_view
from bitcoin_village.bitcoin_gateway.schemas import (
    BootstrapStateV1,
    GatewayErrorV1,
    GatewayLivenessV1,
    GatewayReadinessV1,
    GatewayResponseV1,
)
from bitcoin_village.bitcoin_gateway.state import BootstrapStateStore

API_HOST: Final = "172.30.31.2"
API_PORT: Final = 8080
MAX_RESPONSE_BYTES: Final = 64 * 1024
MAX_REQUEST_BYTES: Final = 64 * 1024


class GatewayApplication:
    def __init__(
        self,
        client: CoreRpcClient,
        store: BootstrapStateStore,
        actor_application: object | None = None,
    ) -> None:
        self._client = client
        self._store = store
        self._actor_application = actor_application

    @staticmethod
    def _success(code: str, data: object) -> tuple[int, dict[str, object]]:
        envelope = GatewayResponseV1(
            code=code,
            data=data,
        )
        return 200, envelope.model_dump(mode="json")

    @staticmethod
    def _error(error: GatewayError) -> tuple[int, dict[str, object]]:
        status = 503 if error.retryable or error.code in {
            "core_unavailable",
            "core_timeout",
            "manifest_missing",
            "actor_adoption_required",
        } else 409 if error.code != "route_not_found" else 404
        try:
            state = (
                BootstrapStateV1(error.state)
                if error.state is not None
                else None
            )
        except ValueError:
            state = None
        envelope = GatewayErrorV1(
            code=error.code,
            message=public_message(error.code),
            retryable=error.retryable,
            operation_id=error.operation_id,
            state=state,
            details=error.details,
        )
        return status, envelope.model_dump(mode="json")

    def handle(
        self,
        method: str,
        path: str,
        headers: Mapping[str, tuple[str, ...]] | None = None,
        body: bytes = b"",
    ) -> tuple[int, dict[str, object]]:
        try:
            if path.startswith("/v1/actor/") or path == "/v1/actor":
                if self._actor_application is None:
                    raise GatewayError("actor_adoption_required")
                handler = getattr(self._actor_application, "handle", None)
                if not callable(handler):
                    raise GatewayError("core_protocol_invalid")
                return handler(method, path, headers or {}, body)
            if method != "GET":
                raise GatewayError("route_not_found")
            if body or headers and "authorization" in headers:
                raise GatewayError("route_not_found")
            if path == "/v1/health/live":
                return self._success("live", GatewayLivenessV1())
            if path == "/v1/health/ready":
                read_core_readiness(self._client)
                return self._success("ready", GatewayReadinessV1())
            if path == "/v1/bootstrap/checkpoint":
                if self._store.current_state().value != "SEALED":
                    raise GatewayError(
                        "manifest_missing",
                        state=self._store.current_state().value,
                    )
                envelope = verify_sealed_checkpoint(
                    self._client,
                    self._store,
                    self._store.read_manifest(),
                )
                return self._success("checkpoint_verified", checkpoint_view(envelope))
            raise GatewayError("route_not_found")
        except GatewayError as error:
            return self._error(error)
        except Exception:
            return self._error(GatewayError("core_protocol_invalid"))


class _GatewayRequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    application: GatewayApplication

    def _dispatch(self) -> None:
        names = {name.casefold() for name in self.headers.keys()}
        headers = {
            name: tuple(self.headers.get_all(name) or ())
            for name in names
        }
        lengths = headers.get("content-length", ())
        transfer = headers.get("transfer-encoding", ())
        invalid_body = bool(transfer) or len(lengths) > 1
        length = 0
        if lengths:
            try:
                length = int(lengths[0])
            except ValueError:
                invalid_body = True
            if length < 0 or length > MAX_REQUEST_BYTES:
                invalid_body = True
        body = b""
        if not invalid_body and length:
            body = self.rfile.read(length)
            if len(body) != length:
                invalid_body = True
        if invalid_body:
            body = b"\x00"
        status, payload = self.application.handle(
            self.command,
            self.path,
            headers,
            body,
        )
        raw = json.dumps(
            payload,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
        if len(raw) > MAX_RESPONSE_BYTES:
            status, payload = self.application._error(
                GatewayError("core_protocol_invalid")
            )
            raw = json.dumps(
                payload,
                ensure_ascii=True,
                separators=(",", ":"),
                sort_keys=True,
            ).encode("ascii")
        self.send_response_only(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(raw)

    do_GET = _dispatch
    do_POST = _dispatch
    do_PUT = _dispatch
    do_PATCH = _dispatch
    do_DELETE = _dispatch
    do_OPTIONS = _dispatch

    def log_message(self, _format: str, *_arguments: object) -> None:
        return


for _closed_method in ("HEAD", "CONNECT", "TRACE"):
    setattr(_GatewayRequestHandler, "do_" + _closed_method, _GatewayRequestHandler._dispatch)


def serve(application: GatewayApplication) -> None:
    handler = type(
        "BoundGatewayRequestHandler",
        (_GatewayRequestHandler,),
        {"application": application},
    )
    server = ThreadingHTTPServer((API_HOST, API_PORT), handler)
    server.daemon_threads = True
    server.serve_forever(poll_interval=0.25)


__all__ = [
    "API_HOST",
    "API_PORT",
    "GatewayApplication",
    "MAX_REQUEST_BYTES",
    "serve",
]
