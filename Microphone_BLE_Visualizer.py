import asyncio
import numpy as np
import matplotlib.pyplot as plt
from bleak import BleakClient, BleakScanner
import struct
import time
from collections import deque
import warnings
import threading
from matplotlib.animation import FuncAnimation
warnings.filterwarnings('ignore')

# BLE UUIDs
SERVICE_UUID = "6E400000-B5A3-F393-E0A9-E50E24DCCA9E"
ACCEL_CHAR_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
GYRO_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
TEMP_CHAR_UUID = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"
MIC_CHAR_UUID = "6E400004-B5A3-F393-E0A9-E50E24DCCA9E"

class SensorVisualizer:
    def __init__(self):
        # Initialize data buffers - smaller buffer for faster updates
        self.buffer_size = 100
        # Use a single time source for all sensors
        self.time_data = deque(maxlen=self.buffer_size)
        self.accel_data = {'x': deque(maxlen=self.buffer_size),
                           'y': deque(maxlen=self.buffer_size),
                           'z': deque(maxlen=self.buffer_size)}
        self.gyro_data = {'x': deque(maxlen=self.buffer_size),
                          'y': deque(maxlen=self.buffer_size),
                          'z': deque(maxlen=self.buffer_size)}
        self.temp_data = deque(maxlen=self.buffer_size)
        
        # Fixed-size audio buffer to prevent shape mismatches
        self.audio_buffer_size = 1000
        self.audio_data = np.zeros(self.audio_buffer_size)
        self.audio_index = 0
        self.audio_timestamp = time.time()
        self.audio_active = False
        
        # Auto-scaling parameters
        self.audio_min = -32768
        self.audio_max = 32768
        self.gyro_min = -300
        self.gyro_max = 300
        
        # Track max amplitude for audio scaling
        self.max_audio_amplitude = 1000
        
        # Lock for thread safety
        self.data_lock = threading.Lock()
        
        # Performance optimization - data ready flags
        self.data_updated = False
        self.redraw_needed = True  # Flag to control redrawing
        
        # Initialize plot with a simpler backend for better performance
        plt.switch_backend('TkAgg')  # More responsive backend
        plt.ion()
        self.fig, (self.ax1, self.ax2, self.ax3, self.ax4) = plt.subplots(4, 1, figsize=(10, 8))
        self.fig.suptitle('NRF52840 Sensor Data')
        
        # Setup plots
        self.setup_plots()
        
        # BLE connection
        self.client = None
        self.connected = False
        self.start_time = time.time()
        self.last_update_time = 0
        
        # Create animation for smoother updates
        self.anim = FuncAnimation(self.fig, self._update_animation, interval=50, blit=True)
        
    def setup_plots(self):
        # Accelerometer plot
        self.accel_lines = [
            self.ax1.plot([], [], 'r-', label='X')[0],
            self.ax1.plot([], [], 'g-', label='Y')[0],
            self.ax1.plot([], [], 'b-', label='Z')[0]
        ]
        self.ax1.set_title('Accelerometer')
        self.ax1.set_ylabel('Acceleration (g)')
        self.ax1.grid(True)
        self.ax1.legend()
        self.ax1.set_ylim(-3, 3)
        
        # Gyroscope plot - auto-scaling will be implemented
        self.gyro_lines = [
            self.ax2.plot([], [], 'r-', label='X')[0],
            self.ax2.plot([], [], 'g-', label='Y')[0],
            self.ax2.plot([], [], 'b-', label='Z')[0]
        ]
        self.ax2.set_title('Gyroscope')
        self.ax2.set_ylabel('Angular Velocity (deg/s)')
        self.ax2.grid(True)
        self.ax2.legend()
        self.ax2.set_ylim(-300, 300)
        
        # Audio plot - auto-scaling will be implemented
        audio_time = np.linspace(0, 0.1, self.audio_buffer_size)
        self.audio_line = self.ax3.plot(audio_time, np.zeros(self.audio_buffer_size), 'b-', label='Audio')[0]
        self.ax3.set_title('Audio')
        self.ax3.set_ylabel('Amplitude')
        self.ax3.grid(True)
        self.ax3.legend()
        self.ax3.set_ylim(-32768, 32768)
        
        # Temperature plot
        self.temp_line = self.ax4.plot([], [], 'r-', label='Temperature')[0]
        self.ax4.set_title('Temperature')
        self.ax4.set_xlabel('Time (s)')
        self.ax4.set_ylabel('Temperature (°C)')
        self.ax4.grid(True)
        self.ax4.legend()
        self.ax4.set_ylim(0, 50)
        
        # Tighten layout once at startup, not during runtime
        plt.tight_layout()
        
    def _update_animation(self, frame):
        # This function is called by FuncAnimation
        if not self.connected or not self.data_updated:
            # Return current lines to maintain animation
            return self.accel_lines + self.gyro_lines + [self.audio_line, self.temp_line]
            
        with self.data_lock:
            self.data_updated = False
            
            # Get the time and sensor data arrays
            time_list = list(self.time_data)
            if len(time_list) < 2:
                return self.accel_lines + self.gyro_lines + [self.audio_line, self.temp_line]
                
            # Update accelerometer
            for i, axis in enumerate(['x', 'y', 'z']):
                self.accel_lines[i].set_data(time_list, list(self.accel_data[axis]))
                
            # Update gyroscope with auto-scaling
            gyro_min_val = float('inf')
            gyro_max_val = float('-inf')
            
            for i, axis in enumerate(['x', 'y', 'z']):
                data = list(self.gyro_data[axis])
                self.gyro_lines[i].set_data(time_list, data)
                
                # Update min/max for auto-scaling
                if data:
                    gyro_min_val = min(gyro_min_val, min(data))
                    gyro_max_val = max(gyro_max_val, max(data))
            
            # Auto-scale gyroscope y-axis
            if gyro_min_val != float('inf') and gyro_max_val != float('-inf'):
                # Add padding of 10%
                padding = max(10, (gyro_max_val - gyro_min_val) * 0.1)
                new_min = gyro_min_val - padding
                new_max = gyro_max_val + padding
                
                # Only update if values changed significantly
                current_ymin, current_ymax = self.ax2.get_ylim()
                if abs(new_min - current_ymin) > padding or abs(new_max - current_ymax) > padding:
                    self.ax2.set_ylim(new_min, new_max)
                    self.gyro_min = new_min
                    self.gyro_max = new_max
                
            # Update temperature
            self.temp_line.set_data(time_list, list(self.temp_data))
            
            # Update audio - using fixed size arrays
            elapsed_audio_time = 0.1
            audio_time = np.linspace(0, elapsed_audio_time, self.audio_buffer_size)
            self.audio_line.set_data(audio_time, self.audio_data)
            
            # Auto-scale audio y-axis based on max amplitude
            audio_range = max(5000, self.max_audio_amplitude * 1.1)  # At least 5000 range
            new_min = -audio_range
            new_max = audio_range
            
            # Only update if values changed significantly
            current_ymin, current_ymax = self.ax3.get_ylim()
            if abs(new_min - current_ymin) > audio_range*0.2 or abs(new_max - current_ymax) > audio_range*0.2:
                self.ax3.set_ylim(new_min, new_max)
                
            # Update audio title based on activity
            now = time.time()
            if now - self.audio_timestamp < 1.0 and self.audio_active:
                self.ax3.set_title(f'Audio - ACTIVE ({self.max_audio_amplitude})')
            else:
                self.ax3.set_title('Audio - Monitoring')
                
            # Update x-axis limits for continuous scrolling
            elapsed_time = time.time() - self.start_time
            window_size = 2.0  # Shorter window for more responsive display
            for ax in [self.ax1, self.ax2, self.ax4]:
                ax.set_xlim(max(0, elapsed_time - window_size), elapsed_time)
                
            # Update titles with current values - only if needed
            if len(self.accel_data['x']) > 0:
                self.ax1.set_title(f'Accel: X: {self.accel_data["x"][-1]:.2f}, Y: {self.accel_data["y"][-1]:.2f}, Z: {self.accel_data["z"][-1]:.2f} g')
            if len(self.gyro_data['x']) > 0:
                self.ax2.set_title(f'Gyro: X: {self.gyro_data["x"][-1]:.2f}, Y: {self.gyro_data["y"][-1]:.2f}, Z: {self.gyro_data["z"][-1]:.2f} deg/s')
            if len(self.temp_data) > 0:
                self.ax4.set_title(f'Temp: {self.temp_data[-1]:.2f} °C')
            
        # Return all lines that need to be updated in the animation
        return self.accel_lines + self.gyro_lines + [self.audio_line, self.temp_line]
        
    def accel_handler(self, sender, data):
        try:
            # Handle different byte orders from ArduinoBLE vs Bluefruit
            try:
                values = struct.unpack('fff', data)
            except struct.error:
                try:
                    values = struct.unpack('<fff', data)  # Try little-endian
                except struct.error:
                    print(f"Unable to unpack accel data, length: {len(data)}")
                    return
                    
            with self.data_lock:
                current_time = time.time() - self.start_time
                # Only add time here if we need to
                if not self.time_data or current_time - self.time_data[-1] >= 0.01:  # at least 10ms between points
                    self.time_data.append(current_time)
                    self.accel_data['x'].append(values[0])
                    self.accel_data['y'].append(values[1])
                    self.accel_data['z'].append(values[2])
                    self.data_updated = True
        except Exception as e:
            print(f"Accel error: {e}")
            
    def gyro_handler(self, sender, data):
        try:
            # Handle different byte orders from ArduinoBLE vs Bluefruit
            try:
                values = struct.unpack('fff', data)
            except struct.error:
                try:
                    values = struct.unpack('<fff', data)  # Try little-endian
                except struct.error:
                    print(f"Unable to unpack gyro data, length: {len(data)}")
                    return
                    
            # Convert radians to degrees if necessary
            if max(abs(values[0]), abs(values[1]), abs(values[2])) < 10:
                # Values likely in radians, convert to degrees
                values = (
                    values[0] * 180 / np.pi,
                    values[1] * 180 / np.pi,
                    values[2] * 180 / np.pi
                )
                
            with self.data_lock:
                if not self.time_data:
                    self.time_data.append(time.time() - self.start_time)
                    
                self.gyro_data['x'].append(values[0])
                self.gyro_data['y'].append(values[1])
                self.gyro_data['z'].append(values[2])
                self.data_updated = True
        except Exception as e:
            print(f"Gyro error: {e}")
            
    def temp_handler(self, sender, data):
        try:
            # Handle different byte orders
            try:
                temp = struct.unpack('f', data)[0]
            except struct.error:
                try:
                    temp = struct.unpack('<f', data)[0]  # Try little-endian
                except struct.error:
                    print(f"Unable to unpack temperature data, length: {len(data)}")
                    return
                    
            with self.data_lock:
                if not self.time_data:
                    self.time_data.append(time.time() - self.start_time)
                
                self.temp_data.append(temp)
                self.data_updated = True
        except Exception as e:
            print(f"Temp error: {e}")
            
    def mic_handler(self, sender, data):
        try:
            has_audio_activity = False
            max_amplitude = 0
            
            # Process only if we have valid audio data
            if len(data) % 2 == 0:  # Even length, likely 16-bit samples
                with self.data_lock:
                    # Process audio data - optimize by reducing operations
                    sample_count = min(len(data) // 2, self.audio_buffer_size)
                    
                    for i in range(0, sample_count * 2, 2):
                        if i + 1 < len(data):
                            # Only try little-endian for performance
                            sample = int.from_bytes(data[i:i+2], byteorder='little', signed=True)
                            
                            # Set sample to 0 if it exceeds the threshold
                            if abs(sample) > 32000:
                                sample = 0
                            
                            # Store sample and track max amplitude
                            self.audio_data[i//2] = sample
                            if abs(sample) > max_amplitude:
                                max_amplitude = abs(sample)
                    
                    # Update remaining buffer with zeros for smoother display
                    if sample_count < self.audio_buffer_size:
                        self.audio_data[sample_count:] = 0
                    
                    # Detect audio activity and update timestamp
                    self.audio_timestamp = time.time()
                    if max_amplitude > 1000:
                        self.audio_active = True
                        self.max_audio_amplitude = max(self.max_audio_amplitude, max_amplitude)
                        # Only log when amplitude changes substantially
                        if abs(self.max_audio_amplitude - max_amplitude) > 1000:
                            print(f"Audio activity detected, max amplitude: {max_amplitude}")
                    else:
                        self.audio_active = False
                        
                    # Signal data update
                    self.data_updated = True
            else:
                # Log this only once
                if len(data) > 0:
                    print(f"Unusual audio data length: {len(data)}")
        except Exception as e:
            print(f"Audio error: {e}")
            
    async def connect(self):
        print("Scanning for NRF52840_Sensors...")
        try:
            # Try to find device by name
            device = await BleakScanner.find_device_by_name("NRF52840_Sensors")
            
            if not device:
                print("Exact name not found, trying partial match...")
                devices = await BleakScanner.discover()
                for d in devices:
                    if d.name and "NRF52840" in d.name:
                        device = d
                        break
                        
            if not device:
                print("Device not found! Please ensure the device is powered on and advertising.")
                return False
                
            print(f"Found device: {device.name} ({device.address})")
            
            # Connect with timeout and MTU specification for better performance
            self.client = BleakClient(device, timeout=3.0)
            await self.client.connect()
            print(f"Connected to {device.name}")
            
            # Set up notifications - use event loop directly for improved responsiveness
            loop = asyncio.get_event_loop()
            await self.client.start_notify(ACCEL_CHAR_UUID, self.accel_handler)
            await self.client.start_notify(GYRO_CHAR_UUID, self.gyro_handler)
            await self.client.start_notify(TEMP_CHAR_UUID, self.temp_handler)
            await self.client.start_notify(MIC_CHAR_UUID, self.mic_handler)
            
            self.connected = True
            self.start_time = time.time()
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            return False
            
    async def run(self):
        if not await self.connect():
            return
            
        try:
            # Let the animation handle updates
            while True:
                await asyncio.sleep(0.01)  # Just keep the event loop running
        except KeyboardInterrupt:
            print("\nStopping visualization...")
        finally:
            if self.client and self.client.is_connected:
                await self.client.disconnect()
                print("Disconnected from device")
            plt.close()

async def main():
    try:
        visualizer = SensorVisualizer()
        await visualizer.run()
    except KeyboardInterrupt:
        print("\nProgram stopped by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        plt.close('all')

if __name__ == "__main__":
    print("Starting Sensor Visualizer...")
    print("Press Ctrl+C to stop")
    asyncio.run(main()) 