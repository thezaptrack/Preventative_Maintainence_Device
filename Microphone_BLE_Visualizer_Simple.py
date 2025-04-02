#!/usr/bin/env python3
import asyncio
import struct
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from bleak import BleakClient, BleakScanner
import time

# BLE UUIDs - Update these if your device uses different UUIDs
AUDIO_CHAR_UUID = "6E400004-B5A3-F393-E0A9-E50E24DCCA9E"

class SimpleMicVisualizer:
    def __init__(self, device_name="NRF52840_Sensors"):
        self.device_name = device_name
        self.client = None
        
        # Audio data
        self.audio_buffer_size = 500  # Keep 500 points in buffer
        self.audio_data = np.zeros(self.audio_buffer_size)
        self.samples_received = 0
        self.max_amplitude = 0
        
        # Setup plot
        self.fig, self.ax = plt.subplots(figsize=(10, 6))
        self.line, = self.ax.plot(np.zeros(self.audio_buffer_size), 'b-')
        self.ax.set_title('Audio Data')
        self.ax.set_xlabel('Sample')
        self.ax.set_ylabel('Amplitude')
        self.ax.grid(True)
        self.ax.set_ylim(-16384, 16384)  # Half the full range initially
        
        # Status text
        self.status_text = self.ax.text(0.02, 0.95, '', transform=self.ax.transAxes, 
                                      fontsize=9, verticalalignment='top')
        
        plt.tight_layout()
    
    def update_plot(self, frame):
        """Update the plot with current audio data"""
        self.line.set_ydata(self.audio_data)
        
        # More gradual auto-scaling
        if self.max_amplitude > 0:
            current_limit = self.ax.get_ylim()[1]
            target_limit = max(16384, self.max_amplitude * 1.2)
            # Smooth transition to new limits
            new_limit = current_limit + (target_limit - current_limit) * 0.1
            self.ax.set_ylim(-new_limit, new_limit)
        
        # Update status text
        self.status_text.set_text(f'Samples: {self.samples_received}\nMax Amplitude: {self.max_amplitude:.0f}')
        
        return self.line, self.status_text
    
    def audio_handler(self, sender, data):
        """Handle incoming audio data from BLE"""
        try:
            if len(data) < 2:
                return
            
            num_samples = len(data) // 2
            format_str = f'<{num_samples}H'  # Use unsigned format since we're not converting in Arduino
            
            try:
                values = struct.unpack(format_str, data[:num_samples*2])
                
                # Convert to signed for display
                values = [(v - 32768) for v in values]
                
                if self.samples_received < 50 or self.samples_received % 100 == 0:
                    print(f"Received packet: {len(data)} bytes, {num_samples} samples")
                    print(f"First few values: {values[:5]}")
                    print(f"Value range: {min(values)} to {max(values)}")
            
                if num_samples > 0:
                    if num_samples >= self.audio_buffer_size:
                        self.audio_data = np.array(values[-self.audio_buffer_size:])
                    else:
                        self.audio_data = np.roll(self.audio_data, -num_samples)
                        self.audio_data[-num_samples:] = values
                    
                    self.samples_received += num_samples
                    current_max = max(abs(np.min(values)), abs(np.max(values)))
                    self.max_amplitude = max(self.max_amplitude, current_max)
            
            except struct.error as e:
                print(f"Error unpacking audio data: {e}")
                print(f"Data length: {len(data)}, Data hex: {data.hex()[:30]}...")
        
        except Exception as e:
            print(f"Error in audio handler: {e}")
    
    async def connect(self):
        """Connect to BLE device and subscribe to audio data"""
        print(f"Scanning for {self.device_name}...")
        
        # Scan for device
        device = None
        devices = await BleakScanner.discover()
        for d in devices:
            print(f"Found: {d.name} ({d.address})")
            if d.name and self.device_name.lower() in d.name.lower():
                device = d
                break
        
        if not device:
            print(f"Device '{self.device_name}' not found!")
            print("Available devices:")
            for d in devices:
                print(f"- {d.name}: {d.address}")
            return False
        
        # Connect to device
        print(f"Connecting to {device.name} ({device.address})...")
        try:
            self.client = BleakClient(device)
            await self.client.connect()
            if not self.client.is_connected:
                print("Failed to connect")
                return False
            
            print(f"Connected to {device.name}")
            
            # List all services and characteristics
            print("Available services and characteristics:")
            for service in self.client.services:
                print(f"Service: {service.uuid}")
                for char in service.characteristics:
                    print(f"  Characteristic: {char.uuid}")
                    print(f"    Properties: {char.properties}")
            
            # Subscribe to audio data
            await self.client.start_notify(AUDIO_CHAR_UUID, self.audio_handler)
            print(f"Subscribed to audio data (UUID: {AUDIO_CHAR_UUID})")
            
            return True
            
        except Exception as e:
            print(f"Error connecting to device: {e}")
            return False
    
    async def run(self):
        """Main run method"""
        # Start animation
        ani = FuncAnimation(
            self.fig, self.update_plot, 
            interval=50,  # Update every 50ms for smoother visualization
            blit=True
        )
        
        # Connect in the background
        connection_task = asyncio.create_task(self.connect())
        
        # Show plot (non-blocking)
        plt.show(block=False)
        
        try:
            # Wait for connection
            connected = await connection_task
            if not connected:
                print("Failed to connect to device. Continuing with empty plot...")
            
            # Keep the program running while plot is shown
            while plt.fignum_exists(self.fig.number):
                await asyncio.sleep(0.1)
                plt.pause(0.001)  # Keep UI responsive
                
        except asyncio.CancelledError:
            print("Operation cancelled")
        except Exception as e:
            print(f"Error during operation: {e}")
        finally:
            # Clean up
            if self.client and self.client.is_connected:
                await self.client.disconnect()
                print("Disconnected from device")
            
            # Close plot if still open
            if plt.fignum_exists(self.fig.number):
                plt.close(self.fig)

async def main():
    """Main entry point"""
    visualizer = SimpleMicVisualizer()
    await visualizer.run()

if __name__ == "__main__":
    # Use the right event loop policy for MacOS
    if hasattr(asyncio, 'WindowsSelectorEventLoopPolicy'):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    # Run the main function
    asyncio.run(main()) 