#!/usr/bin/env python3
"""
Smart Garden BLE Controller
A Python script to control your hydroponic smart garden via Bluetooth Low Energy

Requirements: pip install bleak
"""

import asyncio
import logging
from bleak import BleakScanner, BleakClient
from typing import Optional, Dict, List
import argparse
import sys
import json
import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SmartGardenController:
    """Controller for ESP32-based smart garden system"""
    
    def __init__(self):
        self.client: Optional[BleakClient] = None
        self.device_address: Optional[str] = None
        self.services: Dict = {}
        
        # Known device patterns for smart garden (based on analysis)
        self.target_device_patterns = [
            "smartgarten",
            "smart garden", 
            "esp32",
            "garten",
            "plant",
            "hydro"
        ]
    
    async def scan_devices(self, duration: int = 10) -> List[Dict]:
        """
        Scan for BLE devices and identify potential smart garden controllers
        
        Args:
            duration: Scan duration in seconds
            
        Returns:
            List of discovered devices with details
        """
        logger.info(f"Scanning for BLE devices for {duration} seconds...")
        
        devices = await BleakScanner.discover(timeout=duration)
        discovered_devices = []
        
        print(f"\n🔍 Found {len(devices)} BLE devices:")
        print("-" * 80)
        print(f"{'Device Name':<25} {'MAC Address':<20} {'RSSI':<6} {'Smart Garden?'}")
        print("-" * 80)
        
        for device in devices:
            device_name = device.name or "Unknown"
            is_potential_garden = self._is_potential_garden_device(device_name, device.address)
            
            # Handle different bleak versions - RSSI might be in metadata or not available
            rssi_value = "N/A"
            try:
                if hasattr(device, 'rssi'):
                    rssi_value = device.rssi
                elif hasattr(device, 'metadata') and 'rssi' in device.metadata:
                    rssi_value = device.metadata['rssi']
                elif hasattr(device, 'advertisement_data') and hasattr(device.advertisement_data, 'rssi'):
                    rssi_value = device.advertisement_data.rssi
            except (AttributeError, KeyError):
                rssi_value = "N/A"
            
            device_info = {
                'name': device_name,
                'address': device.address,
                'rssi': rssi_value,
                'is_potential_garden': is_potential_garden
            }
            
            discovered_devices.append(device_info)
            
            # Visual indicator for potential garden devices
            indicator = "🌱 YES" if is_potential_garden else "❌ No"
            
            print(f"{device_name:<25} {device.address:<20} {str(rssi_value):<6} {indicator}")
        
        print("-" * 80)
        return discovered_devices
    
    def _is_potential_garden_device(self, name: str, address: str) -> bool:
        """
        Check if device could be the smart garden controller
        
        Args:
            name: Device name
            address: Device MAC address
            
        Returns:
            True if device matches smart garden patterns
        """
        if not name:
            return False
            
        name_lower = name.lower()
        
        # Check for known patterns
        for pattern in self.target_device_patterns:
            if pattern in name_lower:
                return True
        
        # ESP32 devices often have specific naming patterns
        if any(keyword in name_lower for keyword in ['esp', 'arduino', 'iot']):
            return True
            
        return False
    
    async def connect_to_device(self, address: str) -> bool:
        """
        Connect to a specific BLE device
        
        Args:
            address: MAC address of the device
            
        Returns:
            True if connection successful
        """
        try:
            logger.info(f"Connecting to device: {address}")
            self.client = BleakClient(address)
            await self.client.connect()
            
            if self.client.is_connected:
                self.device_address = address
                logger.info(f"✅ Successfully connected to {address}")
                return True
            else:
                logger.error(f"❌ Failed to connect to {address}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Connection error: {e}")
            return False
    
    async def discover_services(self) -> Dict:
        """
        Discover all services and characteristics of the connected device
        
        Returns:
            Dictionary of services and their characteristics
        """
        if not self.client or not self.client.is_connected:
            logger.error("❌ No device connected")
            return {}
        
        try:
            logger.info("🔍 Discovering services and characteristics...")
            
            # Use the correct method for newer bleak versions
            services = self.client.services
            service_info = {}
            
            print(f"\n📋 Device Services for {self.device_address}:")
            print("=" * 80)
            
            for service in services:
                service_uuid = str(service.uuid)
                service_info[service_uuid] = {
                    'description': service.description,
                    'characteristics': {}
                }
                
                print(f"\n🔧 Service: {service_uuid}")
                print(f"   Description: {service.description}")
                
                for char in service.characteristics:
                    char_uuid = str(char.uuid)
                    properties = []
                    
                    # Check characteristic properties
                    if "read" in char.properties:
                        properties.append("READ")
                    if "write" in char.properties:
                        properties.append("WRITE")
                    if "notify" in char.properties:
                        properties.append("NOTIFY")
                    if "indicate" in char.properties:
                        properties.append("INDICATE")
                    
                    service_info[service_uuid]['characteristics'][char_uuid] = {
                        'description': char.description,
                        'properties': properties
                    }
                    
                    print(f"   📝 Characteristic: {char_uuid}")
                    print(f"      Properties: {', '.join(properties)}")
                    print(f"      Description: {char.description}")
            
            print("=" * 80)
            self.services = service_info
            return service_info
            
        except Exception as e:
            logger.error(f"❌ Service discovery error: {e}")
            return {}
    
    async def read_characteristic(self, service_uuid: str, char_uuid: str) -> bytes:
        """
        Read data from a specific characteristic
        
        Args:
            service_uuid: Service UUID
            char_uuid: Characteristic UUID
            
        Returns:
            Raw bytes data from characteristic
        """
        if not self.client or not self.client.is_connected:
            logger.error("❌ No device connected")
            return b''
        
        try:
            data = await self.client.read_gatt_char(char_uuid)
            logger.info(f"📖 Read from {char_uuid}: {data.hex()} ({len(data)} bytes)")
            return data
        except Exception as e:
            logger.error(f"❌ Read error: {e}")
            return b''
    
    async def write_characteristic(self, service_uuid: str, char_uuid: str, data: bytes) -> bool:
        """
        Write data to a specific characteristic
        
        Args:
            service_uuid: Service UUID
            char_uuid: Characteristic UUID
            data: Bytes to write
            
        Returns:
            True if write successful
        """
        if not self.client or not self.client.is_connected:
            logger.error("❌ No device connected")
            return False
        
        try:
            await self.client.write_gatt_char(char_uuid, data)
            logger.info(f"✍️ Written to {char_uuid}: {data.hex()} ({len(data)} bytes)")
            return True
        except Exception as e:
            logger.error(f"❌ Write error: {e}")
            return False
    
    def decode_timing_data(self, data: bytes) -> Dict:
        """Decode timing information from sensor readings characteristic (b9544001)"""
        if len(data) < 10:
            return {"error": "Insufficient data length"}
        
        # Analyze the hex data: 68026710016802671901
        # This appears to be 5 pairs of bytes
        decoded = {}
        
        # Parse as little-endian 16-bit values
        for i in range(0, min(len(data), 10), 2):
            if i + 1 < len(data):
                value = data[i] | (data[i+1] << 8)
                decoded[f"pair_{i//2}"] = {
                    "raw_bytes": f"{data[i]:02x}{data[i+1]:02x}",
                    "little_endian": value,
                    "big_endian": data[i+1] | (data[i] << 8)
                }
        
        # Try to interpret as timestamps or time offsets
        # Common epoch references: Unix (1970), Arduino millis(), seconds since midnight
        from datetime import datetime as dt
        current_time = dt.now()
        
        for key, value in decoded.items():
            le_val = value["little_endian"]
            be_val = value["big_endian"]
            
            # Check if this could be seconds since midnight
            if 0 <= le_val <= 86400:  # 24 hours in seconds
                hours = le_val // 3600
                minutes = (le_val % 3600) // 60
                seconds = le_val % 60
                value["seconds_since_midnight"] = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
            
            # Check if this could be minutes since midnight
            if 0 <= le_val <= 1440:  # 24 hours in minutes
                hours = le_val // 60
                minutes = le_val % 60
                value["minutes_since_midnight"] = f"{hours:02d}:{minutes:02d}"
        
        return decoded
    
    def analyze_timer_offset(self, backup_timestamp: str, timing_data: Dict, config_data: bytes) -> Dict:
        """Analyze how the device determines timer start offset"""
        from datetime import datetime
        
        # Parse backup timestamp
        backup_time = datetime.fromisoformat(backup_timestamp.replace('Z', '+00:00'))
        backup_hour = backup_time.hour
        backup_minute = backup_time.minute
        
        analysis = {
            "backup_time": backup_time.strftime("%H:%M:%S"),
            "backup_hour": backup_hour,
            "backup_minute": backup_minute,
            "potential_matches": []
        }
        
        # Check sensor timing data for correlations
        for key, data in timing_data.items():
            if "error" not in data:
                le_val = data["little_endian"]
                
                # Check if this matches backup time in various formats
                matches = []
                
                # Minutes since midnight
                backup_minutes = backup_hour * 60 + backup_minute
                if le_val == backup_minutes:
                    matches.append("exact_minutes_since_midnight")
                
                # Seconds since midnight  
                backup_seconds = backup_hour * 3600 + backup_minute * 60
                if le_val == backup_seconds:
                    matches.append("exact_seconds_since_midnight")
                
                # Hour component
                if le_val == backup_hour:
                    matches.append("hour_component")
                    
                # Minute component
                if le_val == backup_minute:
                    matches.append("minute_component")
                
                if matches:
                    analysis["potential_matches"].append({
                        "sensor_pair": key,
                        "value": le_val,
                        "matches": matches
                    })
        
        # Check config data for time correlations
        config_matches = []
        for i, byte_val in enumerate(config_data):
            matches = []
            if byte_val == backup_hour:
                matches.append("hour_component")
            if byte_val == backup_minute:
                matches.append("minute_component")
                
            if matches:
                config_matches.append({
                    "config_byte": i,
                    "value": byte_val,
                    "matches": matches
                })
        
        analysis["config_matches"] = config_matches
        return analysis

    async def read_all_sensors(self) -> Dict:
        """Read all readable characteristics to understand current state"""
        if not self.client or not self.client.is_connected:
            logger.error("❌ No device connected")
            return {}
        
        sensor_data = {}
        service_uuid = "71d7fe50-a841-4c27-9a80-5307bee17c2a"
        
        # Known readable characteristics with their purposes
        readable_chars = [
            "b9544000-3156-4921-a5c3-ed399d9b4433",  # READ - firmware version
            "b9544002-3156-4921-a5c3-ed399d9b4433",  # READ, NOTIFY - sensor data
            "b9544001-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE - sensor readings
            "b9544003-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE - LIGHT CONTROL (MAIN)
            "b9544012-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE, NOTIFY - status
            "b9544013-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE, NOTIFY - status
            "b9544014-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE, NOTIFY - status
            "b9544015-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE - mode/program
            "b9544016-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE - configuration
        ]
        
        print(f"\n📊 Reading all sensor data from {self.device_address}:")
        print("=" * 80)
        
        for char_uuid in readable_chars:
            data = await self.read_characteristic(service_uuid, char_uuid)
            if data:
                hex_str = data.hex()
                try:
                    # Special handling for known characteristics
                    if char_uuid == "b9544000-3156-4921-a5c3-ed399d9b4433":
                        # Firmware version
                        firmware = data.decode('utf-8')
                        print(f"🔧 Firmware: {firmware}")
                        sensor_data['firmware'] = firmware
                        continue
                    
                    elif char_uuid == "b9544001-3156-4921-a5c3-ed399d9b4433":
                        # Sensor readings - may contain timing information
                        timing_data = self.decode_timing_data(data)
                        print(f"🕒 Timing Data Analysis:")
                        for key, value in timing_data.items():
                            print(f"   {key}: {value}")
                        sensor_data['timing_data'] = timing_data
                        continue
                    
                    elif char_uuid == "b9544003-3156-4921-a5c3-ed399d9b4433":
                        # Light control - decode the complete protocol
                        if len(data) >= 5:
                            minutes = data[2] | (data[3] << 8)
                            hours = minutes / 60
                            intensity = data[4]
                            print(f"💡 Light: {hours:.1f}h at {intensity}/255 intensity ({intensity*100//255}%)")
                            sensor_data['light_hours'] = hours
                            sensor_data['light_intensity'] = intensity
                        else:
                            print(f"💡 Light Control: {hex_str} (incomplete data)")
                        continue
                    
                    # Generic interpretation for other characteristics
                    if len(data) == 1:
                        int_val = int.from_bytes(data, 'little')
                        print(f"🔍 {char_uuid[-4:]}: {hex_str} (int: {int_val})")
                    elif len(data) <= 4:
                        int_val = int.from_bytes(data, 'little')
                        print(f"🔍 {char_uuid[-4:]}: {hex_str} (int: {int_val})")
                    else:
                        print(f"🔍 {char_uuid[-4:]}: {hex_str} ({len(data)} bytes)")
                    
                    sensor_data[char_uuid] = {
                        'raw': data,
                        'hex': hex_str
                    }
                    
                except Exception as e:
                    sensor_data[char_uuid] = {'raw': data, 'hex': hex_str, 'error': str(e)}
                    print(f"🔍 {char_uuid[-4:]}: {hex_str} (decode error)")
        
        print("=" * 80)
        return sensor_data
    
    async def backup_current_state(self, filename: Optional[str] = None) -> str:
        """
        Backup all current device settings to a JSON file
        
        Args:
            filename: Optional filename, defaults to timestamp-based name
            
        Returns:
            Filename of the backup
        """
        if not self.client or not self.client.is_connected:
            logger.error("❌ No device connected")
            return ""
        
        if not filename:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"smart_garden_backup_{timestamp}.json"
        
        logger.info(f"💾 Creating backup: {filename}")
        
        # Read all current settings
        backup_data = {
            'device_address': self.device_address,
            'timestamp': datetime.datetime.now().isoformat(),
            'firmware_version': None,
            'characteristics': {}
        }
        
        service_uuid = "71d7fe50-a841-4c27-9a80-5307bee17c2a"
        
        # All characteristics that can be read (including read/write ones)
        readable_chars = [
            "b9544000-3156-4921-a5c3-ed399d9b4433",  # READ - firmware
            "b9544002-3156-4921-a5c3-ed399d9b4433",  # READ, NOTIFY - sensors
            "b9544001-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE - config
            "b9544003-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE - config  
            "b9544012-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE, NOTIFY
            "b9544013-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE, NOTIFY
            "b9544014-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE, NOTIFY
            "b9544015-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE - likely light timer
            "b9544016-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE - config
        ]
        
        print(f"\n💾 Backing up current smart garden settings...")
        print("-" * 60)
        
        for char_uuid in readable_chars:
            try:
                data = await self.read_characteristic(service_uuid, char_uuid)
                if data:
                    backup_data['characteristics'][char_uuid] = {
                        'hex': data.hex(),
                        'length': len(data),
                        'description': 'Unknown'
                    }
                    
                    # Special handling for firmware version
                    if char_uuid == "b9544000-3156-4921-a5c3-ed399d9b4433":
                        try:
                            firmware = data.decode('utf-8')
                            backup_data['firmware_version'] = firmware
                            backup_data['characteristics'][char_uuid]['description'] = 'Firmware Version'
                            print(f"📝 Firmware: {firmware}")
                        except:
                            pass
                    
                    # Identify light control
                    elif char_uuid == "b9544003-3156-4921-a5c3-ed399d9b4433":
                        backup_data['characteristics'][char_uuid]['description'] = 'Light Control (Duration + Intensity)'
                        if len(data) >= 5:
                            minutes = data[2] | (data[3] << 8)
                            hours = minutes / 60
                            intensity = data[4]
                            print(f"💡 Light: {hours:.1f}h at {intensity}/255 intensity")
                        else:
                            print(f"💡 Light Control: {data.hex()}")
                    elif char_uuid == "b9544015-3156-4921-a5c3-ed399d9b4433":
                        backup_data['characteristics'][char_uuid]['description'] = 'Mode/Program Setting'
                        int_val = int.from_bytes(data, 'little') if len(data) <= 4 else "N/A"
                        print(f"🔧 Mode: {data.hex()} (int: {int_val})")
                    
                    else:
                        print(f"📋 {char_uuid[-4:]}: {data.hex()}")
                        
            except Exception as e:
                logger.debug(f"Could not backup {char_uuid}: {e}")
        
        # Save to file
        try:
            with open(filename, 'w') as f:
                json.dump(backup_data, f, indent=2)
            
            print(f"\n✅ Backup saved to: {filename}")
            print(f"   Device: {self.device_address}")
            print(f"   Firmware: {backup_data.get('firmware_version', 'Unknown')}")
            print(f"   Characteristics: {len(backup_data['characteristics'])}")
            print("-" * 60)
            
            return filename
            
        except Exception as e:
            logger.error(f"❌ Failed to save backup: {e}")
            return ""
    
    async def restore_from_backup(self, filename: str) -> bool:
        """
        Restore device settings from a backup file
        
        Args:
            filename: Path to backup JSON file
            
        Returns:
            True if restore was successful
        """
        if not self.client or not self.client.is_connected:
            logger.error("❌ No device connected")
            return False
        
        try:
            with open(filename, 'r') as f:
                backup_data = json.load(f)
        except Exception as e:
            logger.error(f"❌ Failed to load backup file: {e}")
            return False
        
        logger.info(f"🔄 Restoring settings from: {filename}")
        
        service_uuid = "71d7fe50-a841-4c27-9a80-5307bee17c2a"
        
        # Characteristics that can be written to (restore settings)
        writable_chars = [
            "b9544001-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE
            "b9544003-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE  
            "b9544012-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE, NOTIFY
            "b9544013-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE, NOTIFY
            "b9544014-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE, NOTIFY
            "b9544015-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE - light timer
            "b9544016-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE
        ]
        
        print(f"\n🔄 Restoring smart garden settings...")
        print(f"   From backup: {backup_data.get('timestamp', 'Unknown time')}")
        print(f"   Original device: {backup_data.get('device_address', 'Unknown')}")
        print("-" * 60)
        
        success_count = 0
        total_count = 0
        
        for char_uuid in writable_chars:
            if char_uuid in backup_data['characteristics']:
                try:
                    char_data = backup_data['characteristics'][char_uuid]
                    original_bytes = bytes.fromhex(char_data['hex'])
                    
                    print(f"🔄 Restoring {char_uuid[-4:]}: {char_data['hex']}")
                    
                    success = await self.write_characteristic(service_uuid, char_uuid, original_bytes)
                    if success:
                        success_count += 1
                        # Wait a bit between writes
                        await asyncio.sleep(0.2)
                    
                    total_count += 1
                    
                except Exception as e:
                    logger.error(f"❌ Failed to restore {char_uuid}: {e}")
        
        print("-" * 60)
        if success_count == total_count and total_count > 0:
            print(f"✅ Successfully restored all {success_count} settings!")
        elif success_count > 0:
            print(f"⚠️ Partially restored {success_count}/{total_count} settings")
        else:
            print(f"❌ Failed to restore settings")
            
        return success_count > 0
    
    async def set_light_schedule(self, hours: int, intensity: int = 216, backup_first: bool = True) -> bool:
        """
        Set light schedule with duration and intensity using discovered protocol
        
        Args:
            hours: Number of light hours (1-24)
            intensity: Light intensity (0-255, where 0=off, 45=low, 216=normal, 255=max)
            backup_first: Whether to create backup before changing settings
            
        Returns:
            True if command sent successfully
        """
        if not self.client or not self.client.is_connected:
            logger.error("❌ No device connected")
            return False
        
        # Validate inputs
        if not (1 <= hours <= 24):
            logger.error("❌ Hours must be between 1-24")
            return False
        
        if not (0 <= intensity <= 255):
            logger.error("❌ Intensity must be between 0-255")
            return False
        
        # Create backup first if requested
        backup_filename = ""
        if backup_first:
            backup_filename = await self.backup_current_state()
            if not backup_filename:
                logger.error("❌ Failed to create backup - aborting light schedule change")
                return False
        
        service_uuid = "71d7fe50-a841-4c27-9a80-5307bee17c2a"
        
        # Focus on the most likely light timer characteristic first
        write_chars = [
            "b9544015-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE - most likely light timer
            "b9544010-3156-4921-a5c3-ed399d9b4433",  # WRITE only
            "b954400f-3156-4921-a5c3-ed399d9b4433",  # WRITE only
            "b9544001-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE
            "b9544003-3156-4921-a5c3-ed399d9b4433",  # READ, WRITE
        ]
        
        # Try different command formats
        commands_to_try = [
            hours.to_bytes(1, 'little'),           # Single byte (most likely)
            hours.to_bytes(2, 'little'),           # 2 bytes little endian
            bytes([0x01, hours]),                  # Command prefix + hours
            bytes([0x10, hours]),                  # Different prefix
            bytes([hours, 0x00]),                  # Hours + padding
        ]
        
        logger.info(f"💡 Attempting to set light timer to {hours} hours...")
        if backup_filename:
            print(f"🔒 Backup created: {backup_filename}")
        
        for char_uuid in write_chars:
            for cmd_data in commands_to_try:
                try:
                    logger.info(f"🔄 Trying {char_uuid[-4:]}... with {cmd_data.hex()}")
                    success = await self.write_characteristic(service_uuid, char_uuid, cmd_data)
                    if success:
                        # Wait a moment then try to read back status
                        await asyncio.sleep(1)
                        logger.info(f"✅ Light timer command sent! Checking if it worked...")
                        
                        # Read back the characteristic to see if it changed
                        new_data = await self.read_characteristic(service_uuid, char_uuid)
                        if new_data and new_data == cmd_data:
                            print(f"🎉 SUCCESS! Light timer appears to be set to {hours} hours")
                            print(f"🔒 To restore original settings: --restore {backup_filename}")
                            return True
                        else:
                            logger.info(f"📋 Value after write: {new_data.hex() if new_data else 'No data'}")
                            
                except Exception as e:
                    logger.debug(f"Command failed: {e}")
                    continue
        
        logger.warning("⚠️ No successful light timer commands found. Settings unchanged.")
        if backup_filename:
            print(f"🔒 Your backup is safe at: {backup_filename}")
        return False
    
    async def set_light_times(self, start_hour: int, stop_hour: int, intensity: int = 216, backup_first: bool = True) -> bool:
        """
        Set light schedule with EXACT start/stop times using reverse-engineered protocol

        Protocol discovered through app analysis:
        - Writes to characteristic b9544003 (Configuration)
        - Byte 0: (start_hour - 2) % 24  [timezone offset]
        - Byte 1: 0 (unused)
        - Bytes 2-3: duration in minutes (16-bit big-endian)
        - Byte 4: intensity (0-255)
        - Bytes 5-8: 0 (unused)

        Args:
            start_hour: Light start time (0-23, e.g., 6 for 06:00)
            stop_hour: Light stop time (0-23, e.g., 21 for 21:00)
            intensity: Light intensity (0-255, where 0=off, 45=low, 216=normal, 255=max)
            backup_first: Whether to create backup before changing settings

        Returns:
            True if command sent successfully
        """
        if not self.client or not self.client.is_connected:
            logger.error("❌ No device connected")
            return False

        # Validate inputs
        if not (0 <= start_hour <= 23):
            logger.error("❌ Start hour must be between 0-23")
            return False

        if not (0 <= stop_hour <= 23):
            logger.error("❌ Stop hour must be between 0-23")
            return False

        if not (0 <= intensity <= 255):
            logger.error("❌ Intensity must be between 0-255")
            return False

        # Calculate duration
        if stop_hour > start_hour:
            duration_hours = stop_hour - start_hour
        else:
            # Handle overnight schedules (e.g., 22:00 to 06:00 = 8 hours)
            duration_hours = (24 - start_hour) + stop_hour

        if duration_hours == 0:
            logger.error("❌ Start and stop times cannot be the same")
            return False

        duration_minutes = duration_hours * 60

        logger.info(f"💡 Setting lights: {start_hour:02d}:00-{stop_hour:02d}:00 ({duration_hours}h at {intensity*100//255}%)")

        # Create backup if requested
        if backup_first:
            backup_file = await self.backup_current_state()
            if not backup_file:
                logger.warning("⚠️  Backup failed, but continuing...")

        # Encode start hour with timezone offset
        start_byte = (start_hour - 2) % 24

        # Build payload for b9544003 (Configuration characteristic)
        # Format: [start_byte, 0, duration_high, duration_low, intensity, 0, 0, 0, 0]
        payload = bytes([
            start_byte,                        # byte 0: start hour with -2 offset
            0,                                 # byte 1: unused
            (duration_minutes >> 8) & 0xFF,    # byte 2: duration HIGH byte (big-endian)
            duration_minutes & 0xFF,           # byte 3: duration LOW byte
            intensity,                          # byte 4: intensity
            0, 0, 0, 0                         # bytes 5-8: unused
        ])

        service_uuid = "71d7fe50-a841-4c27-9a80-5307bee17c2a"
        config_uuid = "b9544003-3156-4921-a5c3-ed399d9b4433"

        try:
            logger.info(f"📝 Writing schedule to device: {payload.hex()}")
            await self.client.write_gatt_char(config_uuid, payload)
            logger.info(f"✅ Successfully set light schedule!")
            print(f"🎉 Lights will turn on at {start_hour:02d}:00 and off at {stop_hour:02d}:00")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to write schedule: {e}")
            return False
    
    async def disconnect(self):
        """Disconnect from the current device"""
        if self.client and self.client.is_connected:
            await self.client.disconnect()
            logger.info("🔌 Disconnected from device")
            self.client = None
            self.device_address = None

