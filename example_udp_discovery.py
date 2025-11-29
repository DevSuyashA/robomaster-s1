#!/usr/bin/env python3
"""Example usage of UDPDiscoveryListener for discovering Robomaster S1 robots."""

import asyncio

from robomaster_s1 import UDPDiscoveryListener, Timeout, MalformedResponse, DiscoveryFailed


async def discover_robot():
    """Discover a Robomaster S1 robot on the network using UDP broadcast."""
    print("Searching for Robomaster S1 robot on the network...")
    print("Make sure your robot is in STA mode and connected to the same network.")
    print()
    
    listener = UDPDiscoveryListener()
    try:
        robot_ip = await listener.discover(timeout=5.0)
        print(f"✓ Found robot at {robot_ip}")
        return robot_ip
    except Timeout:
        print("✗ No robot broadcast received within 5 seconds")
        print("  Troubleshooting:")
        print("  - Ensure robot is powered on and in STA mode")
        print("  - Check that robot is connected to the same network")
        print("  - Try AP mode or manual IP configuration")
        return None
    except MalformedResponse as e:
        print(f"✗ Received invalid broadcast: {e.reason}")
        print(f"  Raw response: {e.response}")
        return None
    except DiscoveryFailed as e:
        print(f"✗ Discovery failed: {e.details}")
        print("  Check network permissions and port availability")
        return None


async def discover_with_context_manager():
    """Discover robot using async context manager for automatic cleanup."""
    print("Discovering robot with context manager...")
    
    async with UDPDiscoveryListener() as listener:
        try:
            robot_ip = await listener.discover(timeout=5.0)
            print(f"✓ Found robot at {robot_ip}")
            return robot_ip
        except Timeout:
            print("✗ No robot found")
            return None


async def main():
    """Run discovery examples."""
    print("=" * 60)
    print("Robomaster S1 UDP Discovery Example")
    print("=" * 60)
    print()
    
    robot_ip = await discover_robot()
    
    if robot_ip:
        print()
        print(f"Success! You can now connect to the robot at {robot_ip}")
    else:
        print()
        print("Could not discover robot automatically.")
        print("Try using a manual IP address or AP mode.")


if __name__ == "__main__":
    asyncio.run(main())
