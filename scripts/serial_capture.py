#!/usr/bin/env python3
"""
Closed-loop serial capture utility for AI-assisted Arduino / ESP32 / IoT debugging.
Opens a serial port, optionally resets the board, sends test commands, captures
timestamped output until timeout or regex match, detects common crash patterns,
and ALWAYS releases the COM port cleanly on exit.
"""

import argparse
import os
import re
import sys
import time
from pathlib import Path

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    print("ERROR: pyserial is not installed. Run: python -m pip install pyserial", file=sys.stderr)
    sys.exit(1)

ANOMALY_PATTERNS = [
    ("ESP32_CRASH", re.compile(r"Guru Meditation Error|LoadProhibited|StoreProhibited|InstrFetchProhibited|IllegalInstruction", re.I)),
    ("BACKTRACE", re.compile(r"Backtrace:\s*0x[0-9a-fA-F]+", re.I)),
    ("BROWNOUT", re.compile(r"Brownout detector was triggered", re.I)),
    ("WATCHDOG", re.compile(r"Task watchdog got triggered|Interrupt wdt timeout|wdt reset", re.I)),
    ("STACK_OVERFLOW", re.compile(r"Stack canary watchpoint triggered|stack overflow", re.I)),
    ("PANIC_ABORT", re.compile(r"\babort\(\) was called|assert failed:|ESP_ERROR_CHECK failed", re.I)),
    ("I2C_WIFI_ERR", re.compile(r"i2c.*(timeout|nack|error)|WiFi.*(failed|disconnected)|E \(\d+\)", re.I)),
]


def detect_baud_from_pio() -> int:
    pio_ini = Path.cwd() / "platformio.ini"
    if pio_ini.is_file():
        text = pio_ini.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"^\s*monitor_speed\s*=\s*(\d+)", text, re.MULTILINE)
        if m:
            return int(m.group(1))
    return 115200


def auto_select_port() -> str:
    ports = list(serial.tools.list_ports.comports())
    candidates = []
    for p in sorted(ports, key=lambda x: x.device):
        desc = (p.description or "").lower()
        hwid = (p.hwid or "").lower()
        if "bluetooth" in desc or "bthenum" in hwid:
            continue
        if p.vid is not None:
            candidates.append(p)
    if not candidates:
        raise RuntimeError(
            "No USB serial board found. Connect the board or pass --port COMx explicitly."
        )
    return candidates[0].device


