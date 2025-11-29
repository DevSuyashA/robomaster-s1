"""SDK mode verification and health check for Robomaster S1."""

import asyncio
import logging
import re
import time
from typing import Protocol

from robomaster_s1.exceptions import (
    MalformedResponse,
    S1ConnectionError,
    SDKModeNotEnabled,
    Timeout,
)

logger = logging.getLogger(__name__)


class TCPTransport(Protocol):
    """Protocol for TCP transport layer.
    
    This defines the interface that transport implementations must provide
    for SDK verification to work.
    """
    
    async def send(self, data: bytes) -> None:
        """Send data to the robot.
        
        Args:
            data: Raw bytes to send
            
        Raises:
            S1ConnectionError: If the connection is broken
        """
        ...
    
    async def receive(self, timeout: float) -> bytes:
        """Receive data from the robot.
        
        Args:
            timeout: Maximum time to wait for data in seconds
            
        Returns:
            Raw bytes received
            
        Raises:
            Timeout: If no data received within timeout
            S1ConnectionError: If the connection is broken
        """
        ...


async def verify_sdk_mode(tcp_transport: TCPTransport, timeout: float = 2.0) -> str:
    """Verify that SDK mode is enabled on the robot.
    
    Sends the 'command;' instruction to check if the robot is ready for
    external control. This is typically the first command sent after
    establishing a connection.
    
    Args:
        tcp_transport: TCP transport instance for communication
        timeout: Maximum time to wait for response in seconds
        
    Returns:
        Robot response as string (trimmed, without semicolon)
        
    Raises:
        SDKModeNotEnabled: If robot doesn't respond with 'ok'
        Timeout: If robot doesn't respond within timeout period
        MalformedResponse: If response cannot be decoded as UTF-8
        S1ConnectionError: If connection fails
        
    Example:
        >>> async with TCPTransport() as tcp:
        ...     await tcp.connect("192.168.2.1")
        ...     response = await verify_sdk_mode(tcp)
        ...     print(f"SDK verified: {response}")  # Output: "ok"
    """
    try:
        await tcp_transport.send(b"command;")
        logger.debug("Sent SDK mode verification command: 'command;'")
        
        response_bytes = await tcp_transport.receive(timeout)
        
        try:
            response = response_bytes.decode("utf-8")
        except UnicodeDecodeError as e:
            raise MalformedResponse(
                repr(response_bytes),
                f"UTF-8 decode failed: {e}"
            ) from e
        
        response_stripped = response.strip().rstrip(";").lower()
        
        if response_stripped == "ok":
            logger.info("SDK mode verified")
            return response.strip().rstrip(";")
        else:
            raise SDKModeNotEnabled(
                "Robot did not respond with 'ok'. SDK mode may not be enabled. "
                "Verify the S1 firmware hack is active and persists after reboot."
            )
            
    except asyncio.TimeoutError as e:
        raise Timeout(
            "SDK mode verification",
            timeout
        ) from e
    except (SDKModeNotEnabled, MalformedResponse, Timeout):
        raise
    except Exception as e:
        if isinstance(e, S1ConnectionError):
            raise
        raise S1ConnectionError(
            f"SDK mode verification failed: {e}"
        ) from e


async def query_firmware_version(tcp_transport: TCPTransport, timeout: float = 2.0) -> str:
    """Query the robot's firmware version.
    
    Sends the 'version;' command to retrieve firmware information.
    This is useful for health checks and compatibility verification.
    
    Args:
        tcp_transport: TCP transport instance for communication
        timeout: Maximum time to wait for response in seconds
        
    Returns:
        Full firmware version response as string
        
    Raises:
        MalformedResponse: If response starts with 'error' or cannot be decoded
        Timeout: If robot doesn't respond within timeout period
        S1ConnectionError: If connection fails
        
    Warnings:
        Logs a warning if firmware is v00.09+ which may require downgrade
        
    Example:
        >>> async with TCPTransport() as tcp:
        ...     await tcp.connect("192.168.2.1")
        ...     version = await query_firmware_version(tcp)
        ...     print(f"Firmware: {version}")
    """
    try:
        await tcp_transport.send(b"version;")
        logger.debug("Sent firmware version query: 'version;'")
        
        response_bytes = await tcp_transport.receive(timeout)
        
        try:
            response = response_bytes.decode("utf-8")
        except UnicodeDecodeError as e:
            raise MalformedResponse(
                repr(response_bytes),
                f"UTF-8 decode failed: {e}"
            ) from e
        
        response_clean = response.strip()
        
        if response_clean.lower().startswith("error"):
            raise MalformedResponse(
                response_clean,
                "Version query returned error"
            )
        
        version_match = re.search(r'v?(\d+)\.(\d+)', response_clean, re.IGNORECASE)
        if version_match:
            major = int(version_match.group(1))
            minor = int(version_match.group(2))
            
            if major > 0 or minor >= 9:
                logger.warning(
                    "Firmware v00.09+. External SDK support requires downgrade to "
                    "vulnerable version + ARB counter check. See documentation."
                )
        
        logger.debug(f"Firmware version response: {response_clean}")
        return response_clean
        
    except asyncio.TimeoutError as e:
        raise Timeout(
            "firmware version query",
            timeout
        ) from e
    except (MalformedResponse, Timeout):
        raise
    except Exception as e:
        if isinstance(e, S1ConnectionError):
            raise
        raise S1ConnectionError(
            f"Firmware version query failed: {e}"
        ) from e


async def health_check(tcp_transport: TCPTransport) -> dict[str, str]:
    """Run a quick diagnostic health check on the robot connection.
    
    Sends a 'version;' command and measures the roundtrip time to assess
    connection quality and robot responsiveness.
    
    Args:
        tcp_transport: TCP transport instance for communication
        
    Returns:
        Dictionary with health check results:
            - version: Firmware version string
            - latency_ms: Roundtrip time in milliseconds
            - status: "healthy" or "slow" (if >200ms)
            
    Raises:
        Timeout: If command fails to complete
        S1ConnectionError: If connection fails
        
    Example:
        >>> async with TCPTransport() as tcp:
        ...     await tcp.connect("192.168.2.1")
        ...     health = await health_check(tcp)
        ...     print(f"Latency: {health['latency_ms']}ms")
    """
    start_time = time.perf_counter()
    
    try:
        version = await query_firmware_version(tcp_transport)
        
        end_time = time.perf_counter()
        latency_ms = (end_time - start_time) * 1000
        
        status = "healthy" if latency_ms <= 200.0 else "slow"
        
        result = {
            "version": version,
            "latency_ms": f"{latency_ms:.2f}",
            "status": status
        }
        
        logger.info(
            f"Health check: version={version}, latency={latency_ms:.2f}ms"
        )
        
        return result
        
    except Exception as e:
        if isinstance(e, (Timeout, S1ConnectionError)):
            raise
        raise S1ConnectionError(
            f"Health check failed: {e}"
        ) from e
