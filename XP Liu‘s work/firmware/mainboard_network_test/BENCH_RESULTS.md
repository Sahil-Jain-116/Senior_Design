# Bare-mainboard bench results

The measurements below describe the v3 bench session. The subsequent v4 update
removes BSSID pinning at the user's request; see the follow-up at the end and
the current configuration in README.md.

## Setup and scope

- Robot v0.4 / ESP32-S3-WROOM-1-N16, MAC `70:04:1D:AF:76:A0`, 16 MB Flash.
- No motors, encoders, cameras, ToF, UWB, or external 6 V converter attached,
  as reported by the user.
- Mainboard powered externally. User reported CV mode with a 0.4 A current
  limit. This is a limit setting, not a measured operating current.
- User measured TP5 relative to TP6 at 0 V before network tests.
- Computer Qualcomm FastConnect 7800 adapter provides the 2.4 GHz Group55
  hotspot. Host IP `192.168.137.1`; tested board IP `192.168.137.244`;
  intended BSSID `EE:F2:3C:CB:A9:97`.
- Firmware v3 is locally pinned to that BSSID. Credentials and the pinning
  configuration are in the ignored `wifi_credentials.h`.
- Application MD5 `21edb68eb933df0d15b2fd5f0edd342a`, matching the installed
  application's self-calculated MD5 and the host build artifact.

## Completed functional checks

| Check | Observation | Limit |
| --- | --- | --- |
| Flash programming | ROM-only write verified by esptool; runtime application MD5 matches | Does not test all 16 MB or endurance |
| USB serial | Commands and diagnostic replies work on COM8 | Host/software test, not USB signal-integrity qualification |
| RAM | Two patterns over a 32 KiB allocation passed | Not a full RAM test |
| Heap | Startup integrity passed; free heap logged during load | Not long-duration leak qualification |
| NVS | Disposable key write, close/reopen, readback, and removal passed | Not a cold power-cycle persistence test |
| Wi-Fi association | Correct computer hotspot BSSID, DHCP address, approximately -30 to -36 dBm in recorded samples | Bench placement only |
| HTTP echo, v3 | 100/100 messages matched, sizes 1 to 4096 bytes | Local application protocol |
| UDP echo, v3 | 250/250 matched, sizes 8 to 1400 bytes; no observed loss or corruption | Small sample, not a reliability guarantee |
| Bulk transfer, v3 | Five 1 MiB downloads matched byte-for-byte | Application-level throughput 1.75 to 2.03 Mbit/s, not radio maximum |
| BLE GATT, v3 | 40/40 writes/readbacks matched, 8 to 128 bytes | No range or pairing-security test |
| BLE and Wi-Fi coexistence | 10 Wi-Fi status requests passed while BLE was connected | After correcting the v2 software configuration |
| USB removal | Windows device disappeared; Wi-Fi and BLE continued; VBUS_PRESENT_N became 1 | External power remained connected |
| USB reinsertion | VBUS_PRESENT_N returned to 0; serial communication available | Board had an intervening measurement-time power/reset event described below |
| I2C idle/scan | SDA=1, SCL=1, zero devices, zero scan errors | Expected with no external sensors; not a sensor test |
| Motor command GPIOs | RUN_REQUEST and both PWM read low throughout sampled status | Physical TP5 was user-measured separately; no motor actuation |
| Driver fault inputs | Both nFAULT inputs read high | Drivers lack the external 6 V supply; this is not a driver-health pass |

## Battery voltage sensing

User multimeter measurements: TP1 = 7.13 V, TP10 = 1.427 V, both relative to
TP6. Their ratio is approximately 4.997, consistent with the nominal loaded
divider ratio of 5. Around that measurement, the ADC reported approximately
1.413 V at its pin and a 7.065 V BAT_SW estimate, about 1% below the multimeter.
The measurements were not simultaneous. No calibration constant was applied.
Check more points and transients before using the reading for a battery cutoff.

## Failures and follow-up

1. Firmware v2 passed its initial Wi-Fi-only protocol tests and 90.56-second
   soak, but enabling BLE caused an `abort()` in `coex_core_enable`. Firmware
   v3 keeps Wi-Fi modem sleep enabled; BLE initialization and all 40 GATT echo
   tests then passed. The original failure remains recorded in `ble-enable.log`.
2. After the v2 crash, the board associated with a different Group55 AP,
   BSSID `88:C3:97:F7:12:5B`, receiving `192.168.31.35`. Firmware v3 pins this
   bench session to the computer AP. This pin must be removed or updated for
   the school's router; an SSID match alone does not identify the test AP.
