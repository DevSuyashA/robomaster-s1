#!/usr/bin/env python3
"""Unit tests for mode detection with mocked network calls."""

import asyncio
import sys
from unittest.mock import AsyncMock, MagicMock, patch

from robomaster_s1 import ConnectionMode, DiscoveryFailed
from robomaster_s1.mode_detection import (
    _check_interface_in_subnet,
    _detect_ap_mode,
    _detect_sta_mode,
    _detect_usb_mode,
    detect_connection_mode,
    probe_tcp,
)


async def test_probe_tcp_success():
    """Test probe_tcp returns True on successful connection."""
    print("Testing probe_tcp with successful connection...")
    
    mock_reader = AsyncMock()
    mock_writer = MagicMock()
    mock_writer.close = MagicMock()
    mock_writer.wait_closed = AsyncMock()
    
    with patch("asyncio.open_connection", return_value=(mock_reader, mock_writer)):
        result = await probe_tcp("192.168.42.2", 40923, timeout=1.0)
        assert result is True
        mock_writer.close.assert_called_once()
        mock_writer.wait_closed.assert_awaited_once()
    
    print("✓ probe_tcp success test passed")


async def test_probe_tcp_timeout():
    """Test probe_tcp returns False on timeout."""
    print("Testing probe_tcp with timeout...")
    
    async def timeout_connect(*args, **kwargs):
        await asyncio.sleep(10)
    
    with patch("asyncio.open_connection", side_effect=timeout_connect):
        result = await probe_tcp("192.168.42.2", 40923, timeout=0.1)
        assert result is False
    
    print("✓ probe_tcp timeout test passed")


async def test_probe_tcp_connection_refused():
    """Test probe_tcp returns False on connection refused."""
    print("Testing probe_tcp with connection refused...")
    
    with patch("asyncio.open_connection", side_effect=ConnectionRefusedError()):
        result = await probe_tcp("192.168.42.2", 40923, timeout=1.0)
        assert result is False
    
    print("✓ probe_tcp connection refused test passed")


async def test_usb_detection_success():
    """Test USB mode detection when USB-RNDIS is available."""
    print("Testing USB mode detection (success)...")
    
    with patch("robomaster_s1.mode_detection._check_interface_in_subnet", return_value=True):
        with patch("robomaster_s1.mode_detection.probe_tcp", return_value=True):
            result = await _detect_usb_mode()
            assert result == "192.168.42.2"
    
    print("✓ USB detection success test passed")


async def test_usb_detection_no_interface():
    """Test USB mode detection when no USB interface exists."""
    print("Testing USB mode detection (no interface)...")
    
    with patch("robomaster_s1.mode_detection._check_interface_in_subnet", return_value=False):
        result = await _detect_usb_mode()
        assert result is None
    
    print("✓ USB detection no interface test passed")


async def test_usb_detection_no_robot():
    """Test USB mode detection when interface exists but robot not responding."""
    print("Testing USB mode detection (no robot response)...")
    
    with patch("robomaster_s1.mode_detection._check_interface_in_subnet", return_value=True):
        with patch("robomaster_s1.mode_detection.probe_tcp", return_value=False):
            result = await _detect_usb_mode()
            assert result is None
    
    print("✓ USB detection no robot test passed")


async def test_ap_detection_success():
    """Test AP mode detection when connected to robot's AP."""
    print("Testing AP mode detection (success)...")
    
    with patch("robomaster_s1.mode_detection._check_interface_in_subnet", return_value=True):
        with patch("robomaster_s1.mode_detection.probe_tcp", return_value=True):
            result = await _detect_ap_mode()
            assert result == "192.168.2.1"
    
    print("✓ AP detection success test passed")


async def test_ap_detection_failure():
    """Test AP mode detection when not on AP network."""
    print("Testing AP mode detection (failure)...")
    
    with patch("robomaster_s1.mode_detection._check_interface_in_subnet", return_value=False):
        result = await _detect_ap_mode()
        assert result is None
    
    print("✓ AP detection failure test passed")


async def test_sta_detection_via_cache():
    """Test STA mode detection using cached IP."""
    print("Testing STA mode detection (cached IP)...")
    
    with patch("robomaster_s1.mode_detection._get_cached_sta_ip", return_value="192.168.1.100"):
        with patch("robomaster_s1.mode_detection.probe_tcp", return_value=True):
            result = await _detect_sta_mode()
            assert result == "192.168.1.100"
    
    print("✓ STA detection via cache test passed")


async def test_sta_detection_via_udp():
    """Test STA mode detection using UDP discovery."""
    print("Testing STA mode detection (UDP discovery)...")
    
    mock_listener = MagicMock()
    mock_listener.listen = AsyncMock(return_value="192.168.1.150")
    
    with patch("robomaster_s1.mode_detection._get_cached_sta_ip", return_value=None):
        with patch("robomaster_s1.mode_detection._UDPDiscoveryListener", return_value=mock_listener):
            with patch("robomaster_s1.mode_detection.probe_tcp", return_value=True):
                with patch("robomaster_s1.mode_detection._save_cached_sta_ip") as mock_save:
                    result = await _detect_sta_mode()
                    assert result == "192.168.1.150"
                    mock_save.assert_called_once_with("192.168.1.150")
    
    print("✓ STA detection via UDP test passed")


