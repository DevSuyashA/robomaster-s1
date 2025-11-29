#!/usr/bin/env python3
"""Comprehensive validation of S1Connection implementation."""

import asyncio
import inspect
import sys


def validate_class_structure():
    """Validate S1Connection has all required methods and properties."""
    print("Validating class structure...")
    
    from robomaster_s1.connection import S1Connection
    
    # Required methods
    required_methods = [
        '__init__',
        '__aenter__',
        '__aexit__',
        'connect',
        'disconnect',
        'send_command',
        'query',
        'drive',
        'health_check',
        'command_history',
        '_heartbeat_loop',
    ]
    
    # Required properties
    required_properties = [
        'is_connected',
        'connection_mode',
        'robot_ip',
    ]
    
    # Check methods
    for method_name in required_methods:
        if not hasattr(S1Connection, method_name):
            print(f"✗ Missing method: {method_name}")
            sys.exit(1)
        method = getattr(S1Connection, method_name)
        if not callable(method):
            print(f"✗ {method_name} is not callable")
            sys.exit(1)
    print(f"✓ All {len(required_methods)} required methods present")
    
    # Check properties
    for prop_name in required_properties:
        if not hasattr(S1Connection, prop_name):
            print(f"✗ Missing property: {prop_name}")
            sys.exit(1)
        prop = getattr(S1Connection, prop_name)
        if not isinstance(prop, property):
            print(f"✗ {prop_name} is not a property")
            sys.exit(1)
    print(f"✓ All {len(required_properties)} required properties present")
    
    # Check method signatures
    init_sig = inspect.signature(S1Connection.__init__)
    params = list(init_sig.parameters.keys())
    expected_params = ['self', 'auto_detect', 'host', 'port', 'config']
    for param in expected_params:
        if param not in params:
            print(f"✗ __init__ missing parameter: {param}")
            sys.exit(1)
    print("✓ __init__ signature correct")
    
    # Check async methods
    async_methods = ['connect', 'disconnect', 'send_command', 'query', 'drive', 'health_check', '_heartbeat_loop']
    for method_name in async_methods:
        method = getattr(S1Connection, method_name)
        if not asyncio.iscoroutinefunction(method):
            print(f"✗ {method_name} is not async")
            sys.exit(1)
    print(f"✓ All {len(async_methods)} async methods are coroutines")
    
    print("✓ Class structure validation passed\n")


def validate_imports():
    """Validate all required imports."""
    print("Validating imports...")
    
    # Test that S1Connection is exported from main package
    from robomaster_s1 import S1Connection
    print("✓ S1Connection exported from robomaster_s1")
    
    # Test that it can be imported directly
    from robomaster_s1.connection import S1Connection as DirectImport
    print("✓ S1Connection can be imported directly from connection module")
    
    # Test helper classes
    from robomaster_s1.connection import CommandType, TCPTransport, CommandExecutor
    print("✓ Helper classes importable")
    
    # Test helper functions
    from robomaster_s1.connection import (
        detect_connection_mode,
        verify_sdk_mode,
        query_firmware_version,
        perform_health_check,
    )
    print("✓ Helper functions importable")
    
    print("✓ Import validation passed\n")


def validate_type_hints():
    """Validate type hints are present."""
    print("Validating type hints...")
    
    from robomaster_s1.connection import S1Connection
    
    # Check __init__ has type hints
    init_sig = inspect.signature(S1Connection.__init__)
    for param_name, param in init_sig.parameters.items():
        if param_name == 'self':
            continue
        if param.annotation == inspect.Parameter.empty:
            print(f"✗ __init__ parameter {param_name} missing type hint")
            sys.exit(1)
    print("✓ __init__ has type hints")
    
    # Check some key methods have return type hints
    methods_to_check = ['connect', 'disconnect', 'send_command', 'query', 'drive', 'health_check']
    for method_name in methods_to_check:
        method = getattr(S1Connection, method_name)
        sig = inspect.signature(method)
        if sig.return_annotation == inspect.Signature.empty:
            print(f"✗ {method_name} missing return type hint")
            sys.exit(1)
    print(f"✓ {len(methods_to_check)} methods have return type hints")
    
    print("✓ Type hint validation passed\n")


