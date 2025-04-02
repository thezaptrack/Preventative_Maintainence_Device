# NRF52840 Sensor Data Bluetooth Streaming

This project demonstrates how to stream sensor data (accelerometer, gyroscope, temperature, and microphone) from an NRF52840 board over Bluetooth Low Energy (BLE) and visualize it in real-time using Python.

## Hardware Requirements

- NRF52840 development board (Adafruit Feather nRF52840 Express or similar)
- LSM6DS3 6-axis accelerometer and gyroscope sensor
- Analog microphone
- Micro USB cable for programming the NRF52840

## Software Requirements

### Arduino Setup

1. Install the Arduino IDE (version 1.8.0 or newer)
2. Add the Adafruit nRF52 boards to your Arduino IDE:
   - Go to Preferences and add this URL to the "Additional Boards Manager URLs": `https://adafruit.github.io/arduino-board-index/package_adafruit_index.json`
   - Open Boards Manager (Tools > Board > Boards Manager)
   - Search for "nRF52" and install the "Adafruit nRF52" package

3. Install the required libraries:
   - **Adafruit Bluefruit nRF52 Library** (Tools > Manage Libraries > search for "Adafruit Bluefruit nRF52")
   - **LSM6DS3** library for the accelerometer/gyroscope
   - **Wire** library (included with Arduino)

4. Select the appropriate board from Tools > Board > Adafruit nRF52 Boards > "Adafruit Feather nRF52840 Express" (or your specific board)

5. Upload the `20250401/20250401.ino` sketch to your NRF52840 board

### Python Setup

1. Install Python 3.8 or newer
2. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Connect your hardware:
   - Connect the LSM6DS3 sensor to the I2C pins (SDA/SCL) of your nRF52840 board
   - Connect the analog microphone to pin A0

2. Program your NRF52840 board with the Arduino sketch
   
3. Run the Python visualization script:
   ```bash
   python Microphone_BLE_Visualizer.py
   ```
   
4. The script will scan for your NRF52840 device advertising as "NRF52840_Sensors"

5. Once connected, you'll see real-time visualization of all sensor data:
   - Top plot: Accelerometer data (X, Y, Z in g)
   - Second plot: Gyroscope data (X, Y, Z in degrees/second)
   - Third plot: Microphone audio waveform and frequency spectrum
   - Bottom plot: Temperature data (in °C)

## Troubleshooting

- Make sure Bluetooth is enabled on your computer
- On macOS, you may need to authorize the application for Bluetooth usage
- Check that your NRF52840 board is powered and running the sketch
- Verify the sensor connections to the board
- If you see errors about missing libraries, make sure to install all required dependencies

### "Characteristic not found" Error
If you encounter a "Characteristic not found" error:
1. Make sure the UUIDs in the Arduino sketch match those in the Python script exactly
2. The project uses full 128-bit UUIDs following the Nordic UART Service format
3. Try restarting both the NRF52840 board and the Python script
4. On first connection, the Python script will print all available services and characteristics which can help with debugging

### Arduino BLE Library Issues
If you encounter errors related to the BLE library:
1. Make sure you're using the Adafruit Bluefruit nRF52 library, NOT the ArduinoBLE library
2. The ArduinoBLE library is not compatible with nRF52 architecture boards
3. Remove any previously installed ArduinoBLE library to avoid conflicts

## Customization

- Adjust the sampling rates in the Arduino sketch to change data collection frequency
- Modify the `WINDOW_SIZE` in the Python script to change the visualization window
- Change the service and characteristic UUIDs if needed (make sure they match in both scripts) 