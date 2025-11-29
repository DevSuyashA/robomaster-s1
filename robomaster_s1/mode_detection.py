"""Connection mode detection for the Robomaster S1 SDK."""

import asyncio
import logging
import os
import socket
from pathlib import Path
from typing import Optional

from robomaster_s1.config import TCP_PORT, UDP_DISCOVERY_PORT
from robomaster_s1.enums import ConnectionMode
from robomaster_s1.exceptions import DiscoveryFailed

logger = logging.getLogger(__name__)


async def probe_tcp(host: str, port: int = TCP_PORT, timeout: float = 1.0) -> bool:
    """Attempt TCP connection to verify robot is reachable.
    
    Args:
        host: Target IP address
        port: TCP port (default: 40923)
        timeout: Connection timeout in seconds (default: 1.0)
    
    Returns:
        True if connection successful, False otherwise
    
    Example:
        >>> await probe_tcp("192.168.42.2")
        True
    """
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port),
            timeout=timeout
        )
        writer.close()
        await writer.wait_closed()
        return True
    except (asyncio.TimeoutError, OSError, ConnectionError):
        return False


def _check_interface_in_subnet(subnet_prefix: str) -> bool:
    """Check if host has a network interface in the given subnet.
    
    Args:
        subnet_prefix: Network prefix to check (e.g., "192.168.42")
    
    Returns:
        True if an interface exists in the subnet
    """
    try:
        hostname = socket.gethostname()
        addr_info = socket.getaddrinfo(hostname, None, socket.AF_INET)
        
        for info in addr_info:
            ip_addr = info[4][0]
            if ip_addr.startswith(subnet_prefix):
                return True
        
        return False
    except (OSError, socket.gaierror):
        return False


class _UDPDiscoveryListener:
    """UDP discovery listener for STA mode robot detection."""
    
    def __init__(self, port: int = UDP_DISCOVERY_PORT):
        """Initialize UDP listener.
        
        Args:
            port: UDP port to listen on (default: 40926)
        """
        self.port = port
        self._transport: Optional[asyncio.DatagramTransport] = None
        self._discovered_ip: Optional[str] = None
        self._future: Optional[asyncio.Future[Optional[str]]] = None
    
    async def listen(self, timeout: float = 5.0) -> Optional[str]:
        """Listen for UDP broadcast from robot.
        
        Args:
            timeout: Listen duration in seconds (default: 5.0)
        
        Returns:
            Discovered robot IP address, or None if not found
        
        Example:
            >>> listener = _UDPDiscoveryListener()
            >>> robot_ip = await listener.listen(5.0)
            >>> print(robot_ip)
            192.168.1.100
        """
        loop = asyncio.get_running_loop()
        self._future = loop.create_future()
        
        try:
            self._transport, _ = await loop.create_datagram_endpoint(
                lambda: _UDPDiscoveryProtocol(self._on_discovery),
                local_addr=("0.0.0.0", self.port),
                reuse_port=True
            )
            
            try:
                return await asyncio.wait_for(self._future, timeout=timeout)
            except asyncio.TimeoutError:
                return None
        except (OSError, asyncio.TimeoutError) as e:
            logger.debug(f"UDP discovery listen failed: {e}")
            return None
        finally:
            if self._transport:
                self._transport.close()
    
    def _on_discovery(self, ip_addr: str) -> None:
        """Callback when robot is discovered.
        
        Args:
            ip_addr: Discovered robot IP address
        """
        if self._future and not self._future.done():
            self._future.set_result(ip_addr)


class _UDPDiscoveryProtocol(asyncio.DatagramProtocol):
    """Protocol handler for UDP discovery packets."""
    
    def __init__(self, callback):
        """Initialize protocol with discovery callback.
        
        Args:
            callback: Function to call with discovered IP
        """
        self.callback = callback
    
    def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
        """Handle received UDP datagram.
        
        Args:
            data: Received packet data
            addr: Source address tuple (host, port)
        """
        try:
            ip_addr = addr[0]
            if self._is_valid_robot_packet(data, ip_addr):
                logger.debug(f"Valid robot discovery packet from {ip_addr}")
                self.callback(ip_addr)
        except Exception as e:
            logger.debug(f"Error processing discovery packet: {e}")
    
    def _is_valid_robot_packet(self, data: bytes, ip_addr: str) -> bool:
        """Validate if packet is from a Robomaster S1.
        
        Args:
            data: Packet payload
            ip_addr: Source IP address
        
        Returns:
            True if packet appears to be from an S1 robot
        """
        if not data:
            return False
        
        try:
            decoded = data.decode("utf-8", errors="ignore")
            return bool(decoded and ip_addr)
        except Exception:
            return False


def _get_cached_sta_ip() -> Optional[str]:
    """Load last known STA mode IP from cache file.
    
    Returns:
        Cached IP address, or None if not available
    """
    try:
        cache_dir = Path.home() / ".robomaster_s1"
        cache_file = cache_dir / "last_ip"
        
        if cache_file.exists():
            ip_addr = cache_file.read_text().strip()
            if ip_addr:
                logger.debug(f"Found cached STA IP: {ip_addr}")
                return ip_addr
    except Exception as e:
        logger.debug(f"Failed to read cached IP: {e}")
    
    return None


def _save_cached_sta_ip(ip_addr: str) -> None:
    """Save STA mode IP to cache file for future use.
    
    Args:
        ip_addr: IP address to cache
    """
    try:
        cache_dir = Path.home() / ".robomaster_s1"
        cache_dir.mkdir(parents=True, exist_ok=True)
        
        cache_file = cache_dir / "last_ip"
        cache_file.write_text(ip_addr)
        logger.debug(f"Cached STA IP: {ip_addr}")
    except Exception as e:
        logger.debug(f"Failed to cache IP: {e}")


