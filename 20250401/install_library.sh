#!/bin/bash

# Script to install the Seeed_Arduino_Mic library

ARDUINO_LIB_PATH="$HOME/Documents/Arduino/libraries"

# Create Arduino libraries directory if it doesn't exist
mkdir -p "$ARDUINO_LIB_PATH"

# Check if Seeed_Arduino_Mic already exists and remove it
if [ -d "$ARDUINO_LIB_PATH/Seeed_Arduino_Mic" ]; then
  echo "Removing existing Seeed_Arduino_Mic library..."
  rm -rf "$ARDUINO_LIB_PATH/Seeed_Arduino_Mic"
fi

# Copy the library
echo "Copying Seeed_Arduino_Mic library to Arduino libraries folder..."
cp -r "libraries/Seeed_Arduino_Mic" "$ARDUINO_LIB_PATH/"

# Set proper permissions
chmod -R 755 "$ARDUINO_LIB_PATH/Seeed_Arduino_Mic"

echo "Library installed successfully to $ARDUINO_LIB_PATH/Seeed_Arduino_Mic"
echo "Please restart the Arduino IDE if it's currently running." 