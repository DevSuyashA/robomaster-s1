# Connection Mode Detection

This document describes the automatic connection mode detection feature for the Robomaster S1 SDK.

## Overview

The `detect_connection_mode()` function automatically discovers the best way to connect to your Robomaster S1 robot using a priority-based heuristic approach.

## Detection Priority

The detection process follows this priority order:

1. **USB-RNDIS** (Highest Priority)
   - Checks for network interface in `192.168.42.0/24` subnet
   - Attempts TCP connection to `192.168.42.2:40923`
   - Fastest and most reliable connection method

2. **STA Mode** (Medium Priority)
   - First checks cached IP from previous successful connection
   - If no cache, listens for UDP discovery broadcast for 5 seconds
   - Validates discovered IP with TCP probe
   - Caches successful IP to `~/.robomaster_s1/last_ip`

3. **AP Mode** (Lower Priority)
   - Checks if host is connected to robot's Wi-Fi network (`192.168.2.0/24`)
   - Attempts TCP connection to `192.168.2.1:40923`

4. **User Prompt** (Fallback)
   - If all automatic detection fails, prompts user to select mode manually
   - Provides options: AP, STA, USB, or manual IP entry

## Usage

### Basic Usage

```python
import asyncio
from robomaster_s1 import detect_connection_mode

async def main():
    mode, ip = await detect_connection_mode()
    print(f"Detected {mode.name} mode, robot at {ip}")

asyncio.run(main())
```

### With Logging

```python
import asyncio
import logging
from robomaster_s1 import detect_connection_mode, ConnectionMode

logging.basicConfig(level=logging.INFO)

async def main():
    try:
        mode, ip = await detect_connection_mode()
        
        if mode == ConnectionMode.USB:
            print("Using USB direct connection")
        elif mode == ConnectionMode.STA:
            print(f"Robot found on network at {ip}")
        elif mode == ConnectionMode.AP:
            print("Connected to robot's Wi-Fi hotspot")
        
        # Use ip to connect to robot...
        
    except Exception as e:
        print(f"Detection failed: {e}")

asyncio.run(main())
```

## Helper Functions

### probe_tcp()

Test if a TCP connection can be established to a given host and port.

```python
from robomaster_s1 import probe_tcp

# Check if robot is reachable
is_reachable = await probe_tcp("192.168.42.2", port=40923, timeout=1.0)
if is_reachable:
    print("Robot is online!")
```

**Parameters:**
- `host` (str): Target IP address
- `port` (int, optional): TCP port (default: 40923)
- `timeout` (float, optional): Connection timeout in seconds (default: 1.0)

**Returns:**
- `bool`: True if connection successful, False otherwise

## Connection Modes

The detection returns a tuple of `(ConnectionMode, str)` where ConnectionMode can be:

- `ConnectionMode.USB` - USB-RNDIS direct connection
- `ConnectionMode.STA` - Station mode (robot on existing Wi-Fi network)
- `ConnectionMode.AP` - Access Point mode (robot creates its own Wi-Fi)
- `ConnectionMode.UNKNOWN` - Custom IP address provided manually

## Error Handling

If all detection methods fail and the user aborts the prompt, a `DiscoveryFailed` exception is raised:

```python
from robomaster_s1 import detect_connection_mode, DiscoveryFailed

try:
    mode, ip = await detect_connection_mode()
except DiscoveryFailed as e:
    print(f"Could not detect robot: {e}")
    # Handle error or retry
```

## Caching

STA mode detection uses a cache file at `~/.robomaster_s1/last_ip` to remember the last successful IP address. This significantly speeds up detection on subsequent runs.

The cache is automatically:
- Created when a STA mode robot is successfully discovered
- Checked before performing UDP discovery
- Updated when a new STA IP is found

To clear the cache:
```bash
rm ~/.robomaster_s1/last_ip
```

## Network Requirements

### USB Mode
- Robot connected via USB cable
- USB-RNDIS driver installed (usually automatic on Linux/macOS)
- Network interface in `192.168.42.0/24` subnet

### STA Mode
- Robot and computer on same Wi-Fi network
- UDP port 40926 accessible for discovery broadcasts
- TCP port 40923 accessible for commands

### AP Mode
- Computer connected to robot's Wi-Fi hotspot
- Default SSID: `RMTT-XXXXXX` or `RoboMaster-XXXXXX`
- Network interface in `192.168.2.0/24` subnet

## Troubleshooting

### Detection Takes Long Time
- STA mode UDP discovery waits 5 seconds
- To skip, manually select mode when prompted
- Or use cached IP by connecting once successfully

### All Detection Methods Fail
- Verify robot is powered on
- Check network connectivity
- Ensure firewall allows UDP 40926 and TCP 40923
- Try manual mode selection from prompt

### User Prompt Appears Every Time
- USB/AP: Check network interface configuration
- STA: Ensure UDP broadcasts reach your computer
- STA: Check cache file exists at `~/.robomaster_s1/last_ip`

## Testing

The module includes comprehensive unit tests with mocked network calls:

```bash
# Run mode detection tests
python3 test_mode_detection.py

# Run unit tests with mocks
python3 test_mode_detection_unit.py

# Run demo (will attempt real detection)
python3 demo_mode_detection.py
```

## Implementation Details

### Detection Flow

```
detect_connection_mode()
    |
    +-> _detect_usb_mode()
    |   +-> Check 192.168.42.0/24 interface
    |   +-> Probe 192.168.42.2:40923
    |   +-> Return if successful
    |
    +-> _detect_sta_mode()
    |   +-> Check cached IP
    |   |   +-> Probe cached IP
    |   |   +-> Return if successful
    |   +-> Start UDP listener (5s timeout)
    |   +-> Validate discovered IP
    |   +-> Cache IP if successful
    |   +-> Return if successful
    |
    +-> _detect_ap_mode()
    |   +-> Check 192.168.2.0/24 interface
    |   +-> Probe 192.168.2.1:40923
    |   +-> Return if successful
    |
    +-> _prompt_user_for_mode()
        +-> Display menu
        +-> Handle user choice
        +-> Return selected mode
```

### UDP Discovery Protocol

The UDP discovery listener waits for broadcast packets on port 40926. When a packet is received:

1. Extract source IP address
2. Validate packet appears to be from S1 robot
3. Perform TCP probe to verify robot is accessible
4. Return IP if validation succeeds

## Standard Library Only

The entire implementation uses only Python standard library:
- `asyncio` - Async/await and network operations
- `socket` - Network interface checking
- `logging` - Debug and info logging
- `pathlib` - Cache file management
- `os` - Environment access

No external dependencies required.
