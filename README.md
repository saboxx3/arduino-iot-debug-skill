# arduino-iot-debug-skill

Closed-loop firmware development, compilation, flashing, live serial monitoring, and hardware debugging skill for AI coding agents (**Antigravity**, **Claude Code**, **Cursor**, etc.) powered by **PlatformIO Core** and **Python (`pyserial`)**.

Supports **Arduino (Uno/Nano/Mega)**, **ESP32 / S3 / C3**, **ESP8266**, **STM32**, **RP2040**, and 1,000+ PlatformIO boards.

## Features

* **Closed-Loop Debug Workflow (`SKILL.md`)**: Teaches AI agents to write firmware → compile (`pio run`) → flash (`pio run -t upload`) → capture live serial output → diagnose crashes/faults → fix and re-verify.
* **Smart Board Detection (`scripts/list_boards.py`)**: Identifies USB-UART & native USB microcontrollers (CP210x, CH340, FTDI, Espressif USB, Arduino, Pico, ST-Link) while automatically ignoring virtual Bluetooth COM ports.
* **Safe Serial Capture (`scripts/serial_capture.py`)**: Bounded-duration (`--duration`) or regex-triggered (`--until`) serial listener with hardware reset (`--reset`), command injection (`--send`), automatic crash/fault detection (`Guru Meditation`, `Backtrace`, `Brownout`, `Watchdog`, `Stack overflow`), and guaranteed COM port cleanup on exit.
* **ESP32/ESP8266 Backtrace Decoder (`scripts/decode_backtrace.py`)**: Automatically resolves `Backtrace: 0x4...` addresses to exact `file:line` locations using PlatformIO's `addr2line` and `.pio/build/<env>/firmware.elf`.
* **Hardware Safety & Templates (`references/`)**: ESP32/Arduino pinout safety rules (strapping, flash, ADC2+Wi-Fi, 3.3V/5V) and ready-to-use `platformio.ini` templates.

## Requirements

* Python 3.10+
* PlatformIO Core & `pyserial`:
  ```bash
  python -m pip install -U platformio pyserial
  ```

## Installation

### Antigravity (Global Skill)
Clone this repository into your global Antigravity skills folder:
```bash
git clone https://github.com/saboxx3/arduino-iot-debug-skill.git ~/.gemini/config/skills/arduino-iot-debug
```

On Windows PowerShell:
```powershell
git clone https://github.com/saboxx3/arduino-iot-debug-skill.git "$HOME\.gemini\config\skills\arduino-iot-debug"
```

### Other Agents (Claude Code / Cursor)
Copy or clone this directory into your agent's `skills/arduino-iot-debug` folder (e.g. `.claude/skills/arduino-iot-debug` or `.agents/skills/arduino-iot-debug`).

## Usage Examples

```powershell
# 1. Detect connected USB boards
python scripts/list_boards.py

# 2. Capture 10s of boot logs after reset
python scripts/serial_capture.py --port auto --duration 10 --reset --log serial.log

# 3. Send a test command and wait for a response or crash
python scripts/serial_capture.py --port auto --send "status" --until "OK|Guru Meditation" --duration 12

# 4. Decode an ESP32 crash backtrace from captured logs
python scripts/decode_backtrace.py --log serial.log
```

## License

MIT