3. During the first v3 stability soak, after all protocol/data checks passed,
   uptime reset and the board reported `POWER_ON`. The user said they may have
   disturbed the power connection while measuring. That is a plausible cause,
   not a confirmed diagnosis. The first v3 soak is recorded as FAILED and must
   not be summarized as a completely uninterrupted run.

The follow-up no-touch soak passed: 180.234 seconds, 288 HTTP status samples,
no HTTP errors, no uptime reset, no Wi-Fi join-count change, and all sampled
motor command GPIOs low. BLE was enabled near the beginning of this observation
and stayed enabled. A separate 180-second serial capture showed uninterrupted
heartbeat output, reaching uptime 275468 ms. Free heap decreased when BLE was
enabled as expected; no continuing collapse was observed.

This follow-up establishes a short stable bench run; it does not prove the
cause of the earlier `POWER_ON` event or long-duration reliability.

Additional lifecycle checks passed:

- The dedicated computer hotspot was off for approximately 21 seconds.
  The board logged `WIFI_DISCONNECTED` and rejoined the same BSSID about
  4.5 seconds after the hotspot-start operation completed, without rebooting.
  Windows assigned a new DHCP address, `192.168.137.6`.
- The original host checker tried the old IP and timed out. The preserved raw
  result records that harness error. `hotspot-recovery-verified.json` combines
  the captured disconnect/rejoin evidence with a successful follow-up query
  to the new IP, confirming MAC, BSSID, increasing uptime/join count, and low
  motor command GPIOs. The test script now follows the IP in the serial log.
- Serial `w` explicitly disconnected/reconnected Wi-Fi in approximately
  0.61 seconds in this run, without rebooting.
- Serial `r` caused the expected `SOFTWARE` reset. The application restarted,
  reran its self-tests successfully, and automatically joined the computer
  hotspot approximately 3.1 seconds after the command.

State at the end of the v3 tests: Wi-Fi online at `192.168.137.6`, motor command GPIOs
low, BLE off after the final software reset (enable with serial `b` when
needed). The computer's Group55 hotspot remains enabled for continued testing.

## Evidence

Reviewed copies of the raw logs and JSON are in
[`../evidence/session-mainboard/`](../evidence/session-mainboard/).
In that directory, the `.log` names below use `.txt` suffixes; file contents
are unchanged. See the [evidence index and integrity notes](../evidence/README.md).
The original local capture directory was
`C:/Users/xpliu/ECE445/tmp/mainboard-bringup-20261119/`:

- `network-v3-flash.log`: final application write and hash verification.
- `network-results.json`: initial v2 Wi-Fi-only tests.
- `network-v3-results.json`: v3 data tests passed; initial soak caught the reset.
- `ble-v3-results.json`: 40 BLE echoes and 10 concurrent Wi-Fi checks passed.
- `board-events.jsonl`: USB detection and reset snapshots.
- `serial-stability-v3.log`, `stability-v3-results.json`: follow-up observation.
- `hotspot-recovery-results.json`: original capture with old-IP host timeout.
- `hotspot-recovery-verified.json`: follow-up verification at the new DHCP IP.
- `lifecycle-v3-results.json`: explicit reconnect and software-restart checks.

## Not qualified

External peripherals, motor power/drivers, encoder counting, UART headers,
motor-enable reset waveforms, current regulation, load/thermal limits, rail
overshoot/ripple, full Flash/RAM coverage, RF range, and long-duration reliability
remain untested. A reboot after an accidental contact is not a controlled
cold-start or brownout test.

## Follow-up: remove hotspot lock (2026-11-20)

At the user's request, firmware v4 removes BSSID selection entirely and connects
using the existing Group55 SSID/password. The local BSSID macro and the optional
pinning example were removed. No credentials were changed or published.

Compilation, ROM-only application flashing, and data hash verification passed.
The board started successfully, connected to Wi-Fi, and replied over both COM8
and HTTP. The live Wi-Fi driver configuration reports `bssid_locked: false`.
The runtime application MD5 matches the host artifact:
`871fed912701b88a5cf2a705e3b4afea`. Motor request and both PWM GPIOs remain low.
The observed address was still `192.168.137.6`; this is a DHCP lease, not a fixed
address. Future Group55 access points can assign a different address.

Evidence: [`../evidence/v4-unlocked/`](../evidence/v4-unlocked/) contains copies
of the build/upload logs, serial capture, and verified HTTP status. The original
local directory was `C:/Users/xpliu/ECE445/tmp/mainboard-unlocked-20261120/`.
The full v3 load suite was not repeated for this narrow configuration change.
