# New mainboard UART investigation — 2026-12-01

This record describes the newly soldered board. It is separate from the first
mainboard's November bring-up results. After correcting the Pmod contact and
re-entering download mode, UART communication, flashing, boot, status queries,
software reset, and a 30-second heartbeat observation passed.

## Latest verified result

- ESP32-S3 revision v0.1, 40 MHz crystal, MAC `70:04:1D:AF:76:C0`.
- Flash manufacturer `c8`, device `4018`, detected capacity 16 MB.
- Secure Boot and Flash Encryption disabled; no security settings were changed.
- The original first 4 KiB was saved before writing. Its initial bytes repeat
  `5a 00 ff a5`, matching the earlier ROM invalid-header message. This is a
  partial diagnostic capture, not a full Flash backup.
- All four regions passed esptool write/hash verification: bootloader at 0,
  partition table at 0x8000, boot_app0 at 0xe000, application at 0x10000.
- Flashed `ECE445-NET-TEST-v4-UART`; application MD5 is
  `3d3d963bf0d47f72d70cf080bf2d688f`, also verified by the running application.
- Manual RESET started the application. UART `i` returned the correct identity
  and diagnostic JSON; UART `r` restarted it with reset reason SOFTWARE.
- RAM allocation/pattern, heap-integrity, and disposable NVS-key checks passed.
  These do not qualify all RAM or Flash addresses or long-term endurance.
- Following the commanded software reset, 30 heartbeats over 30.172 seconds
  showed increasing uptime and no unexpected reboot.
- RUN_REQUEST and both PWM GPIOs read zero. This is not a motor/load test.
- Wi-Fi was not connected during the observation; BSSID locking remained off.
  Peripherals remain untested.
- Native USB insertion after flashing still produced Windows "Device Descriptor
  Request Failed" (VID_0000/PID_0002); no ESP32 USB serial port appeared. UART
  status remained readable, uptime reached 84216 ms without a reported reset,
  and VBUS_PRESENT_N changed from 1 to 0. VBUS sensing works; native USB data
  communication remains unresolved and must not be marked passed.
- Current Urbana configuration is the normal F14/F15 bridge, not pin_probe.

Evidence: `flash-id-corrected-download.txt`, `security-info.txt`,
`original-boot-header-4k.bin`, `flash-uart-test.txt`, `uart-startup-results.json`,
`uart-startup-results.bin`, and `status-after-usb-insert.json` in the session
evidence directory below.

## Earlier investigation (before the successful flash)

- Urbana FT2232 channel B: COM3, USB serial 887100000004B.
- Both new FPGA configurations built successfully with Vivado 2026.1.
  DRC reported zero checks/violations and the specified timing constraints met.
- Internal FPGA loopback at 115200 baud: 8 rounds of 512 bytes, all exact matches.
  This test did not include Pmod contacts, jumper wires, or the mainboard.
- The bridge configuration was subsequently loaded, with DONE=1 and CRC_ERROR=0.
- Mainboard UART boot output was received through PMODA F15 and J20 pin 2.
  Ordinary boot reported SPI_FAST_FLASH_BOOT and repeatedly printed
  `invalid header: 0xa5ff005a`, with watchdog resets.
- Manual BOOT/RESET produced `boot:0x0 (DOWNLOAD(USB/UART0))` and
  `waiting for download`, including a repeat after adding the host transmit wire.
- Two ROM-only esptool flash-id attempts at 115200 baud received no serial reply.
  Receiving boot text confirms the board-to-host path, not the host-to-board path.

## User-reported meter observations

- R33/R34: 22 ohms; R31/R32: 5.1 kilohms.
- USB data continuity checks passed; no reported shorts to ground or USB VBUS.
- TP7 approximately 3.2 V; TP8 approximately 2.9 V; supply in CV.
  The 10 kilohm R29 / 100 kilohm R46 divider explains the DC ratio.
- Module-side supply, reset, and BOOT button voltage checks were reported normal.
- With UART wires connected, F14, J20 pin 3, and module RX were approximately
  2.6 V relative to mainboard ground. Urbana ground to TP6 was approximately 0 V.
- After detaching the transmit wire at J20 pin 3, that mainboard pin remained
  approximately 2.6 V; the detached wire end measured approximately 140 mV.
  These measurements do not identify a defective mainboard component.

## Earlier output-pin check

The verified bridge was reloaded and COM3 opened in idle state with break off,
without sending bytes. Compare voltage directly at the Urbana F14 header
contact with the detached wire end, using the same ground reference.
Keep the wire detached from J20 pin 3 until the result is understood.

The user subsequently reported approximately 450 mV at the detached wire end,
then approximately 80 mV directly at the unloaded F14 header contact (correcting
an initial 150 mV report). A separate constant-high pin-probe configuration was
built to distinguish the physical output path from the FTDI UART idle state.
It drives F14 and an unused comparison output, PMODA H13, high. Physical voltage
measurements with that configuration are pending; a damaged pin is not proven.

Evidence is under workspace `tmp/mainboard-uart-20261201`, including
`loopback-results.json`, programming logs, raw UART captures, and flash-id logs.
A UART0-console variant of the v4 bench firmware compiled and was flashed
successfully there. Its local credentials and compiled binaries must not be
published. It was generated from mainboard_network_test by routing diagnostic
Serial calls to Serial0, explicitly selecting RX44/TX43 at 115200 baud, keeping
USB CDC initialized separately, and identifying the variant as v4-UART.
