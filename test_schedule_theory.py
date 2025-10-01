#!/usr/bin/env python3
"""
Test Schedule Theory Script

Based on analysis, we believe b9544003 (Configuration) encodes:
- Byte 0: Start hour with offset (start_hour - 2)
- Bytes 2-3: Duration in minutes (little-endian 16-bit)
- Byte 4: Intensity (0-255)

Let's test this theory!
"""

import asyncio
import datetime
from smart_garden_controller import SmartGardenController
import sys

async def set_schedule_direct(controller, start_hour: int, end_hour: int, intensity: int = 216):
    """
    Write schedule directly to b9544003 using our discovered format
    """
    # Calculate duration in minutes
    duration_hours = (end_hour - start_hour) % 24
    duration_minutes = duration_hours * 60

    # Encode start hour (our theory: start_hour - 2)
    start_byte = (start_hour - 2) % 24

    # Build the payload for b9544003
    # Format: [start_byte, 0, duration_high, duration_low, intensity, 0, 0, 0, 0]
    # NOTE: Bytes 2-3 are BIG-ENDIAN (high byte first)!
    payload = bytes([
        start_byte,                        # byte 0: start hour - 2
        0,                                 # byte 1: always 0 (unknown)
        (duration_minutes >> 8) & 0xFF,    # byte 2: duration HIGH byte (big-endian)
        duration_minutes & 0xFF,           # byte 3: duration LOW byte
        intensity,                          # byte 4: intensity
        0, 0, 0, 0                         # bytes 5-8: unknown (always 0)
    ])

    service_uuid = "71d7fe50-a841-4c27-9a80-5307bee17c2a"
    config_uuid = "b9544003-3156-4921-a5c3-ed399d9b4433"

    print(f"\n{'='*60}")
    print(f"📝 Setting schedule: {start_hour:02d}:00 - {end_hour:02d}:00")
    print(f"{'='*60}")
    print(f"Duration: {duration_hours} hours ({duration_minutes} minutes)")
    print(f"Intensity: {intensity}")
    print(f"\nPayload breakdown:")
    print(f"  Byte 0 (start): {start_byte} (calculated as {start_hour} - 2)")
    print(f"  Byte 1: {payload[1]}")
    print(f"  Bytes 2-3 (duration): {duration_minutes} minutes (0x{payload[2]:02x}{payload[3]:02x})")
    print(f"  Byte 4 (intensity): {intensity}")
    print(f"  Full hex: {payload.hex()}")

    try:
        await controller.write_characteristic(service_uuid, config_uuid, payload)
        print("\n✅ Write successful!")
        return True
    except Exception as e:
        print(f"\n❌ Write failed: {e}")
        return False

async def read_current_config(controller):
    """Read and display current b9544003 configuration"""
    service_uuid = "71d7fe50-a841-4c27-9a80-5307bee17c2a"
    config_uuid = "b9544003-3156-4921-a5c3-ed399d9b4433"

    try:
        data = await controller.read_characteristic(service_uuid, config_uuid)
        if data and len(data) >= 5:
            start_byte = data[0]
            # Big-endian: byte 2 is high, byte 3 is low
            duration_minutes = (data[2] << 8) | data[3]
            intensity = data[4]

            # Decode using our theory
            actual_start_hour = (start_byte + 2) % 24
            duration_hours = duration_minutes / 60
            end_hour = (actual_start_hour + int(duration_hours)) % 24

            print(f"\n📖 Current Configuration (b9544003):")
            print(f"  Raw hex: {data.hex()}")
            print(f"  Byte 0: {start_byte}")
            print(f"  Duration: {duration_minutes} minutes ({duration_hours:.1f} hours)")
            print(f"  Intensity: {intensity}")
            print(f"\n🔍 Decoded schedule:")
            print(f"  Start: {actual_start_hour:02d}:00 (byte 0 + 2)")
            print(f"  End: {end_hour:02d}:00")
            print(f"  Duration: {duration_hours:.1f} hours")
            print(f"  Intensity: {intensity}/255 ({intensity*100//255}%)")

            return data
    except Exception as e:
        print(f"❌ Read failed: {e}")

    return None

