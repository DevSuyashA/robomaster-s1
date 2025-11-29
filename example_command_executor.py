#!/usr/bin/env python3
"""Example usage of CommandExecutor with per-command timeout profiles."""

import asyncio
from robomaster_s1 import CommandExecutor, CommandType, TimeoutProfile


class ExampleTCPTransport:
    """Example TCP transport implementation."""
    
    async def connect(self, host: str, port: int = 40923) -> None:
        """Connect to the robot."""
        print(f"Connecting to {host}:{port}...")
        await asyncio.sleep(0.1)
        print("Connected!")
    
    async def send(self, data: bytes) -> None:
        """Send data to the robot."""
        print(f"Sending: {data.decode('utf-8')!r}")
        await asyncio.sleep(0.01)
    
    async def receive(self, timeout: float) -> bytes:
        """Receive data from the robot."""
        await asyncio.sleep(0.05)
        return b"ok;"
    
    async def close(self) -> None:
        """Close the connection."""
        print("Connection closed")


async def main():
    """Demonstrate CommandExecutor usage."""
    print("=" * 60)
    print("CommandExecutor Example")
    print("=" * 60)
    
    # Create TCP transport and connect
    tcp = ExampleTCPTransport()
    await tcp.connect("192.168.2.1")
    
    # Create executor with default timeout profile
    # Default: read_timeout=2.0s, motion_timeout=5.0s
    executor = CommandExecutor(tcp)
    
    print("\n--- Query Commands (READ type, 2s timeout) ---")
    
    # Query version (uses read_timeout)
    print("\n1. Querying version...")
    result = await executor.query("version")
    print(f"   Response: {result}")
    
    # Query battery (uses read_timeout)
    print("\n2. Querying battery...")
    result = await executor.query("battery")
    print(f"   Response: {result}")
    
    print("\n--- Motion Commands (MOTION type, 5s timeout) ---")
    
    # Drive forward (uses motion_timeout)
    print("\n3. Driving forward...")
    result = await executor.drive("chassis move x:0.5 y:0 z:0")
    print(f"   Response: {result}")
    
    # Fire blaster (uses motion_timeout)
    print("\n4. Firing blaster...")
    result = await executor.drive("blaster fire")
    print(f"   Response: {result}")
    
    print("\n--- System Commands (SYSTEM type, 5s timeout) ---")
    
    # System status (uses motion_timeout as default)
    print("\n5. Checking system status...")
    result = await executor.execute("status", CommandType.SYSTEM)
    print(f"   Response: {result}")
    
    print("\n--- Command History ---")
    
    # Display command history
    history = executor.command_history()
    print(f"\nTotal commands executed: {len(history)}")
    
    print("\nCommand history:")
    for i, entry in enumerate(history, 1):
        print(f"  {i}. {entry['command']}")
        print(f"     Response: {entry['response']}")
        print(f"     Latency: {entry['latency_ms']:.2f}ms")
        print(f"     Success: {entry['success']}")
    
    # Calculate average latency
    avg = executor.avg_latency()
    print(f"\nAverage latency: {avg:.2f}ms")
    
    print("\n--- Custom Timeout Profile ---")
    
    # Create executor with custom timeout profile
    custom_profile = TimeoutProfile(read_timeout=1.0, motion_timeout=10.0)
    custom_executor = CommandExecutor(tcp, custom_profile)
    
    print("\n6. Using custom timeout profile (read: 1s, motion: 10s)...")
    result = await custom_executor.query("version")
    print(f"   Response: {result}")
    
    await tcp.close()
    
    print("\n" + "=" * 60)
    print("Example completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
