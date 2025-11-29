#!/usr/bin/env python3
"""Test UDP discovery functionality."""

import asyncio
import sys

from robomaster_s1 import UDPDiscoveryListener, Timeout, MalformedResponse, DiscoveryFailed


async def test_valid_discovery():
    """Test that valid discovery packets are handled correctly."""
    print("Testing valid discovery packet...")
    
    listener_task = None
    sender_transport = None
    
    try:
        async def send_discovery_broadcast():
            await asyncio.sleep(0.1)
            loop = asyncio.get_running_loop()
            transport, _ = await loop.create_datagram_endpoint(
                lambda: asyncio.DatagramProtocol(),
                remote_addr=("127.0.0.1", 40926),
            )
            transport.sendto(b"robot ip 192.168.0.115", ("127.0.0.1", 40926))
            await asyncio.sleep(0.1)
            transport.close()
            return transport
        
        listener = UDPDiscoveryListener()
        listener_task = asyncio.create_task(listener.discover(timeout=2.0))
        sender_transport = await send_discovery_broadcast()
        
        robot_ip = await listener_task
        assert robot_ip == "192.168.0.115", f"Expected 192.168.0.115, got {robot_ip}"
        print(f"✓ Valid discovery packet handled correctly: {robot_ip}")
        
    except Exception as e:
        print(f"✗ Test failed: {e}")
        raise
    finally:
        if listener_task and not listener_task.done():
            listener_task.cancel()


async def test_timeout():
    """Test that timeout is raised when no packet arrives."""
    print("\nTesting discovery timeout...")
    
    try:
        listener = UDPDiscoveryListener()
        await listener.discover(timeout=0.5)
        print("✗ Should have raised Timeout exception")
        sys.exit(1)
    except Timeout as e:
        assert e.timeout_seconds == 0.5
        assert "UDP discovery" in e.operation
        print(f"✓ Timeout raised correctly: {e}")


async def test_malformed_packet():
    """Test that malformed packets are rejected."""
    print("\nTesting malformed packet handling...")
    
    listener_task = None
    sender_transport = None
    
    try:
        async def send_malformed_broadcast():
            await asyncio.sleep(0.1)
            loop = asyncio.get_running_loop()
            transport, _ = await loop.create_datagram_endpoint(
                lambda: asyncio.DatagramProtocol(),
                remote_addr=("127.0.0.1", 40926),
            )
            transport.sendto(b"invalid broadcast packet", ("127.0.0.1", 40926))
            await asyncio.sleep(0.1)
            transport.close()
            return transport
        
        listener = UDPDiscoveryListener()
        listener_task = asyncio.create_task(listener.discover(timeout=2.0))
        sender_transport = await send_malformed_broadcast()
        
        await listener_task
        print("✗ Should have raised MalformedResponse exception")
        sys.exit(1)
        
    except MalformedResponse as e:
        assert "invalid broadcast packet" in e.response
        print(f"✓ Malformed packet rejected correctly: {e.reason}")
    except Exception as e:
        print(f"✗ Unexpected exception: {e}")
        raise
    finally:
        if listener_task and not listener_task.done():
            listener_task.cancel()


async def test_context_manager():
    """Test that context manager works correctly."""
    print("\nTesting context manager...")
    
    try:
        async with UDPDiscoveryListener() as listener:
            task = asyncio.create_task(listener.discover(timeout=0.5))
            try:
                await task
            except Timeout:
                pass
        
        print("✓ Context manager works correctly")
        
    except Exception as e:
        print(f"✗ Context manager test failed: {e}")
        raise


async def main():
    """Run all tests."""
    try:
        await test_valid_discovery()
        await test_timeout()
        await test_malformed_packet()
        await test_context_manager()
        
        print("\n" + "=" * 50)
        print("✓ All UDP discovery tests passed!")
        print("=" * 50)
    except Exception as e:
        print(f"\n✗ Test suite failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
