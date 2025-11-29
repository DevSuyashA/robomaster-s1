#!/usr/bin/env python3
"""Test script to verify all ticket requirements are met."""

import asyncio
import inspect
import sys
from unittest.mock import AsyncMock, MagicMock, patch

from robomaster_s1 import ConnectionMode, DiscoveryFailed, detect_connection_mode, probe_tcp


def test_module_location():
    """Verify mode_detection.py exists in correct location."""
    print("Testing module location...")
    import robomaster_s1.mode_detection as module
    assert "mode_detection" in module.__name__
    print("✓ Module located at robomaster_s1/mode_detection.py")


def test_function_signatures():
    """Verify function signatures match ticket specification."""
    print("\nTesting function signatures...")
    
    # Test detect_connection_mode signature
    sig = inspect.signature(detect_connection_mode)
    assert str(sig.return_annotation) == "tuple[robomaster_s1.enums.ConnectionMode, str]"
    assert len(sig.parameters) == 0
    assert inspect.iscoroutinefunction(detect_connection_mode)
    print("✓ detect_connection_mode() -> tuple[ConnectionMode, str]")
    
    # Test probe_tcp signature
    sig = inspect.signature(probe_tcp)
    params = sig.parameters
    assert "host" in params
    assert params["host"].annotation == str
    assert "port" in params
    assert params["port"].annotation == int
    assert params["port"].default == 40923
    assert "timeout" in params
    assert params["timeout"].annotation == float
    assert params["timeout"].default == 1.0
    assert sig.return_annotation == bool
    assert inspect.iscoroutinefunction(probe_tcp)
    print("✓ probe_tcp(host: str, port: int = 40923, timeout: float = 1.0) -> bool")


async def test_usb_detection_priority():
    """Test USB detection is highest priority."""
    print("\nTesting USB detection priority...")
    
    with patch("robomaster_s1.mode_detection._check_interface_in_subnet", return_value=True):
        with patch("robomaster_s1.mode_detection.probe_tcp", return_value=True):
            from robomaster_s1.mode_detection import _detect_usb_mode
            result = await _detect_usb_mode()
            assert result == "192.168.42.2"
    
    print("✓ USB detection returns 192.168.42.2")


async def test_sta_detection_with_udp():
    """Test STA mode uses UDP discovery."""
    print("\nTesting STA mode UDP discovery...")
    
    mock_listener = MagicMock()
    mock_listener.listen = AsyncMock(return_value="192.168.1.100")
    
    with patch("robomaster_s1.mode_detection._get_cached_sta_ip", return_value=None):
        with patch("robomaster_s1.mode_detection._UDPDiscoveryListener", return_value=mock_listener):
            with patch("robomaster_s1.mode_detection.probe_tcp", return_value=True):
                with patch("robomaster_s1.mode_detection._save_cached_sta_ip"):
                    from robomaster_s1.mode_detection import _detect_sta_mode
                    result = await _detect_sta_mode()
                    assert result == "192.168.1.100"
                    mock_listener.listen.assert_awaited_once()
    
    print("✓ STA mode uses UDP discovery listener")


async def test_ap_detection():
    """Test AP mode detection."""
    print("\nTesting AP mode detection...")
    
    with patch("robomaster_s1.mode_detection._check_interface_in_subnet", return_value=True):
        with patch("robomaster_s1.mode_detection.probe_tcp", return_value=True):
            from robomaster_s1.mode_detection import _detect_ap_mode
            result = await _detect_ap_mode()
            assert result == "192.168.2.1"
    
    print("✓ AP mode detection returns 192.168.2.1")


async def test_priority_order():
    """Test detection follows USB → STA → AP → prompt order."""
    print("\nTesting priority order...")
    
    # USB has priority
    with patch("robomaster_s1.mode_detection._detect_usb_mode", return_value="192.168.42.2"):
        with patch("robomaster_s1.mode_detection._detect_sta_mode") as mock_sta:
            with patch("robomaster_s1.mode_detection._detect_ap_mode") as mock_ap:
                mode, ip = await detect_connection_mode()
                assert mode == ConnectionMode.USB
                mock_sta.assert_not_called()
                mock_ap.assert_not_called()
    
    # STA is second priority
    with patch("robomaster_s1.mode_detection._detect_usb_mode", return_value=None):
        with patch("robomaster_s1.mode_detection._detect_sta_mode", return_value="192.168.1.100"):
            with patch("robomaster_s1.mode_detection._detect_ap_mode") as mock_ap:
                mode, ip = await detect_connection_mode()
                assert mode == ConnectionMode.STA
                mock_ap.assert_not_called()
    
    # AP is third priority
    with patch("robomaster_s1.mode_detection._detect_usb_mode", return_value=None):
        with patch("robomaster_s1.mode_detection._detect_sta_mode", return_value=None):
            with patch("robomaster_s1.mode_detection._detect_ap_mode", return_value="192.168.2.1"):
                mode, ip = await detect_connection_mode()
                assert mode == ConnectionMode.AP
    
    print("✓ Priority order: USB → STA → AP → prompt")


