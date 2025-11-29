#!/usr/bin/env python3
"""Demo script showing mode detection usage."""

import asyncio
import logging

from robomaster_s1 import ConnectionMode, detect_connection_mode


async def main():
    """Demo of connection mode detection."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    print("=" * 60)
    print("Robomaster S1 Connection Mode Detection Demo")
    print("=" * 60)
    print()
    print("This will attempt to auto-detect your S1 connection method.")
    print("Detection priority: USB → STA → AP → User Prompt")
    print()
    print("Starting detection...")
    print("-" * 60)
    
    try:
        mode, ip = await detect_connection_mode()
        print("-" * 60)
        print()
        print(f"✓ Detection successful!")
        print(f"  Mode: {mode.name}")
        print(f"  Robot IP: {ip}")
        print()
        
        if mode == ConnectionMode.USB:
            print("USB mode detected - direct connection via USB cable")
        elif mode == ConnectionMode.STA:
            print("STA mode detected - robot on your Wi-Fi network")
        elif mode == ConnectionMode.AP:
            print("AP mode detected - connected to robot's Wi-Fi hotspot")
        elif mode == ConnectionMode.UNKNOWN:
            print("Manual IP provided - connection mode unknown")
        
    except KeyboardInterrupt:
        print("\n\n✗ Detection cancelled by user")
    except Exception as e:
        print(f"\n✗ Detection failed: {e}")


if __name__ == "__main__":
    asyncio.run(main())
