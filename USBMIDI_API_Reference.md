# Arduino ESP32 USBMIDI Class API Reference

Based on analysis of the Arduino ESP32 framework's USBMIDI implementation (framework-arduinoespressif32).

## Class Overview

The `USBMIDI` class provides USB MIDI 1.0 functionality for ESP32-S2, ESP32-S3, and other ESP32 chips with native USB support.

**Header File**: `USBMIDI.h` (included via `#include "USBMIDI.h"`)

## Initialization

### Constructor
```cpp
USBMIDI();  // Uses default name "TinyUSB MIDI" or SET_USB_MIDI_DEVICE_NAME() macro
USBMIDI(const char *name);  // Set custom device name
```

### Initialization Methods
```cpp
void begin(void);  // Initialize MIDI device
void end(void);    // Shutdown MIDI device
```

### Example
```cpp
#include "USB.h"
#include "USBMIDI.h"

USBMIDI MIDI;

void setup() {
    MIDI.begin();
    USB.begin();
}
```

## Reading MIDI Messages

### Packet Structure
```cpp
typedef struct {
    uint8_t header;   // Contains Cable Number (CN) and Code Index Number (CIN)
    uint8_t byte1;    // First MIDI byte (usually status byte)
    uint8_t byte2;    // Second MIDI byte (data byte 1)
    uint8_t byte3;    // Third MIDI byte (data byte 2)
} midiEventPacket_t;
```

### Reading Methods

#### Read USB MIDI Packet (Recommended for SysEx)
```cpp
bool readPacket(midiEventPacket_t *packet);
```
Returns `true` if a packet was read, `false` if no data available.

**Example:**
```cpp
midiEventPacket_t midi_packet_in = {0, 0, 0, 0};

if (MIDI.readPacket(&midi_packet_in)) {
    uint8_t cable_num = MIDI_EP_HEADER_CN_GET(midi_packet_in.header);
    midi_code_index_number_t code_index = MIDI_EP_HEADER_CIN_GET(midi_packet_in.header);
    
    // Process packet based on code_index
}
```

### Helper Macros
```cpp
#define MIDI_EP_HEADER_CN_GET(x)   (x >> 4)                           // Extract Cable Number
#define MIDI_EP_HEADER_CIN_GET(x)  ((midi_code_index_number_t)((x) & 0xF))  // Extract Code Index Number
```

## Code Index Numbers (CIN)

Used in the packet header to identify message type:

```cpp
typedef enum {
    MIDI_CIN_MISC              = 0,   // Miscellaneous event
    MIDI_CIN_CABLE_EVENT       = 1,   // Cable event
    MIDI_CIN_SYSCOM_2BYTE      = 2,   // 2-byte system common (MTC, SongSelect)
    MIDI_CIN_SYSCOM_3BYTE      = 3,   // 3-byte system common (SPP)
    MIDI_CIN_SYSEX_START       = 4,   // SysEx starts or continues
    MIDI_CIN_SYSEX_END_1BYTE   = 5,   // SysEx ends with 1 data byte
    MIDI_CIN_SYSEX_END_2BYTE   = 6,   // SysEx ends with 2 data bytes
    MIDI_CIN_SYSEX_END_3BYTE   = 7,   // SysEx ends with 3 data bytes
    MIDI_CIN_NOTE_OFF          = 8,
    MIDI_CIN_NOTE_ON           = 9,
    MIDI_CIN_POLY_KEYPRESS     = 10,
    MIDI_CIN_CONTROL_CHANGE    = 11,
    MIDI_CIN_PROGRAM_CHANGE    = 12,
    MIDI_CIN_CHANNEL_PRESSURE  = 13,
    MIDI_CIN_PITCH_BEND_CHANGE = 14,
    MIDI_CIN_1BYTE_DATA        = 15
} midi_code_index_number_t;
```

## SysEx Message Handling

### Receiving SysEx Messages