async def test_detection_usb_priority():
    """Test that USB detection has highest priority."""
    print("Testing USB priority in full detection...")
    
    with patch("robomaster_s1.mode_detection._detect_usb_mode", return_value="192.168.42.2"):
        with patch("robomaster_s1.mode_detection._detect_sta_mode") as mock_sta:
            with patch("robomaster_s1.mode_detection._detect_ap_mode") as mock_ap:
                mode, ip = await detect_connection_mode()
                assert mode == ConnectionMode.USB
                assert ip == "192.168.42.2"
                mock_sta.assert_not_called()
                mock_ap.assert_not_called()
    
    print("✓ USB priority test passed")


async def test_detection_sta_priority():
    """Test that STA detection has second priority."""
    print("Testing STA priority in full detection...")
    
    with patch("robomaster_s1.mode_detection._detect_usb_mode", return_value=None):
        with patch("robomaster_s1.mode_detection._detect_sta_mode", return_value="192.168.1.100"):
            with patch("robomaster_s1.mode_detection._detect_ap_mode") as mock_ap:
                mode, ip = await detect_connection_mode()
                assert mode == ConnectionMode.STA
                assert ip == "192.168.1.100"
                mock_ap.assert_not_called()
    
    print("✓ STA priority test passed")


async def test_detection_ap_priority():
    """Test that AP detection has third priority."""
    print("Testing AP priority in full detection...")
    
    with patch("robomaster_s1.mode_detection._detect_usb_mode", return_value=None):
        with patch("robomaster_s1.mode_detection._detect_sta_mode", return_value=None):
            with patch("robomaster_s1.mode_detection._detect_ap_mode", return_value="192.168.2.1"):
                mode, ip = await detect_connection_mode()
                assert mode == ConnectionMode.AP
                assert ip == "192.168.2.1"
    
    print("✓ AP priority test passed")


async def test_detection_user_prompt_ap():
    """Test user prompt fallback with AP selection."""
    print("Testing user prompt with AP choice...")
    
    with patch("robomaster_s1.mode_detection._detect_usb_mode", return_value=None):
        with patch("robomaster_s1.mode_detection._detect_sta_mode", return_value=None):
            with patch("robomaster_s1.mode_detection._detect_ap_mode", return_value=None):
                with patch("asyncio.to_thread", return_value="A"):
                    mode, ip = await detect_connection_mode()
                    assert mode == ConnectionMode.AP
                    assert ip == "192.168.2.1"
    
    print("✓ User prompt AP test passed")


async def test_detection_user_prompt_usb():
    """Test user prompt fallback with USB selection."""
    print("Testing user prompt with USB choice...")
    
    with patch("robomaster_s1.mode_detection._detect_usb_mode", return_value=None):
        with patch("robomaster_s1.mode_detection._detect_sta_mode", return_value=None):
            with patch("robomaster_s1.mode_detection._detect_ap_mode", return_value=None):
                with patch("asyncio.to_thread", return_value="U"):
                    mode, ip = await detect_connection_mode()
                    assert mode == ConnectionMode.USB
                    assert ip == "192.168.42.2"
    
    print("✓ User prompt USB test passed")


async def test_detection_user_prompt_manual():
    """Test user prompt fallback with manual IP entry."""
    print("Testing user prompt with manual IP...")
    
    with patch("robomaster_s1.mode_detection._detect_usb_mode", return_value=None):
        with patch("robomaster_s1.mode_detection._detect_sta_mode", return_value=None):
            with patch("robomaster_s1.mode_detection._detect_ap_mode", return_value=None):
                with patch("asyncio.to_thread", side_effect=["M", "10.0.0.50"]):
                    mode, ip = await detect_connection_mode()
                    assert mode == ConnectionMode.UNKNOWN
                    assert ip == "10.0.0.50"
    
    print("✓ User prompt manual IP test passed")


async def test_detection_user_abort():
    """Test user prompt abort raises DiscoveryFailed."""
    print("Testing user abort...")
    
    with patch("robomaster_s1.mode_detection._detect_usb_mode", return_value=None):
        with patch("robomaster_s1.mode_detection._detect_sta_mode", return_value=None):
            with patch("robomaster_s1.mode_detection._detect_ap_mode", return_value=None):
                with patch("asyncio.to_thread", side_effect=KeyboardInterrupt()):
                    try:
                        await detect_connection_mode()
                        assert False, "Should have raised DiscoveryFailed"
                    except DiscoveryFailed as e:
                        assert "aborted" in str(e).lower()
    
    print("✓ User abort test passed")


async def main():
    """Run all unit tests."""
    try:
        await test_probe_tcp_success()
        await test_probe_tcp_timeout()
        await test_probe_tcp_connection_refused()
        await test_usb_detection_success()
        await test_usb_detection_no_interface()
        await test_usb_detection_no_robot()
        await test_ap_detection_success()
        await test_ap_detection_failure()
        await test_sta_detection_via_cache()
        await test_sta_detection_via_udp()
        await test_detection_usb_priority()
        await test_detection_sta_priority()
        await test_detection_ap_priority()
        await test_detection_user_prompt_ap()
        await test_detection_user_prompt_usb()
        await test_detection_user_prompt_manual()
        await test_detection_user_abort()
        
        print("\n" + "=" * 60)
        print("✓ All unit tests passed!")
        print("=" * 60)
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
