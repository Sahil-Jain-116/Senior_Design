MAUWBM CARRIER - TWO-UP MOUSE-BITE PANEL
2026-10-29 / ECE445 Team 55

CURRENT APPROVED FABRICATION DESIGN
Two identical 32 x 40 mm carrier boards in one 66 x 40 mm panel.
1 row x 2 columns; 2 mm routed gap; TWO connection bridges.
Each bridge has a minimum 5 mm neck and two rows of five 0.6 mm NPTH holes.
Mouse-bite pitch is 0.9 mm, leaving 0.3 mm webs. Slot ends have 1 mm radius.
No copper or electrical connection crosses either bridge.
This supersedes the earlier three-up, 100 x 40 mm proposal.

FABRICATION SUBMISSION
Use UWB_Carrier_2up_Fabrication.zip, containing this panel's Gerbers and drills.
Customer-provided panel, one design repeated twice (not two different designs).
Panel array: 1 row, 2 columns. Full-panel size: 66 x 40 mm.
Two copper layers, FR-4, nominal thickness 1.6 mm.
Use the course standard color/finish/copper-weight options; no special finish
or component assembly is requested by this design.
Quantity 5 means FIVE FULL PANELS and yields TEN separated bare carriers.
Keep the mouse-bite bridges in delivery. Do not add V-cuts or panelize again.
Separate PTH and NPTH drill files are provided; use both.
The 0.8 mm plated slots are capacitor lead compatibility holes, NOT mouse bites.
The 0.6 mm non-plated holes are mouse bites; 3.2 mm NPTH holes are M3 mounts.
No paste/stencil files are supplied; these carriers are intended for hand assembly.

The course's panel-counting policy and panelization cost coverage remain
unconfirmed. The files have not been submitted, ordered or paid for.
Manufacturer engineering review and the course TA's order approval remain open.
Do not submit the root single-carrier fabrication/ files for this two-up order.

EDITABLE CAD
Open UWB_Carrier_2up.kicad_pro for the manufacturing panel.
The local footprint library is ../UWB_Carrier.pretty; keep the project folders
together. A_ and B_ reference/net prefixes distinguish the two independent
copies in native CAD. Printed designators remain the single-unit labels.
There is no separate panel schematic: the electrical source is the parent
UWB_Carrier.kicad_sch. Geometry/net correspondence was checked independently.
The source single-carrier PCB was not changed by panelization.

CHECKS
DRC.json: 0 PCB violations; 0 unconnected items.
Verification.json: both copies exactly match source pads, nets, tracks and vias;
only silkscreen legibility was adjusted, and no copper crosses breakaway gaps.
Export_Verification.json: independently parsed all seven Gerber layers and
both drill files; profile is 66 x 40 mm; 38 plated holes/slots and 24 NPTH holes.
Gerber_top.png / Gerber_bottom.png are renders of the exported manufacturing
files, not just native-editor screenshots. Colors are illustrative.
The independent reader accepts KiCad's G90 placement with a syntax warning;
missing paste-layer warnings are expected because no stencil is requested.
Parent schematic ERC and source PCB schematic parity both pass.

SEPARATION AND ASSEMBLY
Separate the BARE panel before soldering the UWB modules, capacitors or headers.
Use the two perforated bridges; remove bridge remnants and lightly smooth the
board edges to the original nominal 32 x 40 mm outline.
Assemble six carriers using the six existing purchased MAUWBM modules.
The remaining four bare boards are spares; they do not require additional parts.
Each carrier retains two 3.2 mm mounting holes, 25 mm center spacing.
The module antenna overhangs the individual board by 10.5 mm; assembled outline
is about 32 x 50.5 mm. Keep this antenna clear of the main board and metalwork.
Fit optional PWR/RUN LEDs with their 2.2k resistors, or omit each complete branch.
Both boards work without indicator parts. Optional reset: hold LOW at least 3 s.

POWER AND HARNESS
Supply from MAIN BOARD 3.3 V ONLY. No local regulator is present.
Main-board JP4 shunt stays fitted; J24 stays empty.
J1: 1=3V3, 2=GND, 3=module RX, 4=module TX, 5=RESET/WAKE, 6=NC.
The user accepted the direct-supply prototype with voltage qualification open.
Main DFR0570 is specified 3.3 V +/-0.1 V, while the module manual warns above
3.3 V. Local capacitors do not clamp sustained overvoltage. Qualify voltage,
startup/load transients, sequencing, actual capacitor fit and radio operation.

SOURCES
https://jlcpcb.com/capabilities/pcb-capabilities/
https://courses.physics.illinois.edu/ece445/lab/order-a-pcb.asp
Module manual and vendor footprint provenance are in the parent project.
