# PlatformIO `platformio.ini` Templates

## ESP32 DevKit (Classic)
```ini
[env:esp32dev]
platform = espressif32
board = esp32dev
framework = arduino
monitor_speed = 115200
build_type = debug
monitor_filters = esp32_exception_decoder, time
```

## ESP32-S3 (with Native USB CDC Serial)
```ini
[env:esp32-s3]
platform = espressif32
board = esp32-s3-devkitc-1
framework = arduino
monitor_speed = 115200
build_type = debug
monitor_filters = esp32_exception_decoder, time
build_flags =
    -DARDUINO_USB_MODE=1
    -DARDUINO_USB_CDC_ON_BOOT=1
```

## ESP32-C3
```ini
[env:esp32-c3]
platform = espressif32
board = esp32-c3-devkitm-1
framework = arduino
monitor_speed = 115200
build_type = debug
monitor_filters = esp32_exception_decoder, time
build_flags =
    -DARDUINO_USB_MODE=1
    -DARDUINO_USB_CDC_ON_BOOT=1
```

## Arduino Uno / Nano
```ini
[env:uno]
platform = atmelavr
board = uno
framework = arduino
monitor_speed = 115200

; For Arduino Nano (new bootloader): board = nanoatmega328new
; For Arduino Nano (old bootloader): board = nanoatmega328
```

## ESP8266 (NodeMCU v2 / Wemos D1 Mini)
```ini
[env:nodemcuv2]
platform = espressif8266
board = nodemcuv2
framework = arduino
monitor_speed = 115200
monitor_filters = esp8266_exception_decoder, time
```

## Raspberry Pi Pico (RP2040)
```ini
[env:pico]
platform = raspberrypi
board = pico
framework = arduino
monitor_speed = 115200
```

## STM32 (Blue Pill)
```ini
[env:bluepill]
platform = ststm32
board = bluepill_f103c8
framework = arduino
monitor_speed = 115200
```
