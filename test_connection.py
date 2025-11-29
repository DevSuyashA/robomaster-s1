#!/usr/bin/env python3
"""Test script to verify S1Connection basic functionality."""

import asyncio
import sys


async def test_connection_initialization():
    """Test S1Connection initialization."""
    print("Testing S1Connection initialization...")
    
    from robomaster_s1 import S1Connection, S1ConnectionError
    
    # Test auto-detect mode
    conn = S1Connection(auto_detect=True)
    assert conn.is_connected == False
    print("✓ Auto-detect initialization works")
    
    # Test explicit host mode
    conn = S1Connection(auto_detect=False, host="192.168.2.1")
    assert conn.is_connected == False
    print("✓ Explicit host initialization works")
    
    # Test error when no host and no auto-detect
    try:
        conn = S1Connection(auto_detect=False, host=None)
        print("✗ Should raise error when auto_detect=False and host=None")
        sys.exit(1)
    except S1ConnectionError as e:
        print(f"✓ Correctly raises error: {e}")
    
    print("✓ S1Connection initialization tests passed\n")


async def test_connection_properties():
    """Test S1Connection properties."""
    print("Testing S1Connection properties...")
    
    from robomaster_s1 import S1Connection, S1ConnectionError, ConnectionMode
    
    conn = S1Connection(auto_detect=False, host="192.168.2.1")
    
    # Test is_connected property
    assert conn.is_connected == False
    print("✓ is_connected property works")
    
    # Test connection_mode property
    assert conn.connection_mode == ConnectionMode.UNKNOWN
    print("✓ connection_mode property works")
    
    # Test robot_ip property when not connected
    try:
        # After initialization with explicit host, robot_ip should work
        ip = conn.robot_ip
        assert ip == "192.168.2.1"
        print(f"✓ robot_ip property works: {ip}")
    except S1ConnectionError:
        print("✓ robot_ip raises error when appropriate")
    
    # Test command_history when not connected
    history = conn.command_history()
    assert history == []
    print("✓ command_history works")
    
    print("✓ S1Connection properties tests passed\n")


async def test_send_command_not_connected():
    """Test send_command raises error when not connected."""
    print("Testing send_command when not connected...")
    
    from robomaster_s1 import S1Connection, S1ConnectionError
    
    conn = S1Connection(auto_detect=False, host="192.168.2.1")
    
    try:
        await conn.send_command("version")
        print("✗ Should raise error when not connected")
        sys.exit(1)
    except S1ConnectionError as e:
        assert "Not connected" in str(e)
        print(f"✓ Correctly raises error: {e}")
    
    print("✓ send_command error handling tests passed\n")


async def test_query_and_drive_shortcuts():
    """Test query and drive shortcut methods."""
    print("Testing query and drive shortcut methods...")
    
    from robomaster_s1 import S1Connection, S1ConnectionError
    
    conn = S1Connection(auto_detect=False, host="192.168.2.1")
    
    # Both should raise since not connected
    try:
        await conn.query("version")
        print("✗ query should raise error when not connected")
        sys.exit(1)
    except S1ConnectionError:
        print("✓ query raises error when not connected")
    
    try:
        await conn.drive("chassis move x:0.5 y:0 z:0")
        print("✗ drive should raise error when not connected")
        sys.exit(1)
    except S1ConnectionError:
        print("✓ drive raises error when not connected")
    
    print("✓ Shortcut methods tests passed\n")


async def test_context_manager_structure():
    """Test async context manager structure (without actual connection)."""
    print("Testing async context manager structure...")
    
    from robomaster_s1 import S1Connection
    
    # Just verify the methods exist and are callable
    conn = S1Connection(auto_detect=False, host="192.168.2.1")
    
    assert hasattr(conn, "__aenter__")
    assert hasattr(conn, "__aexit__")
    assert callable(conn.__aenter__)
    assert callable(conn.__aexit__)
    
    print("✓ Context manager methods exist")
    print("✓ Context manager structure tests passed\n")


async def main():
    """Run all tests."""
    print("=" * 50)
    print("Testing S1Connection Implementation")
    print("=" * 50 + "\n")
    
    try:
        await test_connection_initialization()
        await test_connection_properties()
        await test_send_command_not_connected()
        await test_query_and_drive_shortcuts()
        await test_context_manager_structure()
        
        print("=" * 50)
        print("✓ All tests passed!")
        print("=" * 50)
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