**Important**: SysEx messages are split across multiple packets. You must:
1. Detect `MIDI_CIN_SYSEX_START` (CIN = 4) to begin receiving
2. Continue reading packets with CIN = 4 (continuation)
3. Detect end packet: `MIDI_CIN_SYSEX_END_1BYTE`, `MIDI_CIN_SYSEX_END_2BYTE`, or `MIDI_CIN_SYSEX_END_3BYTE`

**Example:**
```cpp
void loop() {
    midiEventPacket_t packet;
    
    if (MIDI.readPacket(&packet)) {
        midi_code_index_number_t cin = MIDI_EP_HEADER_CIN_GET(packet.header);
        
        switch (cin) {
            case MIDI_CIN_SYSEX_START:
                // byte1 = 0xF0 (SYSEX_START)
                // byte2, byte3 = first data bytes
                // Start collecting SysEx data
                break;
                
            case MIDI_CIN_SYSEX_END_1BYTE:
                // byte1 = last data byte
                // byte2, byte3 = unused
                // SysEx complete
                break;
                
            case MIDI_CIN_SYSEX_END_2BYTE:
                // byte1, byte2 = last data bytes
                // byte3 = unused
                // SysEx complete
                break;
                
            case MIDI_CIN_SYSEX_END_3BYTE:
                // byte1, byte2, byte3 = last data bytes
                // SysEx complete (byte3 = 0xF7 SYSEX_END)
                break;
        }
    }
}
```

### Sending SysEx Messages

The `USBMIDI` class does **not** provide a high-level SysEx send method. You must:
1. Manually construct `midiEventPacket_t` structures
2. Use `writePacket()` to send each packet

**Method:**
```cpp
bool writePacket(midiEventPacket_t *packet);
```
Returns `true` if packet was sent successfully.

**SysEx Packet Construction Rules:**
- **Start packet**: `header` = CIN 4 (0x04), `byte1` = 0xF0, `byte2` and `byte3` = first 2 data bytes
- **Continuation packets**: `header` = CIN 4 (0x04), `byte1`, `byte2`, `byte3` = 3 data bytes each
- **End packet**: Use CIN 5, 6, or 7 depending on remaining bytes:
  - CIN 5: 1 byte remaining (typically 0xF7)
  - CIN 6: 2 bytes remaining
  - CIN 7: 3 bytes remaining (last byte typically 0xF7)

**Example - Sending SysEx:**
```cpp
void sendSysEx(uint8_t *data, size_t length) {
    if (length < 2) return;  // Invalid: need at least F0 and F7
    
    size_t pos = 0;
    
    // Start packet: F0 + first 2 data bytes
    midiEventPacket_t packet;
    packet.header = 0x04;  // CIN = 4 (SYSEX_START)
    packet.byte1 = 0xF0;   // SysEx start
    packet.byte2 = (pos < length - 1) ? data[pos++] : 0;
    packet.byte3 = (pos < length - 1) ? data[pos++] : 0;
    MIDI.writePacket(&packet);
    
    // Continuation packets (3 bytes each)
    while (pos + 3 <= length - 1) {  // -1 to reserve space for F7
        packet.header = 0x04;  // CIN = 4 (continuation)
        packet.byte1 = data[pos++];
        packet.byte2 = data[pos++];
        packet.byte3 = data[pos++];
        MIDI.writePacket(&packet);
    }
    
    // End packet
    size_t remaining = length - 1 - pos;  // Remaining bytes before F7
    if (remaining == 0) {
        packet.header = 0x05;  // CIN = 5 (1 byte)
        packet.byte1 = 0xF7;
        packet.byte2 = 0;
        packet.byte3 = 0;
    } else if (remaining == 1) {
        packet.header = 0x06;  // CIN = 6 (2 bytes)
        packet.byte1 = data[pos++];
        packet.byte2 = 0xF7;
        packet.byte3 = 0;
    } else {  // remaining == 2
        packet.header = 0x07;  // CIN = 7 (3 bytes)
        packet.byte1 = data[pos++];
        packet.byte2 = data[pos++];
        packet.byte3 = 0xF7;
    }
    MIDI.writePacket(&packet);
}
```

