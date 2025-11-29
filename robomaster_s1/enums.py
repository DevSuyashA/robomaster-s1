"""Enumerations for the Robomaster S1 SDK."""

from enum import Enum, auto


class ConnectionMode(Enum):
    """Robot connection mode."""

    AP = auto()
    """Access Point mode - robot creates its own Wi-Fi network"""

    STA = auto()
    """Station mode - robot connects to an existing Wi-Fi network"""

    USB = auto()
    """USB direct connection mode"""

    UNKNOWN = auto()
    """Unknown or undetected connection mode"""


class ConnectionState(Enum):
    """Current state of the SDK connection."""

    DISCONNECTED = auto()
    """Not connected to the robot"""

    CONNECTING = auto()
    """Attempting to establish connection"""

    CONNECTED = auto()
    """Successfully connected and ready"""

    RECONNECTING = auto()
    """Attempting to restore lost connection"""

    FAILED = auto()
    """Connection failed and will not be retried"""
