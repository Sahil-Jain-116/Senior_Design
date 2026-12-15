# New mainboard bench progress

Board identity: ESP32-S3 MAC `70:04:1D:AF:76:C0`.

## Wi-Fi

Group55 connection confirmed using the existing private credentials, without BSSID locking. Address during this run: `192.168.137.144`.

`newboard-network-results.json`: 100/100 HTTP echoes, 250/250 UDP echoes, five 1 MiB downloads verified byte-for-byte, and 90.75 seconds of soak without a reboot or a change in network join count. HTTP median RTT 37.34 ms; UDP median RTT 5.17 ms. Motors remained disabled throughout.

## Peripherals

The previously verified UWB was moved to the mainboard's right side and now responds on J15. Another UWB is attached to Urbana Pmod B. This second module has not answered AT queries, including after reloading the Pmod B bridge. Its actual power and wiring still need confirmation; this does not establish a failed module.

The user added the left ToF, external 6 V supply and left motor, then confirmed normal motor voltage, raised-wheel readiness and J12 encoder connection before the recorded jog.

## Installed bench firmware

Source: `../urbana-esp32-bridge/newboard_bench/`.
Build: `../urbana-esp32-bridge/newboard-bench-build/`.
Build log: `bench-build.txt`.

ECE445-BENCH-v1-UART retains Wi-Fi test endpoints, initializes both ToF and UWB interfaces, and reads quadrature encoders. UART0 commands: `i` status, `u` read-only UWB queries, `e` encoder counts, `q` issue a 4-second single-use token, `s` stop. Motion requires `!TOKEN,side,direction,duty` followed by newline (side 0 left / 1 right; direction 0/1; duty 1..76 out of 255). Each jog is capped at 350 ms, ramps over 80 ms, and stops on a driver fault, low battery estimate or incoming UART data. Both PWM channels and RUN are low at startup and after a jog. Motor control is not exposed by the HTTP endpoints.

The UART token is a bench interlock, not a substitute for checking physical readiness.

All four flash regions were written and verified successfully. After manual RESET the application identified as ECE445-BENCH-v1-UART, MD5 `d4cc36553561d1686ec4c488250b1271`, and rejoined Group55 at 192.168.137.144. RAM, heap and NVS checks passed.

Left ToF: chip ID 0xEBAA and initialization succeeded. Initial sample run contained 195 samples and zero valid range statuses; a flat target at a measured distance is pending. Right ToF is not connected.

Right UWB on J15: AT, version, configuration, PAN and report queries all answered. Configuration 7,1,1,1, PAN 1111, report 1. It continuously reported ranges to tag 0, around 95–99 cm; actual physical distance and peer identity remain unverified. No UWB configuration writes were sent. The second UWB on Urbana Pmod B still returned zero UART bytes in a later six-second read/query test.

The user confirmed normal motor supply voltage, left motor raised, and encoder connected at J12. One left motor jog at 51/255 (20%) ran for 350 ms and stopped normally, with encoder delta +149. RUN and both PWM outputs returned to zero, both fault inputs remained high, and the ESP32 did not restart. This is an unloaded functional check, not torque, current, accuracy or full-load qualification. Evidence: `left-jog-once-results.json`.

Urbana has been restored to Pmod A for continued mainboard testing. The mainboard's native USB is not used.

## Dual-motor and updated sensor checks

The user confirmed that both motors were raised, both encoders were connected, and both UWB modules were now on mainboard J14/J15 with no UWB remaining on Urbana Pmod B.

After the user changed the ToF angle, 131/131 left ToF samples had range status 0 and no I2C error. Readings were 69–74 mm, median 71 mm. This verifies valid readings, not absolute distance calibration. J15 answered all configuration queries and supplied 130 range reports during the capture; J14 supplied no UART responses or range reports.

Eight unloaded motor steps completed with normal timeout stops and no driver fault, reboot or Wi-Fi rejoin. Each step lasted approximately 350 ms including an 80 ms PWM ramp. Counts below are measured during the powered interval, excluding coast after RUN goes low.

