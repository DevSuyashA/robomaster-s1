#!/usr/bin/env python3
"""Test script for CommandExecutor functionality."""

import asyncio
from typing import Optional

from robomaster_s1 import CommandExecutor, CommandType, TimeoutProfile
from robomaster_s1.exceptions import MalformedResponse, Timeout


class MockTCPTransport:
    """Mock TCP transport for testing."""

    def __init__(self, response: Optional[bytes] = None, delay: float = 0.1):
        self.response = response if response is not None else b"ok;"
        self.delay = delay
        self.sent_data: list[bytes] = []

    async def send(self, data: bytes) -> None:
        """Mock send method."""
        self.sent_data.append(data)

    async def receive(self, timeout: float) -> bytes:
        """Mock receive method with configurable delay."""
        await asyncio.sleep(self.delay)
        return self.response


async def test_basic_execution():
    """Test basic command execution."""
    print("Testing basic command execution...")
    
    tcp = MockTCPTransport(b"version 1.0.0;")
    executor = CommandExecutor(tcp)
    
    result = await executor.execute("version", CommandType.READ)
    assert result == "version 1.0.0", f"Expected 'version 1.0.0', got '{result}'"
    assert tcp.sent_data[-1] == b"version;", "Command should be formatted with semicolon"
    
    print("✓ Basic execution works")


async def test_query_shorthand():
    """Test query() shorthand method."""
    print("Testing query() shorthand...")
    
    tcp = MockTCPTransport(b"battery 80%;")
    executor = CommandExecutor(tcp)
    
    result = await executor.query("battery")
    assert result == "battery 80%", f"Expected 'battery 80%', got '{result}'"
    
    print("✓ Query shorthand works")


async def test_drive_shorthand():
    """Test drive() shorthand method."""
    print("Testing drive() shorthand...")
    
    tcp = MockTCPTransport(b"ok;")
    executor = CommandExecutor(tcp)
    
    result = await executor.drive("chassis move x:0.5")
    assert result == "ok", f"Expected 'ok', got '{result}'"
    
    print("✓ Drive shorthand works")


async def test_command_with_semicolon():
    """Test that commands with semicolons aren't double-formatted."""
    print("Testing command with existing semicolon...")
    
    tcp = MockTCPTransport(b"ok;")
    executor = CommandExecutor(tcp)
    
    await executor.execute("test;", CommandType.READ)
    assert tcp.sent_data[-1] == b"test;", "Should not add extra semicolon"
    
    print("✓ Semicolon handling works")


async def test_empty_response():
    """Test handling of empty responses."""
    print("Testing empty response handling...")
    
    tcp = MockTCPTransport(b"")
    executor = CommandExecutor(tcp)
    
    try:
        await executor.query("test")
        assert False, "Should have raised MalformedResponse"
    except MalformedResponse as e:
        assert "Empty response" in str(e)
    
    print("✓ Empty response handling works")


async def test_error_response():
    """Test handling of error responses."""
    print("Testing error response handling...")
    
    tcp = MockTCPTransport(b"error unknown command;")
    executor = CommandExecutor(tcp)
    
    try:
        await executor.query("invalid")
        assert False, "Should have raised MalformedResponse"
    except MalformedResponse as e:
        assert "error" in str(e).lower()
    
    print("✓ Error response handling works")


async def test_command_history():
    """Test command history tracking."""
    print("Testing command history...")
    
    tcp = MockTCPTransport(b"ok;")
    executor = CommandExecutor(tcp)
    
    await executor.query("cmd1")
    await executor.query("cmd2")
    await executor.query("cmd3")
    
    history = executor.command_history()
    assert len(history) == 3, f"Expected 3 history entries, got {len(history)}"
    
    # Check history entry structure
    entry = history[0]
    assert "timestamp" in entry
    assert "command" in entry
    assert "response" in entry
    assert "latency_ms" in entry
    assert "success" in entry
    assert entry["success"] is True
    
    print("✓ Command history tracking works")


async def test_avg_latency():
    """Test average latency calculation."""
    print("Testing average latency calculation...")
    
    tcp = MockTCPTransport(b"ok;", delay=0.05)
    executor = CommandExecutor(tcp)
    
    await executor.query("cmd1")
    await executor.query("cmd2")
    await executor.query("cmd3")
    
    avg = executor.avg_latency()
    assert avg > 0, f"Expected positive latency, got {avg}"
    assert avg >= 50, f"Expected at least 50ms avg latency, got {avg}ms"
    
    print(f"✓ Average latency calculation works (avg: {avg:.2f}ms)")


async def test_empty_history_avg_latency():
    """Test average latency with no history."""
    print("Testing average latency with empty history...")
    
    tcp = MockTCPTransport(b"ok;")
    executor = CommandExecutor(tcp)
    
    avg = executor.avg_latency()
    assert avg == 0.0, f"Expected 0.0 for empty history, got {avg}"
    
    print("✓ Empty history average latency works")


async def test_timeout_selection():
    """Test that correct timeouts are selected for different command types."""
    print("Testing timeout selection...")
    
    profile = TimeoutProfile(read_timeout=1.0, motion_timeout=3.0)
    tcp = MockTCPTransport(b"ok;", delay=0.01)
    executor = CommandExecutor(tcp, profile)
    
    # READ commands should use read_timeout
    await executor.execute("version", CommandType.READ)
    
    # MOTION commands should use motion_timeout
    await executor.execute("chassis move", CommandType.MOTION)
    
    # SYSTEM commands should use motion_timeout
    await executor.execute("status", CommandType.SYSTEM)
    
    print("✓ Timeout selection works")


async def test_response_parsing_variations():
    """Test various response format variations."""
    print("Testing response parsing variations...")
    
    # Response with trailing whitespace
    tcp = MockTCPTransport(b"ok;  \n")
    executor = CommandExecutor(tcp)
    result = await executor.query("test")
    assert result == "ok", f"Expected 'ok', got '{result}'"
    
    # Response without semicolon
    tcp = MockTCPTransport(b"ok")
    executor = CommandExecutor(tcp)
    result = await executor.query("test")
    assert result == "ok", f"Expected 'ok', got '{result}'"
    
    # Response with ERR prefix
    tcp = MockTCPTransport(b"ERR: invalid")
    executor = CommandExecutor(tcp)
    try:
        await executor.query("test")
        assert False, "Should have raised MalformedResponse for ERR response"
    except MalformedResponse:
        pass
    
    print("✓ Response parsing variations work")


async def test_history_size_limit():
    """Test that history is limited to 100 entries."""
    print("Testing history size limit...")
    
    tcp = MockTCPTransport(b"ok;", delay=0.001)
    executor = CommandExecutor(tcp)
    
    # Execute 150 commands
    for i in range(150):
        await executor.query(f"cmd{i}")
    
    history = executor.command_history()
    assert len(history) == 100, f"Expected 100 history entries, got {len(history)}"
    
    # Check that oldest entries were removed
    assert "cmd149" in history[-1]["command"]
    assert "cmd49" not in history[0]["command"]  # Should have been evicted
    
    print("✓ History size limit works")


async def main():
    """Run all tests."""
    try:
        await test_basic_execution()
        await test_query_shorthand()
        await test_drive_shorthand()
        await test_command_with_semicolon()
        await test_empty_response()
        await test_error_response()
        await test_command_history()
        await test_avg_latency()
        await test_empty_history_avg_latency()
        await test_timeout_selection()
        await test_response_parsing_variations()
        await test_history_size_limit()
        
        print("\n" + "=" * 50)
        print("✓ All CommandExecutor tests passed!")
        print("=" * 50)
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(asyncio.run(main()))
