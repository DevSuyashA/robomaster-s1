"""High-level async context manager for S1 robot connections.

This module provides the main public API for connecting to and controlling
the DJI Robomaster S1 robot via the SDK protocol.

Example usage:

    async def main():
        async with S1Connection(auto_detect=True) as robot:
            # Auto-detection finds robot
            # TCP connects, SDK verified, firmware checked
            print(f"Connected to {robot.robot_ip}")
            print(f"Mode: {robot.connection_mode.name}")
            
            # Send commands with appropriate timeouts
            version = await robot.query("version")
            print(f"Firmware: {version}")
            
            # Motion commands
            await robot.drive("chassis move x:0.5 y:0 z:0")
            
            # Health check
            health = await robot.health_check()
            print(f"Latency: {health['latency_ms']}ms")
        
        # Connection closed, tasks cancelled
        print("Disconnected")

    asyncio.run(main())

Explicit connection example:

    # Skip auto-detect, connect directly to known IP
    async with S1Connection(auto_detect=False, host="192.168.2.1") as robot:
        await robot.drive("blaster fire")
"""

import asyncio
import logging
import time
from typing import Any

from robomaster_s1.config import ConnectionConfig, TCP_PORT
from robomaster_s1.enums import ConnectionMode, ConnectionState
from robomaster_s1.exceptions import (
    DiscoveryFailed,
    FirmwareTooNew,
    S1ConnectionError,
    SDKModeNotEnabled,
    Timeout,
)

logger = logging.getLogger(__name__)


class CommandType:
    """Command type classification for timeout selection."""
    
    MOTION = "motion"
    READ = "read"
    WRITE = "write"


class TCPTransport:
    """Placeholder for TCP transport layer.
    
    This will be replaced with the actual implementation in a future task.
    """
    
    def __init__(self, host: str, port: int, timeout: float = 2.0):
        self.host = host
        self.port = port
        self.timeout = timeout
        self._connected = False
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
    
    async def connect(self) -> None:
        """Establish TCP connection to robot."""
        try:
            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port),
                timeout=self.timeout
            )
            self._connected = True
            logger.debug(f"TCP connected to {self.host}:{self.port}")
        except asyncio.TimeoutError:
            raise Timeout("TCP connect", self.timeout)
        except ConnectionRefusedError:
            from robomaster_s1.exceptions import ConnectionRefused
            raise ConnectionRefused(self.host, self.port)
    
    async def send(self, data: str) -> None:
        """Send data to robot."""
        if not self._connected or not self._writer:
            raise S1ConnectionError("Not connected")
        self._writer.write(data.encode())
        await self._writer.drain()
    
    async def receive(self, timeout: float | None = None) -> str:
        """Receive data from robot."""
        if not self._connected or not self._reader:
            raise S1ConnectionError("Not connected")
        
        timeout = timeout or self.timeout
        try:
            data = await asyncio.wait_for(
                self._reader.read(1024),
                timeout=timeout
            )
            return data.decode().strip()
        except asyncio.TimeoutError:
            raise Timeout("receive", timeout)
    
    async def close(self) -> None:
        """Close TCP connection."""
        if self._writer:
            self._writer.close()
            await self._writer.wait_closed()
        self._connected = False
        self._reader = None
        self._writer = None
    
    @property
    def is_connected(self) -> bool:
        """Check if TCP connection is active."""
        return self._connected


class CommandExecutor:
    """Placeholder for command execution layer.
    
    This will be replaced with the actual implementation in a future task.
    """
    
    def __init__(self, transport: TCPTransport):
        self.transport = transport
        self._history: list[dict[str, Any]] = []
    
    async def execute(self, command: str, cmd_type: str = CommandType.MOTION, timeout: float | None = None) -> str:
        """Execute a command and return the response."""
        start_time = time.time()
        
        # Ensure command ends with semicolon
        if not command.endswith(";"):
            command += ";"
        
        # Send command
        await self.transport.send(command)
        
        # Receive response
        response = await self.transport.receive(timeout)
        
        # Record in history
        elapsed = time.time() - start_time
        self._history.append({
            "command": command,
            "response": response,
            "type": cmd_type,
            "elapsed_ms": round(elapsed * 1000, 2),
            "timestamp": time.time()
        })
        
        return response
    
    def command_history(self) -> list[dict[str, Any]]:
        """Return command execution history."""
        return self._history.copy()


