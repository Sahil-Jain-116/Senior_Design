# Third-party source and binaries

The camera sketch is adapted from Espressif's [Arduino-ESP32 2.0.17 CameraWebServer example](https://github.com/espressif/arduino-esp32/tree/2.0.17/libraries/ESP32/examples/Camera/CameraWebServer). Existing source notices are retained. `app_httpd.cpp` carries an Espressif Apache-2.0 notice; see [Apache-2.0](licenses/Apache-2.0.txt). Arduino-ESP32's root license is reproduced in [Arduino-ESP32-LGPL-2.1.md](licenses/Arduino-ESP32-LGPL-2.1.md). The upstream distribution includes dependencies with their own notices and licenses; consult that exact release when rebuilding or redistributing its components.

Project changes select the AI Thinker board, separate test credentials into a header, configure Group55 station networking and reconnect behavior, emit startup diagnostics including one UART JPEG, and select the documented capture defaults. The modified source is included in `firmware/CameraWebServer/`. The prebuilt application was compiled with Arduino-ESP32 2.0.17 using the options in `prebuilt/manifest.json`. Bootloader, partition image, and `boot_app0.bin` come from that build/toolchain.

The UART bridge is project source targeting the Urbana XC7S50. Its pin mapping follows Real Digital's published Urbana constraints and schematic linked in `docs/FLASHING.md`. The included bitstream was generated with Vivado 2026.1. Vivado, Arduino toolchains, Python packages, and original full-flash backups are not vendored.

Python dependencies are installed separately from `requirements.txt`; their upstream licenses apply. This document records provenance and does not assign a new blanket license to the ECE445 repository.
