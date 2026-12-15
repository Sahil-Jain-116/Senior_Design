# Team handoff: v0.4 mainboard testing

For the assembled two-wheel robot, use the [December 1 Wi-Fi drive, camera and sensor guide](mainboard_wifi_drive/README.md). The November 20 checks below cover the earlier bare-mainboard firmware.

## What is ready

The tested board already runs **ECE445-NET-TEST-v4**. It connects to a 2.4 GHz
`Group55` network using the existing team password, with **no hotspot/BSSID
lock**. Its IP comes from DHCP. The last observed address, `192.168.137.6`,
is an example, not a permanent address.

The firmware holds RUN_REQUEST, both motor PWM pins, and both direction pins
low. **It has no motor-drive, encoder-counting, or sensor-specific test commands.**
These functions require another test firmware stage before they can be checked.

- [Current network/diagnostic firmware and interface reference](mainboard_network_test/README.md)
- [Minimal USB-only diagnostic firmware](mainboard_bringup/README.md)
- [Measured results, failures, and limits](mainboard_network_test/BENCH_RESULTS.md)
- [Captured evidence](evidence/README.md)
- [Active CAD connection table](../Robot_V1/v0.4/Connections.csv)
- [Engineering and assembly notes](../Robot_V1/v0.4/Engineering.txt)
- [Detailed power qualification plan](../Robot_V1/v0.4/review/preflight/Bench_Test_Plan.txt)

## Completed on the first bare board

These observations apply to the tested board, not automatically to the other robots.

| Check | Recorded result |
| --- | --- |
| 3.3 V / 5 V rails | Reported normal by the assembler; exact readings not recorded |
| TP5 MOTOR_ENABLE to TP6 GND | User measured 0 V |
| Chip / Flash identification | ESP32-S3, 40 MHz crystal, 16 MB Flash; COM8 on the original PC |
| Startup / USB serial / software reset | Passed; manual RESET was needed after the first minimal-firmware upload |
| RAM / heap / NVS | 32 KiB pattern test, startup heap check, and disposable NVS key test passed |
| Wi-Fi HTTP / UDP | 100/100 HTTP and 250/250 UDP payloads matched |
| Bulk data | Five 1 MiB downloads matched byte-for-byte |
| BLE / coexistence | 40/40 BLE echoes and 10 concurrent Wi-Fi queries passed after a software fix |
| USB removal / reinsertion | Wireless operation continued; VBUS detection changed as expected |
| No-touch observation | 180.234 seconds, 288 status samples, no restart or unexpected reassociation |
| Hotspot outage / recovery | Rejoined the same test AP without rebooting; DHCP address changed |
| Software reset / network recovery | Restarted and rejoined automatically |
| Battery divider | TP1 = 7.13 V; TP10 = 1.427 V; ADC about 1% low at that observation |
| I2C scan | Both lines idle high; no devices found, as expected with no sensors attached |
| Final v4 update | Flash verified; USB/HTTP work; actual driver reports `bssid_locked: false` |

There was one POWER_ON reset while measurements were being taken. The assembler
said they may have disturbed the power connection; the cause is not proven.
The first v3 soak therefore failed, followed by the passing no-touch observation.
The full load suite was run on v3; v4 received targeted checks for removing the
BSSID lock. See the report for the earlier BLE configuration failure as well.

## First session on any assembled board

- [ ] Record board ID, tester, date, PCB revision, and installed modules.
- [ ] Disconnect battery, USB, and external modules before inspecting soldering.
- [ ] Inspect polarity, module VIN/VOUT/GND mapping, IC orientation, and solder bridges.
- [ ] With all power off, measure each rail to GND. A stable near-zero resistance
      needs investigation; a brief charging beep alone does not establish a short.
- [ ] Keep motors, UWB, ToF, cameras, and encoders disconnected for initial power checks.
- [ ] Use a current-limited bench supply; do not parallel a battery with it.
- [ ] Connect supply positive to **J1 pin 1**, negative to **J1 pin 2/GND**.
      **JP1 is the camera 5 V jumper, not the battery input.**
- [ ] Connect the external master switch to J2 and close it. J2 is a switch loop,
      not a positive/negative power-input pair.
- [ ] Start at 7.4 V with a low current limit for the initial wiring check. The
      earlier 0.1 A setting was not sufficient evidence of normal startup. The
      tested session later used a 0.4 A limit in CV mode, not a measured 0.4 A load.
      Investigate sustained CC mode, collapsed voltage, or heating before raising the limit.
- [ ] Measure the table below in DC voltage mode, black probe on TP6.

