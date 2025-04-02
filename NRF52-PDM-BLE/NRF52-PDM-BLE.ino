/*
  This example reads audio data from the on-board PDM microphones, and prints
  out the samples to the Serial console. The Serial Plotter built into the
  Arduino IDE can be used to plot the audio data (Tools -> Serial Plotter)

  Please try with the Circuit Playground Bluefruit

  This example code is in the public domain.
*/

#include <PDM.h>
#include <bluefruit.h>
#include <nrf_soc.h>
#include <Adafruit_FlashTransport.h>

// buffer to read samples into, each sample is 16-bits
#define SAMPLES 1600
#define CONN_PARAM 6
#define DATA_NUM 244

#define BUTTON_PIN 6 // Pin number connected to the button
volatile bool sleepMode = false;

short sampleBuffer[DATA_NUM];
boolean isConnected;

boolean isCharging;
float batteryVoltage;

// number of samples read
volatile int samplesRead;
BLEService        uploadService("4fafc201-1fb5-459e-8fcc-c5c9c331914b");
BLECharacteristic dataCharacteristic("beb5483e-36e1-4688-b7f5-ea07361b26a8");
BLECharacteristic batteryLevelChar("9f83442c-7da2-49ca-94e3-b06201a58508", BLERead | BLENotify);
BLECharacteristic batteryStateChar("2BED", BLERead | BLENotify);

// Battery defines
#define BAT_HIGH_CHARGE 22  // HIGH for 50mA, LOW for 100mA
#define BAT_CHARGE_STATE 23 // LOW for charging, HIGH not charging
#define VBAT_MV_PER_LBS (0.003395996F)

void setup() {
  Serial.begin(9600);
  // Battery Setup
  pinMode(VBAT_ENABLE, OUTPUT);
  pinMode(BAT_CHARGE_STATE, INPUT);

  digitalWrite(BAT_HIGH_CHARGE, HIGH); // charge with 50mA


  batteryVoltage = getBatteryVoltage();
  isCharging = isChargingBattery();

  if (isCharging) {
    digitalWrite(LED_GREEN, LOW);
  }

  // Bluetooth setup
  Bluefruit.autoConnLed(false);
  Bluefruit.configPrphBandwidth(BANDWIDTH_MAX);
  Bluefruit.setName("Compass Dev 0000");
  Bluefruit.begin();
  Bluefruit.setName("Compass Dev 0000");

  Bluefruit.setTxPower(4);
  Bluefruit.Periph.setConnectCallback(connect_callback);
  Bluefruit.Periph.setDisconnectCallback(disconnect_callback);
  Bluefruit.Periph.setConnInterval(6, 32);
  Bluefruit.configPrphBandwidth(BANDWIDTH_MAX);
  Bluefruit.configUuid128Count(15);

  uploadService.begin();
  dataCharacteristic.setProperties(CHR_PROPS_NOTIFY);
  dataCharacteristic.setFixedLen(247);
  dataCharacteristic.begin();
  batteryLevelChar.begin();
  batteryStateChar.begin();

  batteryLevelChar.notify32(batteryVoltage);
  batteryStateChar.notify(isCharging ? "0" : "1");


  Bluefruit.Advertising.restartOnDisconnect(true);
  Bluefruit.Advertising.addName();
  Bluefruit.Advertising.setIntervalMS(20, 153);    // in unit of 0.625 ms
  Bluefruit.Advertising.setFastTimeout(30);      // number of seconds in fast mode
  Bluefruit.Advertising.start(0); 

  // configure the data receive callback
  PDM.onReceive(onPDMdata);

  PDM.setBufferSize(DATA_NUM*2);

  // optionally set the gain, defaults to 20
  // PDM.setGain(30);

  // initialize PDM with:
  // - one channel (mono mode)
  PDM.setGain(230);
  // - a 16 kHz sample rate
  if (!PDM.begin(1, 16000)) {
    // Serial.println("Failed to start PDM!");
    while (1) yield();
  }

  PDM.setGain(230);

  // On/Off Button setup - with internal pull-up resistor
  pinMode(BUTTON_PIN, INPUT_PULLDOWN);
  // Attach the interrupt to the button pin
  //attachInterrupt(digitalPinToInterrupt(BUTTON_PIN), buttonPressHandler, CHANGE);
  pinMode(5,OUTPUT);
  pinMode(5,1); //Set as 3V Pin
  sleepMode = false;
}

float getBatteryVoltage() {
  digitalWrite(VBAT_ENABLE, LOW);
  uint32_t adcCount = analogRead(PIN_VBAT);
  float adcVoltage = adcCount * VBAT_MV_PER_LBS;
  float vBat = adcVoltage * (1510.0 / 510.0);

  digitalWrite(VBAT_ENABLE, HIGH);

  return vBat;

}

