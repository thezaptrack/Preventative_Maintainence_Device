# Required Libraries and Setup

## Libraries
This project requires the following libraries:

1. **ArduinoBLE** (comes with Seeed nRF52 mbed-enabled Boards package)
2. **SparkFun LSM6DS3** (install from Library Manager)
3. **Seeed_Arduino_Mic** (included in project)

## Setting up Seeed_Arduino_Mic

The Seeed_Arduino_Mic library must be properly installed to work. Follow these steps:

1. Copy the entire `20250401/libraries/Seeed_Arduino_Mic` folder to your Arduino libraries folder:
   - Windows: `Documents\Arduino\libraries\`
   - Mac: `~/Documents/Arduino/libraries/`
   - Linux: `~/Arduino/libraries/`

2. Alternatively, you can create a symbolic link:
   ```bash
   # On Mac/Linux:
   ln -s /path/to/your/project/20250401/libraries/Seeed_Arduino_Mic ~/Documents/Arduino/libraries/
   
   # On Windows (run as Administrator):
   mklink /D "C:\Users\YourUsername\Documents\Arduino\libraries\Seeed_Arduino_Mic" "C:\path\to\your\project\20250401\libraries\Seeed_Arduino_Mic"
   ```

3. After installing, restart the Arduino IDE.

## Board Setup
To properly set up your board:

1. In the Arduino IDE, go to **Tools > Board > Boards Manager**
2. Search for "Seeed nRF52" and install "Seeed nRF52 mbed-enabled Boards" version 2.9.3 or newer
3. Go to **Tools > Board > Seeed nRF52 mbed-enabled Boards** and select "XIAO nRF52840 Sense"

## Common Issue Fixes

### Linking Errors
If you receive errors like:
```
undefined reference to `MicClass::MicClass(mic_config_t*)'
undefined reference to `vtable for NRF52840_ADC_Class'
```

This indicates that the implementation files (.cpp) are not being correctly linked. Ensure that:
1. You've installed the Seeed_Arduino_Mic library as described above
2. All the .cpp files are in the correct locations in the library folder
3. You're including the library using `#include <mic.h>` (with angle brackets)

### Serial Output
The mbed version of Arduino for the XIAO nRF52840 Sense does not support `Serial.printf()`. Instead, use `Serial.print()` and `Serial.println()` with individual values.

Example:
```arduino
// Do NOT use this (won't work with mbed):
Serial.printf("Accel: %.2f, %.2f, %.2f\n", x, y, z);

// Use this instead:
Serial.print("Accel: ");
Serial.print(x, 2);
Serial.print(", ");
Serial.print(y, 2);
Serial.print(", ");
Serial.println(z, 2);
```

### BLE Implementation
This project uses the ArduinoBLE library (instead of Adafruit's Bluefruit library) which is compatible with the mbed-enabled boards. Key differences:

1. Include `<ArduinoBLE.h>` instead of `<bluefruit.h>`
2. Use `BLE.begin()` instead of `Bluefruit.begin()`
3. Use `BLE.setLocalName()` instead of `Bluefruit.setName()`
4. Use `characteristic.writeValue()` instead of `characteristic.notify()`
5. Call `BLE.poll()` in the loop

## Troubleshooting

If you encounter issues:

1. **Compilation errors about missing libraries**: Make sure you selected the correct board (XIAO nRF52840 Sense)
2. **Microphone not working**: Check if the Seeed_Arduino_Mic library is properly included in your Arduino libraries folder
3. **Cannot connect via BLE**: Verify BLE is properly initialized and advertised
4. **Sensor data not showing**: Check that you're not getting errors from the sensor initializations in the Serial Monitor 