# Robot v0.4 mainboard bring-up

For a teammate's setup and next hardware steps, use the
[team test guide](../TEAM_TEST_GUIDE.md). The machine-specific build command
below records the original session. [Evidence copies](../evidence/README.md)
are available in this repository.

Minimal bench firmware for ESP32-S3-WROOM-1-N16: startup information,
one USB serial heartbeat per second, and a commanded software reset.
Keep motors disconnected. This is not the robot control firmware.

On entering `setup()`, GPIO1 (RUN_REQUEST), GPIO18/47 (left/right PWM),
and GPIO21/7 (left/right direction) are driven low. The firmware does not
enable Wi-Fi, Bluetooth, or external peripherals. It does not measure
the physical MOTOR_ENABLE signal at TP5; check that separately on the bench.

## Serial interface

Use the native USB Serial/JTAG port at 115200 baud. Main power is required;
the board's USB connector does not power the board. Startup waits at most
three seconds for a USB host and then continues independently.

- `i`: print chip, Flash size, reset reason, uptime, and commanded GPIO state.
- `r`: print an acknowledgment and perform a software restart after 250 ms.
- A heartbeat reports a counter, uptime, free heap, and reset reason each second.

After a restart, uptime and heartbeat count restart. A software restart should
report `SOFTWARE`. The physical RESET/EN button may report `POWER_ON`; the
printed reason alone does not distinguish that button from a power cycle.

## Build

Validated compilation uses Arduino-ESP32 2.0.17 and Arduino CLI with this FQBN:

```text
esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=cdc,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=disabled,FlashMode=dio
```

The module has 16 MB Flash and no PSRAM. The firmware uses Hardware CDC/JTAG,
not USB-OTG. On this Windows machine, the installed toolchain requires a short
path to avoid include-file path length errors. The existing short-path CLI
configuration expects `Q:` mapped to the local `tmp/urbana-esp32-bridge` folder.
Inspect drive mappings before using or changing that mapping.

```powershell
& Q:/arduino-cli/arduino-cli.exe compile `
  --config-file Q:/arduino-cli-short.yaml `
  --fqbn 'esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=cdc,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=disabled,FlashMode=dio' `
  --build-path C:/Users/xpliu/ECE445/tmp/mainboard-bringup-20261119/build-short `
  C:/Users/xpliu/ECE445/ECE445/firmware/mainboard_bringup
```

Expected Flash image addresses from the Arduino platform upload recipe:

| Address | Image |
| --- | --- |
| 0x0000 | mainboard_bringup.ino.bootloader.bin |
| 0x8000 | mainboard_bringup.ino.partitions.bin |
| 0xe000 | Arduino core tools/partitions/boot_app0.bin |
| 0x10000 | mainboard_bringup.ino.bin |

Back up the affected sectors before writing if existing firmware must be retained.
For this session, the user confirmed a new board with no firmware to preserve,
so backup was stopped. No complete backup was obtained. Do not use a whole-chip erase.
Build products and raw bench logs are stored outside the repository under
`C:/Users/xpliu/ECE445/tmp/mainboard-bringup-20261119/`.

## Bench acceptance

- Successful image write and verification.
- Startup banner and correct chip/Flash information received on COM8.
- Consecutive heartbeat counters and increasing uptime without spontaneous resets.
- `i` command produces a reply (USB receive and transmit both work).
- `r` command restarts the application and reports `SOFTWARE` afterward.
- Physical RESET button restarts the application with BOOT released.

These checks do not qualify supply transients, RF operation, sensors, motor
drivers, or motor-enable behavior during reset. A full power-cycle test is a
separate bench action.

## Observed results (2026-11-19, America/Chicago)

Target USB serial number/MAC: `70:04:1d:af:76:a0`, COM8.
The user reported a 0.4 A input current limit and CV mode; actual rail voltages
and input current were not instrumented by the host.

- Compilation passed: 259413 bytes reported program usage, 18608 bytes static RAM.
- All four images were written with esptool 5.6.0 in ROM-only (`--no-stub`)
  mode at 115200 baud; all four data hashes verified. See `flash.log`.
- Automatic post-flash reset did not produce application output in the initial
  capture. After the user pressed RESET with BOOT released, the application
  ran and reported `POWER_ON`. The physical button transition itself was not
  captured; the application was running when the monitor reopened.
- The `i` command returned the firmware banner, ESP32-S3, 240 MHz, and
  16777216 Flash bytes, confirming USB communication in both directions.
- The `r` command was acknowledged; ROM reported `RTC_SW_CPU_RST` and
  `SPI_FAST_FLASH_BOOT`, followed by the application banner with `SOFTWARE`.
- Heartbeats restarted at count 1 / uptime 1002 ms and continued through
  count 16 / uptime 16002 ms. No unexpected disconnect, panic, or reset was
  observed during this 25-second capture. See `serial-after-button.log`.
- GPIO low levels are commanded by firmware; physical TP5/PWM voltages have
  not been measured. Motors remained disconnected per the user.

Earlier stub-assisted backup attempts lost communication. ROM-only reading
was stable but slow and was stopped after the user confirmed no existing
firmware needed preservation. No complete Flash backup exists. The cause of
the earlier disconnects remains unproven; increased current limit and changed
download method were both involved. No long-duration or cold-start test has
been claimed.