async def detect_connection_mode() -> tuple[str, ConnectionMode]:
    """Detect robot IP and connection mode via network discovery.
    
    This is a placeholder that will be replaced with actual UDP discovery.
    
    Returns:
        Tuple of (host, connection_mode)
    
    Raises:
        DiscoveryFailed: If no robot is found on the network
    """
    # Placeholder implementation - would use UDP broadcast/multicast discovery
    logger.debug("Starting robot discovery...")
    
    # Try common IP addresses for different modes
    common_hosts = [
        ("192.168.2.1", ConnectionMode.AP),      # AP mode default
        ("192.168.42.2", ConnectionMode.STA),    # STA mode example
        ("192.168.1.1", ConnectionMode.USB),     # USB mode example
    ]
    
    for host, mode in common_hosts:
        try:
            # Quick TCP connection test
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host, TCP_PORT),
                timeout=0.5
            )
            writer.close()
            await writer.wait_closed()
            logger.info(f"Discovered robot at {host} ({mode.name} mode)")
            return host, mode
        except (asyncio.TimeoutError, ConnectionRefusedError, OSError):
            continue
    
    raise DiscoveryFailed("No robot found on common IP addresses")


async def verify_sdk_mode(transport: TCPTransport) -> None:
    """Verify that SDK mode is enabled on the robot.
    
    Sends a test command to verify the robot responds to SDK commands.
    
    Raises:
        SDKModeNotEnabled: If robot doesn't respond to SDK commands
    """
    logger.debug("Verifying SDK mode...")
    
    try:
        # Send version command as SDK verification
        await transport.send("version;")
        response = await transport.receive(timeout=2.0)
        
        if not response or "ok" not in response.lower():
            raise SDKModeNotEnabled()
        
        logger.debug("SDK mode verified")
    except Timeout:
        raise SDKModeNotEnabled()


async def query_firmware_version(transport: TCPTransport) -> str:
    """Query the robot's firmware version.
    
    Returns:
        Firmware version string (e.g., "v00.08.01")
    """
    logger.debug("Querying firmware version...")
    
    await transport.send("version;")
    response = await transport.receive(timeout=2.0)
    
    # Parse version from response
    # Response format typically: "version v00.08.01;"
    if "v00." in response:
        # Extract version string
        parts = response.split()
        for part in parts:
            if part.startswith("v00."):
                version = part.rstrip(";")
                logger.debug(f"Firmware version: {version}")
                return version
    
    # Default fallback
    return "unknown"


async def perform_health_check(transport: TCPTransport) -> dict[str, Any]:
    """Perform health check and measure latency.
    
    Returns:
        Dictionary with health metrics including latency
    """
    logger.debug("Performing health check...")
    
    start_time = time.time()
    await transport.send("version;")
    await transport.receive(timeout=2.0)
    latency_ms = round((time.time() - start_time) * 1000, 2)
    
    return {
        "latency_ms": latency_ms,
        "status": "healthy" if latency_ms < 500 else "degraded"
    }