async def main():
    if len(sys.argv) < 2:
        print("Usage: python test_schedule_theory.py <MAC_ADDRESS> [command] [args]")
        print("\nCommands:")
        print("  read                    - Read and decode current schedule")
        print("  set START END [INTENSITY] - Set schedule (hours 0-23)")
        print("\nExamples:")
        print("  python test_schedule_theory.py <MAC> read")
        print("  python test_schedule_theory.py <MAC> set 6 20")
        print("  python test_schedule_theory.py <MAC> set 8 22 200")
        print("  python test_schedule_theory.py <MAC> interactive")
        return

    mac_address = sys.argv[1]
    command = sys.argv[2] if len(sys.argv) > 2 else "read"

    controller = SmartGardenController()

    # Connect
    print(f"🔌 Connecting to {mac_address}...")
    if not await controller.connect_to_device(mac_address):
        print("❌ Failed to connect")
        return

    await controller.discover_services()
    print("✅ Connected!\n")

    try:
        if command == "read":
            await read_current_config(controller)

        elif command == "set" and len(sys.argv) >= 5:
            start_hour = int(sys.argv[3])
            end_hour = int(sys.argv[4])
            intensity = int(sys.argv[5]) if len(sys.argv) > 5 else 216

            if not (0 <= start_hour <= 23 and 0 <= end_hour <= 23):
                print("❌ Hours must be 0-23")
                return
            if not (0 <= intensity <= 255):
                print("❌ Intensity must be 0-255")
                return

            # Read before
            print("📖 Before:")
            await read_current_config(controller)

            # Set schedule
            await asyncio.sleep(1)
            success = await set_schedule_direct(controller, start_hour, end_hour, intensity)

            if success:
                # Disconnect so app can connect
                await asyncio.sleep(2)
                print("\n🔌 Disconnecting so you can check the app...")
                await controller.disconnect()

                input("\n⏸️  CHECK THE APP NOW! Press ENTER when done...")

                # Reconnect and read back
                print("🔌 Reconnecting...")
                if await controller.connect_to_device(mac_address):
                    await controller.discover_services()
                    print("\n📖 After:")
                    await read_current_config(controller)

        elif command == "interactive":
            # Interactive mode
            while True:
                print("\n" + "="*60)
                response = input("\nEnter start hour (0-23) or 'done': ").strip().lower()
                if response == 'done':
                    break

                try:
                    start_hour = int(response)
                    end_hour = int(input("Enter end hour (0-23): ").strip())
                    intensity_input = input("Intensity (0-255, default 216): ").strip()
                    intensity = int(intensity_input) if intensity_input else 216

                    if not (0 <= start_hour <= 23 and 0 <= end_hour <= 23):
                        print("❌ Hours must be 0-23")
                        continue
                    if not (0 <= intensity <= 255):
                        print("❌ Intensity must be 0-255")
                        continue

                    # Set and verify
                    success = await set_schedule_direct(controller, start_hour, end_hour, intensity)

                    if success:
                        await asyncio.sleep(2)
                        print("\n🔌 Disconnecting for app check...")
                        await controller.disconnect()

                        app_start = input("\n📱 App shows START hour: ").strip()
                        app_end = input("📱 App shows END hour: ").strip()

                        print(f"\n✅ Test complete!")
                        print(f"   We set: {start_hour}:00 - {end_hour}:00")
                        print(f"   App shows: {app_start}:00 - {app_end}:00")

                        if app_start == str(start_hour) and app_end == str(end_hour):
                            print("   🎉 PERFECT MATCH! Theory confirmed!")
                        else:
                            print("   ⚠️  Mismatch - need to adjust theory")

                        # Reconnect for next test
                        print("\n🔌 Reconnecting...")
                        if not await controller.connect_to_device(mac_address):
                            print("❌ Failed to reconnect")
                            break
                        await controller.discover_services()

                except ValueError:
                    print("❌ Invalid input")
                    continue
                except KeyboardInterrupt:
                    print("\n🛑 Interrupted")
                    break
        else:
            print("❌ Invalid command or missing arguments")

    finally:
        await controller.disconnect()
        print("\n🔌 Disconnected")

if __name__ == "__main__":
    asyncio.run(main())
