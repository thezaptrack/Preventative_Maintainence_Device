# Seeed Arduino Mic

This library provides an interface for audio capture on Seeed Studio boards, particularly the XIAO nRF52840 Sense.

## Supported Boards

- Wio Terminal (dma_adc)
- XIAO nRF52840 (nrf52840_adc)
- XIAO MG24 (mg24_adc)

## Installation

The library should be installed in your Arduino libraries folder:

- Windows: `Documents\Arduino\libraries\`
- Mac: `~/Documents/Arduino/libraries/`
- Linux: `~/Arduino/libraries/`

## Usage

```cpp
#include <mic.h>

// Audio buffer settings
#define AUDIO_BUFFER_SIZE 256
int16_t sampleBuffer[AUDIO_BUFFER_SIZE];
volatile bool audioDataReady = false;

// Microphone configuration
mic_config_t mic_config{
  .channel_cnt = 1,
  .sampling_rate = 16000,
  .buf_size = AUDIO_BUFFER_SIZE,
  .debug_pin = 0  // No debug pin
};

// Initialize the microphone
NRF52840_ADC_Class Mic(&mic_config);

void setup() {
  // Initialize microphone
  Mic.set_callback(onAudioData);
  if (!Mic.begin()) {
    Serial.println("Microphone initialization failed!");
    while (1);
  }
  Serial.println("Microphone initialized successfully");
}

// Audio data callback function
static void onAudioData(uint16_t *buf, uint32_t buf_len) {
  // Copy the audio data to our buffer
  if (buf_len > AUDIO_BUFFER_SIZE) {
    buf_len = AUDIO_BUFFER_SIZE;
  }
  
  for (uint32_t i = 0; i < buf_len; i++) {
    sampleBuffer[i] = buf[i];
  }
  
  audioDataReady = true;
}
```

## License

Apache 2.0 - See LICENSE file for details.

## Credits

Adapted from the Arduino PDM library.
Original implementation by Dmitry Maslov (Seeed Studio).

