"""Exception hierarchy for the Robomaster S1 SDK."""


class S1ConnectionError(Exception):
    """Base exception for S1 connection-related errors."""

    pass


class ConnectionRefused(S1ConnectionError):
    """Raised when TCP connection is rejected by the robot.
    
    This typically indicates that the robot is not reachable at the specified
    address or that the SDK port is not available.
    """

    def __init__(self, host: str, port: int) -> None:
        super().__init__(
            f"Connection refused to {host}:{port}. "
            "Verify the robot is powered on and reachable on the network."
        )
        self.host = host
        self.port = port


class Timeout(S1ConnectionError):
    """Raised when a socket operation times out.
    
    This can occur during connection attempts or when waiting for a response
    from the robot.
    """

    def __init__(self, operation: str, timeout_seconds: float) -> None:
        super().__init__(
            f"Timeout after {timeout_seconds}s during {operation}. "
            "Check network connectivity and robot responsiveness."
        )
        self.operation = operation
        self.timeout_seconds = timeout_seconds


class MalformedResponse(S1ConnectionError):
    """Raised when a response from the robot doesn't match the expected protocol.
    
    This may indicate protocol version mismatch or data corruption.
    """

    def __init__(self, response: str, reason: str = "") -> None:
        message = f"Malformed response from robot: {response!r}"
        if reason:
            message += f" ({reason})"
        message += ". Verify firmware compatibility and protocol specification."
        super().__init__(message)
        self.response = response
        self.reason = reason


class SDKModeNotEnabled(S1ConnectionError):
    """Raised when the robot doesn't recognize SDK commands.
    
    This indicates that SDK mode is not active on the robot, which typically
    requires a firmware hack or special configuration.
    """

    def __init__(self, message: str = "SDK mode not enabled. Check if hack is active and persists after reboot.") -> None:
        super().__init__(message)


class FirmwareTooNew(S1ConnectionError):
    """Raised when the robot's firmware is too new (v00.09+).
    
    Newer firmware versions may have removed or changed SDK support,
    requiring a downgrade to a compatible version.
    """

    def __init__(self, firmware_version: str) -> None:
        super().__init__(
            f"Firmware version {firmware_version} is too new (v00.09+). "
            "SDK support may be limited or unavailable. Consider downgrading to v00.08 or earlier."
        )
        self.firmware_version = firmware_version


class MultipleClientsDetected(S1ConnectionError):
    """Raised when multiple SDK clients are detected connecting to the robot.
    
    The robot may not handle concurrent connections reliably, leading to
    command conflicts or unexpected behavior.
    """

    def __init__(self) -> None:
        super().__init__(
            "Multiple SDK clients detected. Concurrent connections may cause conflicts. "
            "Ensure only one client is connected at a time."
        )


class DiscoveryFailed(S1ConnectionError):
    """Raised when robot discovery fails to locate a device on the network.
    
    This can occur during automatic mode detection when no robot responds
    to discovery broadcasts.
    """

    def __init__(self, details: str = "") -> None:
        message = "Failed to discover robot on the network."
        if details:
            message += f" {details}"
        message += " Verify the robot is powered on, connected to the network, and in the correct mode."
        super().__init__(message)
        self.details = details
