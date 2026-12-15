ROBOT V1 v0.4 / PROTO2 - ASSEMBLY SIMPLIFICATION
2026-10-22 / UIUC ECE445 Team 55

Open Robot_V1.kicad_pro in KiCad 10. This is the new active CAD revision.
It was derived from the implemented v0.3 native project, not the earlier root
v0.2 board. All v0.3 native input hashes are preserved and checked.

LATEST REVIEW - PREFLIGHT / NO CAD GEOMETRY CHANGE
Read review/preflight/Report.html and Bench_Test_Plan.txt before release review.
Power/reset, motor, thermal, interface and copper estimates are scoped analyses;
they do not establish complete robot operation. UWB supply compatibility and
physical qualification remain open. IMODE=GND is fixed off-time regulation;
the earlier cycle-by-cycle description was corrected. Vendor-model convergence
failed and is explicitly not counted as a pass. The user has a scope, current-
limited supply and electronic load. Temperature/current probes may be needed
for assembled-board thermal and winding-current tests.
Latest full archive: ../Team55_v0.4_PREFLIGHT_REVIEW_Project.zip.
The previous CAP-UNIVERSAL package remains unchanged at ../Team55_v0.4.zip.

LATEST MECHANICAL UPDATE - CAP-UNIVERSAL
C1/C8/C13 positive pads retain 0.8mm round holes. Negative pads now have
0.8 x 1.8mm plated slots, accepting 2.5/3.5mm lead spacing. User-held
470uF/16V parts are reported as D6/P2.5mm. Original D8/P3.5 alternatives fit too.
The 3D preview retains the maximum D8/P3.5 option, not a measured held-part model.
Exact capacitor series, ESR, ripple and stock quantity remain unknown. School
availability is not confirmed. See review/Capacitor_Fit.txt and its check report.
Previous native CAD is in ../v0.4_history/Before_CAP_UNIVERSAL/; previous full
archive is ../Team55_v0.4_SBM1040_Project.zip. Use the latest CAP_UNIVERSAL package.

LATEST CIRCUIT UPDATE - SBM1040 DIODE AND SHARED UWB SUPPLY JUMPER
JP4 normally connects main 3.3V to both UWB modules. J24 provides 5V/GND/
UWB_VCC for future external regulation with JP4 removed. UART is deliberately
not isolated; do not run with one side unpowered or hot-plug the shunt. See
review/Functional_Verification.txt for wiring, 38 scoped checks and open items.
D1 is free-school-stock SBM1040-13-F (10A/40V), in a new three-pad POWERMITE3
footprint. The bottom cathode pad needs reflow. Paid SSC54 diodes remain spares.
See review/Diode_Qualification.txt and Diode_Checks.json. Nominal component
rating does not establish board continuous current; thermal testing remains.
User confirmed USB-C, ESP32 and buttons against v0.3; geometry is unchanged.
Previous CAD: ../v0.4_history/Before_SBM1040/ and
../Team55_v0.4_UWB_JUMPER_Project.zip.

PRESENTATION / FIT REVISION - PAD-FIT4
DFR0570/DFR0753 now use direct-solder SMD lands based on user-supplied 22 x 16mm
and 24.5 x 20mm outlines and rectified underside photos. No locating pegs or
module-support holes. Black has a fifth isolated diagonal fixing solder land.
mechanical/pad_fit4_thin/ contains corrected raised-pad STL coupons and checks.
The user confirmed dimensions and PCB pad/voltage mapping with a fit photo.
PAD-FIT3 meshes had mirrored Y coordinates (including digits); do not reprint
them. Only STL handedness changed; native PCB module coordinates are unchanged.
See review/Pad_Fit_User_Check.txt for the limited scope of this confirmation.
RESET moved below BOOT to free the upper-left assembly area. All 77 resistors,
capacitors, ICs, transistors and diode have value/model labels; DNP is explicit.
USB remains data/debug only by user decision; use external main power.
UWB sensors mount on the chassis left/right; J14/J15 sit on the corresponding
mainboard edges. ToF sensors mount at the front; J17/J18 sit on the front edge.
The prior checked v0.4 layout is preserved in ../v0.4_history/Before_PAD_FIT2.zip.

