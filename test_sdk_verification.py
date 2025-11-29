#!/usr/bin/env python3
"""Test SDK verification module with mock transport."""

import asyncio
from typing import Optional

from robomaster_s1.sdk_verification import (
    health_check,
    query_firmware_version,
    verify_sdk_mode,
)
from robomaster_s1.exceptions import (
    MalformedResponse,
    SDKModeNotEnabled,
    Timeout,
)


class MockTCPTransport:
    """Mock TCP transport for testing."""
    
    def __init__(self, response: bytes, delay: float = 0.0, raise_timeout: bool = False):
        self.response = response
        self.delay = delay
        self.raise_timeout = raise_timeout
        self.sent_data: Optional[bytes] = None
    
    async def send(self, data: bytes) -> None:
        """Store sent data for verification."""
        self.sent_data = data
    
    async def receive(self, timeout: float) -> bytes:
        """Return mock response."""
        if self.raise_timeout:
            raise asyncio.TimeoutError("Mock timeout")
        
        if self.delay > 0:
            await asyncio.sleep(self.delay)
        
        return self.response


async def test_verify_sdk_mode_success():
    """Test successful SDK mode verification."""
    print("Test: verify_sdk_mode with 'ok;' response")
    transport = MockTCPTransport(b"ok;")
    
    result = await verify_sdk_mode(transport)
    
    assert transport.sent_data == b"command;"
    assert result == "ok"
    print("✓ SDK mode verification successful")


async def test_verify_sdk_mode_failure():
    """Test SDK mode verification failure."""
    print("\nTest: verify_sdk_mode with 'error' response")
    transport = MockTCPTransport(b"error;")
    
    try:
        await verify_sdk_mode(transport)
        assert False, "Should have raised SDKModeNotEnabled"
    except SDKModeNotEnabled as e:
        assert "SDK mode may not be enabled" in str(e)
        print(f"✓ Correctly raised SDKModeNotEnabled: {e}")


async def test_verify_sdk_mode_timeout():
    """Test SDK mode verification timeout."""
    print("\nTest: verify_sdk_mode with timeout")
    transport = MockTCPTransport(b"ok;", raise_timeout=True)
    
    try:
        await verify_sdk_mode(transport, timeout=1.0)
        assert False, "Should have raised Timeout"
    except Timeout as e:
        assert "SDK mode verification" in str(e)
        print(f"✓ Correctly raised Timeout: {e}")


async def test_verify_sdk_mode_malformed():
    """Test SDK mode verification with malformed response."""
    print("\nTest: verify_sdk_mode with invalid UTF-8")
    transport = MockTCPTransport(b"\xff\xfe")
    
    try:
        await verify_sdk_mode(transport)
        assert False, "Should have raised MalformedResponse"
    except MalformedResponse as e:
        assert "UTF-8 decode failed" in str(e)
        print(f"✓ Correctly raised MalformedResponse: {e}")


async def test_query_firmware_version_success():
    """Test successful firmware version query."""
    print("\nTest: query_firmware_version with version response")
    transport = MockTCPTransport(b"v00.08.02;")
    
    result = await query_firmware_version(transport)
    
    assert transport.sent_data == b"version;"
    assert "v00.08.02" in result
    print(f"✓ Firmware version query successful: {result}")


async def test_query_firmware_version_new_firmware():
    """Test firmware version query with v00.09+ warning."""
    print("\nTest: query_firmware_version with v00.09+ (should warn)")
    transport = MockTCPTransport(b"v00.09.01;")
    
    result = await query_firmware_version(transport)
    
    assert "v00.09.01" in result
    print(f"✓ New firmware detected (warning logged): {result}")


async def test_query_firmware_version_error():
    """Test firmware version query with error response."""
    print("\nTest: query_firmware_version with error response")
    transport = MockTCPTransport(b"error: unknown command;")
    
    try:
        await query_firmware_version(transport)
        assert False, "Should have raised MalformedResponse"
    except MalformedResponse as e:
        assert "error" in str(e).lower()
        print(f"✓ Correctly raised MalformedResponse: {e}")


async def test_health_check_healthy():
    """Test health check with fast response."""
    print("\nTest: health_check with fast response")
    transport = MockTCPTransport(b"v00.08.02;", delay=0.05)
    
    result = await health_check(transport)
    
    assert "version" in result
    assert "latency_ms" in result
    assert "status" in result
    assert result["status"] == "healthy"
    print(f"✓ Health check successful: {result}")


async def test_health_check_slow():
    """Test health check with slow response."""
    print("\nTest: health_check with slow response (>200ms)")
    transport = MockTCPTransport(b"v00.08.02;", delay=0.25)
    
    result = await health_check(transport)
    
    assert result["status"] == "slow"
    latency = float(result["latency_ms"])
    assert latency > 200.0
    print(f"✓ Slow connection detected: {result}")


async def main():
    """Run all tests."""
    print("=" * 60)
    print("Testing SDK Verification Module")
    print("=" * 60)
    
    try:
        await test_verify_sdk_mode_success()
        await test_verify_sdk_mode_failure()
        await test_verify_sdk_mode_timeout()
        await test_verify_sdk_mode_malformed()
        await test_query_firmware_version_success()
        await test_query_firmware_version_new_firmware()
        await test_query_firmware_version_error()
        await test_health_check_healthy()
        await test_health_check_slow()
        
        print("\n" + "=" * 60)
        print("✓ All tests passed!")
        print("=" * 60)
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
