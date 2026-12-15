"""Record the user's latest decisions and inventory evidence for this draft."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
(ROOT/'README.txt').write_text('''MAUWBM CARRIER - ROUTED REVIEW DRAFT
2026-10-29 / ECE445 Team 55 / six identical boards

LATEST FABRICATION CHANGE
User approved TWO carriers per panel, joined by TWO mouse-bite bridges.
The completed 66 x 40 mm panel is under panel_2up/.
Use panel_2up/fabrication/ or UWB_Carrier_2up_Fabrication.zip for the panel order.
The root fabrication/ files describe ONE carrier and are retained as reference.
The earlier three-up proposal is superseded and is not manufacturing data.

ENTRY POINT
Open UWB_Carrier.kicad_pro in KiCad 10.
UWB_Carrier.kicad_sch: electrical schematic.
UWB_Carrier.kicad_pcb: routed two-layer review PCB with ground pours.
review/UWB_Carrier.svg: schematic preview.
review/Placement.svg: placement proposal.
fabrication/: exported Gerbers and separate PTH/NPTH drill files.
panel_2up/README.txt contains fabrication settings and quantity interpretation.
Five full panels yield ten bare carriers; only six assemblies are currently needed.

LATEST USER DECISIONS (SUPERSEDE THE EARLIER 5 V PROPOSAL)
- Use main-board 3.3 V directly. No local LDO.
- Keep main-board JP4 shunt fitted. Leave J24 open.
- NEVER apply 5 V to these carriers. No 5 V conversion link is authorized.
- Keep the unresolved module supply-voltage qualification documented.
- Two-layer, approximately 32 x 40 mm board, two M3 mounting holes, and
  straight 1x6 2.54 mm header are accepted as the layout direction.
  User subsequently accepted the final 32 x 40 mm PCB, 32 x 50.5 mm assembled
  outline, 25 mm hole-center spacing, and header/antenna orientation.
- Electrolytic footprint must support 2.5 and 3.5 mm lead pitch.
- LED color is unrestricted. Use free-stock red 1206 indicators.
- Keep only PWR and RUN indicator branches; omit TX/RX LEDs and resistors.
- User confirmed the vendor product matches and the manual numbered photo
  shows the module BACK. In top assembly view, supply pins 1/2 are on RIGHT.
- Free-stock parts can be requested again if needed; avoid extra purchases.
- Two-up mouse-bite panel approved; school counting/charges remain unconfirmed.

CIRCUIT
J1 pins: 1=main 3.3 V, 2=GND, 3=host TX/module RX, 4=host RX/module TX,
5=RESET/WAKEUP, 6=NC. This matches main-board J14/J15 order.
Module: supply pins 1/2; grounds 7/8/16; RX15; TX14; RESET/WAKEUP11.
Reserved module pins 3/4/10 and unused indicator pins 12/13 are unconnected.
C3=100 nF X7R, same 1206 hand-solder footprint as current main board.
C4=100 uF electrolytic, same style of slotted radial footprint as main board,
supporting 2.5/3.5 mm pitch and an 8 mm maximum body diameter. Stock parts
must fit this envelope; their voltage, lead diameter and height still need checking.
PWR/RUN LEDs and 2.2k 0805 series resistors are separate optional branches.
Both may be omitted without interrupting UART or module supply.
PWR means supply present. RUN blink intervals: configuration about 1 second,
working about 0.1 seconds; Tag sleep is an exception. It does not prove ranging.
Optional reset button reuses the main-board PTS645 footprint. Hold LOW >=3 s.
Main-board Q1/Q2 already provide open-drain reset. No main-3.3 V pullup is added.
J2 represents SWD measurement/programming pads, not a required fitted connector.

LAYOUT FOR USER REVIEW
PCB: 32 x 40 mm, 2 layers, 1.6 mm nominal thickness.
Module top extends 10.5 mm beyond the PCB; assembled outline 32 x 50.5 mm.
The vendor package antenna boundary lies 0.3 mm beyond the PCB edge.
Two 3.2 mm M3 holes: centers (3.5,36.5) and (28.5,36.5) mm from top left.
Hole center spacing is 25 mm. User accepted this mechanical envelope and direction.
C3 is next to module supply pins at the top right, away from the reset button.
C4, optional indicators, SWD pads and reset button are below the module.
J1 is at the bottom edge, pin 1 on the left in top assembly view.
J2 left-to-right: V=3V3, G=GND, C=SWCLK, D=SWDIO. These are bare test pads.
Keep the protruding antenna clear of the main PCB, wires and mounting metal.
RF clearance in the assembled robot and capacitor height remain to verify.

MODULE FOOTPRINT EVIDENCE
The user explicitly identified the manual pin photograph as the BACK face.
The package is derived from the official Makerfabs Eagle board, with its
pad numbering remapped to the manual. See review/Module_Pad_Map.json.
The vendor numbering cannot be copied directly into the manual-numbered symbol.
The original vendor file is preserved in sources/; provenance and pin mapping
findings are in review/Vendor_Footprint_Findings.txt.
No independent STEP model was found in the official source repository.
Footprint geometry is present; a photorealistic 3D module is not required for routing.
Native module and SWD footprints have exposed pads but no paste apertures.
The owner subsequently requested a separate SINGLE-UNIT TOP STENCIL including
all 16 module pads and 14 small-component pads. Use stencil_single/fabrication/
or UWB_Carrier_Single_Stencil.zip, not the native board's paste layer.
stencil_single/UWB_Carrier_Single_Stencil.kicad_pcb is an artwork derivative;
it does not replace the electrical PCB or the two-up fabrication panel.
See stencil_single/fabrication/README_STENCIL.txt for the exact inclusion list
and unresolved foil/frame and module thermal-process parameters.

ELECTRICAL QUALIFICATION STILL OPEN
Main PS1 is the DFRobot DFR0570 buck module, specified 5.5-28 V input,
3.3 V +/-0.1 V output, <50 mV peak-to-peak full-load ripple and 2.4 A PEAK.
The manufacturer product page does not identify the internal controller IC.
The saved user photograph is the module underside; it cannot identify that IC.
Do not infer a continuous 2.4 A PCB rating or a guaranteed 3.3 V maximum.
https://www.dfrobot.com/product-1767.html

The MAUWBM manual warns against supply above 3.3 V. The user's observation
that modules worked at 3.4 V does not establish the manufacturer's operating
range. The user has explicitly chosen direct main-board supply for the prototype
with this verification item retained. Measure DC voltage at module pads,
startup overshoot, radio-load transients and motor-load disturbances.
Capacitors reduce local supply disturbances; they do not clamp sustained
overvoltage or replace a regulator. Keep UART logic/power-sequence/back-power
qualification open. Do not power only one connected side without qualification.
The LED resistor candidate gives low indicator current, but check actual
brightness and permissible module indicator-pin loading before populating.

PARTS AND VERIFICATION
See Free_Parts_Review.txt. Catalog presence is not a live stock count.
No purchase or school request was submitted. Existing main-board files are unchanged.
The schematic is checked by KiCad ERC and an independent pin/net comparison.
See review/DRC.json for PCB geometry, connectivity and schematic parity results.
See panel_2up/Verification.json and Export_Verification.json for independent
panel duplication/isolation checks and actual Gerber/drill-file parsing.
Passing CAD checks does not complete power, physical assembly or RF qualification.
Generator scripts refuse to overwrite manually changed generated CAD files.
''',encoding='utf-8')
(ROOT/'Free_Parts_Review.txt').write_text('''FREE PARTS REVIEW - SIX DIRECT-3.3 V MAUWBM CARRIERS
2026-10-29. Local catalog snapshots, not a live inventory count.

SOURCES
A: ../procurement/sources/ECE445_Fall2026.xlsx / Eshop SMD Inventory
B: ../procurement/ECE445_Free_Parts_Request_2026-10-05.xlsx / Order Form
C: ../../../NAS-Codex-Records-2026-10-08/Self-Service-Inventory-2026-10-13.xlsx
D: ../../../NAS-Codex-Records-2026-10-08/ECE445-purchase-update-2026-10-13.txt
E: ../v0.4/BOM.csv and ../v0.4/Inventory_Reconciliation.csv

CORE PARTS, SIX-BOARD TOTALS
MAUWBM: 6 existing purchased modules. These are the same six already allocated
to the robots, not six additional modules.

100 nF X7R 50 V 1206: 6.
  A B23:E23 lists AVX12065C104JAT2A. Main-board BOM calls it 12065C104JAT2A.
  Same main-board hand-solder land pattern. Obtain six beyond main-board needs.
  Free 0805 alternative CC0805KRX7R9BB104 exists at A B14:E14, but is not
  selected because the user prefers main-board-style packages.

100 uF electrolytic: 6, rated at least 6.3 V; 16/25 V catalog candidates.
  C 'Capacitors' B157:K158: cabinet 6, drawer 7, 16 V / 25 V candidates.
  Chosen footprint accommodates 2.5/3.5 mm lead pitch, body D<=8 mm,
  and leads <=0.6 mm using the existing main-board slotted-hole style.
  Height, series and electrical properties are not listed reliably.
  Numeric capacitance conversion columns conflict with the 100uF description;
  those conversion columns were NOT used to determine the value.
  Module manual illustrates tantalum. Electrolytic implementation is the
  user's accepted preference; select and qualify a suitable free-stock part.
  Prior records already requested six UWB-local 100 uF capacitors. If collected,
  reuse those same six on carriers; do not request a duplicate set automatically.

1x6 straight 2.54 mm header: 6, or 36 cuttable header pins.
  Same style/footprint as main-board J14/J15.
  C 'Cabinet List' B6:C6: cabinet 1, drawer 5, Berg headers/jumpers category.
  C 'Connectors' row 62 is a TWO-PIN SHUNT, not evidence of six-pin stock.
  Verify actual header strips and matching six-position cable housings.

OPTIONAL PARTS (NONE REQUIRED TO PASS POWER OR UART)
LTST-C150CKT red 1206 LED: up to 12, two per board (PWR and RUN).
  A B47:D47. Green 0805 LTST-C171GKT at A B46:E46 is not the selected footprint.
RMCF0805JT2K20, 2.2k 5% 0805 resistor: up to 12, one per fitted LED.
  A B90:E90. 2.2k is selected for a low-current indicator prototype; verify
  brightness and the module's indicator-pin drive before fitting branches.
  E lists only four spare purchased 1% 2.2k resistors; do not claim 12 in hand.
PTS645SL43SMTR92 LFS reset switch: up to 6.
  A B114:E114. Reuses main-board switch footprint.
  B B33:C33 requested six, already needed for three main boards. Additional
  free pickup is needed if fitting all six carrier reset switches.
SWD/measurement pads: no purchased components.
M3 fasteners/spacers: final quantity/length depends on mounting arrangement.

REJECTED / SUPERSEDED POWER OPTION
AP2112K-3.3TRG1 exists at A B117:E117 and C 'Surface Mount' B129:E129.
B B18:C18 requests six; D records six received, current availability unverified.
The user subsequently chose main-board 3.3 V DIRECT supply. Therefore there
is NO AP2112 on these carriers, and NO additional LDO input/output capacitors
are required. Do not order or allocate these parts for this carrier revision.
The 5 V J24.1-to-J24.3 link proposal is cancelled. Keep JP4 fitted and J24 open.

CONCLUSION
The catalog covers core passive/connector and optional indicator categories;
no additional paid part has been identified as necessary. This does not prove
current stock, physical dimensions or completed power/RF qualification.
No free-parts request or paid purchase was submitted by this work.
''',encoding='utf-8')
print('Updated decisions and six-board free-parts review.')
