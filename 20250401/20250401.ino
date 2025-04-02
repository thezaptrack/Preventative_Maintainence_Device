/*****************************************************************************/
//  NRF52840_Sensor_BLE.ino
//  Hardware:      NRF52840, LSM6DS3 sensor, and Analog Microphone
//  Author:        Modified from original LSM6DS3 example
//  Date:          April 2025
//
//  Description:   This sketch reads data from LSM6DS3 (accelerometer, gyroscope, 
//                 temperature) and a microphone, then streams it over Bluetooth 
//                 Low Energy (BLE) using the NRF52840 board.
//
//  This library is free software; you can redistribute it and/or
//  modify it under the terms of the GNU Lesser General Public
//  License as published by the Free Software Foundation; either
//  version 2.1 of the License, or (at your option) any later version.
//
/*******************************************************************************/

// For mbed-enabled boards
#include <ArduinoBLE.h>
#include <Wire.h>
#include "LSM6DS3.h"
#include <mic.h>

// Create instance of LSM6DS3
LSM6DS3 myIMU(I2C_MODE, 0x6A);    // I2C device address 0x6A

// Audio buffer settings
#define AUDIO_BUFFER_SIZE 256
int16_t sampleBuffer[AUDIO_BUFFER_SIZE];
volatile bool audioDataReady = false;

// Audio processing variables
int16_t audioAmplitude = 0;  // Track audio amplitude for activity detection
const int16_t AUDIO_THRESHOLD = 100;  // Threshold for considering audio as active

// Microphone configuration
mic_config_t mic_config{
  .channel_cnt = 1,
  .sampling_rate = 16000,
  .buf_size = AUDIO_BUFFER_SIZE,
  .debug_pin = 0  // No debug pin
};

// Initialize the microphone
NRF52840_ADC_Class Mic(&mic_config);

// BLE Service and Characteristics
BLEService sensorService("6E400000-B5A3-F393-E0A9-E50E24DCCA9E");
BLECharacteristic accelChar("6E400001-B5A3-F393-E0A9-E50E24DCCA9E", BLERead | BLENotify, sizeof(float) * 3);
BLECharacteristic gyroChar("6E400002-B5A3-F393-E0A9-E50E24DCCA9E", BLERead | BLENotify, sizeof(float) * 3);
BLECharacteristic tempChar("6E400003-B5A3-F393-E0A9-E50E24DCCA9E", BLERead | BLENotify, sizeof(float));
BLECharacteristic micChar("6E400004-B5A3-F393-E0A9-E50E24DCCA9E", BLERead | BLENotify, AUDIO_BUFFER_SIZE * sizeof(int16_t));

// Timing variables
uint32_t lastUpdate = 0;
const uint32_t UPDATE_INTERVAL = 20; // 20ms = 50Hz update rate (increased from 50ms)

// BLE Service priority settings
const uint8_t BLE_IMU_PRIORITY = 1;  // Higher priority for IMU data
const uint8_t BLE_TEMP_PRIORITY = 2; // Medium priority for temperature
const uint8_t BLE_MIC_PRIORITY = 3;  // Lower priority for audio (larger data)

// LED pins for status indication
#define LED_RED    LEDR     // Red LED for microphone visualization
#define LED_GREEN  LEDG     // Green LED for connected state
#define LED_BLUE   LEDB     // Blue LED for advertising state

// BLE connection state
bool bleConnected = false;
bool advertising = false;

// Connection callback
void blePeripheralConnectHandler(BLEDevice central) {
  Serial.print("Connected to central: ");
  Serial.println(central.address());
  bleConnected = true;
  
  // Turn on green LED to indicate connected state
  digitalWrite(LED_GREEN, LOW);   // LED is active LOW
  digitalWrite(LED_BLUE, HIGH);   // Turn off blue LED
}

// Disconnection callback
void blePeripheralDisconnectHandler(BLEDevice central) {
  Serial.print("Disconnected from central: ");
  Serial.println(central.address());
  bleConnected = false;
  
  // Turn off green LED
  digitalWrite(LED_GREEN, HIGH);  // LED is active LOW
  
  // Start advertising again
  BLE.advertise();
  advertising = true;
  digitalWrite(LED_BLUE, LOW);    // Turn on blue LED for advertising
}

