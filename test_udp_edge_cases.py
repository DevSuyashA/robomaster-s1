#!/usr/bin/env python3
"""Test edge cases for UDP discovery functionality."""

import asyncio
import sys

from robomaster_s1 import UDPDiscoveryListener, MalformedResponse


async def test_non_utf8_packet():
    """Test that non-UTF-8 packets are rejected."""
    print("Testing non-UTF-8 packet handling...")
    
    listener_task = None
    
    try:
        async def send_binary_broadcast():
            await asyncio.sleep(0.1)
            loop = asyncio.get_running_loop()
            transport, _ = await loop.create_datagram_endpoint(
                lambda: asyncio.DatagramProtocol(),
                remote_addr=("127.0.0.1", 40926),
            )
            transport.sendto(b"\xff\xfe\xfd\xfc", ("127.0.0.1", 40926))
            await asyncio.sleep(0.1)
            transport.close()
        
        listener = UDPDiscoveryListener()
        listener_task = asyncio.create_task(listener.discover(timeout=2.0))
        await send_binary_broadcast()
        
        await listener_task
        print("✗ Should have raised MalformedResponse exception")
        sys.exit(1)
        
    except MalformedResponse as e:
        assert "not valid UTF-8" in e.reason
        print(f"✓ Non-UTF-8 packet rejected correctly: {e.reason}")
    finally:
        if listener_task and not listener_task.done():
            listener_task.cancel()


async def test_invalid_ip_formats():
    """Test various invalid IP formats."""
    print("\nTesting invalid IP formats...")
    
    invalid_packets = [
        b"robot ip 256.1.1.1",
        b"robot ip 192.168.1",
        b"robot ip 192.168.1.1.1",
        b"robot ip abc.def.ghi.jkl",
        b"robot ip -1.0.0.1",
        b"robot ip 192.168.1.300",
    ]
    
    for packet in invalid_packets:
        listener_task = None
        try:
            async def send_broadcast(data):
                await asyncio.sleep(0.1)
                loop = asyncio.get_running_loop()
                transport, _ = await loop.create_datagram_endpoint(
                    lambda: asyncio.DatagramProtocol(),
                    remote_addr=("127.0.0.1", 40926),
                )
                transport.sendto(data, ("127.0.0.1", 40926))
                await asyncio.sleep(0.1)
                transport.close()
            
            listener = UDPDiscoveryListener()
            listener_task = asyncio.create_task(listener.discover(timeout=2.0))
            await send_broadcast(packet)
            
            await listener_task
            print(f"✗ Should have rejected: {packet}")
            sys.exit(1)
            
        except MalformedResponse:
            print(f"✓ Rejected invalid packet: {packet.decode('utf-8', errors='replace')}")
        finally:
            if listener_task and not listener_task.done():
                listener_task.cancel()


async def test_valid_ip_edge_cases():
    """Test valid IP addresses at boundaries."""
    print("\nTesting valid IP edge cases...")
    
    valid_ips = [
        "0.0.0.0",
        "255.255.255.255",
        "192.168.0.1",
        "10.0.0.1",
        "172.16.0.1",
    ]
    
    for ip in valid_ips:
        listener_task = None
        try:
            async def send_broadcast(ip_addr):
                await asyncio.sleep(0.1)
                loop = asyncio.get_running_loop()
                transport, _ = await loop.create_datagram_endpoint(
                    lambda: asyncio.DatagramProtocol(),
                    remote_addr=("127.0.0.1", 40926),
                )
                transport.sendto(f"robot ip {ip_addr}".encode(), ("127.0.0.1", 40926))
                await asyncio.sleep(0.1)
                transport.close()
            
            listener = UDPDiscoveryListener()
            listener_task = asyncio.create_task(listener.discover(timeout=2.0))
            await send_broadcast(ip)
            
            result_ip = await listener_task
            assert result_ip == ip, f"Expected {ip}, got {result_ip}"
            print(f"✓ Valid IP accepted: {ip}")
            
        finally:
            if listener_task and not listener_task.done():
                listener_task.cancel()


async def test_packet_with_extra_data():
    """Test packets with extra data after IP are rejected."""
    print("\nTesting packet with extra data is rejected...")
    
    listener_task = None
    
    try:
        async def send_broadcast():
            await asyncio.sleep(0.1)
            loop = asyncio.get_running_loop()
            transport, _ = await loop.create_datagram_endpoint(
                lambda: asyncio.DatagramProtocol(),
                remote_addr=("127.0.0.1", 40926),
            )
            transport.sendto(b"robot ip 192.168.1.100 extra data here", ("127.0.0.1", 40926))
            await asyncio.sleep(0.1)
            transport.close()
        
        listener = UDPDiscoveryListener()
        listener_task = asyncio.create_task(listener.discover(timeout=2.0))
        await send_broadcast()
        
        await listener_task
        print("✗ Should have rejected packet with extra data")
        sys.exit(1)
        
    except MalformedResponse as e:
        assert "invalid IP address format" in e.reason
        print(f"✓ Packet with extra data rejected correctly: {e.reason}")
    finally:
        if listener_task and not listener_task.done():
            listener_task.cancel()


async def main():
    """Run all edge case tests."""
    try:
        await test_non_utf8_packet()
        await test_invalid_ip_formats()
        await test_valid_ip_edge_cases()
        await test_packet_with_extra_data()
        
        print("\n" + "=" * 50)
        print("✓ All UDP discovery edge case tests passed!")
        print("=" * 50)
    except Exception as e:
        print(f"\n✗ Test suite failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
