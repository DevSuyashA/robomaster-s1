#!/usr/bin/env python3
"""Verify that CommandExecutor meets all ticket requirements."""

import inspect
import sys
from typing import get_type_hints

from robomaster_s1 import CommandExecutor, CommandType, TimeoutProfile


def verify_requirements():
    """Verify all requirements from the ticket."""
    print("Verifying CommandExecutor requirements...")
    print("=" * 60)
    
    # Check CommandType enum
    print("\n1. Checking CommandType enum...")
    assert hasattr(CommandType, "READ"), "Missing READ"
    assert hasattr(CommandType, "MOTION"), "Missing MOTION"
    assert hasattr(CommandType, "SYSTEM"), "Missing SYSTEM"
    print("   ✓ CommandType has READ, MOTION, SYSTEM")
    
    # Check CommandExecutor class exists
    print("\n2. Checking CommandExecutor class...")
    assert CommandExecutor is not None
    print("   ✓ CommandExecutor class exists")
    
    # Check __init__ signature
    print("\n3. Checking __init__ signature...")
    init_sig = inspect.signature(CommandExecutor.__init__)
    params = list(init_sig.parameters.keys())
    assert "self" in params
    assert "tcp" in params
    assert "timeout_profile" in params
    default_profile = init_sig.parameters["timeout_profile"].default
    assert isinstance(default_profile, TimeoutProfile)
    print("   ✓ __init__(tcp, timeout_profile=TimeoutProfile())")
    
    # Check methods exist
    print("\n4. Checking required methods...")
    methods = {
        "execute": ["command", "command_type"],
        "query": ["command"],
        "drive": ["command"],
        "command_history": [],
        "avg_latency": [],
    }
    
    for method_name, expected_params in methods.items():
        assert hasattr(CommandExecutor, method_name), f"Missing method: {method_name}"
        method = getattr(CommandExecutor, method_name)
        assert callable(method), f"{method_name} is not callable"
        
        sig = inspect.signature(method)
        params = [p for p in sig.parameters.keys() if p != "self"]
        
        for param in expected_params:
            assert param in sig.parameters, f"{method_name} missing parameter: {param}"
        
        # Check if async
        if method_name in ["execute", "query", "drive"]:
            assert inspect.iscoroutinefunction(method), f"{method_name} should be async"
            print(f"   ✓ async {method_name}() exists with correct signature")
        else:
            print(f"   ✓ {method_name}() exists with correct signature")
    
    # Check return type hints
    print("\n5. Checking return type hints...")
    execute_hints = get_type_hints(CommandExecutor.execute)
    assert execute_hints.get("return") == str, "execute should return str"
    
    query_hints = get_type_hints(CommandExecutor.query)
    assert query_hints.get("return") == str, "query should return str"
    
    drive_hints = get_type_hints(CommandExecutor.drive)
    assert drive_hints.get("return") == str, "drive should return str"
    
    history_hints = get_type_hints(CommandExecutor.command_history)
    # list[dict] in Python 3.10+ or List[Dict] in older versions
    assert "list" in str(history_hints.get("return")).lower()
    
    latency_hints = get_type_hints(CommandExecutor.avg_latency)
    assert latency_hints.get("return") == float, "avg_latency should return float"
    
    print("   ✓ All methods have correct return type hints")
    
    # Check docstrings
    print("\n6. Checking docstrings...")
    assert CommandExecutor.__doc__ is not None, "Missing class docstring"
    assert "Usage Example" in CommandExecutor.__doc__, "Missing usage example in docstring"
    assert CommandExecutor.execute.__doc__ is not None, "Missing execute docstring"
    assert CommandExecutor.query.__doc__ is not None, "Missing query docstring"
    assert CommandExecutor.drive.__doc__ is not None, "Missing drive docstring"
    print("   ✓ All docstrings present with usage example")
    
    # Check that it uses standard library only
    print("\n7. Checking imports (standard library only)...")
    import robomaster_s1.command_executor as cmd_module
    module_source = inspect.getsource(cmd_module)
    
    # Check for standard library imports
    assert "import asyncio" in module_source
    assert "import logging" in module_source
    assert "import time" in module_source
    assert "from collections import deque" in module_source
    assert "from enum import Enum" in module_source
    assert "from typing import Protocol" in module_source
    
    # Check no third-party imports (basic check)
    assert "import requests" not in module_source
    assert "import aiohttp" not in module_source
    assert "import numpy" not in module_source
    
    print("   ✓ Uses standard library only")
    
    # Check timeout profile defaults
    print("\n8. Checking TimeoutProfile defaults...")
    profile = TimeoutProfile()
    assert profile.read_timeout == 2.0, f"Expected read_timeout=2.0, got {profile.read_timeout}"
    assert profile.motion_timeout == 5.0, f"Expected motion_timeout=5.0, got {profile.motion_timeout}"
    print("   ✓ Default timeouts: read=2.0s, motion=5.0s")
    
    print("\n" + "=" * 60)
    print("✓ All requirements verified successfully!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        verify_requirements()
    except AssertionError as e:
        print(f"\n✗ Verification failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