| PWM duty | Direction setting | Left encoder delta | Right encoder delta |
| --- | --- | ---: | ---: |
| 26/255 (10.2%) | 0 | +1 | 0 |
| 51/255 (20.0%) | 0 | +147 | 0 |
| 76/255 (29.8%) | 0 | +298 | 0 |
| 51/255 (20.0%) | 1 | -200 | 0 |

Left encoder movement grows with PWM, and reversal changes the count sign. Direction settings are electrical directions, not verified vehicle forward/reverse. These brief accelerated moves are not steady-state RPM measurements. The opposite encoder did not change in any step.

Right motor/encoder functional validation failed to establish movement: all right counts stayed zero. Motor output stopped after each command. Whether the motor physically moved remains a user observation pending; a manual wheel turn with motor output off is being monitored before any higher-duty test. A successful test-script exit means the bounded commands and stops completed, not that the right motor passed.

Evidence: `dual-peripheral-angle-check.bin`, `motor-step-results.json`, `motor-step-results.csv`, `motor-step-uart.txt`.

## Current crossed encoder wiring

After wiring clarification, do not infer physical motor identity from the historical left/right labels. The user reported changing encoder connections without exchanging the motor power connections, and requested testing the present crossed configuration.

Using the present wiring, each motor output was commanded in both directions at 76/255 PWM for 350 ms, with a 1.5-second coast interval. Connector-indexed encoder deltas include that coast interval:

| Output | Direction | J12 delta | J13 delta |
| --- | --- | ---: | ---: |
| J9 | 0 | 0 | +514 |
| J9 | 1 | 0 | -474 |
| J10 | 0 | 0 | 0 |
| J10 | 1 | 0 | 0 |

J9 currently drives the motor whose encoder is on J13. J10 commands produce no detected motion. RUN and PWM return to zero; fault inputs remain high. This alone does not separate a J10 driver/output fault from a problem with its attached motor or power wiring. A controlled swap of ONLY the J9/J10 two-pin motor connectors, leaving present J12/J13 connections untouched, is still needed for that isolation. Earlier historical left/right labels must not be used as proof that this power swap occurred.

Evidence: `motor-current-cross-results.json`, `motor-current-cross-results.csv`, `motor-current-cross-uart.txt`.

## Confirmed motor-power connector swap

The user explicitly exchanged ONLY the motor connectors J9/J10, left encoder wiring unchanged, and powered the system back up. Urbana's Pmod A bridge was reloaded and verified. The same four bounded commands were repeated:

| Output | Direction | J12 delta | J13 delta |
| --- | --- | ---: | ---: |
| J9 | 0 | +517 | 0 |
| J9 | 1 | -491 | 0 |
| J10 | 0 | 0 | 0 |
| J10 | 1 | 0 | 0 |

Both motor/encoder assemblies now have demonstrated motion through J9: before the controlled swap J13 counted, after it J12 counted. Lack of motion stays with J10 in both directions. Investigation is therefore narrowed to the J10 drive channel (control signal path, driver power/configuration, soldering and output connector), rather than replacing either motor or encoder. The exact failed component has not been identified. All commands ended with RUN/PWM off and fault inputs high; absence of a fault flag does not establish a functional output stage.

Evidence: `motor-confirmed-power-swap-results.json`, `motor-confirmed-power-swap-results.csv`, `motor-confirmed-power-swap-uart.txt`.

## U3 rework retest

The user resoldered the suspected connection, reported normal cold continuity/adjacent-pin checks, and restored power. After reloading the Urbana Pmod A bridge, J10 was tested in both directions at 76/255 PWM for 350 ms each. Both J12 and J13 deltas remained zero in both directions, including the coast interval. The initial/final state checks passed, both fault inputs remained high, and RUN/PWM returned to zero. Motor-bus voltage was previously confirmed by the user; the ADC values in this run (battery estimate 7.435–7.445 V) are battery-side readings, not direct measurements of the 6 V motor rail.

