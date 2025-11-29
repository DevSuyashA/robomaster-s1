"""Configuration dataclasses for the Robomaster S1 SDK."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ConnectionConfig:
    """Configuration for robot connection parameters.
    
    Attributes:
        host: IP address or hostname of the robot
        port: TCP port for SDK commands (default: 40923)
        command_timeout: Maximum time to wait for command responses in seconds
        heartbeat_interval: Interval between heartbeat messages in seconds
    """

    host: str
    port: int = 40923
    command_timeout: float = 2.0
    heartbeat_interval: float = 15.0


@dataclass(frozen=True)
class BackoffPolicy:
    """Exponential backoff policy for connection retries.
    
    Attributes:
        initial_delay: Initial delay before first retry in seconds
        multiplier: Factor to multiply delay by for each retry
        max_delay: Maximum delay between retries in seconds
        max_attempts: Maximum number of retry attempts
        jitter_percent: Random jitter as percentage of delay (0-100)
    """

    initial_delay: float = 1.0
    multiplier: float = 2.0
    max_delay: float = 30.0
    max_attempts: int = 10
    jitter_percent: float = 10.0


@dataclass(frozen=True)
class TimeoutProfile:
    """Timeout configuration for different operation types.
    
    Attributes:
        read_timeout: Timeout for simple read operations in seconds (1-2s)
        motion_timeout: Timeout for motion commands in seconds (3-5s)
    """

    read_timeout: float = 2.0
    motion_timeout: float = 5.0


# Default port constants
TCP_PORT: int = 40923
UDP_DISCOVERY_PORT: int = 40926
