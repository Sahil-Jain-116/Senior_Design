"""Publish current draft navigation and explicitly date superseded review evidence."""
from pathlib import Path
if (Path(__file__).resolve().parents[1]/'v0.3/review/Prototype1_Release.txt').exists():
    raise SystemExit('PROTO1 is released. Edit native files and release-aware tools; this historical generator is disabled.')
ROOT=Path(__file__).resolve().parents[1]/'v0.3'
(ROOT/'README.md').write_text('''# Robot V1 v0.3 — DRAFT

Updated 2026-10-08. The native KiCad schematic and routed two-layer PCB in this
directory match. **Not approved for fabrication or assembly order.** The root
Robot_V1 PCB is historical v0.2; do not use it for this revision.

Open **Robot_V1.kicad_pro** in KiCad 10. The board is 100 × 100 mm with four
M3 holes on a 92 × 80 mm pattern, front-side parts, outward terminals and an
overhanging ESP antenna. Allow enclosure clearance beyond the PCB. There are
153 schematic components and four board-only mounting holes.

## Deliverables

- Native schematic, PCB, project and local symbol/footprint libraries.
- [BOM spreadsheet](BOM_DRAFT.xlsx) and [BOM CSV](BOM_draft.csv), with sourcing status and DNP notes.
- [14-page schematic PDF](review/Robot_V1_v0.3_large_print.pdf); Robot_V1_v0.3.pdf contains the same updated pages.
- [PCB layer/assembly PDF](review/PCB_Layers_DRAFT.pdf).
- [Angled 3D preview](review/PCB_3D_DRAFT.png), plus top and bottom previews.
- [Engineering review](review/PCB_Review_Report.txt), [bring-up instructions](review/Assembly_and_Bringup.txt), [harness pinout](review/Harness_Pinout.csv).
- manufacturing_DRAFT/ and Team55_Robot_V1_v0.3_DRAFT.zip: inspected exports, not an approved order package.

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

Before the first prototype order, close component/harness pinouts, footprints,
power budget, circuit/mechanical review and fabricator DFM gates with the TA.
After assembly, perform the injection, sequence, regeneration, thermal, safety,
USB and RF measurements listed in the report. Digital checks do not prove
hardware performance. Full paste artwork includes DNP apertures; mask them
or make a population-specific stencil. No fabrication order was placed.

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
check_v03_manufacturing.py requires gerbonara and CairoSVG. The BOM spreadsheet
builder uses the bundled artifact-tool runtime. After any native edit, repeat
checks and regenerate PDFs, previews, manufacturing exports and hashes.
''',encoding='utf-8')
for name,prefix in [
 ('review/Pre_PCB_Checklist.txt','HISTORICAL CHECKLIST - 2026-10-05\nSuperseded by PCB_Review_Report.txt (2026-10-08). Original content follows.\n\n'),
 ('simulation/Report.txt','HISTORICAL SIMULATION - 2026-10-05 SCHEMATIC\nThe 2026-10-08 isolation/PCB revision changes this circuit. Old pass counts\ndo not validate current hardware. See ../review/PCB_Review_Report.txt and\n../review/Power_Bounds.json. Original report follows unchanged.\n\n'),
 ('review/PCB_V03_PAUSE_CHECKPOINT_2026-10-08.md','Historical restart checkpoint. Work resumed and the routed DRAFT is now\nRobot_V1/v0.3/Robot_V1.kicad_pcb. For current results see PCB_Review_Report.txt.\nThe work boards below remain historical and must not be fabricated.\n\n')]:
    p=ROOT/name;s=p.read_text(encoding='utf-8')
    if not s.startswith(prefix):p.write_text(prefix+s,encoding='utf-8')
print('Current README and historical-evidence labels updated')
