#!/usr/bin/env python3
"""List connected serial ports and identify Arduino / ESP32 / IoT boards."""

import json
import subprocess
import sys

try:
    import serial.tools.list_ports
except ImportError:
    print("ERROR: pyserial is not installed. Run: python -m pip install pyserial", file=sys.stderr)
    sys.exit(1)

USB_HINTS = {
    0x10C4: "Silicon Labs CP210x (ESP32/ESP8266)",
    0x1A86: "WCH CH340/CH341/CH9102 (Arduino clone / ESP32)",
    0x0403: "FTDI FT232 (Arduino / USB-UART)",
    0x2341: "Arduino Official",
    0x2A03: "Arduino.org",
    0x303A: "Espressif Native USB (ESP32-S2/S3/C3/C6)",
    0x2E8A: "Raspberry Pi Pico (RP2040/RP2350)",
    0x0483: "STMicroelectronics (STM32 / ST-Link)",
    0x16C0: "Teensy / V-USB",
    0x239A: "Adafruit",
}


def is_bluetooth(port) -> bool:
    desc = (port.description or "").lower()
    hwid = (port.hwid or "").lower()
    return "bluetooth" in desc or "bthenum" in hwid


def main() -> int:
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        print("No serial ports found.")
        return 0

    print(f"{'PORT':<8} {'TYPE':<12} {'VID:PID':<11} {'HINT / DESCRIPTION'}")
    print("-" * 78)
    usb_candidates = []
    for p in sorted(ports, key=lambda x: x.device):
        bt = is_bluetooth(p)
        vid_pid = f"{p.vid:04X}:{p.pid:04X}" if p.vid and p.pid else "----:----"
        if bt:
            kind = "BLUETOOTH"
            hint = f"[IGNORE] {p.description}"
        elif p.vid in USB_HINTS:
            kind = "MCU/USB"
            hint = f"{USB_HINTS[p.vid]} | {p.description}"
            usb_candidates.append(p.device)
        elif p.vid is not None:
            kind = "USB-SERIAL"
            hint = p.description or "Unknown USB Serial"
            usb_candidates.append(p.device)
        else:
            kind = "OTHER"
            hint = p.description or "Unknown"
        print(f"{p.device:<8} {kind:<12} {vid_pid:<11} {hint}")

    print("-" * 78)
    if usb_candidates:
        print(f"Recommended USB board port(s): {', '.join(usb_candidates)}")
    else:
        print("No USB microcontroller boards detected. Check USB cable (data-capable) and drivers.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
