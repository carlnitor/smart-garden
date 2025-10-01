# Smart Garden Controller - Quick Start Guide

## 🚀 5-Minute Setup

### Step 1: Environment Setup
```bash
# Create virtual environment
python3 -m venv smart_garden_env
source smart_garden_env/bin/activate

# Install dependencies  
pip install bleak
```

### Step 2: Find Your Device
```bash
python smart_garden_controller.py --scan
```
Look for device named `smartGarten[XXXXXX]` and copy its MAC address.

### Step 3: Backup Current Settings (IMPORTANT!)
```bash
python smart_garden_controller.py --connect <YOUR_MAC_ADDRESS> --backup
```
**Save the backup filename!** You'll need it if something goes wrong.

### Step 4: Read Current Status
```bash
python smart_garden_controller.py --connect <YOUR_MAC_ADDRESS> --read
```
Note the current light timer value (should show as `💡 Light Setting: 02 (int: 2)`).

### Step 5: Test Light Control
```bash
python smart_garden_controller.py --connect <YOUR_MAC_ADDRESS> --light 14
```

## 📱 Common Commands

```bash
# Replace YOUR_MAC with your device address (e.g., 480C47EF-3AEE-793C-4238-CF582AB66A2D)

# Scan for devices
python smart_garden_controller.py --scan

# Backup settings
python smart_garden_controller.py --connect YOUR_MAC --backup

# Read all sensors  
python smart_garden_controller.py --connect YOUR_MAC --read

# Set light timer (12-16 hours typical)
python smart_garden_controller.py --connect YOUR_MAC --light 14

# Set light times (6AM-9PM = 15 hours)
python smart_garden_controller.py --connect YOUR_MAC --light-on 6 --light-off 21

# Set light intensity (50% brightness)
python smart_garden_controller.py --connect YOUR_MAC --intensity 128

# Restore from backup
python smart_garden_controller.py --connect YOUR_MAC --restore backup_filename.json
```

## 🌱 Recommended Light Schedules

| Plant Type | Seedling (Week 1-2) | Vegetative (Week 3-5) | Mature (Week 6+) |
|------------|--------------------|-----------------------|------------------|
| Lettuce/Greens | 13 hours | 15 hours | 14 hours |
| Herbs (Basil, etc.) | 12 hours | 15 hours | 14 hours |
| Tomatoes/Peppers | 13 hours | 15 hours | 15 hours |
| General/Mixed | 12 hours | 15 hours | 14 hours |

## ⚠️ Safety Checklist

✅ **Before making ANY changes:**
1. Create backup: `--backup`
2. Write down backup filename
3. Test connection: `--read`
4. Make small changes first
5. Verify changes worked: `--read` again

✅ **If something goes wrong:**
1. Don't panic - you have backups!
2. Restore: `--restore your_backup_file.json`  
3. Verify restore worked: `--read`

## ⚠️ Important Timer Timing Note

**Light times (`--light-on`/`--light-off`) set the correct duration but NOT the exact daily start time.**

- ✅ `--light-on 6 --light-off 21` = 15 hours duration ✅
- ⚠️ Device determines when to start each day using internal clock
- 💡 Use `--analyze-timing` to investigate the timing mechanism

## 🐛 Quick Troubleshooting

**"No devices found"** → Enable Bluetooth, move closer to device
**"Connection failed"** → Close original app if running, restart garden device
**"Write failed"** → Device might be busy, try again in 30 seconds

## 📝 Example Session

```bash
# 1. Setup (one-time)
python3 -m venv smart_garden_env
source smart_garden_env/bin/activate  
pip install bleak

# 2. Find device
python smart_garden_controller.py --scan
# Output: smartGarten2E718C (480C47EF-3AEE-793C-4238-CF582AB66A2D)

# 3. Backup current state
python smart_garden_controller.py --connect 480C47EF-3AEE-793C-4238-CF582AB66A2D --backup
# Output: ✅ Backup saved to: smart_garden_backup_20250930_122335.json

# 4. Check current settings
python smart_garden_controller.py --connect 480C47EF-3AEE-793C-4238-CF582AB66A2D --read
# Output: 💡 Light Setting: 02 (int: 2)

# 5. Set light timer to 14 hours
python smart_garden_controller.py --connect 480C47EF-3AEE-793C-4238-CF582AB66A2D --light 14
# Output: 🎉 SUCCESS! Light timer appears to be set to 14 hours

# Alternative: Set specific times (6AM-9PM = 15 hours)
python smart_garden_controller.py --connect 480C47EF-3AEE-793C-4238-CF582AB66A2D --light-on 6 --light-off 21
# Output: ✅ Light times updated!

# 6. If needed, restore original settings
python smart_garden_controller.py --connect 480C47EF-3AEE-793C-4238-CF582AB66A2D --restore smart_garden_backup_20250930_122335.json
# Output: ✅ Successfully restored all settings!
```

---

**Need more help?** See the full README.md for detailed documentation.