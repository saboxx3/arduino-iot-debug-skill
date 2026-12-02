# ESP32 & Arduino Pinout / Hardware Safety Reference

## ESP32 (Classic WROOM / WROVER)
* **DO NOT USE (SPI Flash):** GPIO 6, 7, 8, 9, 10, 11 — connected to internal flash; using them causes boot loops/crashes.
* **Strapping Pins (affect boot mode):** GPIO 0 (boot mode), GPIO 2, GPIO 5, GPIO 12 (flash voltage — must NOT be pulled HIGH at boot!), GPIO 15. Avoid attaching external pull-ups/downs that alter boot state.
* **Input-Only Pins (no internal pull-up/down, no output):** GPIO 34, 35, 36 (VP), 39 (VN).
* **ADC2 + Wi-Fi Conflict:** ADC2 pins (GPIO 0, 2, 4, 12–15, 25–27) CANNOT be used with `analogRead()` while Wi-Fi is active. Always use **ADC1** (GPIO 32–39) for analog sensors when Wi-Fi is enabled.
* **Safe General-Purpose GPIOs:** 4, 13, 14, 16, 17, 18, 19, 21 (SDA), 22 (SCL), 23, 25, 26, 27, 32, 33.
* **Logic Level:** 3.3V strictly (NOT 5V tolerant).

## ESP32-S3
* **Native USB:** GPIO 19 (D-), GPIO 20 (D+) — avoid if using USB CDC serial debugging.
* **Strapping Pins:** GPIO 0, 3, 45, 46.
* **PSRAM/Flash (Octal PSRAM boards):** GPIO 35, 36, 37 are reserved on OPI PSRAM variants.
* **USB Serial Flag:** If using native USB port for `Serial`, add to `platformio.ini`:
  `build_flags = -DARDUINO_USB_MODE=1 -DARDUINO_USB_CDC_ON_BOOT=1`

## ESP32-C3
* **Native USB:** GPIO 18 (D-), GPIO 19 (D+).
* **Strapping Pins:** GPIO 2, 8, 9 (boot button).
* **Flash Pins:** GPIO 12–17 (do not use).

## Classic Arduino (Uno / Nano / ATmega328P)
* **UART Serial:** D0 (RX), D1 (TX) — avoid connecting sensors here, otherwise USB upload and `Serial` debug break.
* **RAM Limit:** Only 2 KB SRAM! Use `F("...")` macro for constant strings in `Serial.print()` and avoid `String` concatenation in loops (causes heap fragmentation).
* **Logic Level:** 5V (use a level shifter or voltage divider when talking to 3.3V sensors/ESP modules).
* **Default Buses:** I2C = A4 (SDA), A5 (SCL); SPI = D10 (SS), D11 (MOSI), D12 (MISO), D13 (SCK).