## High-Level MIDI Methods

These convenience methods handle standard MIDI messages:

```cpp
// Note messages
void noteOn(uint8_t note, uint8_t velocity = 0, uint8_t channel = 1);
void noteOff(uint8_t note, uint8_t velocity = 0, uint8_t channel = 1);

// Program/Control changes
void programChange(uint8_t program, uint8_t channel = 1);
void controlChange(uint8_t controller, uint8_t value = 0, uint8_t channel = 1);

// Pressure (aftertouch)
void polyPressure(uint8_t note, uint8_t pressure, uint8_t channel = 1);
void channelPressure(uint8_t pressure, uint8_t channel = 1);

// Pitch bend (multiple overloads)
void pitchBend(int16_t value, uint8_t channel = 1);      // Range: -8192 to 8191
void pitchBend(uint16_t value, uint8_t channel = 1);     // Range: 0 to 16383
void pitchBend(double value, uint8_t channel = 1);       // Range: -1.0 to 1.0
```

## Serial MIDI Interface

For Serial MIDI to USB MIDI bridging:

```cpp
size_t write(uint8_t c);  // Write a single MIDI byte to USB
```

**Example - MIDI Bridge:**
```cpp
void loop() {
    // Serial MIDI to USB MIDI
    if (Serial1.available()) {
        byte data = Serial1.read();
        MIDI.write(data);
    }
    
    // USB MIDI to Serial MIDI
    midiEventPacket_t packet;
    if (MIDI.readPacket(&packet)) {
        // Convert packet to serial bytes and send to Serial1
    }
}
```

## MIDI Status Bytes (Constants)

Useful for parsing and constructing MIDI messages:

```cpp
// System Exclusive
#define MIDI_STATUS_SYSEX_START  0xF0
#define MIDI_STATUS_SYSEX_END    0xF7

// System Common
#define MIDI_STATUS_SYSCOM_TIME_CODE_QUARTER_FRAME  0xF1
#define MIDI_STATUS_SYSCOM_SONG_POSITION_POINTER    0xF2
#define MIDI_STATUS_SYSCOM_SONG_SELECT              0xF3
#define MIDI_STATUS_SYSCOM_TUNE_REQUEST             0xF6

// System Real-Time
#define MIDI_STATUS_SYSREAL_TIMING_CLOCK     0xF8
#define MIDI_STATUS_SYSREAL_START            0xFA
#define MIDI_STATUS_SYSREAL_CONTINUE         0xFB
#define MIDI_STATUS_SYSREAL_STOP             0xFC
#define MIDI_STATUS_SYSREAL_ACTIVE_SENSING   0xFE
#define MIDI_STATUS_SYSREAL_SYSTEM_RESET     0xFF
```

## Key Points for SysEx

1. **No callback system**: The USBMIDI class uses polling, not callbacks. You must call `readPacket()` in your `loop()`.

2. **Packet-based**: All USB MIDI is packet-based (4 bytes per packet). You must handle multi-packet messages.

3. **Manual packet construction**: For sending SysEx, you must build packets manually using `writePacket()`.

4. **CIN values 4-7 are SysEx-related**: Track CIN to detect SysEx start/continuation/end.

5. **Buffer management**: You're responsible for buffering SysEx data across multiple packets.

## Configuration

Ensure your `platformio.ini` has:
```ini
build_flags = 
    -DCONFIG_TINYUSB_MIDI_ENABLED=1
    -DARDUINO_USB_MODE=1
```

## References

- USB MIDI 1.0 Specification: https://www.midi.org/specifications-old/item/usb-midi-1-0-specification
- Example files in framework: `libraries/USB/examples/MIDI/`
