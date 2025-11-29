"""Reconnection logic with exponential backoff and jitter for the Robomaster S1 SDK."""

import asyncio
import logging
import random
import time
from typing import Awaitable, Callable

from robomaster_s1.config import BackoffPolicy
from robomaster_s1.exceptions import S1ConnectionError


logger = logging.getLogger(__name__)


class ReconnectionManager:
    """Manages reconnection attempts with configurable exponential backoff.
    
    This class provides robust connection retry logic with exponential backoff
    and jitter to prevent synchronized reconnection storms. It tracks the state
    of reconnection attempts and provides mechanisms for other coroutines to
    wait for reconnection to complete.
    
    The default backoff curve (with 10% jitter):
    - Attempt 1: ~1.0s (0.9-1.1s)
    - Attempt 2: ~2.0s (1.8-2.2s)
    - Attempt 3: ~4.0s (3.6-4.4s)
    - Attempt 4: ~8.0s (7.2-8.8s)
    - Attempt 5: ~16.0s (14.4-17.6s)
    - Attempt 6: ~30.0s (27.0-33.0s, capped at max_delay)
    - Attempts 7-10: ~30.0s each (capped)
    
    Example usage:
        ```python
        async def connect_to_robot():
            async with TCPTransport() as tcp:
                await tcp.connect("192.168.2.1")
                await verify_sdk_mode(tcp)
        
        manager = ReconnectionManager(
            BackoffPolicy(initial_delay=1.0, max_attempts=10)
        )
        
        try:
            await manager.attempt_connect(connect_to_robot)
            print("Connected!")
        except S1ConnectionError as e:
            print(f"Failed after retries: {e}")
        ```
    
    Attributes:
        attempt_count: Current attempt number (0 when not reconnecting, 1-based during reconnection)
    """
    
    def __init__(self, policy: BackoffPolicy = BackoffPolicy()) -> None:
        """Initialize the reconnection manager.
        
        Args:
            policy: Backoff policy configuration with settings for:
                - initial_delay: Initial delay before first retry (default: 1.0s)
                - multiplier: Factor to multiply delay by for each retry (default: 2.0)
                - max_delay: Maximum delay between retries (default: 30.0s)
                - max_attempts: Maximum number of retry attempts (default: 10)
                - jitter_percent: Random jitter as percentage of delay (default: 10%)
        """
        self._policy = policy
        self._attempt_count = 0
        self._reconnection_event = asyncio.Event()
        self._is_reconnecting = False
        self._start_time: float | None = None
        self._logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    @property
    def attempt_count(self) -> int:
        """Get the current attempt number.
        
        Returns:
            Current attempt number (0 when not reconnecting, 1-based during reconnection)
        """
        return self._attempt_count
    
    async def attempt_connect(self, connect_fn: Callable[[], Awaitable[None]]) -> None:
        """Attempt to connect with exponential backoff retry logic.
        
        This method wraps the provided connection function and implements a retry
        loop with exponential backoff and jitter. On each attempt:
        1. Call the provided connect_fn()
        2. If it succeeds, reset state and log success
        3. If it fails, log the failure and wait before retrying
        4. Apply exponential backoff: delay = min(initial_delay * (multiplier ** attempt), max_delay)
        5. Add random jitter to prevent synchronized reconnection storms
        
        Args:
            connect_fn: Async function that performs the connection. Should raise
                an exception if the connection fails.
        
        Raises:
            S1ConnectionError: If all retry attempts are exhausted without success.
                The exception includes total time elapsed and diagnostic suggestions.
        
        Example:
            ```python
            async def my_connect():
                # Your connection logic here
                await some_connection_operation()
            
            manager = ReconnectionManager()
            await manager.attempt_connect(my_connect)
            ```
        """
        self._is_reconnecting = True
        self._reconnection_event.clear()
        self._start_time = time.time()
        self._attempt_count = 0
        
        last_exception: Exception | None = None
        
        for attempt in range(self._policy.max_attempts):
            self._attempt_count = attempt + 1
            
            try:
                self._logger.info(
                    f"Connection attempt {self._attempt_count}/{self._policy.max_attempts}"
                )
                await connect_fn()
                
                # Success!
                elapsed = time.time() - self._start_time
                self._logger.info(
                    f"Connected successfully after {self._attempt_count} attempt(s) "
                    f"in {elapsed:.2f}s"
                )
                self._attempt_count = 0
                self._is_reconnecting = False
                self._reconnection_event.set()
                return
                
            except Exception as e:
                last_exception = e
                self._logger.warning(
                    f"Connection attempt {self._attempt_count}/{self._policy.max_attempts} "
                    f"failed: {type(e).__name__}: {e}"
                )
                
                # If this was the last attempt, raise the error
                if self._attempt_count >= self._policy.max_attempts:
                    break
                
                # Calculate backoff delay
                base_delay = min(
                    self._policy.initial_delay * (self._policy.multiplier ** attempt),
                    self._policy.max_delay
                )
                
                # Add jitter
                jitter_factor = 1.0 + random.uniform(
                    -self._policy.jitter_percent / 100.0,
                    self._policy.jitter_percent / 100.0
                )
                wait_time = base_delay * jitter_factor
                
                # Log next retry
                next_attempt_time = time.time() + wait_time
                self._logger.info(
                    f"Waiting {wait_time:.2f}s before attempt "
                    f"{self._attempt_count + 1}/{self._policy.max_attempts}"
                )
                
                await asyncio.sleep(wait_time)
        
        # All attempts exhausted
        total_time = time.time() - self._start_time
        self._is_reconnecting = False
        self._reconnection_event.set()  # Unblock any waiters with the exception
        
        error_msg = (
            f"Max reconnection attempts exhausted after {total_time:.1f}s. "
            f"Check: robot power, SDK mode enabled, firmware version, ARB counter."
        )
        
        self._logger.error(error_msg)
        raise S1ConnectionError(error_msg) from last_exception
    
    async def wait_for_reconnection(self) -> None:
        """Wait for the current reconnection loop to complete.
        
        This method blocks until the current reconnection attempt succeeds or
        fails completely. Other coroutines can call this to pause execution
        while reconnection is in progress.
        
        If reconnection succeeds, this method returns normally.
        If reconnection fails (max attempts exhausted), the exception from
        attempt_connect() will be propagated to callers of that method.
        
        Example:
            ```python
            # In one coroutine
            await manager.attempt_connect(connect_fn)
            
            # In another coroutine
            await manager.wait_for_reconnection()
            # Continues when connection is restored
            ```
        """
        if not self._is_reconnecting:
            # Not currently reconnecting, nothing to wait for
            return
        
        await self._reconnection_event.wait()
    
    def reset(self) -> None:
        """Manually reset the reconnection state.
        
        This clears the attempt count and resets internal state. Useful for
        user-triggered reconnect operations or when you want to start fresh
        after a successful connection that later disconnects.
        
        Example:
            ```python
            # Reset state after a graceful disconnect
            manager.reset()
            # Now attempt_connect will start from attempt 1
            await manager.attempt_connect(connect_fn)
            ```
        """
        self._attempt_count = 0
        self._is_reconnecting = False
        self._reconnection_event.clear()
        self._start_time = None
        self._logger.debug("Reconnection state reset")
