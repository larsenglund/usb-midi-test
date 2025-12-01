# USB MIDI test

Test of using MIDI SysEx (System Exclusive Messages) via USB for general purpose two-way communication between a MCU and Android / iOS.

## MCU
Development board ESP32-S2-DevKitM-1 (esp32-s2-saola-1) for Espressif ESP32-S2-MINI-1.
Uses Arduino-ESP32's USB MIDI library.

### Features
- Acts as a USB MIDI device when plugged into a computer or tablet
- Sends SysEx message with data byte 42 (0xF0, 0x42, 0xF7) every second
- Receives SysEx messages, increments all data bytes by 1, and echoes back

### Building and Flashing

#### Prerequisites
- [PlatformIO](https://platformio.org/install) (or Python with pip to install it)
- USB cable for programming and MIDI communication

#### Setup
```bash
# Install PlatformIO (if not already installed)
pip install platformio

# Or use the virtual environment in the project
.venv\Scripts\Activate.ps1  # Windows PowerShell
source .venv/bin/activate    # Linux/macOS
```

#### Build and Upload
```bash
# Build the project
pio run

# Build and upload to ESP32-S2
pio run --target upload

# Monitor serial output
pio device monitor

# Build, upload, and monitor in one command
pio run --target upload && pio device monitor
```

The firmware will be uploaded to the first detected ESP32-S2 board (auto-detected port).

#### USB Connection
After flashing, the ESP32-S2 will enumerate as a USB MIDI device named "ESP32-S2-Saola-1". You may need to:
1. Disconnect and reconnect the USB cable
2. Press the RESET button on the board (or it will reset automatically after upload)
3. Check your OS device manager/system info to verify the MIDI device appears
4. The device will send "0xF0 0x42 0xF7" every second and echo back any received SysEx with incremented data bytes

## PC (Windows)

### Python MIDI Test Application

A Python script (`test_midi.py`) is provided for testing MIDI communication on Windows.

#### Features
- Automatically detects and lists all connected MIDI devices
- Connects to the first available MIDI input device
- Displays all received MIDI messages with:
  - Raw hex values (e.g., `90 3C 40`)
  - Parsed message details (type, channel, note, velocity, etc.)
  - Timestamps for each message
- Sends test Note On messages every 2 seconds to verify bidirectional communication
- Clean shutdown with Ctrl+C

#### Installation
```bash
# Install dependencies
pip install -r requirements.txt
```

#### Usage
```bash
# Run the MIDI monitor
python test_midi.py
```

The script will:
1. List all available MIDI input/output devices
2. Auto-connect to the ESP32-S2 device (e.g., "TinyUSB MIDI 0")
3. Display all incoming MIDI messages in real-time
4. Send periodic test messages and show the ESP32's responses
5. Press Ctrl+C to stop monitoring

#### Example Output
```
Raw MIDI: 90 3D 40
[23:15:42.123] Note On  | Channel:  1 | Note:  61 | Velocity:  64

Raw MIDI: 80 3D 00
[23:15:42.223] Note Off | Channel:  1 | Note:  61 | Velocity:   0
```

**Note**: SysEx message transmission through Windows MIDI drivers to USB devices has known limitations. The script uses Note On messages for testing bidirectional communication instead.

## Android
For testing on Android a simple echo app is used.

## iOS
For testing iOS the app MIDI Wrench is used: https://apps.apple.com/us/app/midi-wrench/id589243566

![alt text](image.png)