Rework has not restored detected motion. Dynamic verification of U3 nSLEEP and EN/PWM at the chip is still needed before identifying a failed driver IC. Evidence: `j10-post-rework-results.json`, `j10-post-rework-results.csv`, `j10-post-rework-uart.txt`.

## Measurement firmware preparation

ECE445-BENCH-v2-UART was compiled and flashed at 0x10000 with successful write verification. App MD5: `9e2db9083abe91580fd815ae89a3e73b`. Bootloader and partition binaries were verified unchanged. Source/build: `../urbana-esp32-bridge/newboard_measure/` and `../urbana-esp32-bridge/newboard-measure-build/`.

The existing short jog commands remain available. A new `vTOKEN,mode` UART command provides a maximum 15-second measurement window: mode 0 raises RUN with both PWM outputs zero; mode 1 raises RUN and ramps J10 PWM to 76/255. A fresh single-use token is required, faults/low battery stop the window, and the host must send a dot keepalive at least every 800 ms. Any other UART byte stops the window. The host script sends keepalives every 200 ms and a stop byte on exit. This software mode has compiled successfully; on-board startup and timeout verification are pending manual RESET. No measurement window has been started yet.

First requested measurement: DMM DC voltage, black probe TP6, red probe U3 pin 3 (left row, third from top with pin 1 at upper left). Expected enabled voltage is near the 3.3 V rail. The user must place probes before the mode 0 window is started. Evidence/scripts: `flash-measure.txt`, `verify_measurement_start.py`, `run_measurement.py`.

After manual RESET, v2 startup/MAC/MD5 and disabled motor outputs were verified. With the user's probes ready, the first mode 0 measurement was started. At 1000 and 2000 ms, firmware reported RUN=1 and duty=0. It stopped early at 2029 ms with reason `fault_or_supply`; RUN and both PWM outputs were confirmed zero in the stop report, with both fault pins high at that instant. This combined reason can represent a latched transient fault edge or the sampled battery/logic check, so the precise cause is not yet determined. The intended 15-second window was not completed and was not retried. Evidence: `measurement-20261201-212726.json`, corresponding UART text, and `measure-early-stop-status.json`.

## Subsequent electrical measurements (user DMM readings)

Later mode 0 windows completed for 15 seconds. The user confirmed TP5 and U3 pin 3 rose to about 3.2 V while enabled and returned low afterward. With mode 1 active, U3 pin 1 read about 1 V DC, consistent with an average of a 30% PWM signal but not proof of waveform quality. J10 differential output read 0 V. One stop report immediately read back duty 76 with RUN=0; a follow-up explicit stop and status check confirmed RUN and both PWM pins zero (`j10-output-measure-stop-check.json`).

User confirmed continuity between U3 output leads and their corresponding J10 terminals. An initially reported output short was corrected by the user: with the motor removed, J10 terminal-to-terminal resistance was **25 megohms**, not near zero. No output short is established.

Mode 0 charge-pump measurements: C11 lower (VCP) relative to upper (VM) approximately -0.11 V; upper to TP6 approximately 6 V; lower to TP6 approximately 5.88 V during the subsequent enabled check. Thus no elevated VCP was observed at C11. User reported near-zero continuity for all four C10/C11-to-U3 pin connections; U3 pins 15/16 and pin 9 to ground also read near zero. Capacitor terminal resistances: C10 about 21 megohms, C11 about 190 kilohms. These in-circuit resistance readings do not validate capacitance or operation.

Next comparison point, verified against PCB coordinates: normal J9 driver U2's reservoir capacitor C6 at (80.5,120), rotated 90 degrees. Its upper pad 2 is VMOTOR_6V; lower pad 1 is CP_L_VCP. The requested comparison is red probe C6 lower, black probe C6 upper during a mode 0 window. No comparison window has been started yet. The failed component remains unconfirmed.

