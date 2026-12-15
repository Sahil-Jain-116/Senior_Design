# Urbana UART bridge for mainboard diagnostics

This volatile FPGA configuration connects Urbana's FT2232 USB UART to PMODA
at 3.3 V logic levels. It does not change configuration flash, reset the ESP32,
or enable motor outputs. Reload it after an Urbana power cycle or PROG press.

## Wiring

Use the official connector diagram to identify the PMODA subsection:
https://www.realdigital.org/img/d3dc91cfe4c3bf1fcff4948f92660aa2.svg

| Urbana header contact | Robot v0.4 J20 contact | Purpose |
| --- | --- | --- |
| PMODA local pin 5, GND | 1, GND | Common ground |
| PMODA local pin 2, JA1_N / F15 | 2, board TX | Receive boot logs |
| PMODA local pin 1, JA1_P / F14 | 3, board RX | Optional transmit/flashing |

F14/F15 are FPGA package names identifying header signals, not places to
attach wires to the FPGA. PMODA numbering is local to its 12-pin subsection,
not the entire 30-contact connector. Do not connect a Pmod power contact.
With the mainboard component side up, ESP32 antenna upward, and USB at left,
J20 runs left to right: GND, TX, RX, RESET_OK, BOOT. Pin 1 has a square pad.

Start with only ground and board TX connected. Keep the mainboard's own USB
unplugged and power it from its verified external supply. Leave J20 pins 4/5
unconnected. The bridge must be programmed before connecting signal wires.
Avoid having one board drive an unpowered board. Keep both boards powered
when attaching the signal after ground, and remove signal wires before power
off. Use short leads and keep motors disconnected during diagnosis.

The mainboard routes J20 UART through U14, enabled by RESET_OK. No received
data alone does not prove the ESP32 is faulty; U14 and its soldering are also
part of the receive path.

## Temporary output-pin probe

`pin_probe.v` and `build_pin_probe.tcl` implement a separate diagnostic:
PMODA local pin 1 (F14) and local pin 3 (H13) are both driven continuously high,
while PMODA pin 2 (F15) still forwards mainboard TX to the computer. Disconnect
the mainboard RX wire and leave both probe outputs unloaded before loading.
This configuration cannot transmit UART commands. Compare the two header
voltages against PMODA GND; both should be near the 3.3 V I/O supply. Restore
the normal bridge before attempting esptool communication.

```text
vivado -mode batch -source SOURCE/build_pin_probe.tcl -tclargs OUTPUT/pin-probe
vivado -mode batch -source SOURCE/program.tcl -tclargs OUTPUT/pin-probe/pin_probe.bit
```

## Build and load

Run from a scratch directory; use absolute paths for SOURCE and OUTPUT.

```text
vivado -mode batch -source SOURCE/build.tcl -tclargs bridge OUTPUT/bridge
vivado -mode batch -source SOURCE/build.tcl -tclargs loopback OUTPUT/loopback
vivado -mode batch -source SOURCE/program.tcl -tclargs OUTPUT/loopback/loopback.bit
```

With no mainboard attached, test exact serial echo at 115200 baud, 8N1, no
flow control. This internal loopback verifies PC/USB/FTDI/FPGA only; it does
not verify the Pmod contacts or mainboard. Then load the actual bridge:

```text
vivado -mode batch -source SOURCE/program.tcl -tclargs OUTPUT/bridge/bridge.bit
```

Do not interpret echoed host data in loopback mode as mainboard communication.
Open the serial capture before pressing mainboard RESET. Capture ordinary
boot first, then hold BOOT, press/release RESET, and release BOOT to capture
download mode. No DTR/RTS automatic reset is wired.

Sources:
- https://www.realdigital.org/doc/496fed57c6b275735fe24c85de5718c2
- https://www.realdigital.org/downloads/1f07b1146ec59e165634a5b6c782a17d.txt
- https://www.realdigital.org/downloads/064514e67fbab05a00650ce69af02486.pdf
- https://docs.espressif.com/projects/esptool/en/latest/esp32s3/advanced-topics/boot-mode-selection.html

Session-specific build, programming, and validation records are saved outside
the repository in `tmp/mainboard-uart-20261201` at the workspace root.
