#!/usr/bin/env python3
"""
USB MIDI Device Monitor for Windows
Tests ESP32-S2 USB MIDI device implementation
"""

import rtmidi2
import time
import sys
from datetime import datetime


def list_midi_devices():
    """List all available MIDI input and output devices"""
    print("\n" + "=" * 60)
    print("Available MIDI Devices")
    print("=" * 60)
    
    input_ports = rtmidi2.get_in_ports()
    output_ports = rtmidi2.get_out_ports()
    
    print(f"\nInput Devices ({len(input_ports)}):")
    if input_ports:
        for i, port in enumerate(input_ports, 1):
            print(f"  {i}. {port}")
    else:
        print("  (none)")
    
    print(f"\nOutput Devices ({len(output_ports)}):")
    if output_ports:
        for i, port in enumerate(output_ports, 1):
            print(f"  {i}. {port}")
    else:
        print("  (none)")
    
    print("=" * 60 + "\n")
    
    return input_ports, output_ports


def format_message(msg, timestamp):
    """Format MIDI message for display"""
    if len(msg) == 0:
        return None
    
    status = msg[0]
    
    # Note Off (0x80-0x8F)
    if 0x80 <= status <= 0x8F:
        channel = (status & 0x0F) + 1
        note = msg[1] if len(msg) > 1 else 0
        velocity = msg[2] if len(msg) > 2 else 0
        return f"[{timestamp}] Note Off | Channel: {channel:2d} | Note: {note:3d} | Velocity: {velocity:3d}"
    
    # Note On (0x90-0x9F)
    elif 0x90 <= status <= 0x9F:
        channel = (status & 0x0F) + 1
        note = msg[1] if len(msg) > 1 else 0
        velocity = msg[2] if len(msg) > 2 else 0
        return f"[{timestamp}] Note On  | Channel: {channel:2d} | Note: {note:3d} | Velocity: {velocity:3d}"
    
    # Control Change (0xB0-0xBF)
    elif 0xB0 <= status <= 0xBF:
        channel = (status & 0x0F) + 1
        controller = msg[1] if len(msg) > 1 else 0
        value = msg[2] if len(msg) > 2 else 0
        return f"[{timestamp}] CC       | Channel: {channel:2d} | Controller: {controller:3d} | Value: {value:3d}"
    
    # Program Change (0xC0-0xCF)
    elif 0xC0 <= status <= 0xCF:
        channel = (status & 0x0F) + 1
        program = msg[1] if len(msg) > 1 else 0
        return f"[{timestamp}] Program  | Channel: {channel:2d} | Program: {program:3d}"
    
    # SysEx (0xF0)
    elif status == 0xF0:
        hex_data = ' '.join(f'{b:02X}' for b in msg)
        return f"[{timestamp}] SysEx    | Data ({len(msg)} bytes): {hex_data}"
    
    # Other message types
    else:
        hex_data = ' '.join(f'{b:02X}' for b in msg)
        return f"[{timestamp}] Other    | Raw ({len(msg)} bytes): {hex_data}"


def monitor_midi(port_name):
    """Connect to MIDI device and monitor incoming messages"""
    print(f"\nConnecting to: {port_name}")
    
    try:
        # Open MIDI input port
        midiin = rtmidi2.MidiIn()
        
        # Find the port index for input
        in_ports = rtmidi2.get_in_ports()
        if port_name not in in_ports:
            print(f"\n✗ Error: Input port '{port_name}' not found")
            return False
        
        in_port_index = in_ports.index(port_name)
        midiin.open_port(in_port_index)
        
        # Open MIDI output port (look for matching output device)
        midiout = None
        out_ports = rtmidi2.get_out_ports()
        # Try to find a matching output port (e.g., "TinyUSB MIDI 1" for "TinyUSB MIDI 0")
        out_port_name = None
        for out_port in out_ports:
            if "TinyUSB" in out_port or "ESP32" in out_port:
                out_port_name = out_port
                break
        
        if out_port_name:
            midiout = rtmidi2.MidiOut()
            out_port_index = out_ports.index(out_port_name)
            midiout.open_port(out_port_index)
            print(f"✓ Output connected to: {out_port_name}")
        else:
            print("⚠ No matching output port found - send functionality disabled")
        
        print(f"✓ Input connected successfully!")
        print("\nMonitoring MIDI messages (Press Ctrl+C to stop)...\n")
        print("-" * 60)
        
        # Track time for periodic SysEx sending
        last_send_time = time.time()
        send_interval = 2.0  # seconds
        
        # Continuously check for messages
        while True:
            # Check if it's time to send test message
            current_time = time.time()
            if midiout and (current_time - last_send_time >= send_interval):
                try:
                    # Send a Note On message (Middle C, velocity 64, channel 1)
                    # Note: SysEx through Windows MIDI to USB devices is problematic
                    midiout.send_noteon(0, 60, 64)  # channel 0 (displays as 1), note 60, velocity 64
                    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    print(f"[{timestamp}] >>> SENT Note On: Channel 1, Note 60, Velocity 64")
                    print()
                except Exception as e:
                    print(f"⚠ Failed to send MIDI: {e}")
                    print()
                last_send_time = current_time
            
            msg_tuple = midiin.get_message()
            if msg_tuple:
                # rtmidi2 returns a tuple: (message_list, timestamp)
                msg_bytes = msg_tuple[0] if isinstance(msg_tuple, tuple) else msg_tuple
                
                # Print raw hex values
                if isinstance(msg_bytes, (list, tuple)):
                    hex_values = ' '.join(f'{b:02X}' for b in msg_bytes)
                    print(f"Raw MIDI: {hex_values}")
                else:
                    print(f"Raw MIDI: {msg_bytes:02X}")
                
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                formatted = format_message(msg_bytes, timestamp)
                if formatted:
                    print(formatted)
                print()  # Blank line between messages
            else:
                time.sleep(0.001)  # Small delay to prevent CPU spinning
                
    except KeyboardInterrupt:
        print("\n" + "-" * 60)
        print("\n✓ Monitoring stopped by user")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        if 'midiin' in locals():
            midiin.close_port()
        if 'midiout' in locals() and midiout:
            midiout.close_port()
    
    return True


def main():
    """Main entry point"""
    print("\n" + "=" * 60)
    print("USB MIDI Device Monitor")
    print("=" * 60)
    
    # List all available devices
    input_ports, output_ports = list_midi_devices()
    
    if not input_ports:
        print("✗ No MIDI input devices found!")
        print("\nPlease ensure:")
        print("  1. Your USB MIDI device is connected")
        print("  2. Device drivers are installed")
        print("  3. Device is recognized by Windows")
        return 1
    
    # Auto-select first device or let user choose
    if len(input_ports) == 1:
        selected_port = input_ports[0]
        print(f"Auto-selecting only available device: {selected_port}")
    else:
        print(f"Multiple devices found. Auto-selecting first: {input_ports[0]}")
        print("(To select a different device, modify the script)")
        selected_port = input_ports[0]
    
    # Start monitoring
    monitor_midi(selected_port)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
