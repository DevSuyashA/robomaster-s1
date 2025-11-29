#!/usr/bin/env python3
"""Example usage of the S1Connection API.

This demonstrates the main features of the S1Connection class for connecting
to and controlling the DJI Robomaster S1 robot.

Note: These examples will fail if there is no actual robot connected.
They are provided for documentation purposes.
"""

import asyncio

from robomaster_s1 import S1Connection


async def example_auto_detect():
    """Example: Auto-detect robot on network."""
    print("Example 1: Auto-detection")
    print("-" * 50)
    
    try:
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
    except Exception as e:
        print(f"Error: {e}")


async def example_explicit_connection():
    """Example: Skip auto-detect, connect directly to known IP."""
    print("\nExample 2: Explicit connection")
    print("-" * 50)
    
    try:
        # Skip auto-detect, connect directly to known IP
        async with S1Connection(auto_detect=False, host="192.168.2.1") as robot:
            await robot.drive("blaster fire")
            print("Blaster fired!")
    except Exception as e:
        print(f"Error: {e}")


async def example_manual_connection():
    """Example: Manual connection management without context manager."""
    print("\nExample 3: Manual connection management")
    print("-" * 50)
    
    try:
        robot = S1Connection(auto_detect=False, host="192.168.2.1")
        
        # Manually connect
        await robot.connect()
        print(f"Connected: {robot.is_connected}")
        
        # Send commands
        version = await robot.query("version")
        print(f"Version: {version}")
        
        # Check command history
        history = robot.command_history()
        print(f"Executed {len(history)} commands")
        
        # Manually disconnect
        await robot.disconnect()
        print(f"Connected: {robot.is_connected}")
    except Exception as e:
        print(f"Error: {e}")


async def example_error_handling():
    """Example: Error handling and recovery."""
    print("\nExample 4: Error handling")
    print("-" * 50)
    
    from robomaster_s1 import S1ConnectionError
    
    robot = S1Connection(auto_detect=False, host="192.168.2.1")
    
    # Try to send command without connecting first
    try:
        await robot.query("version")
    except S1ConnectionError as e:
        print(f"Expected error: {e}")
    
    # Try to initialize without host and without auto-detect
    try:
        bad_robot = S1Connection(auto_detect=False, host=None)
    except S1ConnectionError as e:
        print(f"Expected error: {e}")


async def example_with_config():
    """Example: Custom configuration."""
    print("\nExample 5: Custom configuration")
    print("-" * 50)
    
    from robomaster_s1 import ConnectionConfig
    
    try:
        # Create custom configuration
        config = ConnectionConfig(
            host="192.168.2.1",
            port=40923,
            command_timeout=3.0,
            heartbeat_interval=10.0
        )
        
        async with S1Connection(config=config) as robot:
            print(f"Connected with custom config")
            health = await robot.health_check()
            print(f"Health: {health}")
    except Exception as e:
        print(f"Error: {e}")


async def main():
    """Run all examples."""
    print("=" * 50)
    print("S1Connection Usage Examples")
    print("=" * 50)
    
    # Note: These examples will fail without an actual robot
    # They are provided for documentation purposes
    
    # Example that doesn't require a robot
    await example_error_handling()
    
    # Examples that would work with a real robot
    # Uncomment to test with actual hardware:
    # await example_auto_detect()
    # await example_explicit_connection()
    # await example_manual_connection()
    # await example_with_config()
    
    print("\n" + "=" * 50)
    print("Examples completed")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
