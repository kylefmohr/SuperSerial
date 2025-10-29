#!/usr/bin/env python3

import argparse
import json
import select
import sys
import termios
import tty
import time
import urllib.request

import serial
import serial.tools.list_ports

BOARDS_URL = "https://github.com/kylefmohr/SimplySerial/raw/refs/heads/master/SimplySerial/boards.json"

FALLBACK_VIDS = [
    "04D8",
    "054C",
    "1209",
    "1915",
    "1B4F",
    "2341",
    "239A",
    "2786",
    "2886",
    "2B04",
    "2E8A",
    "303A",
    "30A4",
    "3171",
    "31E2",
    "32BD",
]

def fetch_board_data(url):
    """Downloads and parses the boards.json file."""
    try:
        print("Fetching latest board definitions...")
        with urllib.request.urlopen(url, timeout=5) as response:
            if response.status == 200:
                print("Board definitions updated.")
                return json.loads(response.read().decode())
            else:
                print(f"Warning: Could not fetch board definitions (HTTP {response.status}).")
    except Exception as e:
        print(f"Warning: Could not fetch board definitions. Using fallback. Error: {e}")
    return None

def find_serial_port(board_data):
    """
    Finds the best serial port by prioritizing known boards and vendors from board_data.
    """
    ports = sorted(serial.tools.list_ports.comports(), key=lambda p: p.device)
    
    if not ports:
        return None

    # Use board_data if available
    if board_data:
        known_boards = { (b['vid'], b['pid']): f"{b['make']} {b['model']}" for b in board_data.get('boards', []) }
        known_vendors = { v['vid']: v['make'] for v in board_data.get('vendors', []) }

        exact_matches = []
        vendor_matches = []
        unmatched_usb_ports = []

        for p in ports:
            if p.vid is None or p.pid is None:
                continue

            vid = f"{p.vid:04X}"
            pid = f"{p.pid:04X}"
            
            if (vid, pid) in known_boards:
                p.product = known_boards[(vid, pid)]
                exact_matches.append(p)
            elif vid in known_vendors:
                p.product = f"{known_vendors[vid]} (VID: {vid})"
                vendor_matches.append(p)
            else:
                unmatched_usb_ports.append(p)
        
        if exact_matches:
            return exact_matches[0]
        if vendor_matches:
            return vendor_matches[0]
        if unmatched_usb_ports:
            return unmatched_usb_ports[0]

    else:
        for p in ports:
            if p.vid is None:
                continue
            vid = f"{p.vid:04X}"
            if vid in FALLBACK_VIDS:
                return p

    for p in ports:
        if p.vid is not None:
            return p
            
    # If there are truly no USB serial devices, return None
    return None


def main():
    """Main function to run the serial monitor."""
    parser = argparse.ArgumentParser(description="A Python-based serial monitor inspired by SimplySerial.")
    parser.add_argument("-b", "--baud", type=int, default=115200, help="Baud rate (default: 115200)")
    parser.add_argument("-c", "--com", type=str, help="COM port to use (e.g., /dev/tty.usbmodem14201)")
    args = parser.parse_args()

    board_data = fetch_board_data(BOARDS_URL)

    # Store old terminal settings
    old_settings = termios.tcgetattr(sys.stdin)
    
    try:
        # Set terminal to cbreak mode to read characters one by one
        tty.setcbreak(sys.stdin.fileno())

        last_port_name = None
        
        while True:
            port = None
            if args.com:
                # If a specific port is requested, try to use it
                port_info = next((p for p in serial.tools.list_ports.comports() if p.device == args.com), None)
                if not port_info:
                    sys.stdout.write(f"\rPort {args.com} not found. Waiting...")
                    sys.stdout.flush()
                    time.sleep(1)
                    continue
                port = port_info
            else:
                # Otherwise, find the best port automatically
                port_info = find_serial_port(board_data)
                if not port_info:
                    sys.stdout.write("\rNo USB serial port found. Waiting...")
                    sys.stdout.flush()
                    time.sleep(1)
                    continue
                port = port_info

            # Display a more descriptive connection message
            if port.device != last_port_name:
                #description = port.product if hasattr(port, 'product') and port.product else port.description
                description = str(port.manufacturer) + " " + str(port.description)
                print(f"\nConnecting to {description} ({port.device}) at {args.baud} baud...")
                last_port_name = port.device
                
            try:
                with serial.Serial(port.device, args.baud, timeout=0) as ser:
                    # Clear any "Waiting..." message
                    sys.stdout.write("\r" + " " * 50 + "\r")
                    print(f"Connected. Press Ctrl+x to exit.")
                    
                    while True:
                        # Check if the port is still available
                        if not any(p.device == port.device for p in serial.tools.list_ports.comports()):
                            print("\nDevice disconnected...")
                            break

                        # Use select to wait for data from serial or stdin
                        readable, _, _ = select.select([ser, sys.stdin], [], [], 0.1)
                        
                        # Handle data from serial port
                        if ser in readable:
                            data = ser.read(ser.in_waiting or 1)
                            if not data: continue
                            sys.stdout.write(data.decode('utf-8', errors='replace'))
                            sys.stdout.flush()
                        
                        # Handle user input from stdin
                        if sys.stdin in readable:
                            char = sys.stdin.read(1)
                            if char == '\x18': # ASCII for Ctrl+X
                                print("\nExiting by user request.")
                                return # Exit the main function
                            ser.write(char.encode('utf-8'))

                last_port_name = None # Reset to show "Connecting..." message on reconnect

            except serial.SerialException:
                sys.stdout.write(f"\rCould not open {port.device}. Retrying...")
                sys.stdout.flush()
                time.sleep(1)
            except Exception as e:
                print(f"\nAn unexpected error occurred: {e}")
                time.sleep(1)

    finally:
        # Always restore original terminal settings
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
        print("Terminal settings restored.")


if __name__ == "__main__":
    main()