void deepSleep() {
  sleepMode = true;
  Serial.println("Sleep");
  digitalWrite(LED_BLUE, HIGH);
  //digitalWrite(LED_GREEN, HIGH);
  digitalWrite(LED_RED, HIGH);
  delay(100);
  Adafruit_FlashTransport_QSPI flashTransport;
  flashTransport.begin();
  flashTransport.runCommand(0xB9);
  flashTransport.end();
  nrf_gpio_cfg_sense_input(g_ADigitalPinMap[D6], NRF_GPIO_PIN_PULLDOWN, NRF_GPIO_PIN_SENSE_HIGH);
  //NRF_POWER->SYSTEMOFF = 1;
  sd_power_system_off(); // Enter deep sleep mode
}

bool isChargingBattery() {
  return digitalRead(BAT_CHARGE_STATE) == LOW;
}
 
void bluetoothPairingState() {
  while (!isConnected && !isChargingBattery()) {
      digitalWrite(LED_BLUE, LOW);
      digitalWrite(LED_GREEN, LOW);
      delay(500);
      digitalWrite(LED_BLUE, HIGH);
      digitalWrite(LED_GREEN, HIGH);
      delay(500);
      if (sleepMode == true) {
        break;
      }
  }
}

void loop() {
  /*if (sleepMode){
    return;
  }*/
  if (digitalRead(BUTTON_PIN) == HIGH){
    delay(200);
    deepSleep();
  }
  else {
    sleepMode = false;
    //Serial.println("Chilling");
  }
  if (isConnected && samplesRead) {
    dataCharacteristic.notify((uint8_t*) sampleBuffer, DATA_NUM);
    samplesRead = 0;
  }

  if (isCharging != isChargingBattery()) {
    isCharging = isChargingBattery();
    
    if (isCharging) {
      digitalWrite(LED_RED, HIGH);
      digitalWrite(LED_BLUE, HIGH);
      digitalWrite(LED_GREEN, LOW);
      batteryStateChar.notify("1");
    } else {
      digitalWrite(LED_GREEN, HIGH);
      digitalWrite(LED_BLUE, HIGH);
      if (isConnected) {
        digitalWrite(LED_RED, LOW);
      } else {
        digitalWrite(LED_BLUE, LOW);
      }
      batteryStateChar.notify("0");
    }
  }
  else{
  digitalWrite(LED_BLUE, LOW);
  }
  if (batteryVoltage != getBatteryVoltage()) {
    batteryLevelChar.notify32(batteryVoltage);
  }
}

void onPDMdata() {
  // query the number of bytes available
  int bytesAvailable = PDM.available();

  // read into the sample buffer
  PDM.read(sampleBuffer, bytesAvailable);

  // 16-bit, 2 bytes per sample
  // samplesRead = bytesAvailable / 2;

  for (int i = 0; i < bytesAvailable / 2; i += 2) {
    sampleBuffer[i / 2] = sampleBuffer[i];
  }
  samplesRead = bytesAvailable / 4;
}

void connect_callback(uint16_t conn_handle)
{
  BLEConnection* conn = Bluefruit.Connection(conn_handle);

  digitalWrite(LED_RED, LOW);
  
  isConnected = true;

  // request PHY changed to 2MB
  // Serial.println("Request to change PHY");
  conn->requestPHY();

  // request to update data length
  // Serial.println("Request to change Data Length");
  conn->requestDataLengthUpdate();
    
  // request mtu exchange
  // Serial.println("Request to change MTU");
  conn->requestMtuExchange(DATA_NUM + 3);

  conn->requestConnectionParameter(CONN_PARAM);
  delay(1000);
  // Serial.println("turning on");
  // digitalWrite(LED_GREEN, HIGH);
  // Serial.println("turning on 2");   
  // delay(1000);                    
  
  // delay a bit for request to complete  
  // Serial.println();
  // Serial.print("PHY ----------> "); Serial.println(conn->getPHY());
  // Serial.print("Data length --> "); Serial.println(conn->getDataLength());
  // Serial.print("MTU ----------> "); Serial.println(conn->getMtu());
  // Serial.print("Interval -----> "); Serial.println(conn->getConnectionInterval());    

  // request connection interval of 7.5 ms
  //conn->requestConnectionParameter(6); // in unit of 1.25
  // uint8_t data[182];
  // for(int i = 0; i < 182; i++) {
  //   data[i] = i % 182; // Example data, replace with your actual data
  // }
  // // delay a bit for all the request to complete
  // delay(1000);

  // while (true) {
  //   dataCharacteristic.notify(data, 182);
  // }
}

/**
 * Callback invoked when a connection is dropped
 * @param conn_handle connection where this event happens
 * @param reason is a BLE_HCI_STATUS_CODE which can be found in ble_hci.h
 */
void disconnect_callback(uint16_t conn_handle, uint8_t reason)
{
  (void) conn_handle;
  (void) reason;
  isConnected = false;
  digitalWrite(LED_RED, HIGH);
  // digitalWrite(LED_GREEN, LOW);
  // Serial.println();
  // Serial.print("Disconnected, reason = 0x"); Serial.println(reason, HEX);
}
