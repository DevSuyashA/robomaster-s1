#!/usr/bin/env python3
"""Test script for mode detection functionality."""

import asyncio
import sys


async def test_imports():
    """Test that mode detection functions can be imported."""
    print("Testing mode detection imports...")
    
    from robomaster_s1.mode_detection import detect_connection_mode, probe_tcp
    from robomaster_s1 import detect_connection_mode as detect_from_init
    from robomaster_s1 import probe_tcp as probe_from_init
    
    assert detect_connection_mode is detect_from_init
    assert probe_tcp is probe_from_init
    
    print("✓ Mode detection imports successful")


async def test_probe_tcp():
    """Test TCP probe function."""
    print("\nTesting probe_tcp function...")
    
    from robomaster_s1.mode_detection import probe_tcp
    
    result = await probe_tcp("127.0.0.1", 12345, timeout=0.1)
    assert isinstance(result, bool)
    print(f"✓ probe_tcp returned: {result}")


async def test_detection_signature():
    """Test detect_connection_mode signature without actually running detection."""
    print("\nTesting detect_connection_mode signature...")
    
    from robomaster_s1.mode_detection import detect_connection_mode
    import inspect
    
    sig = inspect.signature(detect_connection_mode)
    print(f"Function signature: {sig}")
    
    assert inspect.iscoroutinefunction(detect_connection_mode)
    print("✓ detect_connection_mode is an async function")


async def test_helper_functions():
    """Test internal helper functions exist."""
    print("\nTesting helper functions...")
    
    from robomaster_s1 import mode_detection
    
    assert hasattr(mode_detection, '_check_interface_in_subnet')
    assert hasattr(mode_detection, '_UDPDiscoveryListener')
    assert hasattr(mode_detection, '_get_cached_sta_ip')
    assert hasattr(mode_detection, '_save_cached_sta_ip')
    assert hasattr(mode_detection, '_detect_usb_mode')
    assert hasattr(mode_detection, '_detect_sta_mode')
    assert hasattr(mode_detection, '_detect_ap_mode')
    assert hasattr(mode_detection, '_prompt_user_for_mode')
    
    print("✓ All helper functions present")


async def test_udp_listener():
    """Test UDP discovery listener can be instantiated."""
    print("\nTesting UDP discovery listener...")
    
    from robomaster_s1.mode_detection import _UDPDiscoveryListener
    
    listener = _UDPDiscoveryListener(port=40926)
    assert listener.port == 40926
    
    print("✓ UDP listener instantiation successful")


async def main():
    """Run all tests."""
    try:
        await test_imports()
        await test_probe_tcp()
        await test_detection_signature()
        await test_helper_functions()
        await test_udp_listener()
        
        print("\n" + "=" * 50)
        print("✓ All mode detection tests passed!")
        print("=" * 50)
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
