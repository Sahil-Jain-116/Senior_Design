# Bare-mainboard network and diagnostic test

Start with the [team test guide](../TEAM_TEST_GUIDE.md) for wiring, portable
setup instructions, and the next hardware steps. Captured results are in the
[evidence directory](../evidence/README.md).

Targets Robot v0.4 / ESP32-S3-WROOM-1-N16 with 16 MB Flash and no PSRAM.
This is bench firmware. Keep motors and external modules disconnected.

GPIO1 RUN_REQUEST, GPIO18/47 PWM, and GPIO21/7 direction are held low.
No test command enables the motor drivers. The user measured TP5 relative to
TP6 as 0 V before this test. Firmware GPIO reads do not replace TP5 measurement.

## Local configuration and build

Copy `wifi_credentials.example.h` to the ignored `wifi_credentials.h` and fill
in the authorized local network credentials. This session reuses the existing
Group55 credentials, with the computer acting as a 2.4 GHz WPA2 hotspot.
Do not publish the credentials header or compiled binaries containing it.
Firmware v4 connects by SSID and password without a BSSID restriction, as
requested by the user for moving between Group55 access points. The earlier
v3 computer-hotspot pin is removed. `/status` reports the actual Wi-Fi driver
configuration as `bssid_locked`; `false` confirms no BSSID lock. DHCP addresses
and the selected access point may change when switching networks.

Arduino-ESP32 2.0.17, Arduino CLI FQBN:

```text
esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=cdc,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=disabled,FlashMode=dio
```

Use the same short toolchain path setup as `../mainboard_bringup/README.md`.
Build with this sketch folder and a separate `network-build` output directory.
ROM-only esptool (`--no-stub`, 115200 baud) was used for this board. Upload
bootloader at 0, partitions at 0x8000, Arduino `boot_app0.bin` at 0xe000,
and the application at 0x10000. Do not erase the whole chip.

## Interfaces

- USB Serial/JTAG, COM8 in this session, 115200 baud.
- `i`: JSON diagnostic status.
- `r`: software reset.
- `w`: deliberate Wi-Fi disconnect followed by reconnect; 15-second retries
  also run when disconnected. Automatic reconnect is enabled.
- `b`: enable BLE advertising and its read/write echo service until reset.
- HTTP `/status`: JSON diagnostics; `/echo`: POST up to 4096 text bytes and
  receive the exact body; `/blob?bytes=N`: download a deterministic byte
  pattern, up to 1048576 bytes. Root `/` lists these endpoints.
- UDP port 4455: echo datagrams up to 1400 bytes to the sending address/port.
- BLE name `ECE445-Mainboard`, service UUID
  `44500001-1111-2222-3333-444455556666`, read/write echo characteristic
  `44500002-1111-2222-3333-444455556666`, at most 128 bytes per write.

The bench endpoints are unauthenticated and should only be used on the trusted
test network. They cannot enable motors. Reset and Wi-Fi/BLE control are serial
commands only. The program uses station mode; it does not create a board hotspot.

## Diagnostic meaning

- RAM: two data-pattern passes over a 32 KiB allocation, not a full RAM test.
- Heap: allocator integrity at startup, plus current/minimum free heap.
- Flash: the application calculates its MD5; compare it with the built binary.
- NVS: write, close/reopen, read, and remove one disposable `probe` key in the
  `bringup-test` namespace. This does not test every Flash address or endurance.
- GPIO4 ADC: 16-sample average of calibrated millivolt readings. Multiply by
  the nominal loaded divider ratio of 5 for a BAT_SW estimate. Calibrate against
  a multimeter before using this for battery cutoff.
- GPIO35: active-low USB VBUS detection. Expected 0 with USB, 1 without USB.
- GPIO0: BOOT button level and count of loop samples while low. The sample
  counter is not a debounced count of button presses.
- GPIO38/48: raw driver nFAULT inputs. With the 6 V motor supply absent,
  a high reading does not establish motor-driver health.
- I2C on GPIO8/9: startup idle levels and scan at 100 kHz. No responding devices
  is expected with all external modules disconnected. This cannot validate a
  sensor or I2C signal quality.

Heartbeat output pauses during a synchronous bulk HTTP transfer. An uptime
reset, reset banner, or unexpected Wi-Fi join is a separate fault indicator.
Wi-Fi modem sleep remains enabled for ESP32-S3 Wi-Fi/BLE coexistence on the
installed core. BLE is off until explicitly requested. These bench measurements
do not qualify battery life or low-power operation.

## Host verification

`test_network.py` uses Python's standard library. It checks exact HTTP/UDP
payloads, five 1 MiB transfers, and a timed status/echo soak. UDP follows normal
host routing, or binds to the address supplied with `--local-ip`. An optional
`--expected-mac` checks board identity. HTTP bypasses system proxies.

```text
python test_network.py BOARD_IP --soak 90 --output network-results.json
```

`test_ble.py` uses Bleak 3.1.0. Enable BLE with serial `b` first. It scans only
for this service, checks 40 write/read echoes, and checks Wi-Fi status while
BLE is connected. A scan result alone is not counted as a communication pass.

```text
python test_ble.py BOARD_IP --output ble-results.json
```

`test_stability.py` logs a targeted no-restart observation. `test_lifecycle.py`
uses `--port` (default COM8) to check reconnect and software-reset commands,
following new IPs reported on serial. Use `--require-same-ap` only when the
bench requires that additional constraint. `test_hotspot_recovery.py` temporarily stops the dedicated
bench hotspot and restarts it in a `finally` block, using supplied local
PowerShell scripts. The stop script must check the intended hotspot and avoid
interrupting unrelated clients. Do not run these tests concurrently with a
stability test or another process holding COM8 open.

Reviewed copies of build, upload, and session evidence are committed under
`../evidence/`; original local paths in captures are historical. Hardware
results and exclusions are in `BENCH_RESULTS.md`. Do not overwrite historical
captures with another board's results.
