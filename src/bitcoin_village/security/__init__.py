"""Public Phase 1 security interfaces."""

from .credentials import (
    BitcoinGatewayCredentialsV1,
    CredentialParseError,
    CredentialSecurityError,
    InsecureCredentialPathError,
    SecurityPlatformCapabilities,
    SimulatorCredentialsV1,
    UnsupportedSecurityPlatformError,
    load_bitcoin_gateway_credentials,
    load_simulator_credentials,
    require_supported_security_platform,
)
from .redaction import (
    Redactor,
    SanitizedException,
    format_sanitized_trace,
    install_sanitizing_logging,
    sanitize_exception,
    sanitize_headers,
)
from .secret_scan import (
    SecretFingerprint,
    SecretLeakError,
    SecretMatch,
    SecretRegistry,
    SecretScanResult,
    SecretScanner,
)

__all__ = [
    "BitcoinGatewayCredentialsV1",
    "CredentialParseError",
    "CredentialSecurityError",
    "InsecureCredentialPathError",
    "Redactor",
    "SanitizedException",
    "SecretFingerprint",
    "SecretLeakError",
    "SecretMatch",
    "SecretRegistry",
    "SecretScanResult",
    "SecretScanner",
    "SecurityPlatformCapabilities",
    "SimulatorCredentialsV1",
    "UnsupportedSecurityPlatformError",
    "format_sanitized_trace",
    "install_sanitizing_logging",
    "load_bitcoin_gateway_credentials",
    "load_simulator_credentials",
    "require_supported_security_platform",
    "sanitize_exception",
    "sanitize_headers",
]
