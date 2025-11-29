"""Low-level async TCP transport for Robomaster S1 control commands."""

import asyncio
from typing import Optional

from robomaster_s1.exceptions import ConnectionRefused, S1ConnectionError, Timeout


class TCPTransport:
    """Async TCP transport for port 40923 control commands.
    
    Provides low-level socket operations for sending and receiving UTF-8
    encoded commands and responses that use semicolon terminators.
    
    Usage Example:
        ```python
        async with TCPTransport() as tcp:
            await tcp.connect("192.168.2.1")
            await tcp.send(b"version;")
            response = await tcp.receive(timeout=2.0)  # b"Robot Version: ..."
        ```
    
    Protocol Details:
        - Commands are UTF-8 encoded ASCII text ending with `;` (e.g., `command;`)
        - Responses are also UTF-8 text ending with `;`
        - Success response: `ok;`
        - Error response: may contain `error:` prefix or other strings
        - No framing beyond semicolon terminator
    """

    def __init__(self, default_timeout: float = 2.0) -> None:
        """Initialize the TCP transport.
        
        Args:
            default_timeout: Default timeout for socket operations in seconds
        """
        self._reader: Optional[asyncio.StreamReader] = None
        self._writer: Optional[asyncio.StreamWriter] = None
        self._default_timeout = default_timeout

    @property
    def is_connected(self) -> bool:
        """Return current connection state.
        
        Returns:
            True if the connection is active, False otherwise
        """
        return (
            self._writer is not None
            and not self._writer.is_closing()
            and self._reader is not None
        )

    async def connect(self, host: str, port: int = 40923) -> None:
        """Open TCP connection to the robot.
        
        Args:
            host: IP address or hostname of the robot
            port: TCP port for SDK commands (default: 40923)
            
        Raises:
            ConnectionRefused: If connection is rejected by the robot
            S1ConnectionError: If already connected
        """
        if self.is_connected:
            raise S1ConnectionError("Already connected")

        try:
            self._reader, self._writer = await asyncio.open_connection(host, port)
        except (ConnectionRefusedError, OSError) as e:
            raise ConnectionRefused(host, port) from e

    async def disconnect(self) -> None:
        """Close the TCP socket gracefully.
        
        Ensures the connection is properly closed and resources are cleaned up.
        Safe to call even if not connected.
        """
        if self._writer is not None:
            try:
                self._writer.close()
                await self._writer.wait_closed()
            except Exception:
                pass
            finally:
                self._writer = None
                self._reader = None

    async def send(self, payload: bytes) -> None:
        """Send raw bytes over the TCP connection.
        
        Args:
            payload: Raw bytes to send (should not be empty)
            
        Raises:
            S1ConnectionError: If not connected or payload is empty
        """
        if not payload:
            raise S1ConnectionError("Cannot send empty payload")

        if not self.is_connected:
            raise S1ConnectionError("Not connected")

        try:
            self._writer.write(payload)
            await self._writer.drain()
        except Exception as e:
            await self.disconnect()
            raise S1ConnectionError("Connection lost") from e

    async def receive(self, timeout: Optional[float] = None) -> bytes:
        """Block until bytes are received or timeout occurs.
        
        Args:
            timeout: Maximum time to wait for data in seconds.
                    If None, uses the default timeout.
            
        Returns:
            Received bytes from the socket
            
        Raises:
            S1ConnectionError: If not connected or connection lost
            Timeout: If no data received within timeout period
        """
        if not self.is_connected:
            raise S1ConnectionError("Not connected")

        timeout_value = timeout if timeout is not None else self._default_timeout

        try:
            data = await asyncio.wait_for(
                self._reader.read(4096), timeout=timeout_value
            )
            if not data:
                await self.disconnect()
                raise S1ConnectionError("Connection lost")
            return data
        except asyncio.TimeoutError as e:
            raise Timeout("receive", timeout_value) from e
        except Exception as e:
            await self.disconnect()
            raise S1ConnectionError("Connection lost") from e

    async def __aenter__(self) -> "TCPTransport":
        """Enter async context manager.
        
        Returns:
            Self for use in async with statements
        """
        return self

    async def __aexit__(
        self,
        exc_type: Optional[type],
        exc_val: Optional[BaseException],
        exc_tb: Optional[object],
    ) -> None:
        """Exit async context manager and ensure cleanup.
        
        Args:
            exc_type: Exception type if an exception was raised
            exc_val: Exception value if an exception was raised
            exc_tb: Exception traceback if an exception was raised
        """
        await self.disconnect()
