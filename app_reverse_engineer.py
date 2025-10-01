#!/usr/bin/env python3
"""
App Reverse Engineering Script

This script helps you discover what bytes the app writes for different schedules.

Process:
1. Script reads current state
2. You set a schedule in the APP
3. Script reads new state and shows what changed
4. Repeat for different schedules to find the pattern
"""

import asyncio
import json
import datetime
from smart_garden_controller import SmartGardenController
import sys

async def main():
    if len(sys.argv) < 2:
        print("Usage: python app_reverse_engineer.py <MAC_ADDRESS>")
        return

    mac_address = sys.argv[1]
    controller = SmartGardenController()

    print("\n" + "="*60)
    print("🔬 APP REVERSE ENGINEERING SESSION")
    print("="*60)
    print("\nThis will help discover what the app writes for schedules.")
    print("We'll read the device state, you change it in the app,")
    print("then we'll read again and show what changed.")
    print("="*60)

    # Connect
    if not await controller.connect_to_device(mac_address):
        print("❌ Failed to connect")
        return

    await controller.discover_services()

    service_uuid = "71d7fe50-a841-4c27-9a80-5307bee17c2a"

    # All characteristics to monitor
    chars = {
        "b9544000-3156-4921-a5c3-ed399d9b4433": "Firmware Version",
        "b9544001-3156-4921-a5c3-ed399d9b4433": "Sensor/Timing Data",
        "b9544002-3156-4921-a5c3-ed399d9b4433": "Sensor Buffer",
        "b9544003-3156-4921-a5c3-ed399d9b4433": "Configuration",
        "b9544012-3156-4921-a5c3-ed399d9b4433": "Status #1",
        "b9544013-3156-4921-a5c3-ed399d9b4433": "Status #2",
        "b9544014-3156-4921-a5c3-ed399d9b4433": "Status #3",
        "b9544015-3156-4921-a5c3-ed399d9b4433": "Light Timer (old?)",
        "b9544016-3156-4921-a5c3-ed399d9b4433": "Multi-Config",
    }

    results = []
    test_num = 0

    try:
        while True:
            test_num += 1
            print(f"\n{'='*60}")
            print(f"📊 TEST #{test_num}")
            print("="*60)

            # Read BEFORE
            print("\n📖 Reading current state...")
            before_state = {}
            for char_uuid, desc in chars.items():
                try:
                    data = await controller.read_characteristic(service_uuid, char_uuid)
                    before_state[char_uuid] = {
                        "hex": data.hex() if data else "",
                        "bytes": list(data) if data else [],
                        "description": desc
                    }
                except Exception as e:
                    print(f"⚠️  Could not read {desc}: {e}")

            # Disconnect so app can connect
            print("🔌 Disconnecting...")
            await controller.disconnect()

            # Wait for user to change in app
            print("\n" + "🔔"*30)
            print("⏸️  NOW USE THE APP TO SET A SCHEDULE!")
            print("🔔"*30)
            schedule_desc = input("\nDescribe what you set (e.g., '6:00-20:00'): ").strip()

            if schedule_desc.lower() == 'done':
                break

            app_start_hour = input("Start hour (0-23): ").strip()
            app_start_min = input("Start minute (0-59, or blank for 0): ").strip() or "0"
            app_end_hour = input("End hour (0-23): ").strip()
            app_end_min = input("End minute (0-59, or blank for 0): ").strip() or "0"

            # Reconnect and read AFTER
            print("\n🔌 Reconnecting...")
            if not await controller.connect_to_device(mac_address):
                print("❌ Failed to reconnect")
                break

            await controller.discover_services()

            print("📖 Reading new state...")
            after_state = {}
            for char_uuid, desc in chars.items():
                try:
                    data = await controller.read_characteristic(service_uuid, char_uuid)
                    after_state[char_uuid] = {
                        "hex": data.hex() if data else "",
                        "bytes": list(data) if data else [],
                        "description": desc
                    }
                except Exception as e:
                    print(f"⚠️  Could not read {desc}: {e}")

            # Compare and show changes
            print("\n" + "="*60)
            print("🔍 CHANGES DETECTED:")
            print("="*60)

            changes_found = False
            for char_uuid in before_state.keys():
                if char_uuid in after_state:
                    before_hex = before_state[char_uuid]["hex"]
                    after_hex = after_state[char_uuid]["hex"]

                    if before_hex != after_hex:
                        changes_found = True
                        desc = before_state[char_uuid]["description"]
                        print(f"\n✓ {desc} ({char_uuid[:8]}...)")
                        print(f"  BEFORE: {before_hex}")
                        print(f"  AFTER:  {after_hex}")

                        # Show byte-by-byte
                        before_bytes = before_state[char_uuid]["bytes"]
                        after_bytes = after_state[char_uuid]["bytes"]

                        if len(before_bytes) == len(after_bytes):
                            print(f"  Byte changes:")
                            for i, (b, a) in enumerate(zip(before_bytes, after_bytes)):
                                if b != a:
                                    print(f"    Byte {i}: {b:3d} (0x{b:02x}) → {a:3d} (0x{a:02x}) [delta: {a-b:+d}]")

            if not changes_found:
                print("❌ No changes detected! Make sure you saved in the app.")

            # Save result
            result = {
                "test_number": test_num,
                "timestamp": datetime.datetime.now().isoformat(),
                "schedule_description": schedule_desc,
                "app_start_hour": app_start_hour,
                "app_start_minute": app_start_min,
                "app_end_hour": app_end_hour,
                "app_end_minute": app_end_min,
                "before": before_state,
                "after": after_state
            }
            results.append(result)

            print("\n💾 Result recorded.")
            cont = input("\nTest another schedule? (yes/done): ").strip().lower()
            if cont == 'done':
                break

    except KeyboardInterrupt:
        print("\n🛑 Interrupted")
    finally:
        # Save all results
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"app_reverse_engineer_{timestamp}.json"

        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)

        print(f"\n💾 All results saved to: {filename}")
        print(f"📊 Total tests: {len(results)}")

        await controller.disconnect()
        print("🔌 Disconnected")

if __name__ == "__main__":
    asyncio.run(main())
