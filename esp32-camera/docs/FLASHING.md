# Wiring, Urbana bridge, and ESP32-CAM flashing

## Hardware used

- AI Thinker ESP32-CAM with 4 MB flash and PSRAM.
- Real Digital Urbana (XC7S50) as a USB-to-UART bridge, connected through its **PROG/UART/PWR** USB port. The external-power USB-C port alone does not provide the UART/JTAG connection.
- Arduino UNO R4 Minima as a USB-powered **5V supply only**. No Arduino sketch or Arduino UART connection is needed for this arrangement.
- Common ground and stable physical connections. Power off before changing connections.

The ESP32-CAM's 5V input feeds its onboard regulator. Its 3V3 pin is the 3.3 V rail; UART/GPIO signals use 3.3 V logic. For this tested arrangement, power **5V and GND only**, leave the 3V3 power pin unconnected, and never put 5 V on an ESP32 GPIO or Urbana PMOD signal. An Arduino 5V pin supplies power when the Arduino itself is USB-powered; no software switch is required. If the camera browns out, use an adequate regulated 5 V supply with common ground instead of adding a second supply in parallel.

## Exact signal mapping

The pin numbers below refer to the **12-pin PMODA subsection** of Urbana's expansion connector, not a linear count across the entire larger connector. Identify the subsection and pin-1 orientation from the manufacturer's diagram before wiring.

| Source | Destination | Function |
| --- | --- | --- |
| Urbana PMODA pin 1, `JA1_P`, FPGA F14 | ESP32-CAM `U0R` | Computer TX to camera RX |
| Urbana PMODA pin 2, `JA1_N`, FPGA F15 | ESP32-CAM `U0T` | Camera TX to computer RX |
| Urbana PMODA pin 5, GND | ESP32-CAM GND and Arduino GND | Common ground |
| Arduino 5V | ESP32-CAM 5V | Camera power |
| ESP32-CAM IO0 | ESP32-CAM GND, **only while entering/flashing bootloader** | Download mode |

Do not connect the Arduino RX/TX pins. Urbana's FPGA receives the PC UART on B16 and returns data on A16; the supplied Verilog forwards the signals combinationally to F14/F15 without baud-rate sampling.

Official references:

