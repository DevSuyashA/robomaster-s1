# UDP Discovery Listener Implementation

## Overview
Implemented UDP broadcast listener for discovering Robomaster S1 robots in STA mode on port 40926.

## Files Created/Modified

### New Files
1. **robomaster_s1/udp_discovery.py** - Main implementation
   - `UDPDiscoveryListener` class with async context manager support
   - `_DiscoveryProtocol` internal protocol handler
   - `_is_valid_ip()` IP validation helper

2. **test_udp_discovery.py** - Comprehensive test suite
   - Valid discovery packet handling
   - Timeout behavior
   - Malformed packet rejection
   - Context manager functionality

3. **test_udp_edge_cases.py** - Edge case testing
   - Non-UTF-8 packet handling
   - Invalid IP format validation
   - Valid IP boundary testing
   - Extra data rejection

4. **example_udp_discovery.py** - Usage examples
   - Basic discovery workflow
   - Context manager usage
   - Error handling patterns

### Modified Files
1. **robomaster_s1/__init__.py** - Added UDPDiscoveryListener to exports

## Implementation Details

### Class: UDPDiscoveryListener

**Methods:**
- `async discover(timeout: float = 5.0) -> str`
  - Listens for UDP broadcasts on 0.0.0.0:40926
  - Returns robot IP address as string
  - Raises `Timeout` if no packet within timeout
  - Raises `MalformedResponse` if invalid packet format
  - Raises `DiscoveryFailed` on socket errors

- `async __aenter__() / __aexit__(...)` - Context manager support
- `async close()` - Manual cleanup if not using context manager

### Packet Format
- Expected: `robot ip 192.168.x.x`
- Parsed by: UTF-8 decode → split on whitespace → extract last token
- Validated: 4 octets, each 0-255, separated by dots

### Error Handling
1. **Timeout**: No broadcast received within timeout period
   - Provides operation name and timeout duration
   
2. **MalformedResponse**: Invalid packet format
   - Includes raw response and reason for debugging
   - Covers: wrong prefix, missing IP, invalid IP format, non-UTF-8 data
   
3. **DiscoveryFailed**: Socket/OS level errors
   - Port in use, permission denied, etc.
   - Includes OS error details

### Technical Features
- Uses `asyncio.create_datagram_endpoint()` for UDP
- Maximum packet size: 1024 bytes
- Proper resource cleanup via context manager
- Full type hints throughout
- Standard library only (no external dependencies)

## Testing

All tests passing:
- ✓ Valid packet parsing and IP extraction
- ✓ Timeout behavior (0.5s test timeout)
- ✓ Malformed packet rejection
- ✓ Non-UTF-8 packet handling
- ✓ Invalid IP format validation (256.x, missing octets, extra octets, etc.)
- ✓ Valid IP edge cases (0.0.0.0, 255.255.255.255)
- ✓ Context manager cleanup
- ✓ Socket resource management

## Usage Example

```python
import asyncio
from robomaster_s1 import UDPDiscoveryListener, Timeout

async def main():
    listener = UDPDiscoveryListener()
    try:
        robot_ip = await listener.discover(timeout=5.0)
        print(f"Found robot at {robot_ip}")
    except Timeout:
        print("No robot broadcast received, try AP mode or manual IP")

asyncio.run(main())
```

Or with context manager:

```python
async with UDPDiscoveryListener() as listener:
    robot_ip = await listener.discover(timeout=5.0)
```

## Verification

All ticket requirements met:
- ✓ File: `robomaster_s1/udp_discovery.py`
- ✓ Class: `UDPDiscoveryListener`
- ✓ Listens on UDP 0.0.0.0:40926
- ✓ Method: `async discover(timeout: float = 5.0) -> str`
- ✓ Packet format parsing: `robot ip 192.168.x.x`
- ✓ IP validation (dots, octets 0-255)
- ✓ Error handling (Timeout, MalformedResponse, DiscoveryFailed)
- ✓ Uses `asyncio.create_datagram_endpoint()`
- ✓ Max packet size: 1024 bytes
- ✓ Standard library only
- ✓ Full type hints
- ✓ Context manager support (`async with`)
- ✓ Clean socket cleanup
