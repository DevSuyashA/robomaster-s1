"""UDP broadcast discovery for Robomaster S1 in STA mode."""

import asyncio
import re
from types import TracebackType
from typing import Optional, Type

from robomaster_s1.config import UDP_DISCOVERY_PORT
from robomaster_s1.exceptions import DiscoveryFailed, MalformedResponse, Timeout


class UDPDiscoveryListener:
    """UDP broadcast listener for discovering S1 robots in STA mode.
    
    The S1 broadcasts its IP address on UDP port 40926 when in STA mode,
    allowing automatic discovery without manual IP configuration.
    
    Usage:
        async with UDPDiscoveryListener() as listener:
            robot_ip = await listener.discover(timeout=5.0)
            print(f"Found robot at {robot_ip}")
    
    Example:
        listener = UDPDiscoveryListener()
        try:
            robot_ip = await listener.discover(timeout=5.0)
            print(f"Found robot at {robot_ip}")
        except Timeout:
            print("No robot broadcast received, try AP mode or manual IP")
    """
    
    def __init__(self) -> None:
        """Initialize the UDP discovery listener."""
        self._transport: Optional[asyncio.DatagramTransport] = None
        self._protocol: Optional["_DiscoveryProtocol"] = None
    
    async def __aenter__(self) -> "UDPDiscoveryListener":
        """Enter async context manager."""
        return self
    
    async def __aexit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc_val: Optional[BaseException],
        exc_tb: Optional[TracebackType],
    ) -> None:
        """Exit async context manager and cleanup resources."""
        await self.close()
    
    async def discover(self, timeout: float = 5.0) -> str:
        """Listen for UDP broadcast and return robot IP address.
        
        Blocks until a valid broadcast is received or timeout expires.
        The S1 broadcasts packets containing: "robot ip 192.168.x.x"
        
        Args:
            timeout: Maximum time to wait for a broadcast in seconds
        
        Returns:
            The discovered robot IP address as a string
        
        Raises:
            Timeout: No broadcast received within the timeout period
            MalformedResponse: Received packet has invalid format
            DiscoveryFailed: Socket error occurred (port in use, permission denied, etc.)
        """
        try:
            loop = asyncio.get_running_loop()
            
            self._protocol = _DiscoveryProtocol()
            self._transport, _ = await loop.create_datagram_endpoint(
                lambda: self._protocol,
                local_addr=("0.0.0.0", UDP_DISCOVERY_PORT),
            )
            
            try:
                robot_ip = await asyncio.wait_for(
                    self._protocol.wait_for_discovery(),
                    timeout=timeout,
                )
                return robot_ip
            except asyncio.TimeoutError:
                raise Timeout(
                    operation="UDP discovery",
                    timeout_seconds=timeout,
                )
        except OSError as e:
            raise DiscoveryFailed(
                f"Socket error: {e.strerror or str(e)}. "
                "Check if port is in use or permissions are insufficient."
            )
        finally:
            await self.close()
    
    async def close(self) -> None:
        """Close the UDP socket and cleanup resources."""
        if self._transport is not None:
            self._transport.close()
            self._transport = None
        self._protocol = None


class _DiscoveryProtocol(asyncio.DatagramProtocol):
    """Internal protocol handler for UDP discovery broadcasts."""
    
    MAX_PACKET_SIZE = 1024
    
    def __init__(self) -> None:
        """Initialize the protocol handler."""
        self._future: asyncio.Future[str] = asyncio.Future()
    
    def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
        """Handle received UDP datagram.
        
        Args:
            data: Received packet data
            addr: Source address (host, port) tuple
        """
        if self._future.done():
            return
        
        try:
            if len(data) > self.MAX_PACKET_SIZE:
                self._future.set_exception(
                    MalformedResponse(
                        response=f"<packet too large: {len(data)} bytes>",
                        reason="exceeds 1024 byte limit",
                    )
                )
                return
            
            message = data.decode("utf-8").strip()
            
            robot_ip = self._parse_discovery_packet(message)
            self._future.set_result(robot_ip)
        except UnicodeDecodeError:
            self._future.set_exception(
                MalformedResponse(
                    response=data.hex(),
                    reason="not valid UTF-8",
                )
            )
        except MalformedResponse as e:
            self._future.set_exception(e)
    
    def error_received(self, exc: Exception) -> None:
        """Handle protocol errors.
        
        Args:
            exc: The error that occurred
        """
        if not self._future.done():
            self._future.set_exception(
                DiscoveryFailed(f"Protocol error: {exc}")
            )
    
    async def wait_for_discovery(self) -> str:
        """Wait for a discovery packet to be received.
        
        Returns:
            The discovered robot IP address
        
        Raises:
            MalformedResponse: Invalid packet format
            DiscoveryFailed: Protocol error
        """
        return await self._future
    
    @staticmethod
    def _parse_discovery_packet(message: str) -> str:
        """Parse the discovery broadcast packet.
        
        Expected format: "robot ip 192.168.x.x"
        
        Args:
            message: The decoded packet message
        
        Returns:
            The extracted and validated IP address
        
        Raises:
            MalformedResponse: Packet format is invalid or IP is malformed
        """
        if not message.startswith("robot ip "):
            raise MalformedResponse(
                response=message,
                reason="packet does not start with 'robot ip '",
            )
        
        parts = message.split()
        if len(parts) < 3:
            raise MalformedResponse(
                response=message,
                reason="packet missing IP address after 'robot ip'",
            )
        
        ip_address = parts[-1]
        
        if not _is_valid_ip(ip_address):
            raise MalformedResponse(
                response=message,
                reason=f"invalid IP address format: {ip_address}",
            )
        
        return ip_address


def _is_valid_ip(ip: str) -> bool:
    """Validate IP address format.
    
    Checks for basic IPv4 format: 4 octets separated by dots,
    each octet in range 0-255.
    
    Args:
        ip: The IP address string to validate
    
    Returns:
        True if valid IPv4 format, False otherwise
    """
    if not re.match(r"^\d+\.\d+\.\d+\.\d+$", ip):
        return False
    
    try:
        octets = [int(octet) for octet in ip.split(".")]
        return all(0 <= octet <= 255 for octet in octets)
    except ValueError:
        return False