async def main():
    """Main function with command-line interface"""
    parser = argparse.ArgumentParser(description="Smart Garden BLE Controller")
    parser.add_argument("--scan", action="store_true", help="Scan for BLE devices")
    parser.add_argument("--connect", type=str, help="Connect to device by MAC address")
    parser.add_argument("--read", action="store_true", help="Read all sensor data from connected device")
    parser.add_argument("--backup", action="store_true", help="Create backup of current settings")
    parser.add_argument("--restore", type=str, help="Restore settings from backup file")
    parser.add_argument("--light", type=int, help="Set light duration hours (1-24)")
    parser.add_argument("--light-on", type=int, help="Set light start time (hour 0-23, e.g., 6 for 06:00)")
    parser.add_argument("--light-off", type=int, help="Set light stop time (hour 0-23, e.g., 21 for 21:00)")
    parser.add_argument("--intensity", type=int, help="Set light intensity (0-255, 0=off, 255=max)")
    parser.add_argument("--no-backup", action="store_true", help="Skip automatic backup when changing settings")
    parser.add_argument("--duration", type=int, default=10, help="Scan duration in seconds")
    parser.add_argument("--analyze-timing", action="store_true", help="Analyze timer offset mechanism using backup file")
    
    args = parser.parse_args()
    
    controller = SmartGardenController()
    
    try:
        if args.scan or not args.connect:
            # Scan for devices
            devices = await controller.scan_devices(args.duration)
            
            # Show potential garden devices
            garden_devices = [d for d in devices if d['is_potential_garden']]
            if garden_devices:
                print(f"\n🌱 Potential Smart Garden Devices Found:")
                for device in garden_devices:
                    print(f"   • {device['name']} ({device['address']}) - RSSI: {device['rssi']}")
                print(f"\nTo connect and read sensors:")
                print(f"python {sys.argv[0]} --connect <MAC_ADDRESS> --read")
                print(f"\nTo backup current settings:")
                print(f"python {sys.argv[0]} --connect <MAC_ADDRESS> --backup")
                print(f"\nTo set light schedule (with automatic backup):")
                print(f"python {sys.argv[0]} --connect <MAC_ADDRESS> --light 14 --intensity 216")
                print(f"\nTo set light times:")
                print(f"python {sys.argv[0]} --connect <MAC_ADDRESS> --light-on 6 --light-off 21")
            else:
                print("\n⚠️  No obvious smart garden devices found.")
                print("Try connecting to ESP32 or unknown devices manually.")
        
        if args.connect:
            # Connect to specific device
            if await controller.connect_to_device(args.connect):
                # Discover services
                await controller.discover_services()
                
                # Create backup if requested
                if args.backup:
                    backup_file = await controller.backup_current_state()
                    if backup_file:
                        print(f"✅ Settings backed up successfully!")
                
                # Restore from backup if requested
                if args.restore:
                    success = await controller.restore_from_backup(args.restore)
                    if success:
                        print(f"✅ Settings restored from backup!")
                        # Read back to confirm
                        await asyncio.sleep(1)
                        await controller.read_all_sensors()
                    else:
                        print(f"❌ Failed to restore from backup")
                
                # Read sensor data if requested
                if args.read:
                    sensor_data = await controller.read_all_sensors()
                
                # Set light schedule with start/stop times if requested
                if args.light_on is not None or args.light_off is not None:
                    if args.light_on is not None and args.light_off is not None:
                        # Default intensity if not specified
                        intensity = args.intensity if args.intensity is not None else 216
                        
                        if 0 <= args.light_on <= 23 and 0 <= args.light_off <= 23 and 0 <= intensity <= 255:
                            # Use backup unless explicitly disabled
                            use_backup = not args.no_backup
                            success = await controller.set_light_times(args.light_on, args.light_off, intensity, backup_first=use_backup)
                            if success:
                                print(f"✅ Light times updated!")
                                # Read back to confirm
                                await asyncio.sleep(1)
                                await controller.read_all_sensors()
                        else:
                            print("❌ Hours must be 0-23 and intensity must be 0-255")
                    else:
                        print("❌ Both --light-on and --light-off must be specified together")
                
                # Set light schedule with duration if requested
                elif args.light or args.intensity is not None:
                    # Default values if not specified
                    hours = args.light if args.light else 14
                    intensity = args.intensity if args.intensity is not None else 216
                    
                    if 1 <= hours <= 24 and 0 <= intensity <= 255:
                        # Use backup unless explicitly disabled
                        use_backup = not args.no_backup
                        success = await controller.set_light_schedule(hours, intensity, backup_first=use_backup)
                        if success:
                            print(f"✅ Light schedule updated!")
                            # Read back to confirm
                            await asyncio.sleep(1)
                            await controller.read_all_sensors()
                    else:
                        print("❌ Hours must be 1-24 and intensity must be 0-255")
                
                # Analyze timing mechanism if requested  
                if args.analyze_timing:
                    # Read current data
                    sensor_data = await controller.read_all_sensors()
                    
                    # Look for most recent backup file if none specified
                    import os
                    import glob
                    
                    backup_files = glob.glob("smart_garden_backup_*.json")
                    if backup_files:
                        # Use most recent backup
                        latest_backup = max(backup_files, key=os.path.getctime)
                        
                        # Load backup data
                        import json
                        with open(latest_backup, 'r') as f:
                            backup_data = json.load(f)
                        
                        print(f"\n🕐 Timer Offset Analysis using {latest_backup}:")
                        print("=" * 60)
                        
                        # Get timing data from sensor readings
                        timing_hex = backup_data["characteristics"]["b9544001-3156-4921-a5c3-ed399d9b4433"]["hex"]
                        config_hex = backup_data["characteristics"]["b9544016-3156-4921-a5c3-ed399d9b4433"]["hex"]
                        
                        timing_data = controller.decode_timing_data(bytes.fromhex(timing_hex))
                        analysis = controller.analyze_timer_offset(
                            backup_data["timestamp"],
                            timing_data,
                            bytes.fromhex(config_hex)
                        )
                        
                        print(f"Backup taken at: {analysis['backup_time']}")
                        print(f"Sensor matches: {analysis['potential_matches']}")
                        print(f"Config matches: {analysis['config_matches']}")
                        
                        if not analysis['potential_matches'] and not analysis['config_matches']:
                            print("❌ No obvious time correlations found")
                            print("💡 The device may use:")
                            print("   - Internal RTC (Real Time Clock)")  
                            print("   - Relative timing from power-on")
                            print("   - Different time encoding than expected")
                    else:
                        print("❌ No backup files found. Create a backup first with --backup")
                
                if not any([args.read, args.backup, args.restore, args.light, args.light_on, args.light_off, args.intensity is not None, args.analyze_timing]):
                    print(f"\n🎮 Device connected! Available commands:")
                    print(f"  --read            Read all sensor values")
                    print(f"  --backup          Create backup of current settings")
                    print(f"  --restore X       Restore from backup file X")
                    print(f"  --light N         Set light duration to N hours (1-24)")
                    print(f"  --light-on H --light-off H   Set light start/stop times (0-23)")
                    print(f"  --intensity N     Set light intensity (0-255)")
                    print(f"  --no-backup       Skip backup when changing settings")
                    print(f"\nExamples:")
                    print(f"  --light-on 6 --light-off 21    Lights on 06:00-21:00 (15h)")
                    print(f"  --light 14 --intensity 128     14 hours at 50% intensity")
                    
                    # Show current settings
                    await controller.read_all_sensors()
            
    except KeyboardInterrupt:
        logger.info("\n🛑 Interrupted by user")
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
    finally:
        await controller.disconnect()

if __name__ == "__main__":
    asyncio.run(main())