async def _detect_usb_mode() -> Optional[str]:
    """Detect USB-RNDIS connection.
    
    Returns:
        Robot IP if detected, None otherwise
    """
    logger.debug("Checking for USB-RNDIS connection...")
    
    if _check_interface_in_subnet("192.168.42"):
        logger.debug("Found interface in 192.168.42.0/24 subnet")
        
        if await probe_tcp("192.168.42.2", TCP_PORT, timeout=1.0):
            logger.info("USB-RNDIS detected at 192.168.42.2")
            return "192.168.42.2"
    
    logger.debug("USB-RNDIS not detected")
    return None


async def _detect_sta_mode() -> Optional[str]:
    """Detect STA mode connection via UDP discovery.
    
    Returns:
        Robot IP if detected, None otherwise
    """
    logger.debug("Attempting STA mode discovery via UDP...")
    
    cached_ip = _get_cached_sta_ip()
    if cached_ip:
        logger.debug(f"Trying cached STA IP: {cached_ip}")
        if await probe_tcp(cached_ip, TCP_PORT, timeout=1.0):
            logger.info(f"STA mode robot found at cached IP: {cached_ip}")
            return cached_ip
    
    listener = _UDPDiscoveryListener()
    discovered_ip = await listener.listen(timeout=5.0)
    
    if discovered_ip:
        if await probe_tcp(discovered_ip, TCP_PORT, timeout=1.0):
            logger.info(f"STA mode robot discovered via UDP: {discovered_ip}")
            _save_cached_sta_ip(discovered_ip)
            return discovered_ip
    
    logger.debug("STA mode not detected")
    return None


async def _detect_ap_mode() -> Optional[str]:
    """Detect AP mode connection.
    
    Returns:
        Robot IP if detected, None otherwise
    """
    logger.debug("Checking for AP mode connection...")
    
    if _check_interface_in_subnet("192.168.2"):
        logger.debug("Found interface in 192.168.2.0/24 subnet")
        
        if await probe_tcp("192.168.2.1", TCP_PORT, timeout=1.0):
            logger.info("AP mode detected at 192.168.2.1")
            return "192.168.2.1"
    
    logger.debug("AP mode not detected")
    return None


async def _prompt_user_for_mode() -> tuple[ConnectionMode, str]:
    """Prompt user to select connection mode manually.
    
    Returns:
        Tuple of (ConnectionMode, robot_ip)
    
    Raises:
        DiscoveryFailed: If user aborts or provides invalid input
    """
    logger.debug("Prompting user for connection mode selection...")
    
    try:
        prompt = (
            "\nAuto-detection failed. Choose connection mode:\n"
            "  (A)P mode - Robot creates Wi-Fi network (192.168.2.1)\n"
            "  (S)TA mode - Robot on existing network (UDP discovery)\n"
            "  (U)SB mode - Direct USB connection (192.168.42.2)\n"
            "  (M)anual - Enter custom IP address\n"
            "Enter choice [A/S/U/M]: "
        )
        
        choice = await asyncio.to_thread(input, prompt)
        choice = choice.strip().upper()
        
        if choice == "A":
            logger.info("User selected AP mode")
            return (ConnectionMode.AP, "192.168.2.1")
        
        elif choice == "S":
            logger.info("User selected STA mode, attempting discovery...")
            discovered_ip = await _detect_sta_mode()
            
            if not discovered_ip:
                ip_prompt = "Enter robot IP address: "
                custom_ip = await asyncio.to_thread(input, ip_prompt)
                custom_ip = custom_ip.strip()
                
                if not custom_ip:
                    raise DiscoveryFailed("No IP address provided")
                
                discovered_ip = custom_ip
            
            return (ConnectionMode.STA, discovered_ip)
        
        elif choice == "U":
            logger.info("User selected USB mode")
            return (ConnectionMode.USB, "192.168.42.2")
        
        elif choice == "M":
            logger.info("User selected manual IP entry")
            ip_prompt = "Enter robot IP address: "
            custom_ip = await asyncio.to_thread(input, ip_prompt)
            custom_ip = custom_ip.strip()
            
            if not custom_ip:
                raise DiscoveryFailed("No IP address provided")
            
            return (ConnectionMode.UNKNOWN, custom_ip)
        
        else:
            raise DiscoveryFailed(f"Invalid choice: {choice}")
    
    except (KeyboardInterrupt, EOFError):
        raise DiscoveryFailed("User aborted connection mode selection")


async def detect_connection_mode() -> tuple[ConnectionMode, str]:
    """Auto-detect S1 connection method using heuristic priority.
    
    Detection priority order:
        1. USB-RNDIS (192.168.42.0/24) - Highest priority
        2. STA mode (UDP discovery) - Medium priority
        3. AP mode (192.168.2.0/24) - Lower priority
        4. User prompt - Fallback
    
    Returns:
        Tuple of (ConnectionMode, robot_ip)
    
    Raises:
        DiscoveryFailed: If detection fails and user aborts
    
    Example:
        >>> mode, ip = await detect_connection_mode()
        >>> print(f"Detected {mode.name} mode, robot at {ip}")
        Detected USB mode, robot at 192.168.42.2
    """
    logger.info("Starting connection mode detection...")
    
    usb_ip = await _detect_usb_mode()
    if usb_ip:
        return (ConnectionMode.USB, usb_ip)
    
    sta_ip = await _detect_sta_mode()
    if sta_ip:
        return (ConnectionMode.STA, sta_ip)
    
    ap_ip = await _detect_ap_mode()
    if ap_ip:
        return (ConnectionMode.AP, ap_ip)
    
    logger.warning("All auto-detection methods failed")
    return await _prompt_user_for_mode()
