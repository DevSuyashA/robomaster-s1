#!/usr/bin/env python3
"""Test script to verify all imports and exception messages."""

import sys


def test_imports():
    """Test that all classes can be imported."""
    print("Testing imports...")
    
    # Test direct module imports
    from robomaster_s1 import exceptions, config, enums
    
    # Test exception imports
    from robomaster_s1.exceptions import (
        S1ConnectionError,
        ConnectionRefused,
        Timeout,
        MalformedResponse,
        SDKModeNotEnabled,
        FirmwareTooNew,
        MultipleClientsDetected,
        DiscoveryFailed,
    )
    
    # Test config imports
    from robomaster_s1.config import (
        ConnectionConfig,
        BackoffPolicy,
        TimeoutProfile,
        TCP_PORT,
        UDP_DISCOVERY_PORT,
    )
    
    # Test enum imports
    from robomaster_s1.enums import ConnectionMode, ConnectionState
    
    # Test __init__ exports
    from robomaster_s1 import (
        S1ConnectionError,
        ConnectionRefused,
        Timeout,
        MalformedResponse,
        SDKModeNotEnabled,
        FirmwareTooNew,
        MultipleClientsDetected,
        DiscoveryFailed,
        ConnectionConfig,
        BackoffPolicy,
        TimeoutProfile,
        TCP_PORT,
        UDP_DISCOVERY_PORT,
        ConnectionMode,
        ConnectionState,
    )
    
    print("✓ All imports successful")


def test_exceptions():
    """Test exception messages are user-friendly."""
    print("\nTesting exception messages...")
    
    from robomaster_s1.exceptions import (
        ConnectionRefused,
        Timeout,
        MalformedResponse,
        SDKModeNotEnabled,
        FirmwareTooNew,
        MultipleClientsDetected,
        DiscoveryFailed,
    )
    
    # Test ConnectionRefused
    exc = ConnectionRefused("192.168.1.1", 40923)
    print(f"ConnectionRefused: {exc}")
    assert exc.host == "192.168.1.1"
    assert exc.port == 40923
    
    # Test Timeout
    exc = Timeout("connect", 5.0)
    print(f"Timeout: {exc}")
    assert exc.operation == "connect"
    assert exc.timeout_seconds == 5.0
    
    # Test MalformedResponse
    exc = MalformedResponse("invalid data", "missing delimiter")
    print(f"MalformedResponse: {exc}")
    assert exc.response == "invalid data"
    assert exc.reason == "missing delimiter"
    
    # Test SDKModeNotEnabled
    exc = SDKModeNotEnabled()
    print(f"SDKModeNotEnabled: {exc}")
    
    # Test FirmwareTooNew
    exc = FirmwareTooNew("v00.09.01")
    print(f"FirmwareTooNew: {exc}")
    assert exc.firmware_version == "v00.09.01"
    
    # Test MultipleClientsDetected
    exc = MultipleClientsDetected()
    print(f"MultipleClientsDetected: {exc}")
    
    # Test DiscoveryFailed
    exc = DiscoveryFailed("No response on UDP port")
    print(f"DiscoveryFailed: {exc}")
    assert exc.details == "No response on UDP port"
    
    print("✓ All exception messages are user-friendly")


def test_config():
    """Test configuration dataclasses."""
    print("\nTesting configuration dataclasses...")
    
    from robomaster_s1.config import (
        ConnectionConfig,
        BackoffPolicy,
        TimeoutProfile,
        TCP_PORT,
        UDP_DISCOVERY_PORT,
    )
    
    # Test ConnectionConfig
    config = ConnectionConfig(host="192.168.1.1")
    assert config.host == "192.168.1.1"
    assert config.port == 40923
    assert config.command_timeout == 2.0
    assert config.heartbeat_interval == 15.0
    print(f"ConnectionConfig: {config}")
    
    # Test BackoffPolicy
    backoff = BackoffPolicy()
    assert backoff.initial_delay == 1.0
    assert backoff.multiplier == 2.0
    assert backoff.max_delay == 30.0
    assert backoff.max_attempts == 10
    assert backoff.jitter_percent == 10.0
    print(f"BackoffPolicy: {backoff}")
    
    # Test TimeoutProfile
    timeout = TimeoutProfile()
    assert timeout.read_timeout == 2.0
    assert timeout.motion_timeout == 5.0
    print(f"TimeoutProfile: {timeout}")
    
    # Test port constants
    assert TCP_PORT == 40923
    assert UDP_DISCOVERY_PORT == 40926
    print(f"TCP_PORT: {TCP_PORT}, UDP_DISCOVERY_PORT: {UDP_DISCOVERY_PORT}")
    
    # Test immutability
    try:
        config.host = "new_host"
        print("✗ ConnectionConfig is not frozen!")
        sys.exit(1)
    except AttributeError:
        print("✓ ConnectionConfig is properly frozen")
    
    print("✓ All config dataclasses working correctly")


def test_enums():
    """Test enumerations."""
    print("\nTesting enumerations...")
    
    from robomaster_s1.enums import ConnectionMode, ConnectionState
    
    # Test ConnectionMode
    assert hasattr(ConnectionMode, "AP")
    assert hasattr(ConnectionMode, "STA")
    assert hasattr(ConnectionMode, "USB")
    assert hasattr(ConnectionMode, "UNKNOWN")
    print(f"ConnectionMode values: {[m.name for m in ConnectionMode]}")
    
    # Test ConnectionState
    assert hasattr(ConnectionState, "DISCONNECTED")
    assert hasattr(ConnectionState, "CONNECTING")
    assert hasattr(ConnectionState, "CONNECTED")
    assert hasattr(ConnectionState, "RECONNECTING")
    assert hasattr(ConnectionState, "FAILED")
    print(f"ConnectionState values: {[s.name for s in ConnectionState]}")
    
    print("✓ All enumerations working correctly")


def main():
    """Run all tests."""
    try:
        test_imports()
        test_exceptions()
        test_config()
        test_enums()
        print("\n" + "=" * 50)
        print("✓ All tests passed!")
        print("=" * 50)
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
