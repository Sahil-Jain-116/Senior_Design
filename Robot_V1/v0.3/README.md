# Robot V1 v0.3 — PROTO1

Updated 2026-10-08. The native KiCad schematic and routed two-layer PCB in this
directory match. **Owner-authorized first prototype fabrication: five bare PCBs and a top stencil.** The root
Robot_V1 PCB is historical v0.2; do not use it for this revision.

Open **Robot_V1.kicad_pro** in KiCad 10. The board is 100 × 100 mm with four
M3 holes on a 92 × 80 mm pattern, front-side parts, outward terminals and an
overhanging ESP antenna. Allow enclosure clearance beyond the PCB. There are
153 schematic components and four board-only mounting holes.

## Deliverables

- Native schematic, PCB, project and local symbol/footprint libraries.
- [BOM spreadsheet](BOM_PROTO1.xlsx) and [BOM CSV](BOM_PROTO1.csv), with sourcing status and DNP notes.
- [14-page schematic PDF](review/Robot_V1_v0.3_large_print.pdf); Robot_V1_v0.3.pdf contains the same updated pages.
- [PCB layer/assembly PDF](review/PCB_Layers_PROTO1.pdf).
- [Angled 3D preview](review/PCB_3D_PROTO1.png), plus top and bottom previews.
- [Engineering review](review/PCB_Review_Report.txt), [bring-up instructions](review/Assembly_and_Bringup.txt), [harness pinout](review/Harness_Pinout.csv).
- manufacturing_PROTO1/ and Team55_Robot_V1_v0.3_PROTO1.zip: inspected first-prototype fabrication exports.
- stencil_PROTO1/Robot_V1_Default_F_Paste.gtp: top stencil for the default BOM,
  with all six DNP resistors omitted; included in the same ZIP with its preview
  and outline reference. No bottom stencil is required.

## Circuit and interfaces

Retains external 6 V, 5 V and 3.3 V converters, ESP32-S3-WROOM-1-N16, dual
DRV8874, hardware NC stop loop, watchdog/rearm latch, dual UWB UART, two ToF
headers and two central independent ESP camera module headers. The N16 GPIO map is not
interchangeable with an N8R8 DevKit.

U14 isolates battery/current ADCs. U15/U16 isolate peripheral/debug data paths;
MCU and peripheral supervisors qualify connection. ToF shutdown pull-ups now
use the MCU rail; ADC capacitors are before isolation. Nominal current ADC
gain is about 0.479 V/A and initial current limit about 1.49 A. Calibrate these;
do not use the earlier revision's firmware constants.

F1 is off-board before J1. J3/J4/J19 are custom converter harnesses: 1/2 feed
input/ground, 3/4 return regulated output/ground. Never apply battery voltage
to pin 3. Generic terminals must match the full footprint and current rating.
USB VBUS is detection only. UART debug requires MCU/PER power and open-drain
reset/boot controls. Use the harness file before wiring.

Camera headers J22/J23 and jumper headers JP1/JP2/JP3 are fitted. Power shunts
and UART selector shunts are absent by default; R44/R45 and encoder pull-ups
R11..R14 remain DNP. Both cameras can stream independently over Wi-Fi after
combined 5 V load qualification. JP3 selects only one camera UART; J20 external
UART debug must be disconnected. GPIO36 and camera pin 5 are NC. See
[directional layout and camera wiring](review/Directional_Layout_Review.txt).

## Verification and release boundary

Digital results: **0 ERC violations, 0 PCB DRC violations, 0 unconnected items
and 0 schematic parity issues**. Independently checked 485 connected pins and
199 critical assertions. Results and the four existing ignored ERC categories
are recorded in review/Verification.txt, ERC.json and PCB_DRC.json. The review
report also lists the five existing ignored DRC categories; no individual DRC
exclusions are configured. Actual
manufacturing files were independently parsed/rendered; see Manufacturing_Check.json.
The 2026-10-05 simulation results and restart checkpoint are historical.

The owner accepted the first five-board prototype iteration on 2026-10-08.
See [prototype release](review/Prototype1_Release.txt) for scope and open risks.
Confirm fabricator DFM and stencil options during TA order processing. Verify
physical component/harness matches before assembly and powered testing.
After assembly, perform the injection, sequence, regeneration, thermal, safety,
USB and RF measurements listed in the report. Digital checks do not prove
hardware performance. Use the default-population stencil in stencil_PROTO1/;
the full native paste artwork still includes DNP apertures. No fabrication
order was placed.

## Editing and reproduction

Local libraries use ${KIPRJMOD}. Standard 3D models require KiCad 10 libraries;
the watchdog includes a local approximate envelope, not vendor mechanical CAD.
Vendor originals and procurement records are unchanged and do not establish
delivered inventory.

Edit native files normally. ../tools/build_v03.py is a guarded schematic
generator, not a background synchronizer. It refuses changed manifest hashes;
preserve/reconcile manual edits before regeneration. It does not overwrite the
final PCB. Seed/routing scripts write temporary work boards. The final native
board is authoritative, and the restart checkpoints are historical.

../tools/verify_v03.ps1 repeats native and bounded DC checks.
check_v03_manufacturing.py and build_v03_stencil.py require gerbonara and CairoSVG.
Run build_v03_stencil.py after PCB or population edits and before packaging.
The BOM spreadsheet
builder uses the bundled artifact-tool runtime. After any native edit, repeat
checks and regenerate PDFs, previews, manufacturing exports and hashes.
