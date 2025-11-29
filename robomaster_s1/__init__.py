"""Robomaster S1 SDK for Python 3.10+."""

from robomaster_s1.config import (
    BackoffPolicy,
    ConnectionConfig,
    TCP_PORT,
    TimeoutProfile,
    UDP_DISCOVERY_PORT,
)
from robomaster_s1.enums import ConnectionMode, ConnectionState
from robomaster_s1.exceptions import (
    ConnectionRefused,
    DiscoveryFailed,
    FirmwareTooNew,
    MalformedResponse,
    MultipleClientsDetected,
    S1ConnectionError,
    SDKModeNotEnabled,
    Timeout,
)
from robomaster_s1.sdk_verification import (
    health_check,
    query_firmware_version,
    verify_sdk_mode,
)

__all__ = [
    # Configuration
    "ConnectionConfig",
    "BackoffPolicy",
    "TimeoutProfile",
    "TCP_PORT",
    "UDP_DISCOVERY_PORT",
    # Enums
    "ConnectionMode",
    "ConnectionState",
    # Exceptions
    "S1ConnectionError",
    "ConnectionRefused",
    "Timeout",
    "MalformedResponse",
    "SDKModeNotEnabled",
    "FirmwareTooNew",
    "MultipleClientsDetected",
    "DiscoveryFailed",
    # SDK Verification
    "verify_sdk_mode",
    "query_firmware_version",
    "health_check",
]
