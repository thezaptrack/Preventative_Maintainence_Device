# Hardware Wiring Guide

## Components

1. Seeed XIAO nRF52840 Sense Board (includes built-in LSM6DS3 IMU)
2. Analog Microphone (compatible with NRF52840 ADC)

## Wiring Connections

### Built-in LSM6DS3 IMU 

The XIAO nRF52840 Sense board already has an LSM6DS3 IMU built-in with proper connections, so no external wiring is needed for the IMU.

### Analog Microphone to XIAO nRF52840

For the analog microphone connection, we're using the Seeed Arduino Mic library which is designed to work with the NRF52840's ADC.

| Microphone Pin | XIAO nRF52840 Pin | Description     |
|----------------|-----------------|-----------------|
| VCC            | 3.3V            | Power Supply    |
| GND            | GND             | Ground          |
| OUT            | A0/D0           | Audio Data Input |

Note: The microphone connection should use the A0/D0 pin on the XIAO nRF52840 Sense board, as this is the designated pin for PDM microphone input.

## Power Considerations

- The system can be powered via USB or with a LiPo battery connected to the XIAO nRF52840 board
- Ensure stable power supply for reliable ADC readings from the microphone
- Consider adding a capacitor (10-100μF) between VCC and GND near the microphone to reduce power supply noise

## Mounting Recommendations

For effective vibration and sound monitoring:

1. **Vibration Sensing (IMU):**
   - Mount the XIAO nRF52840 Sense board directly onto the machine surface being monitored
   - Use a rigid mounting method to ensure good vibration transfer
   - Orient the board axes consistently with the machine's primary movement directions

2. **Sound Sensing (Microphone):**
   - Position microphone within 10-20cm of the sound source
   - Avoid placing in direct airflow paths
   - Consider using acoustic foam to reduce ambient noise

3. **Temperature Sensing (IMU):**
   - The LSM6DS3 provides temperature data
   - Position the board near heat-generating components for most relevant readings

## Enclosure

- Use a dust and moisture-resistant enclosure (IP54 or better) for industrial environments
- Include ventilation if operating in high-temperature environments
- Secure all wiring with strain relief to prevent disconnection during vibration
- Consider magnetic mounts for easy installation and repositioning 