The C6 comparison window subsequently completed for 15 seconds with RUN high, both PWM outputs zero, and a verified timeout stop (`measurement-20261201-220050.json`). The user measured **+5 V across C6**. This supports an abnormal charge-pump branch on U3: corresponding C11 was approximately -0.11 V with VM at 6 V and VCP at 5.88 V. This comparison does not yet distinguish incorrect/open/damaged C10 or C11, a solder connection not detected by the continuity checks, or an internal U3 fault. Schematic values: C10 22 nF / 25 V; C11 100 nF / 50 V. In-circuit high resistance alone cannot qualify either capacitor. Recommended next isolation is checking actual capacitance with one terminal lifted, or substitution with known-good correctly valued capacitors, starting with C10, before replacing U3.

## U3 replacement restored J10 operation

The user replaced U3 and reported normal cold checks with the motor unplugged. After loading the Urbana bridge, the mode 0 window completed normally (`measurement-20261201-233159.json`). The user measured **5 V across C11**, showing restored charge-pump voltage. The user then confirmed the motor was reconnected at J10 with power off, power restored, wheels raised and probes removed.

Four bounded J10 tests completed successfully, each lasting 350 ms with a coast interval before the next command. The currently connected motor reports on J13; J12 did not change in any of these commands.

| Duty | Direction setting | Powered J13 delta | J13 delta including coast |
| --- | --- | ---: | ---: |
| 51/255 (20%) | 0 | -145 | -217 |
| 76/255 (29.8%) | 0 | -300 | -466 |
| 51/255 (20%) | 1 | +173 | +246 |
| 76/255 (29.8%) | 1 | +264 | +406 |

Both directions produced encoder movement, and increasing duty increased movement magnitude in each direction. All commands ended with RUN and PWM off, no reported driver fault, and verified stopped status afterward. This establishes unloaded short-duration motor/encoder functionality, not full-load or steady-state speed performance. The fault disappeared after replacing/resoldering U3; an internal fault of the removed IC versus a solder-joint defect was not independently separated.

Evidence: `j10-u3-replaced-results.json`, `j10-u3-replaced-results.csv`, `j10-u3-replaced-uart.txt`.

## Native USB recognition after user rework

After the user reworked USB, Windows enumerated the new mainboard as Espressif VID 303A / PID 1001, serial `70:04:1D:AF:76:C0`, native CDC **COM9**, plus its USB JTAG interface. All present matching PnP devices reported OK. Urbana remained COM3; COM7 belongs to the LG device.

COM9 opened successfully at 115200 with DTR/RTS deasserted and stayed open for a two-second read. No console bytes arrived, consistent with the current bench firmware placing its diagnostic output on UART0/COM3 rather than USB CDC. The UART0 status confirmed the matching MAC, v2 firmware, USB-present input low, and all motor outputs low. This verifies enumeration and port access in the current cable orientation; USB application round-trip, flashing, reverse orientation, and sustained USB reliability have not yet been tested. Evidence: `native-usb-after-rework.json`.

## Native USB firmware and renewed dual-UWB test

The user confirmed both UWB modules remain on J14/J15, but the Urbana-to-J20 UART wires have been removed. Therefore the initial empty COM3 capture was a disconnected console, not evidence of two failed UWB modules.

COM9 successfully performed esptool chip/flash identification with automatic boot entry/reset, then flashed and verified ECE445-BENCH-v3-USB. This variant preserves v2 test functionality and private Group55 credentials, moves diagnostic console I/O to native USB, and adds `p` for per-UWB byte/frame/error and idle-level diagnostics. It starts with motors disabled. Bootloader and partition layout were verified unchanged; only the application at 0x10000 was updated. Native USB application status/MAC/image-hash checks passed. Use COM9 and the v3 firmware identity for subsequent tests; older scripts that require v1/v2 or COM3 must be adapted before use. Sources/build: `../urbana-esp32-bridge/newboard_usb/`, `../urbana-esp32-bridge/newboard-usb-build/`.

