"""Non-serializable internal authorization contexts for Phase 3 operations."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Literal

from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.schemas import BootstrapStateV1

AuthorizationScope = Literal["readiness", "checkpoint_read", "bootstrap_admin"]
_BOOTSTRAP_TOKEN = object()


@dataclass(frozen=True, slots=True)
class AuthorizationContextV1:
    scope: AuthorizationScope
    operation_id: str
    bootstrap_id: str
    expected_prior_state: BootstrapStateV1

    def __post_init__(self) -> None:
        if not self.operation_id or len(self.operation_id) > 96:
            raise GatewayError("authorization_denied")
        if not self.bootstrap_id.startswith("bvs-bootstrap-v1-"):
            raise GatewayError("authorization_denied")


class BootstrapAuthority:
    """Capability that cannot be reconstructed from an HTTP payload."""

    __slots__ = ("_token", "bootstrap_id")

    def __init__(self, token: object, bootstrap_id: str) -> None:
        if token is not _BOOTSTRAP_TOKEN:
            raise GatewayError("authorization_denied")
        self._token = token
        self.bootstrap_id = bootstrap_id

    def context(
        self,
        operation_name: str,
        sequence: int,
        expected_prior_state: BootstrapStateV1,
    ) -> AuthorizationContextV1:
        if self._token is not _BOOTSTRAP_TOKEN:
            raise GatewayError("authorization_denied")
        digest = hashlib.sha256(
            (
                self.bootstrap_id
                + "\x00"
                + str(sequence)
                + "\x00"
                + operation_name
            ).encode("ascii")
        ).hexdigest()[:24]
        return AuthorizationContextV1(
            scope="bootstrap_admin",
            operation_id=f"op-{operation_name}-{digest}",
            bootstrap_id=self.bootstrap_id,
            expected_prior_state=expected_prior_state,
        )

    def __repr__(self) -> str:
        return "BootstrapAuthority(<internal>)"


def mint_bootstrap_authority(bootstrap_id: str) -> BootstrapAuthority:
    """Mint the capability only for the local administrative entry point."""

    return BootstrapAuthority(_BOOTSTRAP_TOKEN, bootstrap_id)


def require_authority(
    authority: BootstrapAuthority,
    bootstrap_id: str,
) -> None:
    if (
        not isinstance(authority, BootstrapAuthority)
        or authority._token is not _BOOTSTRAP_TOKEN
        or authority.bootstrap_id != bootstrap_id
    ):
        raise GatewayError("authorization_denied")


__all__ = [
    "AuthorizationContextV1",
    "BootstrapAuthority",
    "mint_bootstrap_authority",
    "require_authority",
]
