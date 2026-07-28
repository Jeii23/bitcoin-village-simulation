"""Bearer authentication and non-serializable Phase 4 authorization contexts."""

from __future__ import annotations

import base64
import binascii
import hmac
from enum import StrEnum

from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.keys import actor_capability_fingerprint
from bitcoin_village.bitcoin_gateway.wallet_repository import ActorWalletRepository
from bitcoin_village.bitcoin_gateway.wallet_schemas import (
    ActorCapabilityRecordV1,
    ActorWalletRecordV1,
)


class ActorAuthorizationScopeV1(StrEnum):
    WALLET_READ = "wallet_read"
    ADDRESS_READ = "address_read"
    ADDRESS_CREATE = "address_create"
    WALLET_CREATE = "wallet_create"
    RESERVATION_READ = "reservation_read"
    RESERVATION_CREATE = "reservation_create"
    RESERVATION_RELEASE = "reservation_release"


_CONTEXT_FACTORY_TOKEN = object()


class ActorCapabilitySecretBuffer:
    """Mutable decoded capability bytes, separate from the authorization context."""

    __slots__ = ("_value",)

    def __init__(self, value: bytes) -> None:
        if not isinstance(value, bytes) or len(value) != 32:
            raise GatewayError("authorization_denied")
        self._value = bytearray(value)

    def copy_for_derivation(self) -> bytes:
        if len(self._value) != 32:
            raise GatewayError("authorization_denied")
        return bytes(self._value)

    @property
    def cleared(self) -> bool:
        return len(self._value) == 0

    def clear(self) -> None:
        for index in range(len(self._value)):
            self._value[index] = 0
        self._value.clear()

    def __repr__(self) -> str:
        return "ActorCapabilitySecretBuffer(<redacted>)"

    __str__ = __repr__

    def __reduce__(self) -> object:
        raise TypeError("actor capability secret buffers are not serializable")

    def __getstate__(self) -> object:
        raise TypeError("actor capability secret buffers are not serializable")


class ActorAuthorizationContextV1:
    """Internal token-free owner context with no generic serialization hooks."""

    __slots__ = ("_factory_token", "_principal", "_repository", "_scope")

    def __init__(
        self,
        factory_token: object,
        principal: ActorCapabilityRecordV1,
        repository: ActorWalletRepository,
        scope: ActorAuthorizationScopeV1,
    ) -> None:
        if (
            factory_token is not _CONTEXT_FACTORY_TOKEN
            or not isinstance(principal, ActorCapabilityRecordV1)
            or not isinstance(repository, ActorWalletRepository)
            or not isinstance(scope, ActorAuthorizationScopeV1)
        ):
            raise GatewayError("authorization_denied")
        self._factory_token = factory_token
        self._principal = principal
        self._repository = repository
        self._scope = scope

    def __repr__(self) -> str:
        return "ActorAuthorizationContextV1(<internal-redacted>)"

    __str__ = __repr__

    def __reduce__(self) -> object:
        raise TypeError("actor authorization contexts are not serializable")

    def __getstate__(self) -> object:
        raise TypeError("actor authorization contexts are not serializable")


def _decode_capability_token(token: str) -> bytes:
    if (
        not isinstance(token, str)
        or len(token) != 48
        or not token.startswith("bvs4_")
    ):
        raise GatewayError("authorization_denied")
    encoded = token[5:]
    if any(
        character
        not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
        for character in encoded
    ):
        raise GatewayError("authorization_denied")
    try:
        decoded = base64.b64decode(
            encoded + "=",
            altchars=b"-_",
            validate=True,
        )
    except (ValueError, binascii.Error):
        raise GatewayError("authorization_denied") from None
    if (
        len(decoded) != 32
        or base64.urlsafe_b64encode(decoded).rstrip(b"=").decode("ascii") != encoded
    ):
        raise GatewayError("authorization_denied")
    return decoded


def authenticate_actor_bearer(
    authorization_header: str,
    repository: ActorWalletRepository,
    scope: ActorAuthorizationScopeV1,
) -> tuple[ActorAuthorizationContextV1, ActorCapabilitySecretBuffer]:
    """Authenticate exactly one normalized Authorization header."""

    if (
        not isinstance(authorization_header, str)
        or not authorization_header.startswith("Bearer ")
        or authorization_header.count(" ") != 1
    ):
        raise GatewayError("authorization_denied")
    decoded = bytearray(_decode_capability_token(authorization_header[7:]))
    buffer: ActorCapabilitySecretBuffer | None = None
    try:
        candidate = actor_capability_fingerprint(bytes(decoded))
        matched: str | None = None
        for stored in repository.list_capability_fingerprints():
            if hmac.compare_digest(candidate, stored):
                matched = stored
        principal = (
            None if matched is None else repository.principal_by_fingerprint(matched)
        )
        if principal is None or principal.adoption_status != "ADOPTED":
            raise GatewayError("authorization_denied")
        buffer = ActorCapabilitySecretBuffer(bytes(decoded))
        context = ActorAuthorizationContextV1(
            _CONTEXT_FACTORY_TOKEN,
            principal,
            repository,
            scope,
        )
        return context, buffer
    except Exception:
        if buffer is not None:
            buffer.clear()
        raise
    finally:
        for index in range(len(decoded)):
            decoded[index] = 0
        decoded.clear()


def require_actor_principal(
    context: ActorAuthorizationContextV1,
) -> ActorCapabilityRecordV1:
    if (
        not isinstance(context, ActorAuthorizationContextV1)
        or context._factory_token is not _CONTEXT_FACTORY_TOKEN
        or context._principal.adoption_status != "ADOPTED"
        or not isinstance(context._scope, ActorAuthorizationScopeV1)
    ):
        raise GatewayError("authorization_denied")
    stored = context._repository.principal_by_fingerprint(
        context._principal.capability_fingerprint
    )
    if stored != context._principal or stored.adoption_status != "ADOPTED":
        raise GatewayError("authorization_denied")
    return stored


def require_route_scope(
    context: ActorAuthorizationContextV1,
    expected_scope: ActorAuthorizationScopeV1,
) -> None:
    if (
        not isinstance(context, ActorAuthorizationContextV1)
        or context._factory_token is not _CONTEXT_FACTORY_TOKEN
        or not isinstance(expected_scope, ActorAuthorizationScopeV1)
        or context._scope is not expected_scope
    ):
        raise GatewayError("authorization_denied")


def require_owned_wallet(
    context: ActorAuthorizationContextV1,
    wallet_handle: str,
) -> ActorWalletRecordV1:
    principal = require_actor_principal(context)
    if context._scope not in {
        ActorAuthorizationScopeV1.WALLET_READ,
        ActorAuthorizationScopeV1.ADDRESS_READ,
        ActorAuthorizationScopeV1.ADDRESS_CREATE,
        ActorAuthorizationScopeV1.RESERVATION_READ,
        ActorAuthorizationScopeV1.RESERVATION_CREATE,
        ActorAuthorizationScopeV1.RESERVATION_RELEASE,
    }:
        raise GatewayError("authorization_denied")
    wallet = context._repository.wallet_for_actor(
        principal.actor_ordinal,
        wallet_handle,
    )
    if wallet is None:
        raise GatewayError("authorization_denied")
    return wallet


__all__ = [
    "ActorAuthorizationContextV1",
    "ActorAuthorizationScopeV1",
    "ActorCapabilitySecretBuffer",
    "authenticate_actor_bearer",
    "require_actor_principal",
    "require_owned_wallet",
    "require_route_scope",
]