def pulse_reset(ser: serial.Serial) -> None:
    """Safely toggle DTR/RTS to reset Arduino or ESP32 without entering bootloader."""
    ser.dtr = False
    ser.rts = True
    time.sleep(0.12)
    ser.rts = False
    ser.dtr = False
    time.sleep(0.05)


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture serial output from Arduino/ESP32 safely.")
    parser.add_argument("--port", default="auto", help="COM port (e.g. COM5) or 'auto' (default)")
    parser.add_argument("--baud", type=int, default=None, help="Baud rate (defaults to platformio.ini monitor_speed or 115200)")
    parser.add_argument("--duration", type=float, default=10.0, help="Max seconds to listen (default: 10)")
    parser.add_argument("--reset", action="store_true", help="Toggle RTS/DTR to reset the board before capturing")
    parser.add_argument("--until", default=None, help="Regex pattern to stop early when matched")
    parser.add_argument("--tail-after-match", type=float, default=1.5, help="Extra seconds to capture after --until matches (default: 1.5)")
    parser.add_argument("--send", action="append", default=[], help="Command string to send over serial (can be repeated)")
    parser.add_argument("--send-delay", type=float, default=1.5, help="Seconds to wait before sending --send commands (default: 1.5)")
    parser.add_argument("--line-ending", choices=["nl", "crlf", "cr", "none"], default="nl", help="Line ending for --send (default: nl)")
    parser.add_argument("--log", default=None, help="Optional file path to save timestamped output")
    args = parser.parse_args()

    baud = args.baud or detect_baud_from_pio()
    try:
        port = auto_select_port() if args.port.lower() == "auto" else args.port
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    until_re = re.compile(args.until) if args.until else None
    ending_map = {"nl": "\n", "crlf": "\r\n", "cr": "\r", "none": ""}
    eol = ending_map[args.line_ending]

    print(f"[CAPTURE] Opening {port} @ {baud} baud (max {args.duration:.1f}s)...")
    ser = None
    log_fh = None
    lines = []
    anomalies = []
    matched_until = False
    stop_at = None

    try:
        if args.log:
            Path(args.log).parent.mkdir(parents=True, exist_ok=True)
            log_fh = open(args.log, "w", encoding="utf-8", errors="replace")

        ser = serial.Serial()
        ser.port = port
        ser.baudrate = baud
        ser.timeout = 0.1
        ser.dtr = False
        ser.rts = False
        ser.open()

        if args.reset:
            print("[CAPTURE] Pulsing reset (RTS/DTR)...")
            pulse_reset(ser)

        start = time.monotonic()
        end_time = start + args.duration
        sent_cmds = False
        buf = bytearray()

        while True:
            now = time.monotonic()
            if now >= end_time:
                break
            if stop_at is not None and now >= stop_at:
                break

            if args.send and not sent_cmds and (now - start) >= args.send_delay:
                for cmd in args.send:
                    payload = (cmd + eol).encode("utf-8")
                    ser.write(payload)
                    ser.flush()
                    ts = f"{time.monotonic() - start:6.2f}s"
                    out = f"[{ts}] >>> TX: {cmd}"
                    print(out)
                    if log_fh:
                        log_fh.write(out + "\n")
                    time.sleep(0.2)
                sent_cmds = True

            chunk = ser.read(ser.in_waiting or 1)
            if not chunk:
                continue

            buf.extend(chunk)
            while b"\n" in buf:
                raw_line, _, rest = buf.partition(b"\n")
                buf = bytearray(rest)
                text = raw_line.decode("utf-8", errors="replace").rstrip("\r")
                ts = f"{time.monotonic() - start:6.2f}s"
                formatted = f"[{ts}] {text}"
                print(formatted)
                if log_fh:
                    log_fh.write(formatted + "\n")
                lines.append(text)

                for tag, pat in ANOMALY_PATTERNS:
                    if pat.search(text):
                        anomalies.append((tag, text))

                if until_re and not matched_until and until_re.search(text):
                    matched_until = True
                    stop_at = time.monotonic() + args.tail_after_match

        # Flush any trailing partial line
        if buf:
            text = buf.decode("utf-8", errors="replace").rstrip("\r")
            ts = f"{time.monotonic() - start:6.2f}s"
            formatted = f"[{ts}] {text}"
            print(formatted)
            if log_fh:
                log_fh.write(formatted + "\n")
            lines.append(text)
            for tag, pat in ANOMALY_PATTERNS:
                if pat.search(text):
                    anomalies.append((tag, text))

    except serial.SerialException as exc:
        print(f"ERROR: Could not access {port}: {exc}", file=sys.stderr)
        return 3
    except KeyboardInterrupt:
        print("\n[CAPTURE] Interrupted by user.")
    finally:
        if ser is not None and ser.is_open:
            try:
                ser.close()
            except Exception:
                pass
        if log_fh is not None:
            log_fh.close()

    elapsed = time.monotonic() - start if "start" in locals() else 0.0
    print("-" * 60)
    print(f"[SUMMARY] Port={port} | Baud={baud} | Elapsed={elapsed:.2f}s | Lines={len(lines)} | Port released.")
    if matched_until:
        print(f"[SUMMARY] Matched --until pattern: {args.until}")
    if anomalies:
        print(f"[SUMMARY] Detected {len(anomalies)} potential fault(s):")
        seen = set()
        for tag, msg in anomalies:
            key = (tag, msg)
            if key not in seen:
                seen.add(key)
                print(f"  - [{tag}] {msg}")
    else:
        print("[SUMMARY] No crash/fault patterns detected.")
    if args.log:
        print(f"[SUMMARY] Saved log to: {os.path.abspath(args.log)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