| Point | Meaning / expected state | Your reading |
| --- | --- | --- |
| TP1 | BAT_SW, below J1 input by the protection/wiring voltage drop | _____ V |
| TP7 | Approximately 3.3 V | _____ V |
| TP3 | Approximately 5 V | _____ V |
| TP5 | MOTOR_ENABLE, approximately 0 V with this test firmware | _____ V |
| TP10 | Battery ADC input, approximately TP1 / 5 while RESET_OK is high | _____ V |
| TP2 or J3 pin 3 | Approximately 6 V only after the external DFR0946 is connected | _____ V / not connected |

If locating TP2: component side up, USB on the left, battery terminals along the
bottom; TP2 is near the right edge below J10, about 5 mm from the right edge and
32 mm from the bottom. J10 motor-output terminals are not substitutes for TP2.

## Repeat the controller and network checks

1. Keep external main power connected and attach a USB **data** cable. USB does
   not power or charge this board. Find the actual serial port in Device Manager
   or `python -m serial.tools.list_ports`; COM8 was specific to the first PC.
2. Connect the computer to the same Group55 LAN, or provide a 2.4 GHz WPA2
   Group55 hotspot. Avoid multiple same-name APs during controlled comparisons.
   Client isolation on a router can prevent PC-to-board communication.
3. Open the serial monitor at 115200 baud. Send `i`; record firmware, MAC, IP,
   BSSID, reset reason, and `bssid_locked`. Current firmware must report v4 and
   `false`. Do not assume the old IP or MAC applies to another robot.
4. Visit `http://BOARD_IP/status`. Check `run_request_pin`, `pwm_l_pin`, and
   `pwm_r_pin` are 0, and the RAM/NVS/heap checks are true.
5. Close the serial monitor before a script that opens the same port. Run the
   tests below one at a time. Do not reset, change the hotspot, or touch the
   power wiring during a stability test.

From the repository root, using Python 3.10 or newer:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r firmware/mainboard_network_test/requirements.txt
New-Item -ItemType Directory -Force build/bench-results | Out-Null