class S1Connection:
    """High-level async context manager for S1 robot connections.
    
    This is the main public API for users to connect to and control the
    DJI Robomaster S1 robot. It orchestrates mode detection, TCP connection,
    SDK verification, reconnection, and command execution.
    
    Attributes:
        auto_detect: Whether to automatically detect robot IP and mode
        host: Robot IP address (if known)
        port: TCP port for SDK commands (default: 40923)
        config: Connection configuration object
    """
    
    def __init__(
        self,
        auto_detect: bool = True,
        host: str | None = None,
        port: int = 40923,
        config: ConnectionConfig | None = None
    ):
        """Initialize S1 connection parameters.
        
        Args:
            auto_detect: If True, detect robot IP/mode on connect. If False,
                        use explicit host parameter.
            host: Robot IP address. If provided, auto_detect is ignored.
            port: TCP port for SDK commands (default: 40923)
            config: Optional ConnectionConfig object. If provided, overrides
                   other parameters.
        
        Raises:
            S1ConnectionError: If auto_detect=False and host=None
        """
        if not auto_detect and host is None:
            raise S1ConnectionError(
                "Must provide host when auto_detect=False. "
                "Either set auto_detect=True or provide explicit host."
            )
        
        self._auto_detect = auto_detect
        self._host = host
        self._port = port
        self._config = config
        
        # Connection state
        self._state = ConnectionState.DISCONNECTED
        self._mode = ConnectionMode.UNKNOWN
        self._transport: TCPTransport | None = None
        self._executor: CommandExecutor | None = None
        self._firmware_version = "unknown"
        
        # Background tasks
        self._heartbeat_task: asyncio.Task[None] | None = None
        
        logger.debug(f"S1Connection initialized (auto_detect={auto_detect}, host={host}, port={port})")
    
    async def __aenter__(self) -> "S1Connection":
        """Async context manager entry.
        
        Returns:
            Self for use in async with statement
        """
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type: type[BaseException] | None, exc_val: BaseException | None, exc_tb: Any) -> None:
        """Async context manager exit.
        
        Ensures clean disconnection even if exceptions occur.
        """
        await self.disconnect()
    
    async def connect(self, force_reconnect: bool = False) -> None:
        """Connect to the S1 robot.
        
        Performs the full connection sequence:
        1. Mode detection (if auto_detect enabled)
        2. TCP connection
        3. SDK mode verification
        4. Firmware version query
        5. Health check
        6. Start heartbeat task
        
        Args:
            force_reconnect: If True, disconnect and reconnect even if already connected
        
        Raises:
            S1ConnectionError: If connection fails at any stage
            DiscoveryFailed: If auto-detect fails to find robot
            SDKModeNotEnabled: If robot doesn't respond to SDK commands
            FirmwareTooNew: If firmware version is v00.09 or newer (warning only)
        """
        # Early return if already connected
        if self._state == ConnectionState.CONNECTED and not force_reconnect:
            logger.debug("Already connected, skipping connect")
            return
        
        # Disconnect if reconnecting
        if force_reconnect and self._state == ConnectionState.CONNECTED:
            await self.disconnect(graceful=True)
        
        self._state = ConnectionState.CONNECTING
        logger.info("Connecting to S1...")
        
        try:
            # Step 1: Mode detection
            if self._auto_detect and self._host is None:
                logger.debug("Auto-detect enabled, discovering robot...")
                self._host, self._mode = await detect_connection_mode()
            elif self._host:
                # Explicit host provided, assume mode is unknown
                self._mode = ConnectionMode.UNKNOWN
                logger.debug(f"Using explicit host: {self._host}")
            
            # Step 2: TCP connection
            timeout = self._config.command_timeout if self._config else 2.0
            self._transport = TCPTransport(self._host, self._port, timeout=timeout)
            await self._transport.connect()
            
            # Step 3: SDK mode verification
            await verify_sdk_mode(self._transport)
            
            # Step 4: Query firmware version
            self._firmware_version = await query_firmware_version(self._transport)
            
            # Check for firmware too new (warning, not fatal)
            if self._firmware_version.startswith("v00.09") or self._firmware_version.startswith("v00.1"):
                logger.warning(
                    f"Firmware {self._firmware_version} is v00.09 or newer. "
                    "SDK support may be limited. Consider downgrading to v00.08 or earlier."
                )
            
            # Step 5: Health check
            health = await perform_health_check(self._transport)
            latency_ms = health["latency_ms"]
            
            # Step 6: Instantiate command executor
            self._executor = CommandExecutor(self._transport)
            
            # Step 7: Start heartbeat task
            heartbeat_interval = self._config.heartbeat_interval if self._config else 15.0
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop(heartbeat_interval))
            
            # Success!
            self._state = ConnectionState.CONNECTED
            logger.info(
                f"Connected to S1 at {self._host} ({self._mode.name} mode). "
                f"Firmware: {self._firmware_version}. Latency: {latency_ms}ms"
            )
            
        except Exception as e:
            self._state = ConnectionState.FAILED
            logger.error(f"Connection failed: {e}")
            # Clean up partial connection
            if self._transport:
                await self._transport.close()
            raise
    
    async def disconnect(self, graceful: bool = True) -> None:
        """Disconnect from the S1 robot.
        
        Args:
            graceful: If True, attempt graceful shutdown. If False, force close.
        """
        if self._state == ConnectionState.DISCONNECTED:
            return
        
        logger.info("Disconnecting from S1...")
        
        # Cancel heartbeat task
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
            self._heartbeat_task = None
        
        # Close TCP connection
        if self._transport:
            await self._transport.close()
            self._transport = None
        
        self._executor = None
        self._state = ConnectionState.DISCONNECTED
        logger.info("Disconnected from S1")
    
    async def send_command(self, command: str, cmd_type: str = CommandType.MOTION) -> str:
        """Send a command to the robot.
        
        Args:
            command: Command string (e.g., "chassis move x:0.5 y:0 z:0")
            cmd_type: Command type for timeout selection (MOTION, READ, WRITE)
        
        Returns:
            Response string from robot
        
        Raises:
            S1ConnectionError: If not connected or command execution fails
        """
        if self._state != ConnectionState.CONNECTED or not self._executor:
            raise S1ConnectionError(
                "Not connected. Call `await connection.connect()` first."
            )
        
        try:
            response = await self._executor.execute(command, cmd_type=cmd_type)
            return response
        except (Timeout, S1ConnectionError) as e:
            logger.error(f"Command failed: {e}")
            # Trigger reconnection attempt
            logger.warning("Connection lost, attempting to reconnect...")
            self._state = ConnectionState.RECONNECTING
            try:
                await self.connect(force_reconnect=True)
            except Exception as reconnect_error:
                logger.error(f"Reconnection failed: {reconnect_error}")
            raise
    
    async def query(self, command: str) -> str:
        """Send a read/query command to the robot.
        
        Shorthand for send_command(command, CommandType.READ).
        
        Args:
            command: Query command string (e.g., "version")
        
        Returns:
            Response string from robot
        """
        return await self.send_command(command, cmd_type=CommandType.READ)
    
    async def drive(self, command: str) -> str:
        """Send a motion/drive command to the robot.
        
        Shorthand for send_command(command, CommandType.MOTION).
        
        Args:
            command: Motion command string (e.g., "chassis move x:0.5 y:0 z:0")
        
        Returns:
            Response string from robot
        """
        return await self.send_command(command, cmd_type=CommandType.MOTION)
    
    async def health_check(self) -> dict[str, Any]:
        """Perform health check and return diagnostic information.
        
        Returns:
            Dictionary with health metrics including:
                - latency_ms: Round-trip latency in milliseconds
                - firmware_version: Robot firmware version
                - status: "healthy" or "degraded"
        """
        if self._state != ConnectionState.CONNECTED or not self._transport:
            raise S1ConnectionError("Not connected")
        
        health = await perform_health_check(self._transport)
        health["firmware_version"] = self._firmware_version
        return health
    
    @property
    def is_connected(self) -> bool:
        """Check if connected to robot.
        
        Returns:
            True if connected, False otherwise
        """
        return self._state == ConnectionState.CONNECTED
    
    @property
    def connection_mode(self) -> ConnectionMode:
        """Get detected connection mode.
        
        Returns:
            ConnectionMode enum value (AP, STA, USB, or UNKNOWN)
        """
        return self._mode
    
    @property
    def robot_ip(self) -> str:
        """Get robot IP address.
        
        Returns:
            Robot IP address string
        
        Raises:
            S1ConnectionError: If not connected or IP unknown
        """
        if not self._host:
            raise S1ConnectionError("Robot IP unknown. Connect first.")
        return self._host
    
    def command_history(self) -> list[dict[str, Any]]:
        """Get command execution history.
        
        Returns:
            List of command records with timing and response information
        """
        if not self._executor:
            return []
        return self._executor.command_history()
    
    async def _heartbeat_loop(self, interval: float) -> None:
        """Background heartbeat task.
        
        Sends periodic version queries to keep connection alive and detect
        connection loss early.
        
        Args:
            interval: Time between heartbeats in seconds
        """
        logger.debug(f"Heartbeat task started (interval={interval}s)")
        
        while True:
            try:
                await asyncio.sleep(interval)
                
                if self._state != ConnectionState.CONNECTED or not self._transport:
                    break
                
                # Send heartbeat (version query)
                await self._transport.send("version;")
                await self._transport.receive(timeout=2.0)
                logger.debug("Heartbeat OK")
                
            except asyncio.CancelledError:
                logger.debug("Heartbeat task cancelled")
                break
            except Exception as e:
                logger.warning(f"Heartbeat failed: {e}")
                # Trigger reconnection
                if self._state == ConnectionState.CONNECTED:
                    self._state = ConnectionState.RECONNECTING
                    try:
                        await self.connect(force_reconnect=True)
                    except Exception as reconnect_error:
                        logger.error(f"Reconnection from heartbeat failed: {reconnect_error}")
                        break
