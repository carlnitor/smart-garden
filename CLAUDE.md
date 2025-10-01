# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a reverse-engineered Python BLE controller for ESP32-based smart garden/hydroponic systems. The original Android app (`smartGarten`) was removed from app stores, so this project recreates the BLE communication protocol to enable direct device control.

**Key Components:**
- `smart_garden_controller.py` - Main BLE controller (950 lines)
- `extracted_apk/` - Decompiled Android app for protocol reference
- `smart_garden_backup_*.json` - Device state backups (auto-generated)

## Development Environment

### Setup
```bash
# Create virtual environment
python3 -m venv smart_garden_env
source smart_garden_env/bin/activate  # Windows: smart_garden_env\Scripts\activate

# Install dependencies
pip install bleak>=0.21.0 asyncio-mqtt>=0.16.1
```

### Common Commands
```bash
# Scan for devices
python smart_garden_controller.py --scan

# Read device state
python smart_garden_controller.py --connect <MAC_ADDRESS> --read

# Backup settings (always do before changes)
python smart_garden_controller.py --connect <MAC_ADDRESS> --backup

# Set light duration (hours)
python smart_garden_controller.py --connect <MAC_ADDRESS> --light 14

# Set light times (calculates duration)
python smart_garden_controller.py --connect <MAC_ADDRESS> --light-on 6 --light-off 21

# Set light intensity (0-255)
python smart_garden_controller.py --connect <MAC_ADDRESS> --intensity 128

# Restore from backup
python smart_garden_controller.py --connect <MAC_ADDRESS> --restore <backup_file.json>

# Analyze timing mechanism
python smart_garden_controller.py --connect <MAC_ADDRESS> --analyze-timing
```

## Code Architecture

### BLE Protocol Structure

**Service UUID:** `71d7fe50-a841-4c27-9a80-5307bee17c2a`

**Key Characteristics:**
- `b9544000` - Firmware version (READ)
- `b9544001` - Sensor readings (READ/WRITE): Temperature, humidity, timing data
- `b9544002` - Sensor buffer (READ/NOTIFY): 24-byte continuous data
- **`b9544003` - Configuration (READ/WRITE): LIGHT SCHEDULE - 9 bytes [FULLY DECODED]**
- `b9544015` - Light timer (READ/WRITE): Legacy/alternate control
- `b9544016` - Multi-config (READ/WRITE): Purpose unknown (NOT used for scheduling)
- `b954400f`, `b9544010` - Commands (WRITE): Control commands
- `b9544011` - Notifications (NOTIFY): Real-time updates
- `b9544012-14` - Status flags (READ/WRITE/NOTIFY)

### Core Classes

**SmartGardenController** (`smart_garden_controller.py:21`)
- `scan_devices()` - BLE discovery with smart garden detection
- `connect_to_device()` - Establish BLE connection
- `read_all_sensors()` - Read and decode all characteristics
- `set_light_schedule()` - Control light duration (writes to `b9544016`)
- `set_light_times()` - Convert start/stop times to duration
- `backup_current_state()` - Save all characteristic values to JSON
- `restore_from_backup()` - Restore device state from JSON
- `decode_timing_data()` - Parse 10-byte timing/sensor data
- `analyze_timer_offset()` - Investigate daily start time mechanism

### Data Formats

**Light Schedule (`b9544003`):** 9 bytes [FULLY DECODED] ✅
```
Byte 0: (start_hour - 2) % 24        [Start time with timezone offset]
Byte 1: 0                             [Unused]
Bytes 2-3: duration_in_minutes        [16-bit big-endian]
Byte 4: intensity (0-255)             [Light brightness]
Bytes 5-8: 0                          [Unused]
```

**Example:** 06:00-21:00 at 85% intensity (216/255)
```
0x04 00 03 84 d8 00 00 00 00
   │  │   │  │  │
   │  │   │  │  └─ Intensity: 216
   │  │   └──┴──── Duration: 0x0384 = 900 minutes = 15 hours
   │  └─────────── Unused
   └────────────── Start: 6 - 2 = 4
```

**Sensor Readings (`b9544001`):** Variable length
- Temperature/humidity readings (first bytes)
- Additional timing/sensor data

**Backup JSON Structure:**
```json
{
  "device_address": "MAC",
  "timestamp": "ISO-8601",
  "firmware_version": "1.10.0",
  "characteristics": {
    "uuid": {
      "hex": "raw_hex_data",
      "length": byte_count,
      "description": "human_readable"
    }
  }
}
```

