# Zaptrack Preventative Maintenance Sensor

This project uses a NRF52840 board with LSM6DS3 IMU sensor and analog microphone to create a multimodal sensor system for predictive maintenance. The system streams vibration, audio, and temperature data over Bluetooth Low Energy (BLE) to a centralized cloud platform.

## Purpose

The goal is to enable real-time monitoring and predictive analytics of critical manufacturing equipment by:
- Capturing vibration data (accelerometer) to detect mechanical issues
- Recording audio to identify anomalous sounds
- Monitoring temperature to detect overheating
- Feeding time-series data into machine learning models to predict failures

This multimodal approach provides a comprehensive view of machine health, helping to identify early signs of mechanical failure such as:
- Spindle imbalance
- Motor degradation
- Bearing wear
- Other mechanical issues

## Hardware Requirements

- NRF52840 development board (such as Seeed XIAO nRF52840 Sense)
- LSM6DS3 IMU sensor (already on the Seeed XIAO nRF52840 Sense)
- Analog microphone (compatible with Seeed_Arduino_Mic library)
- USB cable for programming
- Power source (USB or battery)

## Software Dependencies

- Arduino IDE
- Seeed nRF52 mbed-enabled Boards package (version 2.9.3 or later)
- SparkFun LSM6DS3 library
- ArduinoBLE library (installed with the mbed-enabled boards package)
- Seeed_Arduino_Mic library (included in this project)

## Setup Instructions

1. Install the Seeed nRF52 mbed-enabled Boards package in Arduino IDE
   - In Arduino IDE, go to Tools > Board > Boards Manager
   - Search for "Seeed nRF52" and install "Seeed nRF52 mbed-enabled Boards"

2. Install the SparkFun LSM6DS3 library
   - In Arduino IDE, go to Sketch > Include Library > Manage Libraries
   - Search for "LSM6DS3" and install the SparkFun LSM6DS3 library

3. Select the correct board
   - Go to Tools > Board > Seeed nRF52 mbed-enabled Boards
   - Select "XIAO nRF52840 Sense"

4. Connect the hardware according to the pin definitions in the sketch and the WIRING.md file

5. Upload the sketch to your NRF52840 board

6. Use the included Python visualizer (Microphone_BLE_Visualizer.py) to connect and receive sensor data
   ```
   python Microphone_BLE_Visualizer.py
   ```

## BLE Service and Characteristics

The device creates a BLE service with UUID: `6E400000-B5A3-F393-E0A9-E50E24DCCA9E`

It exposes four characteristics:
- Accelerometer data: `6E400001-B5A3-F393-E0A9-E50E24DCCA9E` (3 floats: X, Y, Z)
- Gyroscope data: `6E400002-B5A3-F393-E0A9-E50E24DCCA9E` (3 floats: X, Y, Z)
- Temperature data: `6E400003-B5A3-F393-E0A9-E50E24DCCA9E` (1 float in °C)
- Microphone data: `6E400004-B5A3-F393-E0A9-E50E24DCCA9E` (buffer of int16_t samples)

## Client Applications

Data from this device can be received by:
- The included Python visualizer (Microphone_BLE_Visualizer.py)
- Custom mobile applications
- BLE-enabled edge devices
- Cloud gateways
- Any BLE client application capable of parsing the data format

## Processing the Data

The collected data should be:
1. Received and timestamped at the client
2. Pre-processed (filtering, normalization)
3. Feature extraction for machine learning
4. Analyzed against baseline patterns
5. Visualized in dashboards
6. Used to trigger alerts when anomalies are detected 