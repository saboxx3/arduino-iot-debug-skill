---
name: arduino-iot-debug
description: >-
  Closed-loop firmware development, compilation, flashing, live serial monitoring,
  and hardware debugging for Arduino, ESP32, ESP8266, STM32, RP2040, and other IoT
  microcontrollers using PlatformIO Core. Use whenever writing, building, uploading,
  listening to serial output, diagnosing crashes/boot loops, or debugging embedded
  and IoT projects.
---

# Arduino & IoT Closed-Loop Debug Skill

Use this skill to develop, compile, flash, listen to, and iteratively debug embedded firmware on real hardware (primarily Arduino & ESP32 series, plus any PlatformIO-supported MCU).

## Golden Rules

1. **Never run an unbounded serial monitor** (`pio device monitor` hangs indefinitely). Always use [serial_capture.py](./scripts/serial_capture.py) with a timeout (`--duration`) or stop pattern (`--until`).
2. **Never leave a COM port open before flashing.** `serial_capture.py` always releases the port on exit.
3. **Ignore virtual Bluetooth COM ports.** Always detect the actual USB-UART / native USB port using [list_boards.py](./scripts/list_boards.py).
4. **Verify on hardware after every meaningful fix.** Do not assume a compile success means the firmware works—flash, listen, and inspect the serial output.
5. **Check pin safety before wiring or assigning GPIOs.** Consult [esp32_pinout_safety.md](./references/esp32_pinout_safety.md) for ESP32/Arduino constraints.

---

## Closed-Loop Workflow

### Step 1: Identify Connected Hardware & Project Setup
List connected boards and find the right COM port (run from the skill directory or pass its full path):
```powershell
python "$HOME\.gemini\config\skills\arduino-iot-debug\scripts\list_boards.py"
```
If the workspace does not yet have a `platformio.ini`, create one using the templates in [platformio_templates.md](./references/platformio_templates.md) (or `pio project init --board <board_id>`).

### Step 2: Write / Edit Firmware with Structured Debug Logging
When debugging an issue, instrument key checkpoints with concise prefixed logs so you can pinpoint hangs, resets, or bad sensor values:
```cpp
Serial.println(F("[BOOT] Firmware starting..."));
Serial.printf("[SENSOR] temp=%.2f hum=%.2f\n", temp, hum); // ESP32/ESP8266
```
Prefer non-blocking timing (`millis()`) over long `delay()` calls so watchdogs (WDT) do not trigger.

### Step 3: Compile Firmware
```powershell
pio run
```
If there are multiple environments in `platformio.ini`, target one with `pio run -e <env>`. Fix all compiler warnings/errors before flashing.

### Step 4: Upload to Device
```powershell
pio run -t upload
```
Specify port explicitly if multiple boards are connected:
```powershell
pio run -t upload --upload-port COM5
```
If an ESP32 fails to connect during upload (`Failed to connect to ESP32`), instruct the user to hold the `BOOT` button while upload starts, or check USB cable/driver.

### Step 5: Listen to the Device (Serial Capture)
Immediately after upload, capture live serial output:
```powershell
python "$HOME\.gemini\config\skills\arduino-iot-debug\scripts\serial_capture.py" --port auto --duration 10 --reset
```

Useful options:
* `--port COM5` — Explicit COM port (`auto` picks the first USB-UART/MCU port and skips Bluetooth ports).
* `--baud 115200` — Explicit baud rate (defaults to `monitor_speed` in `platformio.ini`, else `115200`).
* `--duration 12` — Listen for 12 seconds then cleanly close the port.
* `--reset` — Pulse DTR/RTS to reset the board and capture boot messages from line 1.
* `--until "READY|ERROR|Guru Meditation"` — Stop early when a pattern is seen (keeps reading `--tail-after-match 1.5` seconds to capture full crash traces).
* `--send "status"` — Send a command over serial after `--send-delay 1.5` seconds (repeatable).
* `--log debug_serial.log` — Save timestamped output to a file for deeper analysis.

### Step 6: Diagnose & Decode Crashes
`serial_capture.py` automatically highlights common hardware faults:
* **ESP32 `Guru Meditation Error` / `Backtrace: 0x...`**: Run [decode_backtrace.py](./scripts/decode_backtrace.py) to resolve exact `file:line` locations from `.pio/build/<env>/firmware.elf`:
  ```powershell
  python "$HOME\.gemini\config\skills\arduino-iot-debug\scripts\decode_backtrace.py" --log debug_serial.log
  ```
* **`Brownout detector was triggered`**: Power supply droop (weak USB cable/port, Wi-Fi TX spike, or servo/relay drawing too much current).
* **`Task watchdog got triggered` / `WDT`**: Blocking loop without `yield()`/`vTaskDelay()` or stuck I2C/SPI bus.
* **Garbled characters (``)**: Baud rate mismatch between `Serial.begin(...)` and `--baud` / `monitor_speed` (note: ESP32 ROM bootloader prints at `115200` or `74880` for ESP8266 before app `Serial.begin`).
* **Silent output**: Wrong COM port, missing `while (!Serial)` / USB CDC flag (`-DARDUINO_USB_CDC_ON_BOOT=1` on ESP32-S3/C3), or board stuck in bootloader mode.

### Step 7: Fix & Repeat
Form a concrete hypothesis from the captured logs, apply the minimal code fix, recompile (`pio run`), upload (`pio run -t upload`), and re-run `serial_capture.py` until the expected behavior is verified cleanly.
