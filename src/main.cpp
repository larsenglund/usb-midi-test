#include <Arduino.h>
#include <USB.h>
#include <USBMIDI.h>

USBMIDI MIDI;

// Buffer for incoming SysEx messages
uint8_t sysexBuffer[64];
uint8_t sysexPos = 0;
bool receivingSysex = false;

// Timing for periodic transmission
unsigned long lastSendTime = 0;
const unsigned long sendInterval = 1000; // 1 second

// Send a SysEx message
void sendSysEx(uint8_t *data, size_t len) {
  midiEventPacket_t packet;
  size_t pos = 0;
  
  while (pos < len) {
    size_t remaining = len - pos;
    
    if (pos == 0 && remaining >= 3) {
      // First packet with 3+ bytes: CIN = 4 (SysEx start or continue)
      packet.header = 0x04;
      packet.byte1 = data[pos++];
      packet.byte2 = data[pos++];
      packet.byte3 = data[pos++];
    } else if (remaining >= 3) {
      // Continuation packet with 3+ bytes
      packet.header = 0x04;
      packet.byte1 = data[pos++];
      packet.byte2 = data[pos++];
      packet.byte3 = data[pos++];
    } else if (remaining == 1) {
      // SysEx ends with 1 byte: CIN = 5
      packet.header = 0x05;
      packet.byte1 = data[pos++];
      packet.byte2 = 0;
      packet.byte3 = 0;
    } else if (remaining == 2) {
      // SysEx ends with 2 bytes: CIN = 6
      packet.header = 0x06;
      packet.byte1 = data[pos++];
      packet.byte2 = data[pos++];
      packet.byte3 = 0;
    }
    
    MIDI.writePacket(&packet);
  }
}

// Process complete SysEx message
void processSysEx() {
  Serial.print("Received SysEx message (");
  Serial.print(sysexPos);
  Serial.println(" bytes):");
  
  // Print received message
  for (size_t i = 0; i < sysexPos; i++) {
    Serial.printf("0x%02X ", sysexBuffer[i]);
  }
  Serial.println();
  
  // Process: increment all data bytes (skip 0xF0 start and 0xF7 end)
  for (size_t i = 1; i < sysexPos - 1; i++) {
    sysexBuffer[i] = (sysexBuffer[i] + 1) & 0x7F; // Increment and keep in MIDI range (0-127)
  }
  
  // Echo back the modified message
  Serial.println("Echoing modified SysEx:");
  for (size_t i = 0; i < sysexPos; i++) {
    Serial.printf("0x%02X ", sysexBuffer[i]);
  }
  Serial.println();
  
  sendSysEx(sysexBuffer, sysexPos);
  
  // Reset for next message
  sysexPos = 0;
  receivingSysex = false;
}

void setup() {
  Serial.begin(115200);
  delay(2000); // Wait for serial to be ready
  
  Serial.println("\n\n=================================");
  Serial.println("USB MIDI Device Starting...");
  Serial.println("=================================");
  
  // Initialize USB MIDI
  Serial.println("Initializing MIDI...");
  MIDI.begin();
  
  Serial.println("Initializing USB...");
  USB.begin();
  
  Serial.println("USB initialization complete");
  Serial.println("Waiting for USB connection...");
  
  // Don't block - let USB enumerate in background
  delay(1000);
  
  Serial.println("Ready! Starting main loop...");
}

void loop() {
  // Handle incoming MIDI messages
  midiEventPacket_t packet;
  while (MIDI.readPacket(&packet)) {
    uint8_t cin = packet.header & 0x0F;
    
    // Check for Note On (CIN 0x09)
    if (cin == 0x09) {
      uint8_t channel = packet.byte1 & 0x0F;
      uint8_t note = packet.byte2;
      uint8_t velocity = packet.byte3;
      
      Serial.printf("Received Note On: note=%d, velocity=%d, channel=%d\n", note, velocity, channel);
      
      // Send back one note higher
      uint8_t higherNote = (note < 127) ? note + 1 : 127;
      MIDI.noteOn(higherNote, velocity, channel + 1);
      Serial.printf("Sent Note On: note=%d, velocity=%d, channel=%d\n", higherNote, velocity, channel + 1);
      
      // Send Note Off after 100ms
      delay(100);
      MIDI.noteOff(higherNote, 0, channel + 1);
      Serial.printf("Sent Note Off: note=%d\n", higherNote);
    }
    // Check for Note Off (CIN 0x08)
    else if (cin == 0x08) {
      uint8_t channel = packet.byte1 & 0x0F;
      uint8_t note = packet.byte2;
      
      Serial.printf("Received Note Off: note=%d, channel=%d\n", note, channel);
    }
    // Check for SysEx packets
    // CIN 0x04 = SysEx start or continue
    // CIN 0x05 = SysEx ends with 1 byte
    // CIN 0x06 = SysEx ends with 2 bytes
    // CIN 0x07 = SysEx ends with 3 bytes
    else if (cin == 0x04) {
      // SysEx start or continue - 3 bytes
      if (sysexPos < sizeof(sysexBuffer)) sysexBuffer[sysexPos++] = packet.byte1;
      if (sysexPos < sizeof(sysexBuffer)) sysexBuffer[sysexPos++] = packet.byte2;
      if (sysexPos < sizeof(sysexBuffer)) sysexBuffer[sysexPos++] = packet.byte3;
      receivingSysex = true;
    } else if (cin == 0x05) {
      // SysEx ends with 1 byte
      if (sysexPos < sizeof(sysexBuffer)) sysexBuffer[sysexPos++] = packet.byte1;
      if (receivingSysex) processSysEx();
    } else if (cin == 0x06) {
      // SysEx ends with 2 bytes
      if (sysexPos < sizeof(sysexBuffer)) sysexBuffer[sysexPos++] = packet.byte1;
      if (sysexPos < sizeof(sysexBuffer)) sysexBuffer[sysexPos++] = packet.byte2;
      if (receivingSysex) processSysEx();
    } else if (cin == 0x07) {
      // SysEx ends with 3 bytes
      if (sysexPos < sizeof(sysexBuffer)) sysexBuffer[sysexPos++] = packet.byte1;
      if (sysexPos < sizeof(sysexBuffer)) sysexBuffer[sysexPos++] = packet.byte2;
      if (sysexPos < sizeof(sysexBuffer)) sysexBuffer[sysexPos++] = packet.byte3;
      if (receivingSysex) processSysEx();
    }
  }
  
  // Send periodic SysEx message with data byte 42 and MIDI note
  unsigned long currentTime = millis();
  if (currentTime - lastSendTime >= sendInterval) {
    lastSendTime = currentTime;
    
    // Send SysEx message
    uint8_t sysexMsg[] = {0xF0, 0x42, 0xF7}; // SysEx start, data 42, SysEx end
    sendSysEx(sysexMsg, sizeof(sysexMsg));
    Serial.println("Sent SysEx: 0xF0 0x42 0xF7");
    
    // Send MIDI Note On (Middle C, velocity 100 on channel 1)
    MIDI.noteOn(60, 100, 1);
    Serial.println("Sent Note On: C4 (60)");
    
    // Wait 100ms then send Note Off
    delay(100);
    MIDI.noteOff(60, 0, 1);
    Serial.println("Sent Note Off: C4 (60)");
  }
}

