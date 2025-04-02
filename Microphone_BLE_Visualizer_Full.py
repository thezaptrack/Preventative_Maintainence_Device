#!/usr/bin/env python3
import asyncio
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from bleak import BleakClient, BleakScanner
import struct
import time
from collections import deque

# BLE UUIDs
SERVICE_UUID = "6E400000-B5A3-F393-E0A9-E50E24DCCA9E"
ACCEL_CHAR_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
GYRO_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
TEMP_CHAR_UUID = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"
MIC_CHAR_UUID = "6E400004-B5A3-F393-E0A9-E50E24DCCA9E"

class SensorVisualizer:
    def __init__(self, device_name="NRF52840_Sensors"):
        self.device_name = device_name
        self.client = None
        self.start_time = time.time()
        
        # Increased audio buffer for better historical view
        self.audio_buffer_size = 2000  # Show 2000 samples for better history
        self.audio_data = np.zeros(self.audio_buffer_size)
        self.samples_received = 0
        self.max_amplitude = 0
        
        # Motion sensor data buffers (last 5 seconds at 50Hz = 250 samples)
        self.buffer_size = 250
        self.time_data = deque(maxlen=self.buffer_size)
        self.accel_data = {
            'x': deque(maxlen=self.buffer_size),
            'y': deque(maxlen=self.buffer_size),
            'z': deque(maxlen=self.buffer_size)
        }
        self.gyro_data = {
            'x': deque(maxlen=self.buffer_size),
            'y': deque(maxlen=self.buffer_size),
            'z': deque(maxlen=self.buffer_size)
        }
        self.temp_data = deque(maxlen=self.buffer_size)
        
        # Setup plots
        plt.style.use('dark_background')  # Use dark theme for better visibility
        self.fig, (self.ax1, self.ax2, self.ax3, self.ax4) = plt.subplots(4, 1, figsize=(12, 10))
        self.fig.suptitle('NRF52840 Sensor Data', fontsize=12)
        
        # Accelerometer plot
        self.accel_lines = [
            self.ax1.plot([], [], 'r-', label='X', linewidth=1)[0],
            self.ax1.plot([], [], 'g-', label='Y', linewidth=1)[0],
            self.ax1.plot([], [], 'b-', label='Z', linewidth=1)[0]
        ]
        self.ax1.set_title('Accelerometer (g)')
        self.ax1.grid(True, alpha=0.3)
        self.ax1.legend(loc='upper right')
        self.ax1.set_ylim(-3, 3)
        
        # Gyroscope plot
        self.gyro_lines = [
            self.ax2.plot([], [], 'r-', label='X', linewidth=1)[0],
            self.ax2.plot([], [], 'g-', label='Y', linewidth=1)[0],
            self.ax2.plot([], [], 'b-', label='Z', linewidth=1)[0]
        ]
        self.ax2.set_title('Gyroscope (deg/s)')
        self.ax2.grid(True, alpha=0.3)
        self.ax2.legend(loc='upper right')
        self.ax2.set_ylim(-250, 250)
        
        # Temperature plot
        self.temp_line, = self.ax3.plot([], [], 'r-', label='Temperature', linewidth=1)
        self.ax3.set_title('Temperature (°C)')
        self.ax3.grid(True, alpha=0.3)
        self.ax3.legend(loc='upper right')
        self.ax3.set_ylim(15, 35)
        
        # Audio plot with larger buffer
        audio_time = np.linspace(0, self.audio_buffer_size/16000, self.audio_buffer_size)
        self.audio_line, = self.ax4.plot(audio_time, np.zeros(self.audio_buffer_size), 'b-', 
                                       label='Audio', linewidth=1)
        self.ax4.set_title('Audio Waveform')
        self.ax4.set_xlabel('Time (s)')
        self.ax4.grid(True, alpha=0.3)
        self.ax4.legend(loc='upper right')
        self.ax4.set_ylim(-16384, 16384)
        
        plt.tight_layout()
        
    def update_plot(self, frame):
        current_time = time.time() - self.start_time
        time_window = 5.0  # 5-second window for motion sensors
        
        # Update motion sensor plots if we have data
        if len(self.time_data) > 0:
            times = list(self.time_data)
            
            # Update accelerometer
            for i, axis in enumerate(['x', 'y', 'z']):
                self.accel_lines[i].set_data(times, list(self.accel_data[axis]))
            self.ax1.set_xlim(max(0, current_time - time_window), current_time)
            
            # Update gyroscope with auto-scaling
            max_gyro = -float('inf')
            min_gyro = float('inf')
            for i, axis in enumerate(['x', 'y', 'z']):
                data = list(self.gyro_data[axis])
                self.gyro_lines[i].set_data(times, data)
                if data:
                    max_gyro = max(max_gyro, max(data))
                    min_gyro = min(min_gyro, min(data))
            
            if max_gyro != -float('inf'):
                margin = (max_gyro - min_gyro) * 0.1
                self.ax2.set_ylim(min_gyro - margin, max_gyro + margin)
            self.ax2.set_xlim(max(0, current_time - time_window), current_time)
            
            # Update temperature
            self.temp_line.set_data(times, list(self.temp_data))
            self.ax3.set_xlim(max(0, current_time - time_window), current_time)
        
        # Update audio plot
        self.audio_line.set_ydata(self.audio_data)
        
        # Auto-scale audio with smoothing
        if self.max_amplitude > 0:
            current_limit = self.ax4.get_ylim()[1]
            target_limit = max(16384, self.max_amplitude * 1.2)
            new_limit = current_limit + (target_limit - current_limit) * 0.1
            self.ax4.set_ylim(-new_limit, new_limit)
        
        # Update titles with current values
        if len(self.accel_data['x']) > 0:
            self.ax1.set_title(f'Accel: X:{self.accel_data["x"][-1]:.2f} Y:{self.accel_data["y"][-1]:.2f} Z:{self.accel_data["z"][-1]:.2f} g')
        if len(self.gyro_data['x']) > 0:
            self.ax2.set_title(f'Gyro: X:{self.gyro_data["x"][-1]:.0f} Y:{self.gyro_data["y"][-1]:.0f} Z:{self.gyro_data["z"][-1]:.0f} °/s')
        if len(self.temp_data) > 0:
            self.ax3.set_title(f'Temp: {self.temp_data[-1]:.1f}°C')
        self.ax4.set_title(f'Audio (Samples: {self.samples_received}, Max: {self.max_amplitude:.0f})')
        
        return self.accel_lines + self.gyro_lines + [self.temp_line, self.audio_line]
    
    def accel_handler(self, sender, data):
        try:
            values = struct.unpack('<fff', data)  # Little-endian float values
            current_time = time.time() - self.start_time
            self.time_data.append(current_time)
            self.accel_data['x'].append(values[0])
            self.accel_data['y'].append(values[1])
            self.accel_data['z'].append(values[2])
        except Exception as e:
            print(f"Accelerometer error: {e}")
    
    def gyro_handler(self, sender, data):
        try:
            values = struct.unpack('<fff', data)  # Little-endian float values
            # Convert to degrees/sec if in radians
            if max(abs(values[0]), abs(values[1]), abs(values[2])) < 10:
                values = tuple(v * 180 / np.pi for v in values)
            self.gyro_data['x'].append(values[0])
            self.gyro_data['y'].append(values[1])
            self.gyro_data['z'].append(values[2])
        except Exception as e:
            print(f"Gyroscope error: {e}")
    
    def temp_handler(self, sender, data):
        try:
            temp = struct.unpack('<f', data)[0]  # Little-endian float
            self.temp_data.append(temp)
        except Exception as e:
            print(f"Temperature error: {e}")
    
    def audio_handler(self, sender, data):
        try:
            if len(data) < 2:
                return
            
            num_samples = len(data) // 2
            format_str = f'<{num_samples}h'  # Signed 16-bit values
            
            try:
                values = struct.unpack(format_str, data[:num_samples*2])
                
                if self.samples_received < 50 or self.samples_received % 100 == 0:
                    print(f"Audio packet: {len(data)} bytes, {num_samples} samples")
                    print(f"Range: {min(values)} to {max(values)}")
                
                if num_samples > 0:
                    # Shift and update buffer
                    self.audio_data = np.roll(self.audio_data, -num_samples)
                    self.audio_data[-num_samples:] = values
                    
                    self.samples_received += num_samples
                    current_max = max(abs(np.min(values)), abs(np.max(values)))
                    self.max_amplitude = max(self.max_amplitude, current_max)
            
            except struct.error as e:
                print(f"Audio unpacking error: {e}")
                print(f"Data length: {len(data)}, Data hex: {data.hex()[:30]}...")
        
        except Exception as e:
            print(f"Audio error: {e}")
    
    async def connect(self):
        print(f"Scanning for {self.device_name}...")
        
        device = await BleakScanner.find_device_by_name(self.device_name)
        if not device:
            print("Exact name not found, trying partial match...")
            devices = await BleakScanner.discover()
            for d in devices:
                if d.name and "NRF52840" in d.name:
                    device = d
                    break
        
        if not device:
            print("Device not found!")
            return False
        
        print(f"Connecting to {device.name}...")
        try:
            self.client = BleakClient(device)
            await self.client.connect()
            print("Connected!")
            
            # Subscribe to all characteristics
            await self.client.start_notify(ACCEL_CHAR_UUID, self.accel_handler)
            await self.client.start_notify(GYRO_CHAR_UUID, self.gyro_handler)
            await self.client.start_notify(TEMP_CHAR_UUID, self.temp_handler)
            await self.client.start_notify(MIC_CHAR_UUID, self.audio_handler)
            print("Subscribed to all sensors")
            
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            return False
    
    async def run(self):
        # Start animation
        ani = FuncAnimation(
            self.fig, self.update_plot,
            interval=20,  # 50 FPS update
            blit=True
        )
        
        # Connect in background
        connection_task = asyncio.create_task(self.connect())
        
        # Show plot
        plt.show(block=False)
        
        try:
            connected = await connection_task
            if not connected:
                print("Failed to connect. Showing empty plot...")
            
            while plt.fignum_exists(self.fig.number):
                await asyncio.sleep(0.1)
                plt.pause(0.001)
        except Exception as e:
            print(f"Error: {e}")
        finally:
            if self.client and self.client.is_connected:
                await self.client.disconnect()
            plt.close()

async def main():
    visualizer = SensorVisualizer()
    await visualizer.run()

if __name__ == "__main__":
    print("Starting Full Sensor Visualizer...")
    if hasattr(asyncio, 'WindowsSelectorEventLoopPolicy'):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main()) 