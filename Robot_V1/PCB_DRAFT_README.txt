PCB draft notes | 2026-10-02
Historical report translated into English; status and results retain their original date.

Open Robot_V1.kicad_pro and its PCB editor, or open Robot_V1.kicad_pcb directly.
This is a functional placement draft without signal routing, not a fabrication-ready PCB.

Completed
- 150 x 110 mm two-layer outline with four 3.2 mm/M3 non-plated mounting holes.
- Imported all 96 schematic footprints from the actual KiCad netlist, including the temporary F1 placeholder.
- Two 22-pin DevKit sockets: 2.54 mm pitch, 22.86 mm row spacing; antenna toward the board edge and space for USB plugs.
- Dual drivers/outputs on the right, battery/external converters at the rear, sensors/UWB at the front.
- Two UWB, two ToF, and an 18-pin removable camera interface. Modules connect through short harnesses, rather than all mounting directly on the board.
- Bottom ground reference zone and antenna keepout; ground continuity and return paths still require verification after routing.
- U2/U3 use the project-specific DRV8874_PWP0016J_Thermal footprint.
  TI PWP0016J/4223595B dimensions: signal pads 1.5 x 0.45 mm, row spacing 5.8 mm, pitch 0.65 mm; thermal copper 3.4 x 5 mm, solder-mask opening 2.46 x 3.55 mm.
  Paste windows are preliminary. Via filling/tenting and stencil openings must be reviewed against the manufacturer's process.
  Source: https://www.ti.com/lit/ds/symlink/drv8874.pdf

Check results (not an all-clear DRC result)
- PCB pad nets match 335 schematic pin mappings.
- Zero reported component-overlap, copper-clearance, board-edge, and silkscreen violations in the recorded draft.
- 239 unrouted items remain because signal routing has not started.
- One schematic/PCB footprint mismatch remains: F1 has no selected schematic footprint. A two-position terminal is only a space placeholder, not a selected fuse holder.
- No exclusions were used to hide those issues. Full report: review/PCB_DRC_draft.rpt.
- Zero signal tracks. A ground zone does not imply that all ground pins are connected.

Required follow-up
1. Select the exact F1 fuse/holder; the placeholder is not releasable. Verify the full SS54 manufacturer part number, losses, thermal behavior, and current rating.
2. Confirm the F970 plate, 6 V/5 V converters, connector MPNs, crystal load capacitance, and electrolytic dimensions.
3. Measure DevKit underside clearance, socket height, USB clearance, and chassis hole locations; check with a 1:1 print.
4. Design the UWB adapter PCB. J14/J15 do not implement the bare MAUWBM 2.2 mm pad pattern.
5. Test loaded motor starting, LDO transient response/temperature, encoder levels, and camera timing.
6. Route driver loops, thermal paths, power, and digital signals; resolve unrouted nets and placeholders, then run full DRC.

Fine-pitch settings: U4 pad-local clearance 0.15 mm; default elsewhere 0.2 mm. No fabricator capability has been selected.
The input schematic remains v0.2. tools/build_pcb_draft.py overwrites the PCB; back up manual edits first.
The earlier schematic/netlist remain in archive/v0.1. This revision changes the DRV8874 footprint, not the driver IC.
No Gerber/drill order package or procurement submission was produced by this draft step.
