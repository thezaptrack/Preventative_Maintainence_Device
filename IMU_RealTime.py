import serial
import time
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import numpy as np

# Configure serial port
SERIAL_PORT = '/dev/cu.SLAB_USBtoUART'  # Update this based on your system
BAUD_RATE = 9600
WINDOW_SIZE = 100  # Number of data points to display

class IMUVisualizer:
    def __init__(self, num_imus=6):
        self.num_imus = num_imus
        self.fig, (self.ax1, self.ax2) = plt.subplots(2, 1, figsize=(15, 10))
        
        # Initialize serial connection
        try:
            self.ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
            print(f"Connected to {SERIAL_PORT}")
            time.sleep(2)  # Wait for connection to stabilize
        except serial.SerialException as e:
            print(f"Error opening serial port: {e}")
            raise e

        # Initialize data structures for each IMU
        self.times = [deque(maxlen=WINDOW_SIZE) for _ in range(num_imus)]
        self.acc_x = [deque(maxlen=WINDOW_SIZE) for _ in range(num_imus)]
        self.acc_y = [deque(maxlen=WINDOW_SIZE) for _ in range(num_imus)]
        self.acc_z = [deque(maxlen=WINDOW_SIZE) for _ in range(num_imus)]
        self.gyro_x = [deque(maxlen=WINDOW_SIZE) for _ in range(num_imus)]
        self.gyro_y = [deque(maxlen=WINDOW_SIZE) for _ in range(num_imus)]
        self.gyro_z = [deque(maxlen=WINDOW_SIZE) for _ in range(num_imus)]

        # Initialize line objects for plotting
        self.acc_lines = []
        self.gyro_lines = []
        
        colors = ['r', 'g', 'b', 'c', 'm', 'y']
        
        # Create line objects for each IMU
        for i in range(num_imus):
            # Accelerometer lines
            acc_x_line, = self.ax1.plot([], [], f'{colors[i]}-', label=f'IMU {i} X')
            acc_y_line, = self.ax1.plot([], [], f'{colors[i]}--', label=f'IMU {i} Y')
            acc_z_line, = self.ax1.plot([], [], f'{colors[i]}:', label=f'IMU {i} Z')
            self.acc_lines.extend([acc_x_line, acc_y_line, acc_z_line])
            
            # Gyroscope lines
            gyro_x_line, = self.ax2.plot([], [], f'{colors[i]}-', label=f'IMU {i} X')
            gyro_y_line, = self.ax2.plot([], [], f'{colors[i]}--', label=f'IMU {i} Y')
            gyro_z_line, = self.ax2.plot([], [], f'{colors[i]}:', label=f'IMU {i} Z')
            self.gyro_lines.extend([gyro_x_line, gyro_y_line, gyro_z_line])

        # Configure plot settings
        self.ax1.set_title('Accelerometer Data')
        self.ax1.set_xlabel('Time (s)')
        self.ax1.set_ylabel('Acceleration (g)')
        self.ax1.grid(True)
        self.ax1.legend(loc='upper left')

        self.ax2.set_title('Gyroscope Data')
        self.ax2.set_xlabel('Time (s)')
        self.ax2.set_ylabel('Angular Velocity (deg/s)')
        self.ax2.grid(True)
        self.ax2.legend(loc='upper left')

        plt.tight_layout()

        # Send command to start IMU readings
        self.ser.write(b'm\n')
        time.sleep(0.5)

    def update_plot(self, frame):
        if self.ser.in_waiting > 0:
            try:
                line = self.ser.readline().decode('utf-8').strip()
                
                # Skip non-data lines
                if not line or ',' not in line or any(word in line for word in ['initialized', 'format', 'State']):
                    return self.acc_lines + self.gyro_lines

                # Parse data
                data = line.split(',')
                if len(data) == 8:  # timestamp, imu_num, ax, ay, az, gx, gy, gz
                    timestamp = float(data[0]) / 1000.0  # Convert to seconds
                    imu_num = int(data[1])
                    
                    if 0 <= imu_num < self.num_imus:
                        # Convert acceleration to g and gyro to degrees/s
                        ax, ay, az = [float(x) / 9.81 for x in data[2:5]]  # Convert to g
                        gx, gy, gz = [float(x) * 180/np.pi for x in data[5:8]]  # Convert to deg/s
                        
                        # Update data queues
                        self.times[imu_num].append(timestamp)
                        self.acc_x[imu_num].append(ax)
                        self.acc_y[imu_num].append(ay)
                        self.acc_z[imu_num].append(az)
                        self.gyro_x[imu_num].append(gx)
                        self.gyro_y[imu_num].append(gy)
                        self.gyro_z[imu_num].append(gz)

                        # Update line data
                        for i in range(self.num_imus):
                            # Update accelerometer lines
                            self.acc_lines[i*3 + 0].set_data(list(self.times[i]), list(self.acc_x[i]))
                            self.acc_lines[i*3 + 1].set_data(list(self.times[i]), list(self.acc_y[i]))
                            self.acc_lines[i*3 + 2].set_data(list(self.times[i]), list(self.acc_z[i]))
                            
                            # Update gyroscope lines
                            self.gyro_lines[i*3 + 0].set_data(list(self.times[i]), list(self.gyro_x[i]))
                            self.gyro_lines[i*3 + 1].set_data(list(self.times[i]), list(self.gyro_y[i]))
                            self.gyro_lines[i*3 + 2].set_data(list(self.times[i]), list(self.gyro_z[i]))

                        # Adjust plot limits
                        for ax in [self.ax1, self.ax2]:
                            ax.relim()
                            ax.autoscale_view()

            except (ValueError, IndexError, UnicodeDecodeError) as e:
                print(f"Error processing data: {e}")

        return self.acc_lines + self.gyro_lines

    def start(self):
        ani = animation.FuncAnimation(
            self.fig, 
            self.update_plot, 
            interval=10,  # Update every 10ms
            blit=True
        )
        plt.show()

    def __del__(self):
        if hasattr(self, 'ser') and self.ser.is_open:
            self.ser.close()

if __name__ == "__main__":
    try:
        visualizer = IMUVisualizer()
        visualizer.start()
    except KeyboardInterrupt:
        print("\nVisualization stopped by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        plt.close('all')