## Development Guidelines

### Safety-First Approach
- **Always create backups before write operations** - Implemented via `backup_first=True` parameter
- **All setting changes auto-backup** unless `--no-backup` specified
- **Restore functionality** for reverting changes
- **Never commit secrets** - Device MAC addresses in backups are OK (local hardware IDs)

### BLE Communication Patterns
- Read operations use `client.read_gatt_char(uuid)`
- Write operations use `client.write_gatt_char(uuid, bytes)`
- Notifications require `client.start_notify(uuid, callback)`
- Always check `client.is_connected` before operations
- Use `asyncio.sleep(1)` after writes to allow device processing

### Protocol Breakthrough (October 2025) 🎉
- **SOLVED:** Complete light schedule protocol reverse-engineered
- **Start time control:** ✅ Working via characteristic `b9544003`
- **End time control:** ✅ Calculated from start + duration
- **Timezone encoding:** Start hour uses -2 offset (byte 0 = actual_hour - 2)
- **Duration format:** Big-endian 16-bit integer in minutes
- **All timing features:** ✅ Fully functional

### Testing New Features
1. Create backup: `--backup`
2. Make change with small, safe values
3. Read back to verify: `--read`
4. Test for 24+ hours to observe full cycle
5. Document findings in code comments
6. Add restore capability: `--restore`

## Plant Growing Schedules

From extracted APK database (`extracted_apk/assets/flutter_assets/assets/plantdb/`):

| Plant Type | Week 0-1 | Week 2-3 | Week 4-5 | Week 6-8 |
|------------|----------|----------|----------|----------|
| General | 12h | 15h | 15h | 14h |
| Lettuce | 13h | 15h | 15h | 14h |
| Herbs | 12h | 15h | 15h | 14h |
| Vegetables | 13h | 15h | 15h | N/A |
| Basil | 12h | 15h | 15h | 14h |

**Light intensity range:** 85% (216/255) for vegetative growth

## Reverse Engineering Reference

### Original APK Details
- **Package:** `de.simpleplant.smartgarten`
- **Version:** 1.11.0 (build 34)
- **Framework:** Flutter (assets in `extracted_apk/assets/flutter_assets/`)
- **BLE Protocol:** Defined in `extracted_apk/bledata.proto`
- **Firmware:** ESP32 v1.10.0 (built Mar 26, 2021) in `extracted_apk/assets/firmware/`

### Files for Protocol Research
- `extracted_apk/bledata.proto` - Protobuf message definitions
- `extracted_apk/AndroidManifest.xml` - App permissions and config
- `extracted_apk/assets/firmware/firmware.bin` - ESP32 binary (for future analysis)
- `extracted_apk/smali/` - Decompiled Java/Kotlin code

### Device Information
- **Hardware:** ESP32-based controller
- **Firmware:** 1.10.0 (read from characteristic `b9544000`)
- **Device name pattern:** `smartGarten[XXXXXX]` (6 hex digits)
- **Bluetooth:** BLE/GATT, standard profiles

## Troubleshooting

### Common Issues
- **"No devices found"** - Enable system Bluetooth, move closer, increase scan duration
- **"Connection failed"** - Disconnect from original app, restart device, check MAC address
- **"Write failed"** - Device busy or protected characteristic, retry after 30s
- **"Permission denied" (Linux)** - Add user to `bluetooth` group or use `sudo`

### Debug Logging
```python
# Enable in smart_garden_controller.py:18
logging.basicConfig(level=logging.DEBUG)
```

## Future Development Areas

### Known Protocol Gaps
1. ~~**Timer offset mechanism**~~ - ✅ SOLVED (see b9544003 format above)
2. **Pump control** - Watering system characteristics (not yet mapped)
3. **Nutrient dosing** - EC adjustment commands
4. **Temperature control** - Heating/cooling integration
5. **pH sensors** - Calibration and reading commands
6. **Notifications** - Real-time event subscriptions via `b9544011`
7. **Purpose of `b9544016`** - 10-byte characteristic (not used for scheduling)

### Enhancement Ideas
- Web interface using Flask/FastAPI
- Automated plant-specific schedules
- Historical data logging (SQLite)
- Home Assistant integration
- Mobile app (React Native)
- Multiple device management