void setup() {
  // Initialize serial for debugging
  Serial.begin(115200);
  while (!Serial) delay(10);
  Serial.println("NRF52840 Sensor Hub");

  // Initialize LEDs
  pinMode(LED_RED, OUTPUT);
  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_BLUE, OUTPUT);
  
  // Set initial LED states (LEDs are active LOW)
  digitalWrite(LED_RED, HIGH);    // Red off
  digitalWrite(LED_GREEN, HIGH);  // Green off
  digitalWrite(LED_BLUE, HIGH);   // Blue off

  // Initialize IMU with higher data rate
  if (myIMU.begin() != 0) {
    Serial.println("IMU initialization failed!");
    while (1);
  }
  Serial.println("IMU initialized successfully");

  // Configure IMU settings for higher sampling rate
  myIMU.settings.gyroEnabled = 1;
  myIMU.settings.accelEnabled = 1;
  myIMU.settings.tempEnabled = 1;
  myIMU.settings.accelRange = 4;      // ±4g
  myIMU.settings.gyroRange = 2000;    // ±2000dps
  myIMU.settings.accelSampleRate = 416;  // 416Hz for faster response (was 104Hz)
  myIMU.settings.gyroSampleRate = 416;   // 416Hz for faster response (was 104Hz)

  // Initialize microphone
  Mic.set_callback(onAudioData);
  if (!Mic.begin()) {
    Serial.println("Microphone initialization failed!");
    while (1);
  }
  Serial.println("Microphone initialized successfully");

  // Initialize BLE
  setupBLE();
}

void loop() {
  // Poll BLE events
  BLE.poll();
  
  // Check if device should be advertising
  if (!bleConnected && !advertising) {
    BLE.advertise();
    advertising = true;
    digitalWrite(LED_BLUE, LOW);  // Turn on blue LED for advertising
    Serial.println("Started advertising");
  }
  
  if (!BLE.connected()) {
    return;
  }

  uint32_t currentTime = millis();
  if (currentTime - lastUpdate >= UPDATE_INTERVAL) {
    lastUpdate = currentTime;
    
    // Read and send IMU data
    float accelData[3] = {
      myIMU.readFloatAccelX(),
      myIMU.readFloatAccelY(),
      myIMU.readFloatAccelZ()
    };
    accelChar.writeValue(accelData, sizeof(accelData));
    
    float gyroData[3] = {
      myIMU.readFloatGyroX(),
      myIMU.readFloatGyroY(),
      myIMU.readFloatGyroZ()
    };
    gyroChar.writeValue(gyroData, sizeof(gyroData));
    
    float temperature = myIMU.readTempC();
    tempChar.writeValue(&temperature, sizeof(temperature));

    // Print debug info
    Serial.print("Accel: ");
    Serial.print(accelData[0], 2);
    Serial.print(", ");
    Serial.print(accelData[1], 2);
    Serial.print(", ");
    Serial.println(accelData[2], 2);
    
    Serial.print("Gyro: ");
    Serial.print(gyroData[0], 2);
    Serial.print(", ");
    Serial.print(gyroData[1], 2);
    Serial.print(", ");
    Serial.println(gyroData[2], 2);
    
    Serial.print("Temp: ");
    Serial.print(temperature, 2);
    Serial.println("°C");
    
    // Send audio data if available
    if (audioDataReady) {
      // Always send the audio data (remove the threshold)
      micChar.writeValue(sampleBuffer, AUDIO_BUFFER_SIZE * sizeof(int16_t));
      Serial.print("Audio: ");
      Serial.print(AUDIO_BUFFER_SIZE);
      Serial.print(" samples sent");
      Serial.println();
      
      audioDataReady = false;
    } else {
      // Slowly fade the red LED when no audio is active
      static int fadeValue = 255;
      fadeValue = (fadeValue - 5) % 255;
      analogWrite(LED_RED, fadeValue);
    }
  }
}

void setupBLE() {
  // Initialize ArduinoBLE library
  if (!BLE.begin()) {
    Serial.println("Starting BLE failed!");
    while (1);
  }
  
  // Set advertised name
  BLE.setLocalName("NRF52840_Sensors");
  BLE.setDeviceName("NRF52840_Sensors");
  
  // Set event handlers
  BLE.setEventHandler(BLEConnected, blePeripheralConnectHandler);
  BLE.setEventHandler(BLEDisconnected, blePeripheralDisconnectHandler);
  
  // Set advertised service UUID
  BLE.setAdvertisedService(sensorService);
  
  // Add characteristics to the service
  sensorService.addCharacteristic(accelChar);
  sensorService.addCharacteristic(gyroChar);
  sensorService.addCharacteristic(tempChar);
  sensorService.addCharacteristic(micChar);
  
  // Add service
  BLE.addService(sensorService);
  
  // Start advertising
  BLE.advertise();
  advertising = true;
  digitalWrite(LED_BLUE, LOW);    // Turn on blue LED for advertising
  
  Serial.println("BLE setup complete");
  Serial.println("Bluetooth device active, waiting for connections...");
  Serial.print("Service UUID: ");
  Serial.println("6E400000-B5A3-F393-E0A9-E50E24DCCA9E");
}

// Audio data callback function - update for better signal handling
static void onAudioData(uint16_t *buf, uint32_t buf_len) {
  // Only process when we have actual data
  if (buf_len == 0) return;
  
  // Process a complete buffer at once
  uint32_t samples_to_copy = min(buf_len, AUDIO_BUFFER_SIZE);
  
  // For NRF52840, use raw values directly as the example does
  for (uint32_t i = 0; i < samples_to_copy; i++) {
    // Use values directly like the example does
    sampleBuffer[i] = buf[i];
  }
  
  // Signal that data is ready
  audioDataReady = true;
}