async def validate_initialization_logic():
    """Validate initialization logic and error handling."""
    print("Validating initialization logic...")
    
    from robomaster_s1 import S1Connection, S1ConnectionError, ConnectionConfig
    
    # Test 1: auto_detect=True
    conn = S1Connection(auto_detect=True)
    assert not conn.is_connected
    print("✓ auto_detect=True initialization works")
    
    # Test 2: explicit host
    conn = S1Connection(auto_detect=False, host="192.168.2.1")
    assert not conn.is_connected
    assert conn.robot_ip == "192.168.2.1"
    print("✓ Explicit host initialization works")
    
    # Test 3: host provided overrides auto_detect
    conn = S1Connection(auto_detect=True, host="192.168.2.1")
    assert conn.robot_ip == "192.168.2.1"
    print("✓ Explicit host overrides auto_detect")
    
    # Test 4: error when no host and no auto_detect
    try:
        conn = S1Connection(auto_detect=False, host=None)
        print("✗ Should raise S1ConnectionError")
        sys.exit(1)
    except S1ConnectionError:
        print("✓ Raises error when auto_detect=False and host=None")
    
    # Test 5: config parameter
    config = ConnectionConfig(
        host="192.168.2.1",
        port=40923,
        command_timeout=3.0,
        heartbeat_interval=10.0
    )
    conn = S1Connection(config=config)
    assert not conn.is_connected
    print("✓ ConnectionConfig initialization works")
    
    print("✓ Initialization logic validation passed\n")


async def validate_command_error_handling():
    """Validate command methods raise appropriate errors."""
    print("Validating command error handling...")
    
    from robomaster_s1 import S1Connection, S1ConnectionError
    
    conn = S1Connection(auto_detect=False, host="192.168.2.1")
    
    # Test send_command
    try:
        await conn.send_command("version")
        print("✗ send_command should raise when not connected")
        sys.exit(1)
    except S1ConnectionError as e:
        assert "Not connected" in str(e)
        print("✓ send_command raises error when not connected")
    
    # Test query
    try:
        await conn.query("version")
        print("✗ query should raise when not connected")
        sys.exit(1)
    except S1ConnectionError:
        print("✓ query raises error when not connected")
    
    # Test drive
    try:
        await conn.drive("chassis move x:1")
        print("✗ drive should raise when not connected")
        sys.exit(1)
    except S1ConnectionError:
        print("✓ drive raises error when not connected")
    
    # Test health_check
    try:
        await conn.health_check()
        print("✗ health_check should raise when not connected")
        sys.exit(1)
    except S1ConnectionError:
        print("✓ health_check raises error when not connected")
    
    print("✓ Command error handling validation passed\n")


async def validate_properties():
    """Validate properties work correctly."""
    print("Validating properties...")
    
    from robomaster_s1 import S1Connection, ConnectionMode
    
    conn = S1Connection(auto_detect=False, host="192.168.2.1")
    
    # Test is_connected
    assert conn.is_connected == False
    assert isinstance(conn.is_connected, bool)
    print("✓ is_connected property works")
    
    # Test connection_mode
    assert conn.connection_mode == ConnectionMode.UNKNOWN
    assert isinstance(conn.connection_mode, ConnectionMode)
    print("✓ connection_mode property works")
    
    # Test robot_ip
    ip = conn.robot_ip
    assert ip == "192.168.2.1"
    assert isinstance(ip, str)
    print("✓ robot_ip property works")
    
    # Test command_history
    history = conn.command_history()
    assert isinstance(history, list)
    assert len(history) == 0
    print("✓ command_history method works")
    
    print("✓ Properties validation passed\n")


def validate_docstrings():
    """Validate docstrings are present."""
    print("Validating docstrings...")
    
    from robomaster_s1.connection import S1Connection
    
    # Check class docstring
    if not S1Connection.__doc__:
        print("✗ S1Connection missing class docstring")
        sys.exit(1)
    print("✓ S1Connection has class docstring")
    
    # Check key methods have docstrings
    methods_to_check = [
        '__init__', '__aenter__', '__aexit__',
        'connect', 'disconnect', 'send_command',
        'query', 'drive', 'health_check',
        'is_connected', 'connection_mode', 'robot_ip',
        'command_history'
    ]
    
    for method_name in methods_to_check:
        method = getattr(S1Connection, method_name)
        if hasattr(method, 'fget'):  # Property
            method = method.fget
        if not method.__doc__:
            print(f"✗ {method_name} missing docstring")
            sys.exit(1)
    
    print(f"✓ All {len(methods_to_check)} key methods have docstrings")
    print("✓ Docstring validation passed\n")


async def main():
    """Run all validations."""
    print("=" * 60)
    print("S1Connection Implementation Validation")
    print("=" * 60 + "\n")
    
    try:
        # Synchronous validations
        validate_class_structure()
        validate_imports()
        validate_type_hints()
        validate_docstrings()
        
        # Async validations
        await validate_initialization_logic()
        await validate_command_error_handling()
        await validate_properties()
        
        print("=" * 60)
        print("✓ All validations passed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Validation failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
