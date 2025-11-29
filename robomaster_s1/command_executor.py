"""Command execution layer with per-command timeout profiles."""

import asyncio
import logging
import time
from collections import deque
from enum import Enum, auto
from typing import Protocol

from robomaster_s1.config import TimeoutProfile
from robomaster_s1.exceptions import MalformedResponse, S1ConnectionError, Timeout

logger = logging.getLogger(__name__)


class TCPTransport(Protocol):
    """Protocol defining the interface for TCP transport layer."""

    async def send(self, data: bytes) -> None:
        """Send data over the TCP connection."""
        ...

    async def receive(self, timeout: float) -> bytes:
        """Receive data from the TCP connection with timeout."""
        ...


class CommandType(Enum):
    """Type of command being executed."""

    READ = auto()
    """Queries, health checks (version, battery, etc.)"""

    MOTION = auto()
    """Movement, firing, LED control"""

    SYSTEM = auto()
    """Status, diagnostics"""


class CommandExecutor:
    """Wraps TCPTransport to provide higher-level command interface with timeout management.
    
    Tracks command history and latency for monitoring connection quality.
    
    Usage Example:
        ```python
        async with TCPTransport() as tcp:
            await tcp.connect("192.168.2.1")
            
            executor = CommandExecutor(tcp)
            
            # Query (1-2s timeout)
            version = await executor.query("version")
            print(f"Version: {version}")
            
            # Motion command (3-5s timeout)
            await executor.drive("chassis move x:0.5 y:0 z:0.5")
            
            # Check history
            print(executor.command_history())  # List of recent commands + latencies
            print(f"Avg latency: {executor.avg_latency()}ms")
        ```
    """

    def __init__(
        self, tcp: TCPTransport, timeout_profile: TimeoutProfile = TimeoutProfile()
    ) -> None:
        """Initialize the command executor.
        
        Args:
            tcp: TCPTransport instance for sending and receiving data
            timeout_profile: Timeout configuration for different operation types
        """
        self._tcp = tcp
        self._timeout_profile = timeout_profile
        self._history: deque[dict[str, object]] = deque(maxlen=100)

    async def execute(
        self, command: str, command_type: CommandType = CommandType.MOTION
    ) -> str:
        """Execute a command with appropriate timeout based on command type.
        
        Args:
            command: Command string to send to the robot
            command_type: Type of command (READ, MOTION, or SYSTEM)
        
        Returns:
            Response string from the robot (trimmed, without semicolon)
        
        Raises:
            Timeout: If the command times out
            MalformedResponse: If the response is invalid or empty
            S1ConnectionError: If there's a connection error
        """
        # Format command with semicolon if not present
        formatted_command = command if command.endswith(";") else f"{command};"

        # Select timeout based on command type
        if command_type == CommandType.READ:
            timeout = self._timeout_profile.read_timeout
        else:  # MOTION or SYSTEM
            timeout = self._timeout_profile.motion_timeout

        # Track start time for latency measurement
        start_time = time.perf_counter()
        success = False
        response_str = ""

        try:
            # Send UTF-8 encoded command via TCP
            logger.debug(
                f"Sending command: {formatted_command!r} (type={command_type.name}, timeout={timeout}s)"
            )
            encoded_command = formatted_command.encode("utf-8")
            await self._tcp.send(encoded_command)

            # Await response with timeout
            try:
                response_bytes = await asyncio.wait_for(
                    self._tcp.receive(timeout), timeout=timeout
                )
            except asyncio.TimeoutError:
                logger.error(
                    f"Command timeout after {timeout}s: {formatted_command!r}"
                )
                raise Timeout(f"command execution: {formatted_command!r}", timeout)

            # Parse response
            response_str = self._parse_response(response_bytes)
            logger.debug(f"Received response: {response_str!r}")

            success = True
            return response_str

        except S1ConnectionError:
            # Already logged and formatted, just re-raise
            raise
        except OSError as e:
            # Connection error (TCP disconnected)
            logger.error(f"TCP connection error during command: {e}")
            raise S1ConnectionError(
                f"TCP connection error during command execution: {e}. "
                "Connection may have been lost. Try reconnecting to the robot."
            ) from e
        finally:
            # Calculate latency and record in history
            end_time = time.perf_counter()
            latency_ms = (end_time - start_time) * 1000

            history_entry: dict[str, object] = {
                "timestamp": end_time,
                "command": formatted_command,
                "response": response_str,
                "latency_ms": latency_ms,
                "success": success,
            }
            self._history.append(history_entry)

            logger.debug(
                f"Command completed: success={success}, latency={latency_ms:.2f}ms"
            )

    def _parse_response(self, response_bytes: bytes) -> str:
        """Parse and validate response from robot.
        
        Args:
            response_bytes: Raw bytes received from robot
        
        Returns:
            Parsed response string (trimmed, without semicolon)
        
        Raises:
            MalformedResponse: If response is invalid or indicates an error
        """
        # Decode UTF-8 bytes to string
        try:
            response_str = response_bytes.decode("utf-8")
        except UnicodeDecodeError as e:
            logger.error(f"Failed to decode response as UTF-8: {response_bytes!r}")
            raise MalformedResponse(
                response_bytes.hex(), "Invalid UTF-8 encoding"
            ) from e

        # Strip whitespace and semicolon suffix
        response_str = response_str.strip()
        if response_str.endswith(";"):
            response_str = response_str[:-1].strip()

        # Check for empty response
        if not response_str:
            logger.error("Received empty response from robot")
            raise MalformedResponse("", "Empty response from robot")

        # Check for error responses
        if response_str.lower().startswith("error") or response_str.startswith("ERR"):
            logger.error(f"Robot returned error response: {response_str!r}")
            raise MalformedResponse(
                response_str, "Robot returned error response (protocol error)"
            )

        return response_str

    async def query(self, command: str) -> str:
        """Execute a query command (READ type).
        
        Shorthand for execute(command, CommandType.READ).
        Used for version, battery, and other read operations.
        
        Args:
            command: Query command to send
        
        Returns:
            Response string from the robot
        """
        return await self.execute(command, CommandType.READ)

    async def drive(self, command: str) -> str:
        """Execute a motion command (MOTION type).
        
        Shorthand for execute(command, CommandType.MOTION).
        Used for chassis movement, blaster firing, LED control, etc.
        
        Args:
            command: Motion command to send
        
        Returns:
            Response string from the robot
        """
        return await self.execute(command, CommandType.MOTION)

    def command_history(self) -> list[dict[str, object]]:
        """Return list of recent commands executed.
        
        Returns:
            List of command history entries, each containing:
            - timestamp: Time when command completed (as float)
            - command: Command string that was sent
            - response: Response received from robot
            - latency_ms: Round-trip latency in milliseconds
            - success: Whether the command succeeded
        """
        return list(self._history)

    def avg_latency(self) -> float:
        """Calculate average round-trip latency from command history.
        
        Returns:
            Average latency in milliseconds, or 0.0 if no history
        """
        if not self._history:
            return 0.0

        total_latency = sum(
            entry["latency_ms"]
            for entry in self._history
            if isinstance(entry["latency_ms"], (int, float))
        )
        count = len(self._history)

        return total_latency / count if count > 0 else 0.0