The renewed test queried both ports. J15 answered AT, version, configuration, PAN and report queries: software v01_01_006, hardware v01_03_000, CFG 7,1,1,1, PAN 1111, report enabled. It supplied 196 range frames to tag 0, with example distances 76–77 cm. Peer identity and physical distance have not yet been verified. J14 received zero bytes, zero valid frames and zero rejected frames; its idle RX/TX levels were both high. No module configuration changes were sent.

The user was asked whether other UWB peers are powered nearby, and to swap the complete J14/J15 module connections with mainboard power and native USB disconnected. This controlled swap is pending and will distinguish a module/carrier UART fault from a mainboard-port fault. Evidence: `native-usb-chip-id.txt`, `flash-native-usb-bench.txt`, `usb-uwb-20261201-234056.json` and `.txt`.

## UWB controlled-swap result

The user confirmed the complete J14/J15 module connections were exchanged and that only these two UWB modules were powered nearby. In the follow-up native USB capture, J14 answered all five read-only queries with the same known anchor identity/configuration (7,1,1,1, PAN 1111) and delivered 194 range reports to tag 0. J15 did not answer and had no increase in its UART byte/frame counters during the observation interval. Its nonzero counters were cumulative history, not new replies during this test.

The no-response condition followed the module/associated carrier or harness from J14 to J15. Both mainboard UART ports have now communicated successfully with the known working anchor. With only the two modules powered, ongoing anchor-to-tag reports support operation of the radio link between these modules; physical distance accuracy remains unvalidated. The remaining issue is the serial communication of the module now on J15, including its carrier/harness wiring or module UART configuration. No UWB configuration was modified, and motors remained disabled. Evidence: `usb-uwb-20261201-234242.json` and `.txt`.

## Replacement J15 module and paired ranging

The user substituted another module on J15. Both ports then answered configuration queries. J14 retained CFG 7,1,1,1 (anchor 7); the replacement J15 was CFG 0,1,1,1 (anchor 0), PAN 1111, reports enabled. With two anchors there were no range reports. Evidence: `usb-uwb-20261201-234411.json`.

ECE445-BENCH-v4-USB was compiled, flashed via COM9, verified, and automatically restarted. It preserves the bench functionality and adds a bounded, whitelisted UWB command forwarding interface (`>side,AT-command` followed by newline); factory restore is not permitted by this interface. Source/build: `../urbana-esp32-bridge/newboard_uwb4/`, `../urbana-esp32-bridge/newboard-uwb4-build/`. Current firmware identity is v4, not v3; older exact-identity scripts must be updated before reuse.

An initial J15 AT query timed out after firmware installation (`uwb-pair-20261201-234759.json`). A subsequent test read both modules, temporarily changed J15 to CFG 0,0,1,1 (tag 0), and verified the readback. No RF reports appeared before a restart; both modules subsequently answered 50 AT queries each. Evidence: `uwb-pair-20261201-234827.json`.

Following the vendor SAVE/restart procedure, J15's tag-0 test configuration was saved and that module restarted. Its post-restart readback confirmed CFG 0,0,1,1. This is a persistent change from its recorded original anchor-0 configuration; J14 remains anchor 7. Both use PAN 1111, 6.8 Mbps, filtering on, reports on. Antenna delay was not changed.

The paired test then received 201 reports from EACH port in a 20-second observation window. Each side reported 73–78 cm, median 75 cm, for tag 0 / anchor 7. Both also passed 50/50 subsequent AT queries with no query retries/timeouts in that run. USB/MAC/image identity and stopped motor states were verified.

The user estimates the actual antenna separation as 30 cm. Accordingly, the observed median is about 45 cm too large. Radio and serial functionality passed this bench check, but distance accuracy has NOT passed. A measured longer line-of-sight baseline should be checked before changing antenna-delay calibration. Evidence: `uwb-pair-20261201-234919.json` and `.txt`, `flash-uwb4.txt`.
