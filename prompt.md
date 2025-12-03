Create a plan for a simple MIDI application for a ESP32-S2-DevKitM-1. When the devboard is plugged in via USB to a computer or tablet it should show up as a MIDI device and start sending the sysex message 42 once every second. If it receives a sysex message it will add one to the sysex data and send it back.
Use Arduino-ESP32's USB MIDI library and PlatformIO in VSCode.