- [Urbana product and documentation](https://www.realdigital.org/hardware/urbana)
- [PMOD pin diagram](https://www.realdigital.org/img/d3dc91cfe4c3bf1fcff4948f92660aa2.svg)
- [Urbana master constraints](https://www.realdigital.org/downloads/1f07b1146ec59e165634a5b6c782a17d.txt)
- [Urbana schematic](https://www.realdigital.org/downloads/064514e67fbab05a00650ce69af02486.pdf)

Breadboard rows normally connect in groups of five; opposite sides of the center trench are separate. Ensure the two camera pin rows do not short across connected holes. The ESP32-CAM GND pins share ground, but the IO0 pin must still be identified correctly; IO16 is not IO0.

## Program the Urbana UART bridge

Install Vivado with cable drivers. From `esp32-camera/`, with `vivado` on PATH:

```powershell
vivado -mode batch -source urbana/program_bridge.tcl
```

The script expects exactly one XC7S50 connected to the local hardware server and loads the included `urbana/uart_bridge.bit`. The tested environment used Vivado 2026.1. If needed, start `hw_server` from the Vivado installation before running it.

This loads FPGA configuration memory, not permanent FPGA flash. **Repeat after unplugging Urbana USB or pressing its PROG button.** Keep Urbana connected while power-cycling the camera. The Urbana PROG button does not reset the ESP32.

To regenerate the bitstream from the supplied Verilog and constraints:

```powershell
Push-Location urbana
vivado -mode batch -source build.tcl
Pop-Location
```

## Flash the firmware

First build the application from source using the instructions below. Use the documented custom firmware directory and manifest when running the flash helper.

Install `requirements.txt` as described in the README. List ports:

```powershell
.\.venv\Scripts\python.exe -m serial.tools.list_ports -v
```

The tested PC used COM3 for Urbana and COM6 for Arduino. These are examples, not guaranteed assignments. Select the Urbana FTDI UART port; the Arduino port is only associated with the power-supply board.

1. Program the Urbana bridge above.
2. Disconnect Arduino USB to remove camera power.
3. Connect camera **IO0 to GND**; keep the UART and other ground connections in place.
4. Reconnect Arduino USB. IO0 is sampled when the camera resets/powers up.
5. Close serial monitors and run the command below with the actual Urbana COM port.

```powershell
.\.venv\Scripts\python.exe tools/flash.py --port COM3 --output backups/camera1-first-flash
```

The tool checks the firmware manifest, reads the target MAC, requires 4 MB flash, saves the entire original flash, then writes and verifies the four images. A backup takes roughly two minutes at the tested baud rate. Each operation requires a new or empty output directory. A failed/incomplete backup stops the write. If interrupted, retain that directory and use a new one for a retry.

| Flash offset | Image |
| --- | --- |
| `0x1000` | `CameraWebServer.ino.bootloader.bin` |
| `0x8000` | `CameraWebServer.ino.partitions.bin` |
| `0xe000` | `boot_app0.bin` |
| `0x10000` | `CameraWebServer.ino.bin` |

For a second board, power off before swapping and use a separate backup directory. Optionally pass `--exclude-mac PREVIOUS_CAMERA_MAC` to catch accidentally flashing the same board twice.

After flashing:

1. Disconnect Arduino USB.
2. Remove **only the IO0-to-GND boot jumper**. Keep all other ground connections.
3. Start the boot listener, then reconnect Arduino USB:

```powershell
.\.venv\Scripts\python.exe tools/capture_boot.py --port COM3 --output output/camera1-boot --timeout 120
```

The listener saves a startup log and the UART diagnostic JPEG. Look for `CAMERA_FRAME_OK`, `WIFI_CONNECTED: Group55 IP=...`, and `Camera Ready!`. Firmware startup includes binary JPEG data, so a plain serial terminal may show garbled text during that section. Use the HTTP verifier afterward to confirm actual network access.

If reset is blocked by a breadboard, the Arduino USB power cycle above resets the camera. Keep Urbana powered to retain the bridge. If flashing cannot synchronize, check IO0 at power-up, ground, TX/RX direction, and whether the FPGA bridge was lost. If the camera remains in download mode after flashing, remove IO0-to-GND and reset again.

## Build the camera source

Install Arduino CLI, then install the exact Espressif core:

```powershell
arduino-cli core update-index --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core install esp32:esp32@2.0.17 --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
Copy-Item firmware/CameraWebServer/wifi_credentials.example.h firmware/CameraWebServer/wifi_credentials.h
arduino-cli compile --fqbn "esp32:esp32:esp32cam:FlashMode=dio,FlashFreq=40,CPUFreq=160" --build-path build firmware/CameraWebServer
```

The local credentials header is ignored by Git; enter your own SSID and password in the local copy before compiling. Keep the sketch's `partitions.csv`. Windows builds can fail when generated paths/command lines are too long; use a short checkout/build path or a free `subst` drive letter if that happens.

The original application binary contains network settings and is kept privately. To flash a **new build**, prepare a separate directory containing the three generated `CameraWebServer.ino*.bin` files, `boot_app0.bin` from the installed core's `tools/partitions/`, and a `manifest.json` containing a `sha256` map for those four filenames. Calculate hashes from the new files, then pass `--firmware-dir PATH`. Do not label a rebuilt image as the exact tested binary just because the source is unchanged: build paths and metadata can affect its hash.

Changing the test network requires changing `wifi_credentials.h`, rebuilding, and reflashing each camera. It does not require changing the Urbana bitstream.
