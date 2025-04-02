# Development Roadmap for Sensor Visualization

This document outlines the step-by-step process for expanding the simplified audio visualizer to include all sensor data.

## Phase 1: Verify Audio Visualization (Current)

- [x] Create simplified audio-only visualizer
- [ ] Test with NRF52840 device
- [ ] Verify audio data is received and displayed
- [ ] Debug any connection or display issues
- [ ] Confirm auto-scaling works for audio visualization

## Phase 2: Add Accelerometer Data

Once audio visualization is working reliably:

1. Add accelerometer UUID constant:
   ```python
   ACCEL_CHAR_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
   ```

2. Modify visualization class:
   ```python
   # Add to __init__
   self.accel_data = {'x': [], 'y': [], 'z': []}
   self.fig, (self.ax1, self.ax) = plt.subplots(2, 1, figsize=(10, 10))
   self.accel_lines = [
       self.ax1.plot([], [], 'r-', label='X')[0],
       self.ax1.plot([], [], 'g-', label='Y')[0],
       self.ax1.plot([], [], 'b-', label='Z')[0]
   ]
   ```

3. Create accelerometer handler:
   ```python
   def accel_handler(self, sender, data):
       try:
           values = struct.unpack('fff', data)
           self.accel_data['x'].append(values[0])
           self.accel_data['y'].append(values[1])
           self.accel_data['z'].append(values[2])
           # Keep only the last 100 points
           for axis in ['x', 'y', 'z']:
               if len(self.accel_data[axis]) > 100:
                   self.accel_data[axis] = self.accel_data[axis][-100:]
           # Update plot
           self.update_accel_plot()
       except Exception as e:
           print(f"Accel error: {e}")
   ```

4. Enable accelerometer notification in connect() method:
   ```python
   await self.client.start_notify(ACCEL_CHAR_UUID, self.accel_handler)
   ```

## Phase 3: Add Gyroscope Data

1. Add gyroscope UUID constant:
   ```python
   GYRO_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
   ```

2. Extend visualization class for gyroscope:
   ```python
   # Add to __init__
   self.gyro_data = {'x': [], 'y': [], 'z': []}
   self.fig, (self.ax1, self.ax2, self.ax) = plt.subplots(3, 1, figsize=(10, 15))
   self.gyro_lines = [
       self.ax2.plot([], [], 'r-', label='X')[0],
       self.ax2.plot([], [], 'g-', label='Y')[0],
       self.ax2.plot([], [], 'b-', label='Z')[0]
   ]
   ```

3. Create gyroscope handler:
   ```python
   def gyro_handler(self, sender, data):
       try:
           values = struct.unpack('fff', data)
           # Convert to degrees if in radians
           if max(abs(values[0]), abs(values[1]), abs(values[2])) < 10:
               values = (
                   values[0] * 180 / np.pi,
                   values[1] * 180 / np.pi,
                   values[2] * 180 / np.pi
               )
           self.gyro_data['x'].append(values[0])
           self.gyro_data['y'].append(values[1])
           self.gyro_data['z'].append(values[2])
           # Keep only the last 100 points
           for axis in ['x', 'y', 'z']:
               if len(self.gyro_data[axis]) > 100:
                   self.gyro_data[axis] = self.gyro_data[axis][-100:]
           # Update plot
           self.update_gyro_plot()
       except Exception as e:
           print(f"Gyro error: {e}")
   ```

4. Enable gyroscope notification in connect() method:
   ```python
   await self.client.start_notify(GYRO_CHAR_UUID, self.gyro_handler)
   ```

## Phase 4: Add Temperature Data

1. Add temperature UUID constant:
   ```python
   TEMP_CHAR_UUID = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"
   ```

2. Extend visualization class for temperature:
   ```python
   # Add to __init__
   self.temp_data = []
   self.temp_time = []
   self.fig, (self.ax1, self.ax2, self.ax3, self.ax) = plt.subplots(4, 1, figsize=(10, 20))
   self.temp_line, = self.ax3.plot([], [], 'r-', label='Temperature')
   ```

3. Create temperature handler:
   ```python
   def temp_handler(self, sender, data):
       try:
           temp = struct.unpack('f', data)[0]
           self.temp_data.append(temp)
           self.temp_time.append(time.time())
           # Keep only the last 100 points
           if len(self.temp_data) > 100:
               self.temp_data = self.temp_data[-100:]
               self.temp_time = self.temp_time[-100:]
           # Update plot
           self.update_temp_plot()
       except Exception as e:
           print(f"Temperature error: {e}")
   ```

4. Enable temperature notification in connect() method:
   ```python
   await self.client.start_notify(TEMP_CHAR_UUID, self.temp_handler)
   ```

## Phase 5: Optimize and Integrate

1. Create a unified plotting method:
   ```python
   def update_all_plots(self):
       # Update all plots at once
       self.update_accel_plot()
       self.update_gyro_plot() 
       self.update_temp_plot()
       self.update_plot()  # Audio plot
       
       # Refresh the canvas once for efficiency
       self.fig.canvas.draw()
       self.fig.canvas.flush_events()
   ```

2. Add plot layout adjustments:
   ```python
   # Add to __init__
   plt.tight_layout()
   ```

3. Implement time synchronization:
   ```python
   # Use a common time base for all plots
   def get_relative_time(self):
       return time.time() - self.start_time
   ```

## Phase 6: Add Advanced Features

1. Add data export capability:
   ```python
   def export_data(self, filename):
       # Export collected data to CSV
       import pandas as pd
       data = {
           'accel_x': self.accel_data['x'],
           'accel_y': self.accel_data['y'],
           'accel_z': self.accel_data['z'],
           'gyro_x': self.gyro_data['x'],
           'gyro_y': self.gyro_data['y'],
           'gyro_z': self.gyro_data['z'],
           'temperature': self.temp_data
       }
       df = pd.DataFrame(data)
       df.to_csv(filename)
       print(f"Data exported to {filename}")
   ```

2. Add anomaly detection:
   ```python
   def check_anomalies(self):
       # Simple threshold-based anomaly detection
       if max(self.accel_data['x']) > ACCEL_THRESHOLD:
           print("Anomaly detected in acceleration X")
   ```

## Troubleshooting Tips

If visualization issues persist:

1. Check matplotlib backend:
   ```python
   import matplotlib
   matplotlib.use('TkAgg')  # Try different backends: 'Qt5Agg', 'MacOSX', etc.
   ```

2. Verify BLE data reception:
   ```python
   # Add to handlers
   print(f"Received data: {data.hex()}")
   ```

3. Check data types and ranges:
   ```python
   # Add to handlers
   print(f"Unpacked values: {values}, types: {[type(v) for v in values]}")
   ```

4. Test with dummy data if needed:
   ```python
   # For testing without device
   self.audio_data = np.sin(np.linspace(0, 10, self.audio_buffer_size)) * 10000
   self.update_plot()
   ``` 