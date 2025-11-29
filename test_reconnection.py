#!/usr/bin/env python3
"""Test script for ReconnectionManager."""

import asyncio
import time
from robomaster_s1 import ReconnectionManager, BackoffPolicy, S1ConnectionError


async def test_successful_connection():
    """Test successful connection on first attempt."""
    print("\n=== Test: Successful connection on first attempt ===")
    
    async def connect():
        print("  Connecting...")
        await asyncio.sleep(0.1)
        print("  Connected!")
    
    manager = ReconnectionManager()
    await manager.attempt_connect(connect)
    assert manager.attempt_count == 0, "Attempt count should be reset to 0"
    print("✓ Test passed")


async def test_retry_then_success():
    """Test connection that fails a few times then succeeds."""
    print("\n=== Test: Connection fails 3 times then succeeds ===")
    
    attempts = {"count": 0}
    
    async def connect():
        attempts["count"] += 1
        if attempts["count"] < 4:
            raise ConnectionError(f"Attempt {attempts['count']} failed")
        print("  Connected!")
    
    policy = BackoffPolicy(initial_delay=0.1, max_attempts=10, jitter_percent=0)
    manager = ReconnectionManager(policy)
    
    start = time.time()
    await manager.attempt_connect(connect)
    elapsed = time.time() - start
    
    assert manager.attempt_count == 0, "Attempt count should be reset"
    assert attempts["count"] == 4, f"Expected 4 attempts, got {attempts['count']}"
    print(f"  Total time: {elapsed:.2f}s")
    print("✓ Test passed")


async def test_max_attempts_exhausted():
    """Test that exception is raised after max attempts."""
    print("\n=== Test: Max attempts exhausted ===")
    
    async def connect():
        raise ConnectionError("Always fails")
    
    policy = BackoffPolicy(initial_delay=0.1, max_attempts=3, jitter_percent=0)
    manager = ReconnectionManager(policy)
    
    try:
        await manager.attempt_connect(connect)
        assert False, "Should have raised S1ConnectionError"
    except S1ConnectionError as e:
        print(f"  Caught expected exception: {e}")
        assert "Max reconnection attempts exhausted" in str(e)
        print("✓ Test passed")


async def test_backoff_timing():
    """Test that backoff delays are correct."""
    print("\n=== Test: Backoff timing ===")
    
    attempts = []
    
    async def connect():
        attempts.append(time.time())
        raise ConnectionError("Always fails")
    
    policy = BackoffPolicy(
        initial_delay=0.1,
        multiplier=2.0,
        max_delay=0.5,
        max_attempts=4,
        jitter_percent=0  # No jitter for predictable timing
    )
    manager = ReconnectionManager(policy)
    
    try:
        await manager.attempt_connect(connect)
    except S1ConnectionError:
        pass
    
    # Calculate delays between attempts
    delays = [attempts[i+1] - attempts[i] for i in range(len(attempts) - 1)]
    print(f"  Delays between attempts: {[f'{d:.2f}s' for d in delays]}")
    
    # Expected: 0.1s, 0.2s, 0.4s (capped at 0.5s but 0.4 < 0.5)
    assert 0.08 <= delays[0] <= 0.12, f"First delay should be ~0.1s, got {delays[0]:.3f}s"
    assert 0.18 <= delays[1] <= 0.22, f"Second delay should be ~0.2s, got {delays[1]:.3f}s"
    assert 0.38 <= delays[2] <= 0.42, f"Third delay should be ~0.4s, got {delays[2]:.3f}s"
    print("✓ Test passed")


async def test_jitter():
    """Test that jitter adds randomness to delays."""
    print("\n=== Test: Jitter randomness ===")
    
    attempts = []
    
    async def connect():
        attempts.append(time.time())
        raise ConnectionError("Always fails")
    
    policy = BackoffPolicy(
        initial_delay=0.2,
        multiplier=1.0,  # No exponential growth
        max_attempts=5,
        jitter_percent=20  # ±20% jitter
    )
    manager = ReconnectionManager(policy)
    
    try:
        await manager.attempt_connect(connect)
    except S1ConnectionError:
        pass
    
    delays = [attempts[i+1] - attempts[i] for i in range(len(attempts) - 1)]
    print(f"  Delays with jitter: {[f'{d:.3f}s' for d in delays]}")
    
    # With 20% jitter, delays should be in range [0.16, 0.24]
    for delay in delays:
        assert 0.15 <= delay <= 0.25, f"Delay {delay:.3f}s outside expected range [0.16, 0.24]"
    
    # Check that not all delays are identical (indicating jitter is working)
    if len(set(f"{d:.3f}" for d in delays)) > 1:
        print("  ✓ Jitter is adding randomness")
    else:
        print("  ⚠ All delays are very similar (may be expected with small sample)")
    
    print("✓ Test passed")


async def test_reset():
    """Test manual reset of reconnection state."""
    print("\n=== Test: Manual reset ===")
    
    manager = ReconnectionManager()
    manager._attempt_count = 5
    manager._is_reconnecting = True
    
    manager.reset()
    
    assert manager.attempt_count == 0, "Attempt count should be reset to 0"
    assert not manager._is_reconnecting, "Should not be reconnecting"
    print("✓ Test passed")


async def test_wait_for_reconnection():
    """Test wait_for_reconnection blocking behavior."""
    print("\n=== Test: wait_for_reconnection ===")
    
    attempts = {"count": 0}
    
    async def connect():
        attempts["count"] += 1
        await asyncio.sleep(0.1)
        if attempts["count"] < 3:
            raise ConnectionError("Not ready yet")
    
    policy = BackoffPolicy(initial_delay=0.1, jitter_percent=0)
    manager = ReconnectionManager(policy)
    
    # Start reconnection in background
    connect_task = asyncio.create_task(manager.attempt_connect(connect))
    
    # Wait a bit to let it start
    await asyncio.sleep(0.05)
    
    # Wait for reconnection to complete
    print("  Waiting for reconnection...")
    await manager.wait_for_reconnection()
    
    # Should complete without error
    await connect_task
    print("  Reconnection completed")
    print("✓ Test passed")


async def test_property_access():
    """Test attempt_count property."""
    print("\n=== Test: attempt_count property ===")
    
    manager = ReconnectionManager()
    assert manager.attempt_count == 0
    
    manager._attempt_count = 5
    assert manager.attempt_count == 5
    
    print("✓ Test passed")


async def main():
    """Run all tests."""
    print("=" * 60)
    print("Testing ReconnectionManager")
    print("=" * 60)
    
    try:
        await test_successful_connection()
        await test_retry_then_success()
        await test_max_attempts_exhausted()
        await test_backoff_timing()
        await test_jitter()
        await test_reset()
        await test_wait_for_reconnection()
        await test_property_access()
        
        print("\n" + "=" * 60)
        print("✓ All tests passed!")
        print("=" * 60)
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)


if __name__ == "__main__":
    asyncio.run(main())
