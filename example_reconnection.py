#!/usr/bin/env python3
"""Example demonstrating ReconnectionManager usage."""

import asyncio
import logging
from robomaster_s1 import ReconnectionManager, BackoffPolicy, S1ConnectionError

# Configure logging to see the reconnection attempts
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


class RobotSimulator:
    """Simulates a robot that may be temporarily unavailable."""
    
    def __init__(self):
        self.attempt_counter = 0
    
    async def connect(self):
        """Simulates connecting to a robot."""
        self.attempt_counter += 1
        
        # Simulate the robot being unavailable for the first 3 attempts
        if self.attempt_counter < 4:
            raise ConnectionError(f"Robot not responding (attempt {self.attempt_counter})")
        
        # Simulate successful connection
        print("✓ Successfully connected to robot at 192.168.2.1:40923")


async def main():
    """Main example demonstrating different reconnection scenarios."""
    
    print("=" * 70)
    print("Example 1: Connection succeeds after retries")
    print("=" * 70)
    
    # Create a robot simulator
    robot = RobotSimulator()
    
    # Create a reconnection manager with custom policy
    manager = ReconnectionManager(
        BackoffPolicy(
            initial_delay=1.0,
            multiplier=2.0,
            max_delay=30.0,
            max_attempts=10,
            jitter_percent=10
        )
    )
    
    try:
        await manager.attempt_connect(robot.connect)
        print(f"Connection established! Attempts made: {robot.attempt_counter}")
    except S1ConnectionError as e:
        print(f"Failed to connect: {e}")
    
    print("\n" + "=" * 70)
    print("Example 2: Connection fails after all retries")
    print("=" * 70)
    
    # Reset for next example
    manager.reset()
    
    async def always_fails():
        raise ConnectionError("Robot is powered off")
    
    # Use a shorter retry policy for this example
    manager_short = ReconnectionManager(
        BackoffPolicy(
            initial_delay=0.5,
            max_attempts=3,
            jitter_percent=10
        )
    )
    
    try:
        await manager_short.attempt_connect(always_fails)
    except S1ConnectionError as e:
        print(f"✓ Expected failure caught: {e}")
    
    print("\n" + "=" * 70)
    print("Example 3: Using wait_for_reconnection in another coroutine")
    print("=" * 70)
    
    # Create a new robot simulator
    robot2 = RobotSimulator()
    
    async def monitor_connection(mgr):
        """Monitor connection status while reconnection is in progress."""
        print("Monitor: Waiting for reconnection to complete...")
        await mgr.wait_for_reconnection()
        print("Monitor: Connection restored, resuming operations")
    
    manager_concurrent = ReconnectionManager(
        BackoffPolicy(initial_delay=0.5, max_attempts=10)
    )
    
    # Start reconnection and monitoring concurrently
    reconnect_task = asyncio.create_task(
        manager_concurrent.attempt_connect(robot2.connect)
    )
    monitor_task = asyncio.create_task(
        monitor_connection(manager_concurrent)
    )
    
    await asyncio.gather(reconnect_task, monitor_task)
    print("✓ Both tasks completed successfully")
    
    print("\n" + "=" * 70)
    print("All examples completed!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
