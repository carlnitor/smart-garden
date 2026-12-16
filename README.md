# Smart Garden BLE Controller

> **⚠️ AI-Assisted Development Notice**
> This project was developed with significant assistance from AI. While tested, there may be errors or edge cases not yet discovered. Use at your own risk and always create backups before modifying device settings.

A Python-based Bluetooth Low Energy (BLE) controller for ESP32-based smart garden/hydroponic systems. This project reverse-engineered the communication protocol from a defunct Android app to enable direct control of smart garden devices from any computer.

**📱 Live web app:** [carlnitor.github.io/smart-garden](https://carlnitor.github.io/smart-garden/) — control your device via Web Bluetooth, no install required. Source in [`docs/`](docs/).

Requires a Chromium-based browser (Chrome, Edge, Opera, Brave) on Android, Windows, macOS, Linux, or ChromeOS. **Not supported** on Safari (iOS/macOS) or Firefox — those browsers don't implement Web Bluetooth. iPhone users can't use the web app at all.

## 🌱 Project Background

**Problem:** The original smart garden Android app (`smartGarten`) was removed from all app stores and the developer went out of business, leaving users unable to control their home hydroponic systems.

**Solution:** We reverse-engineered the BLE communication protocol and created a cross-platform Python controller that can run from any laptop/desktop with Bluetooth support.

## 🔍 What We Discovered

### Device Information
- **Hardware:** ESP32-based garden controller
- **Firmware Version:** 1.10.0 (built Mar 26, 2021)
- **Communication:** Bluetooth Low Energy (BLE/GATT)
- **Device Name Pattern:** `smartGarten[XXXXXX]` (e.g., `smartGarten2E718C`)

### BLE Protocol Structure
- **Service UUID:** `71d7fe50-a841-4c27-9a80-5307bee17c2a`
- **Communication:** Standard GATT characteristics with custom data formats
- **Architecture:** Read sensors, write commands, receive notifications

## 📋 BLE Characteristics Mapping

| Characteristic | Properties | Purpose | Current Value | Description |
|----------------|-----------|---------|---------------|-------------|
| `b9544000` | READ | Firmware Version | `312e31302e30` | "1.10.0" |
| `b9544002` | READ, NOTIFY | Sensor Buffer | `000000...` | 24 bytes of sensor data |
| `b9544001` | READ, WRITE | Sensor Readings | `68026710016802671901` | Temperature, humidity, etc. |
| `b9544003` | READ, WRITE | Configuration | `04000384d800000000` | System settings |
| `b9544012` | READ, WRITE, NOTIFY | Status #1 | `00` | Device status |
| `b9544013` | READ, WRITE, NOTIFY | Status #2 | `00` | Device status |
| `b9544014` | READ, WRITE, NOTIFY | Status #3 | `00` | Device status |
| `b9544015` | READ, WRITE | **Light Timer** | `02` | **Current: 2 (hours or mode)** |
| `b9544016` | READ, WRITE | Multi-Config | `010200000101010000` | Complex settings |
| `b9544010` | WRITE | Command #1 | N/A | Write-only commands |
| `b954400f` | WRITE | Command #2 | N/A | Write-only commands |
| `b9544011` | NOTIFY | Notifications | N/A | Real-time updates |

### Plant Database (From Original APK)

The original app included detailed plant growing schedules:

| Plant Type | Week 0-1 | Week 2-3 | Week 4-5 | Week 6-8 | Light Hours Range |
|------------|----------|----------|----------|----------|-------------------|
| General | 12h | 15h | 15h | 14h | 12-15h |
| Lettuce | 13h | 15h | 15h | 14h | 13-15h |
| Herbs | 12h | 15h | 15h | 14h | 12-15h |
| Vegetables | 13h | 15h | 15h | N/A | 13-15h |
| Basil | 12h | 15h | 15h | 14h | 12-15h |

## 🛠️ Installation

### Prerequisites
- Python 3.7+
- Bluetooth adapter (built into most laptops)
- Operating System: macOS, Linux, or Windows

### Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/carlnitor/smart-garden.git
   cd smart-garden
   ```

2. **Create virtual environment:**
   ```bash
   python3 -m venv smart_garden_env
   source smart_garden_env/bin/activate  # On Windows: smart_garden_env\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Verify installation:**
   ```bash
   python smart_garden_controller.py --scan
   ```

## 🎮 Usage

### Basic Commands

#### 1. Scan for Devices
```bash
python smart_garden_controller.py --scan
```
**Output:** Lists all BLE devices, highlights potential smart garden controllers.

#### 2. Read Current Settings
```bash
python smart_garden_controller.py --connect <MAC_ADDRESS> --read
```
**Example:**
```bash
python smart_garden_controller.py --connect 480C47EF-3AEE-793C-4238-CF582AB66A2D --read
```

#### 3. Backup Current Settings
```bash
python smart_garden_controller.py --connect <MAC_ADDRESS> --backup
```
**Creates:** `smart_garden_backup_YYYYMMDD_HHMMSS.json`

#### 4. Set Light Timer (with automatic backup)
```bash
# Set specific start/stop times (calculates duration automatically)
python smart_garden_controller.py --connect <MAC_ADDRESS> --light-on <START_HOUR> --light-off <STOP_HOUR>

# Set light intensity (0-255)
python smart_garden_controller.py --connect <MAC_ADDRESS> --intensity <INTENSITY>
```
**Examples:**
```bash
# Lights on 6AM-9PM (15 hours) at default intensity
python smart_garden_controller.py --connect 480C47EF-3AEE-793C-4238-CF582AB66A2D --light-on 6 --light-off 21

# Lights on 6AM-9PM (15 hours) at 50% intensity
python smart_garden_controller.py --connect 480C47EF-3AEE-793C-4238-CF582AB66A2D --light-on 6 --light-off 21 --intensity 128

# Evening lights: 8AM-10PM at 75% intensity
python smart_garden_controller.py --connect 480C47EF-3AEE-793C-4238-CF582AB66A2D --light-on 8 --light-off 22 --intensity 191
```

#### 5. Restore from Backup
```bash
python smart_garden_controller.py --connect <MAC_ADDRESS> --restore <BACKUP_FILE>
```
**Example:**
```bash
python smart_garden_controller.py --connect 480C47EF-3AEE-793C-4238-CF582AB66A2D --restore smart_garden_backup_20250930_122335.json
```

### Advanced Options

| Option | Description | Example |
|--------|-------------|---------|
| `--no-backup` | Skip automatic backup when changing settings | `--light-on 6 --light-off 20 --no-backup` |
| `--duration N` | Scan for N seconds (default: 10) | `--scan --duration 30` |
| `--light-on H` | Set light start time (hour 0-23) | `--light-on 6 --light-off 21` |
| `--light-off H` | Set light stop time (hour 0-23) | `--light-on 6 --light-off 21` |
| `--intensity N` | Set light intensity (0-255) | `--intensity 128` |

## 📁 Project Structure

```
smart-garden/
├── smart_garden_controller.py      # Main BLE controller script
├── smart_garden_backup_*.json      # Backup files (auto-generated)
├── requirements.txt                # Python dependencies
├── README.md                      # This documentation
├── CLAUDE.md                      # Development guide for Claude Code
├── PROTOCOL_DISCOVERY.md          # Protocol reverse-engineering details
├── QUICK_START.md                 # Quick start guide
├── extracted_apk/                 # Original APK analysis
│   └── assets/flutter_assets/
│       └── assets/
│           ├── firmware/
│           │   ├── firmware.bin   # ESP32 firmware (1.10.0)
│           │   └── version.txt
│           └── plantdb/
│               └── *.csv          # Plant growing schedules
└── smart_garden_env/              # Python virtual environment
```

## 🔒 Safety Features

### Automatic Backup System
- **Every command that changes settings automatically creates a backup first**
- **Backup files include timestamp and device info**
- **JSON format for human readability**
- **Restore function to undo any changes**

### Backup File Format
```json
{
  "device_address": "480C47EF-3AEE-793C-4238-CF582AB66A2D",
  "timestamp": "2025-09-30T12:23:35.123456",
  "firmware_version": "1.10.0",
  "characteristics": {
    "b9544015-3156-4921-a5c3-ed399d9b4433": {
      "hex": "02",
      "length": 1,
      "description": "Potential Light Timer"
    }
    // ... more characteristics
  }
}
```

## 🧪 Testing Protocol

Before making any changes to your device:

1. **Create a backup:**
   ```bash
   python smart_garden_controller.py --connect <MAC> --backup
   ```

2. **Test the change:**
   ```bash
   python smart_garden_controller.py --connect <MAC> --light-on 6 --light-off 20
   ```

3. **Verify it worked:**
   ```bash
   python smart_garden_controller.py --connect <MAC> --read
   ```

4. **If something goes wrong, restore:**
   ```bash
   python smart_garden_controller.py --connect <MAC> --restore <backup_file>
   ```

## ✅ SOLVED: Exact Start/Stop Time Control

### Protocol Discovery Breakthrough! 🎉

**Great news:** We've successfully reverse-engineered the complete timing protocol! You can now set EXACT start and stop times.

#### How it works:
- ✅ `--light-on 6 --light-off 21` now sets lights to turn on at **exactly 06:00** and off at **21:00**
- ✅ The device respects both **start time** and **duration**
- ✅ Works across all time ranges, including overnight schedules

#### Technical Implementation:
The schedule is controlled by characteristic `b9544003` (Configuration):
```
Byte 0: (start_hour - 2) % 24     [timezone offset encoding]
Byte 1: 0                          [unused]
Bytes 2-3: duration_in_minutes     [16-bit big-endian]
Byte 4: intensity                  [0-255]
Bytes 5-8: 0                       [unused]
```

#### Current Status:
- **Start Time Control:** ✅ Working perfectly
- **End Time Control:** ✅ Working perfectly
- **Duration Control:** ✅ Working perfectly
- **Intensity Control:** ✅ Working perfectly

## 🔬 Technical Details

### Communication Protocol
- **Transport:** Bluetooth Low Energy (BLE) GATT
- **Data Format:** Binary data (mix of little-endian and big-endian)
- **Command Structure:** Direct characteristic writes
- **Response:** Read characteristics to verify changes

### Light Schedule Control (FULLY DECODED)
The complete light schedule is controlled by characteristic `b9544003` (Configuration):

**Format:** 9 bytes
```
[0]: Start hour with offset = (desired_hour - 2) % 24
[1]: Unused (always 0)
[2]: Duration HIGH byte (big-endian)
[3]: Duration LOW byte
[4]: Intensity (0-255)
[5-8]: Unused (always 0)
```

**Example:** To set 06:00-21:00 at 85% intensity:
```
Start: 6 → byte[0] = (6 - 2) = 4
Duration: 15 hours = 900 minutes → bytes[2-3] = 0x0384
Intensity: 85% = 216 → byte[4] = 216
Result: 0x04 00 03 84 d8 00 00 00 00
```

**Note:** Characteristic `b9544016` (Multi-Config) is NOT used for scheduling despite earlier theories.

### Reverse Engineering Process
1. **APK Analysis:** Extracted and decompiled original Android app
2. **Protocol Discovery:** Found BLE protobuf definitions and service UUIDs
3. **Firmware Analysis:** Identified ESP32 Arduino firmware v1.10.0
4. **Plant Database:** Extracted CSV files with growing schedules
5. **Live Testing:** Connected to actual device to map characteristics

## 🐛 Troubleshooting

### Common Issues

#### "No devices found"
- **Cause:** Bluetooth disabled or device not in range
- **Solution:** Enable Bluetooth, move closer to device, try longer scan duration

#### "Connection failed" 
- **Cause:** Device busy, paired with phone, or out of range
- **Solution:** Disconnect from phone app, move closer, restart device

#### "Write failed"
- **Cause:** Incorrect data format or protected characteristic
- **Solution:** Check backup files for correct format, try different characteristics

#### "Permission denied" (Linux)
- **Cause:** Bluetooth permissions
- **Solution:** Run with `sudo` or add user to bluetooth group

### Debug Mode
Enable detailed logging:
```bash
export PYTHONPATH=.
python -c "import logging; logging.basicConfig(level=logging.DEBUG)" smart_garden_controller.py --connect <MAC> --read
```

## 🚀 Future Enhancements

### Planned Features
1. **Web Interface:** Browser-based control panel
2. **Scheduling:** Automated plant-specific light schedules
3. **Monitoring:** Historical data logging and charts  
4. **Mobile App:** React Native app for phone control
5. **Home Assistant Integration:** Smart home platform support

### Protocol Research Needed
- **Pump Control:** Identify watering system characteristics
- **Nutrient Control:** EC (electrical conductivity) adjustment commands
- **Temperature Control:** Heating/cooling system integration
- **Sensor Calibration:** Temperature, humidity, pH sensor management

## 📚 References

### Original APK Analysis
- **Package:** `de.simpleplant.smartgarten`
- **Version:** 1.11.0 (build 34)
- **Target SDK:** Android 12 (API 31)
- **Flutter Version:** Based on extracted assets

### ESP32 Firmware
- **Version:** 1.10.0
- **Build Date:** March 26, 2021, 06:09:28
- **Framework:** esp32-arduino-lib-builder
- **Compiler:** v3.3.5-1-g85c430

### BLE Standards
- **GATT Specification:** Bluetooth 5.0+
- **Service UUID:** Custom (not standard Bluetooth service)
- **Characteristic Properties:** Standard READ/WRITE/NOTIFY

## ⚠️ Disclaimer

**This project is for educational and personal use only.**

- **Safety:** Always create backups before changing settings
- **Warranty:** Using this tool may void device warranty
- **Legal:** Reverse engineering done for interoperability purposes only
- **Responsibility:** Users are responsible for any device damage

## 🤝 Contributing

To contribute to this project:

1. **Document your findings** in the same detail as above
2. **Test thoroughly** with backup/restore procedures
3. **Update characteristic mapping** if you discover new functions
4. **Share plant schedules** that work well with your setup

## ⚖️ Legal Notice & Copyright

This repository contains reverse-engineered protocol information and extracted assets from the original "smartGarten" Android application for **research and interoperability purposes only**.

### Original App Status
- **Developer:** SimplePlant GmbH
- **App Status:** Removed from all app stores (Google Play, etc.)
- **Last Version:** 1.11.0 (build 34)
- **Current Availability:** No longer maintained or distributed

### Fair Use Justification
This project is distributed under the doctrine of **fair use** and **interoperability** for the following reasons:

1. **Abandoned Software:** The original developer is no longer in business and the app is unavailable
2. **Interoperability:** This code enables users to operate hardware they legally own
3. **No Commercial Use:** This is a non-commercial, educational, and research project
4. **Consumer Rights:** Users have a legitimate need to control devices they purchased
5. **Transformative Use:** Creates new functionality (cross-platform control) not present in original app

### What This Repository Contains
- ✅ **Original work:** Python controller code (MIT License)
- ✅ **Protocol documentation:** Reverse-engineered BLE communication (research)
- ⚠️ **Reference materials:** Extracted APK assets for protocol analysis only
- ⚠️ **Original APK:** Included for archival/research purposes

### Disclaimer
**This project is provided "as-is" for educational and research purposes.** If you are a copyright holder with concerns, please open an issue and we will address them promptly.

**Users:** This software enables you to control hardware you own. Use responsibly and in compliance with local laws.

*This documentation was created as part of the smart garden controller reverse engineering project. Last updated: September 30, 2025*