#!/usr/bin/env python3
import asyncio
import struct
from bleak import BleakClient, BleakScanner

# BLE UUIDs - Adjust these if your device uses different UUIDs
AUDIO_CHAR_UUID = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"
SERVICE_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"

class AudioTester:
    def __init__(self, device_name="NRF52840_Sensors"):
        self.device_name = device_name
        self.client = None
        self.packets_received = 0
        self.last_values = []
        self.running = True

    def audio_handler(self, sender, data):
        """Handle incoming audio data"""
        try:
            # Try different unpack formats depending on your data format
            # For 16-bit signed integers (common audio format)
            if len(data) >= 20:  # At least 10 int16 values
                values = struct.unpack('<10h', data[:20])
                self.last_values = values
            elif len(data) >= 2:  # At least 1 int16 value
                num_samples = len(data) // 2
                format_str = f'<{num_samples}h'
                values = struct.unpack(format_str, data[:num_samples*2])
                self.last_values = values
            
            self.packets_received += 1
            
            # Print diagnostic info every 10 packets
            if self.packets_received % 10 == 0:
                print(f"Received {self.packets_received} audio packets")
                print(f"Raw data length: {len(data)} bytes")
                print(f"Sample values: {self.last_values[:5]}...")
                print(f"Min: {min(self.last_values) if self.last_values else 'N/A'}, "
                      f"Max: {max(self.last_values) if self.last_values else 'N/A'}")
                print("-" * 40)

        except Exception as e:
            print(f"Error processing audio data: {e}")
            print(f"Raw data: {data.hex()}")

    async def scan_for_device(self):
        """Scan for the BLE device"""
        print(f"Scanning for {self.device_name}...")
        
        devices = await BleakScanner.discover()
        for device in devices:
            print(f"Found: {device.name} ({device.address})")
            if device.name and self.device_name.lower() in device.name.lower():
                return device
        
        return None

    async def connect(self):
        """Connect to the BLE device and subscribe to notifications"""
        device = await self.scan_for_device()
        
        if not device:
            print(f"Device '{self.device_name}' not found. Available devices:")
            devices = await BleakScanner.discover()
            for d in devices:
                print(f"- {d.name}: {d.address}")
            return False
        
        print(f"Connecting to {device.name} ({device.address})...")
        
        try:
            self.client = BleakClient(device)
            await self.client.connect()
            print(f"Connected to {device.name}")
            
            # List services and characteristics
            print("Services and characteristics:")
            for service in self.client.services:
                print(f"Service: {service.uuid}")
                for char in service.characteristics:
                    print(f"  Characteristic: {char.uuid}")
                    print(f"    Properties: {char.properties}")
            
            # Start notifications for audio data
            await self.client.start_notify(AUDIO_CHAR_UUID, self.audio_handler)
            print(f"Subscribed to audio notifications")
            
            return True
            
        except Exception as e:
            print(f"Connection error: {e}")
            return False

    async def run(self):
        """Main run function"""
        if not await self.connect():
            print("Failed to connect to device")
            return
        
        print("Listening for audio data. Press Ctrl+C to exit.")
        try:
            # Keep the program running
            while self.running:
                await asyncio.sleep(1)
                
        except asyncio.CancelledError:
            pass
        finally:
            # Clean up
            if self.client and self.client.is_connected:
                await self.client.disconnect()
                print("Disconnected")

async def main():
    tester = AudioTester()
    try:
        await tester.run()
    except KeyboardInterrupt:
        print("Test stopped by user")
        tester.running = False

if __name__ == "__main__":
    asyncio.run(main()) 