DELIVERABLES
  Robot_V1.kicad_sch / V04_*.kicad_sch: cover and ten functional sheets.
  Robot_V1.kicad_pcb: fully routed 140 x 120 mm, four-layer board.
  Robot_V1.pretty / Robot_V1.kicad_sym: project-local libraries.
  review/Schematic.pdf: complete circuit drawings.
  review/PCB_Layers.pdf: assembly drawing and copper-layer plots.
  review/PCB_Top.png: populated default-variant preview.
  BOM.csv / Inventory_Reconciliation.csv / Removed_Components.csv.
  GPIO.csv / Connections.csv: current firmware and harness reference.
  Engineering.txt: calculations, assembly, operating limits and open checks.
  manufacturing_PROTO2/: Gerbers, plated/unplated drills, drill report.
  Team55_v0.4_PROTO2_Gerbers.zip: bare-board manufacturing package.
  stencil_default/: top stencil with all DNP locations omitted.
  assembly/SMT_Default_Positions.csv: placement aid, not a PCBA order.
  review/ERC.json / DRC.json / Independent_Checks.json: actual CAD results.

DECISIONS IMPLEMENTED
Two onboard DRV8874 retained. External watchdog, ARM pulse, fault latch and
current telemetry removed. Battery measurement and driver current regulation
retained. Reset supervisor plus AND gate qualify RUN_REQUEST; hardware defaults
to motors disabled. A fresh START command is a REQUIRED firmware behavior, not
something a passive circuit can authenticate. Firmware is not present here.

One DFR0570 supplies main 3.3 V. DFR0570 and DFR0753 solder directly onto the
main board. Their photo-derived footprints require the supplied print-fit test.
The larger DFR0946 stays on the chassis. Master switch and external battery fuse
remain; there is no emergency-stop connector.

Both motors/encoders, two UWB, two ToF, USB-C and UART are retained. The purchased
ESP32-CAM is an independent camera/controller, connected with a custom 5-wire
power/UART harness. It does not connect a raw camera ribbon to the main ESP32-S3.
Camera B and spare I2C retain footprints and wiring but are default DNP.

REDUCTION (same counting method, references include unpopulated options)
                                   v0.3       v0.4
  Total schematic references        153        110
  Fitted physical items (*)         135         91
  Resistors, including DNP            61         37
  Distinct nominal resistor values   11          6
  Capacitors, including DNP           33         24
  Distinct nominal capacitor values   7          6
  (*) Excludes bare test pads, loose shunts, mounting hardware and offboard parts.
      v0.4 includes its two newly board-mounted power modules. Whole-system
      component reduction is not identical to this main-board comparison.

All default 10k resistors are axial THT; common 100n decouplers are 1206.
Purchased precision resistors and special capacitors stay 0805. Driver charge-
pump capacitors, bulk capacitance and critical bypasses have not been deleted
merely to reduce counts. Fine-pitch ICs and USB-C remain suitable for reflow.

INVENTORY
Default three-board usage does not exceed any recorded paid quantity. Unused
paid parts remain spares, including 2.87k/8.2k/47k/49.9k resistors, the 3-input
gate, flip-flop and external DRV carriers. The TPS3431 was only quoted, not bought.
Free pickup changes and camera-B shortages are explicit in Engineering.txt.

STATUS AND LIMITS
CAD is routed and passes the supplied checks. This is an engineering prototype,
not a physically validated production release. No boards were ordered. Before
ordering, confirm remaining terminals/harness and actual four-layer stackup.
Before connecting UWB, resolve the supplier's strict 3.3 V wording against the
DFR0570's 3.3 +/-0.1 V output specification (see Engineering.txt). Supply thermal
and motor-stall tests remain open. Do not equate zero DRC errors with validation
of these operating limits.

EDITING AND RECHECKING
Edit native CAD normally. Regenerate checks and plots with tools/export_v04.py
using KiCad 10 Python and --cli pointing to kicad-cli. Then run tools/check_v04.py
tools/check_v04_diode.py, tools/check_v04_capacitors.py and
tools/verify_v04_functional.py; check_v04_exports.py reads the Gerbers.
Paths are relative to Robot_V1; scripts live in ../tools/. parts_v04.py refreshes
the inventory tables from the current BOM and the recorded procurement ledger.

The other *_v04 development scripts are historical construction stages. They
are guarded with --rebuild-draft because running them can overwrite final
placement/routing or reintroduce a temporary layout. They are not a one-command
release build. Router intermediates are not needed to open/edit the deliverable.

Board and schematic checks contain no per-item exclusions. The JSON reports
list KiCad's disabled check categories, so the scope of 'zero issues' is visible.
The independent audit checks 383 connected pins, physical pad/net mapping,
critical control/power connections, DNP agreement, paid stock and old-file hashes.
