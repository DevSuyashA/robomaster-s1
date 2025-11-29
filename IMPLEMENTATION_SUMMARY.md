# Reconnection Backoff Implementation Summary

## Files Created/Modified

### New Files
1. **robomaster_s1/reconnection.py** (231 lines)
   - `ReconnectionManager` class with exponential backoff and jitter

### Modified Files
1. **robomaster_s1/__init__.py**
   - Added import and export for `ReconnectionManager`

### Test/Example Files (for validation)
1. **test_reconnection.py** - Comprehensive unit tests
2. **example_reconnection.py** - Usage examples with realistic scenarios

## Implementation Details

### ReconnectionManager Class

**Initialization:**
- `__init__(policy: BackoffPolicy = BackoffPolicy())` with defaults:
  - initial_delay: 1.0s
  - multiplier: 2.0
  - max_delay: 30.0s
  - max_attempts: 10
  - jitter_percent: 10%

**Public Methods:**
1. `async attempt_connect(connect_fn: Callable[[], Awaitable[None]]) -> None`
   - Implements retry loop with exponential backoff
   - Computes wait time: `min(initial_delay * (multiplier ** attempt), max_delay)`
   - Adds jitter: `wait_time *= (1 + random.uniform(-jitter_percent/100, +jitter_percent/100))`
   - Raises `S1ConnectionError` after max attempts with diagnostic message
   - Resets state on success

2. `async wait_for_reconnection() -> None`
   - Blocks until current reconnection completes
   - Uses `asyncio.Event` for signaling
   - Allows other coroutines to pause during reconnection

3. `reset() -> None`
   - Manually resets attempt count and internal state
   - Useful for user-triggered reconnect

4. `attempt_count -> int` (property)
   - Returns current attempt number (0 when not reconnecting, 1-based during reconnection)

**State Tracking:**
- Uses `asyncio.Event()` for signaling reconnection success
- Logs all attempts with timestamps, attempt numbers, and wait durations
- Tracks total elapsed time for error reporting

**Error Handling:**
- Catches all exceptions from `connect_fn()`
- Logs each failure with exception details
- On final failure, raises detailed `S1ConnectionError` with diagnostics:
  - Total time elapsed
  - Suggestions: robot power, SDK mode, firmware version, ARB counter

**Logging:**
- INFO level: Connection attempts, successful connections, wait times
- WARNING level: Failed attempts with exception details
- ERROR level: Final failure after max attempts

## Features Implemented

✅ Exponential backoff calculation  
✅ Random jitter (±10% by default)  
✅ Configurable policy via `BackoffPolicy` dataclass  
✅ Full type hints  
✅ Comprehensive logging  
✅ Async/await support  
✅ State tracking with `asyncio.Event`  
✅ Concurrent coroutine support via `wait_for_reconnection()`  
✅ Manual reset capability  
✅ Detailed error messages with diagnostics  
✅ Documented backoff curve in docstrings  
✅ Usage examples in docstrings  

## Testing Coverage

All tests pass successfully:
- Successful connection on first attempt
- Connection after multiple retries
- Max attempts exhausted (exception raised)
- Backoff timing accuracy
- Jitter randomness
- Manual reset functionality
- `wait_for_reconnection()` blocking behavior
- Property access

## Backoff Curve (Default 10% Jitter)

| Attempt | Base Delay | Range (with jitter) |
|---------|-----------|---------------------|
| 1       | 1.0s      | 0.9-1.1s           |
| 2       | 2.0s      | 1.8-2.2s           |
| 3       | 4.0s      | 3.6-4.4s           |
| 4       | 8.0s      | 7.2-8.8s           |
| 5       | 16.0s     | 14.4-17.6s         |
| 6-10    | 30.0s     | 27.0-33.0s (capped)|

## Dependencies

All from Python standard library:
- `asyncio` - async operations and Event
- `logging` - structured logging
- `random` - jitter calculation
- `time` - timestamp tracking
- `typing` - type hints

Robomaster S1 SDK imports:
- `robomaster_s1.config.BackoffPolicy` - configuration dataclass
- `robomaster_s1.exceptions.S1ConnectionError` - exception type