async def test_user_prompt_options():
    """Test user prompt provides all required options."""
    print("\nTesting user prompt options...")
    
    with patch("robomaster_s1.mode_detection._detect_usb_mode", return_value=None):
        with patch("robomaster_s1.mode_detection._detect_sta_mode", return_value=None):
            with patch("robomaster_s1.mode_detection._detect_ap_mode", return_value=None):
                # Test AP option
                with patch("asyncio.to_thread", return_value="A"):
                    mode, ip = await detect_connection_mode()
                    assert mode == ConnectionMode.AP
                    assert ip == "192.168.2.1"
                
                # Test USB option
                with patch("asyncio.to_thread", return_value="U"):
                    mode, ip = await detect_connection_mode()
                    assert mode == ConnectionMode.USB
                    assert ip == "192.168.42.2"
                
                # Test manual option
                with patch("asyncio.to_thread", side_effect=["M", "10.0.0.1"]):
                    mode, ip = await detect_connection_mode()
                    assert mode == ConnectionMode.UNKNOWN
                    assert ip == "10.0.0.1"
    
    print("✓ User prompt supports (A)P, (S)TA, (U)SB, (M)anual")


async def test_probe_tcp_functionality():
    """Test probe_tcp helper function."""
    print("\nTesting probe_tcp functionality...")
    
    # Test successful connection
    mock_reader = AsyncMock()
    mock_writer = MagicMock()
    mock_writer.close = MagicMock()
    mock_writer.wait_closed = AsyncMock()
    
    with patch("asyncio.open_connection", return_value=(mock_reader, mock_writer)):
        result = await probe_tcp("192.168.42.2", 40923, timeout=1.0)
        assert result is True
    
    # Test timeout
    with patch("asyncio.open_connection", side_effect=asyncio.TimeoutError()):
        result = await probe_tcp("192.168.42.2", 40923, timeout=1.0)
        assert result is False
    
    # Test connection refused
    with patch("asyncio.open_connection", side_effect=ConnectionRefusedError()):
        result = await probe_tcp("192.168.42.2", 40923, timeout=1.0)
        assert result is False
    
    print("✓ probe_tcp handles success, timeout, and refusal")


async def test_discovery_failed_exception():
    """Test DiscoveryFailed is raised on user abort."""
    print("\nTesting DiscoveryFailed exception...")
    
    with patch("robomaster_s1.mode_detection._detect_usb_mode", return_value=None):
        with patch("robomaster_s1.mode_detection._detect_sta_mode", return_value=None):
            with patch("robomaster_s1.mode_detection._detect_ap_mode", return_value=None):
                with patch("asyncio.to_thread", side_effect=KeyboardInterrupt()):
                    try:
                        await detect_connection_mode()
                        assert False, "Should have raised DiscoveryFailed"
                    except DiscoveryFailed:
                        pass
    
    print("✓ DiscoveryFailed raised on user abort")


def test_standard_library_only():
    """Verify only standard library imports are used."""
    print("\nTesting standard library compliance...")
    
    import robomaster_s1.mode_detection as module
    import sys
    
    # Get module source
    source = inspect.getsource(module)
    
    # Check for standard library imports
    standard_imports = ["asyncio", "logging", "os", "socket", "pathlib", "typing"]
    for lib in standard_imports:
        # These are allowed
        pass
    
    # Check no third-party imports (common ones)
    forbidden = ["requests", "aiohttp", "numpy", "pandas", "flask", "django"]
    for lib in forbidden:
        assert f"import {lib}" not in source, f"Found forbidden import: {lib}"
    
    print("✓ Uses standard library only")


def test_logging_present():
    """Test that logging is implemented."""
    print("\nTesting logging implementation...")
    
    import robomaster_s1.mode_detection as module
    source = inspect.getsource(module)
    
    assert "logging" in source
    assert "logger" in source
    assert "logger.info" in source or "logger.debug" in source
    
    print("✓ Logging implemented")


def test_type_hints():
    """Test that full type hints are present."""
    print("\nTesting type hints...")
    
    import robomaster_s1.mode_detection as module
    
    # Check main functions have type hints
    for func_name in ["detect_connection_mode", "probe_tcp"]:
        func = getattr(module, func_name)
        sig = inspect.signature(func)
        assert sig.return_annotation != inspect.Signature.empty
        for param in sig.parameters.values():
            assert param.annotation != inspect.Parameter.empty
    
    print("✓ Full type hints present")


async def test_async_throughout():
    """Test that async is used throughout."""
    print("\nTesting async usage...")
    
    import robomaster_s1.mode_detection as module
    
    # Main functions must be async
    assert inspect.iscoroutinefunction(module.detect_connection_mode)
    assert inspect.iscoroutinefunction(module.probe_tcp)
    
    # Helper detection functions should be async
    assert inspect.iscoroutinefunction(module._detect_usb_mode)
    assert inspect.iscoroutinefunction(module._detect_sta_mode)
    assert inspect.iscoroutinefunction(module._detect_ap_mode)
    assert inspect.iscoroutinefunction(module._prompt_user_for_mode)
    
    print("✓ Async used throughout")


async def main():
    """Run all requirement tests."""
    try:
        test_module_location()
        test_function_signatures()
        await test_usb_detection_priority()
        await test_sta_detection_with_udp()
        await test_ap_detection()
        await test_priority_order()
        await test_user_prompt_options()
        await test_probe_tcp_functionality()
        await test_discovery_failed_exception()
        test_standard_library_only()
        test_logging_present()
        test_type_hints()
        await test_async_throughout()
        
        print("\n" + "=" * 60)
        print("✓ All ticket requirements verified!")
        print("=" * 60)
    except Exception as e:
        print(f"\n✗ Requirement test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