# Replace BOARD_IP and PORT with this board's current values.
.\.venv\Scripts\python.exe firmware/mainboard_network_test/test_network.py BOARD_IP --output build/bench-results/network.json
.\.venv\Scripts\python.exe firmware/mainboard_network_test/test_stability.py BOARD_IP --seconds 180 --output build/bench-results/stability.json
.\.venv\Scripts\python.exe firmware/mainboard_network_test/test_lifecycle.py BOARD_IP --port PORT --output build/bench-results/lifecycle.json
```

`test_network.py` follows normal routing for UDP. Use `--local-ip HOST_LAN_IP`
only when selecting a specific interface is necessary. Optional
`--expected-mac BOARD_MAC` guards against testing the wrong board. Lifecycle
testing follows DHCP addresses reported on serial; `--require-same-ap` is an
optional stricter bench condition, not a requirement of unlocked v4 firmware.

For BLE, send `b` over serial, then run:

```powershell
.\.venv\Scripts\python.exe firmware/mainboard_network_test/test_ble.py BOARD_IP --output build/bench-results/ble.json
```

Only one matching board should advertise, or specify `--address BLE_ADDRESS`.
If repeating a BLE test after disconnect, reset the board and send `b` again.
BLE starts disabled after reset; the Wi-Fi modem-sleep setting must remain enabled.

For physical USB detection, leave external power on, unplug USB, and query HTTP:
`vbus_present_n` should change from 0 to 1 while uptime continues. Reinsert USB
and expect 0. Do this separately from scripts needing serial access. A manual
RESET should restart the application with BOOT released. BOOT alone is not RESET.

For an AP-outage test, use a dedicated test hotspot with no unrelated clients.
Turn it off for about 20 seconds and back on with the same credentials; capture
serial output and use the **new IP** if DHCP changes. An optional Windows runner
is included:

```powershell
.\.venv\Scripts\python.exe firmware/mainboard_network_test/test_hotspot_recovery.py BOARD_IP --port PORT --stop-script firmware/mainboard_network_test/tools/stop-hotspot.ps1 --start-script firmware/mainboard_network_test/tools/start-hotspot.ps1 --output build/bench-results/hotspot.json
```

The helpers use Windows tethering APIs and read the ignored credential header.
The stop helper checks the SSID and refuses multiple clients. If the Windows
version does not support the session-hotspot API, use Windows Settings manually.
With v4 unlocked, another Group55 AP may keep the board online during an outage;
that is not proof of recovery to the intended AP. Record the BSSID.

## Build or flash a different board

The already-tested board does not need reflashing just to repeat these checks.
For another board, copy `wifi_credentials.example.h` to `wifi_credentials.h`
in `mainboard_network_test/`, then obtain the existing team password through
the team's usual private channel. Do not commit that header or a binary containing it.

Use Arduino-ESP32 **2.0.17**, ESP32S3 Dev Module, Hardware CDC/JTAG, USB CDC On
Boot enabled, 16 MB Flash, 3 MB app / 9.9 MB FATFS partition scheme, PSRAM
disabled, and DIO 80 MHz Flash mode. The full FQBN is in the firmware README.
For Arduino CLI, from the repository root:

```powershell
arduino-cli compile --fqbn 'esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=cdc,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=disabled,FlashMode=dio' --output-dir build/mainboard-network firmware/mainboard_network_test
```

Use a short checkout/toolchain path on Windows if the old GCC reports missing
headers despite the files existing. The original Q: mapping is a historical
workaround, not a drive your computer must already have.

If automatic download-mode entry fails: hold BOOT, press/release RESET, release
BOOT. Set `PORT` below to the actual port, and `CORE_DIR` to the installed
Arduino-ESP32 2.0.17 directory that contains `tools/partitions/boot_app0.bin`.
In the following command, replace those placeholders before running it:

```powershell
.\.venv\Scripts\python.exe -m esptool --chip esp32s3 --port PORT --baud 115200 --before no-reset --after hard-reset --no-stub write-flash --compress --flash-mode dio --flash-freq 80m --flash-size 16MB 0x0 build/mainboard-network/mainboard_network_test.ino.bootloader.bin 0x8000 build/mainboard-network/mainboard_network_test.ino.partitions.bin 0xe000 CORE_DIR/tools/partitions/boot_app0.bin 0x10000 build/mainboard-network/mainboard_network_test.ino.bin
```

Use the Python environment containing esptool. Back up any firmware that must
be preserved on other boards. This writes the application and boot layout;
do not use a whole-chip erase. Check every reported data hash. If application
output does not appear after programming, press RESET alone, then send `i`.

## Next hardware stage: external 6 V supply (not yet tested)

Keep motors and other external modules disconnected.

- [ ] With output disabled, wire the DFR0946 module to a suitable current-limited
      input supply. Confirm its actual IN/OUT markings before applying power.
- [ ] Test the module separately and adjust its unloaded output to **6.0 V**.
- [ ] Turn power off before connecting it to the board. Confirm J3 pin numbers
      from the CAD/silkscreen, not a left/right assumption:

| Mainboard J3 | Net | External converter connection |
| --- | --- | --- |
| 1 | BAT_SW | DFR0946 IN+ |
| 2 | GND | DFR0946 IN- |
| 3 | VMOTOR_6V | DFR0946 OUT+ |
| 4 | GND | DFR0946 OUT- |

- [ ] Reapply power and measure TP2/J3-3 = approximately 6.0 V.
- [ ] Recheck TP7 = approximately 3.3 V, TP3 = approximately 5 V, TP5 = approximately 0 V.
- [ ] Record actual input current, CV/CC state, temperatures, and any restart.
- [ ] If an electronic load and scope are available, follow the existing
      [power qualification plan](../Robot_V1/v0.4/review/preflight/Bench_Test_Plan.txt)
      for load steps and startup behavior. A correct no-load 6 V reading is
      not a motor-load or thermal qualification.

## Later stages: record as pending until performed

1. **Encoders:** power off, attach one encoder with its verified pinout, then
   manually rotate the wheel and check A/B signals, counts, and direction.
   Implement counting/readout first; current v4 does not count encoders.
2. **One motor:** after the 6 V supply passes, use dedicated motor-test firmware
   with explicit start/stop, short time-limited drive, and stop-on-reset/timeout.
   With power off, wire one motor; lift the wheels; start at low duty and check
   direction, encoder response, current, and temperature. No initial stall tests.
3. **Second motor, then both:** repeat single-side checks before combined load.
   Verify stopping behavior before putting the robot on the floor.
4. **ToF / UWB / cameras:** add one at a time with power off, verify the supply
   and signal levels, then use the appropriate peripheral firmware. The current
   scan does not initialize a ToF sensor or resolve address conflicts. Resolve
   the documented MAUWBM/3.3 V supply-tolerance question before attaching UWB.
   See the engineering notes for camera power-return and JP3 isolation details.

Do not treat driver nFAULT pullups, unconnected headers, or a successful Wi-Fi
test as proof that these external functions work.

## Record each board's new results

| Field | Value |
| --- | --- |
| Tester / date / board ID / PCB revision | |
| Firmware version / application MD5 / Wi-Fi MAC | |
| Supply setpoint / current limit / actual input current | |
| TP1 / TP7 / TP3 / TP5 / TP10 / TP2 | |
| Attached modules and wiring changes | |
| IP / BSSID / RSSI / host interface | |
| Test command and evidence filenames | |
| Pass / fail / not tested, with exact symptom | |

Save failures as well as passes. Keep credentials and binaries private; add
reviewed JSON/text evidence and a concise English result note to Git. Record
new tests under a new board/run label rather than overwriting this session.
