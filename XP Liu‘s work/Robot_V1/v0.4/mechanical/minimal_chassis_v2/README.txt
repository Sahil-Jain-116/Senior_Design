ECE445 M02 - CLEAN CHASSIS AND PASSIVE TAG FRAME
2026-11-03 | Units: mm | CAD review; physical fit remains untested

This is the current design description. M01/M01B review documents are historical.
No R01-R10 chassis solids are reused. Only the locked Tag receiving interface is
reconstructed from its original equations, with the R07 chamfer and front seat.
Existing Tag STL files are referenced in place, never regenerated or resized.

DATUM AND MAIN DIMENSIONS
Review coordinates: X vehicle-left, Y rearward, Z above the flat deck underside.
Fusion coordinates: Xf=X+127, Yf=Y+145, Zf=Z. Ground is nominal Z=-13.85.
Deck 254 x305 x3; X=-127..127, Y=-145..160. Main PCB bottom Z18.
Passive frame 270.8 x321.8, outer X=+/-135.4, Y=-153.4..168.4.
Frame low rim Z0.25..4.25, pads rest directly on deck Z3. Frame top Z116.
Side rims clear the nominal tire outside edge by3.5. Wheel/hub offset is not
measured, so this is a packaging check, not a certified tire clearance.

Hardware                         Review placement                  Confidence
Main PCB140 x120                 X-62..78,Y16..136,Z18..19.6      PCB confirmed
PCB D3.2 holes                   X-58/+74,Y20/132                  PCB confirmed
Battery plate43 x84 rotated      X-53..-10,Y-72..12,bottomZ3        User confirmed
Battery installed height71       TopZ74                            User confirmed
DFR0946 envelope39 x70 x32        X16..55,Y-81..-11,bottomZ3         Unmeasured
FIT0450 motor gearbox centers    X+/-86, shaftY-73,Z18.65           Official STEP
D65 x25 wheels                   CenterX+/-112,Y-73,Z18.65          D/W confirmed
Caster ball contact              X0,Y135,groundZ-13.85              Proposed
Caster flange underside seat     Z10.15                            24 nominal total
Phone example165 x75 x12         X+/-82.5,Y-112..-100,bottomZ18     Example only
Front ToF/ESP/ToF centers         X-32.8/0/+32.8,Y~-140             Optics unmeasured
Rear ESP provision               X0,Y154                           Optional occupancy
UWB32 x40, extension10.5          X+/-99,Y~73,PCBbottomZ90           PCB confirmed
UWB antenna extension            Z130..140.5                       CAD envelope

Motor bearing surfaces are taken from the complete vendor STEP, not a box.
Right seat Z7.5 and left Z7.3 place the two nominal output axes at Z18.65.
The asymmetric0.2 correction follows the vendor gearbox faces. Encoder boards
project below those faces; trays support only the gearbox and leave encoder
clearance. Official nominal CAD is not proof of a received hardware revision.
Wheel ground clearance:65/2-18.65=13.85. Caster seat:24-13.85=10.15.
The manufacturer lists20 body height plus4 protruding ball height for FIT0007:
https://www.dfrobot.com/product-225.html
Flange outline, actual underside components and cable connectors remain open.

PRINTED BOM:9 PIECES PER ROBOT (EXCLUDES ALREADY PRINTED TAGS AND FIT COUPONS)
01 Base x1: floor, ribs, power stops, PCB seats, sensor edge supports, dock
   receivers and wire/tie slots are integral. Flat underside, no patched shell.
02 Motor trays x2: separate because exact received motor/hub fit can be corrected
   by reprinting a small tray. Broad gearbox seats and rectangular tongues carry
   loads; raw filament cross-pins prevent withdrawal. Dock position is fixed;
   no claim of an unbuilt XY indexing grid or continuous physical height slide.
03 Caster saddle x1: separate so actual flange/height can be adjusted with one
   replacement piece. Direct side legs bear on floor; two underside keys locate
   it. Ties retain flange and saddle through accessible openings.
04 Phone shoes x2: separate for lateral adjustment and different phone cases.
   Keys slide in two parallel keyways; straps pass through both shoe and deck.
   Seat height is an editable parameter,18 nominal; changing height means a
   small reprint. Design target145..180 landscape length and8..16 thickness is
   untested. Pads/straps must avoid the actual camera, buttons and connector.
05 UWB posts x2: separate to print their long webs flat in the layer plane and
   replace one damaged post. Shoulder/rectangular tenon carries bending; stock
   filament pin prevents withdrawal. The head supports only the lower PCB area.
06 Passive Tag frame x1: separate because it must lift off with all electronics
   still on the chassis. Four broad pads and loose locating tenons align it;
   accessible ties/soft straps retain it. Open top, no roof or switch mount.

TAG LOCATIONS AND LOCKED INTERFACE
Front centers(+/-89,-151,36), detection square50, carrier68.5; rail topZ78.
Side centers(+/-133,108,58), detection square80, carrier106; rail topZ116.
Rear centers(+/-60,166,58), detection square80, carrier106; rail topZ116.
Six IDs per robot remain A0-5,B6-11,C12-17. See tag_layout.json for nominal poses.
Native blank Tag references are clearance envelopes, not replacement Tag prints.
Locked widths69/106.5, thickness3.2, original front seating face, back lip,
R07 triangle chamfer and bottom stop are retained. Open top permits insertion.
Use a removable thin elastic loop through the upper rail anchors and over the
carrier top edge to prevent bounce; remove it before sliding a Tag upward.
Do not cross the printed detection square or white quiet zone with the loop.

RETENTION, ACCESS AND ASSEMBLY
1. Trial the pin/socket and both Tag rail coupons with actual filament and tags.
2. Strap the motors onto their broad trays, dock tongues and install stock pins.
3. Fit caster flange under its bridge and tie it; insert its underside keys into
   the deck and retain before the PCB is fitted above it.
4. Thread phone straps through deck and shoe slots, set width and add soft pads.
5. Fit power equipment independently. Battery and converter lift upward; check
   actual plate sliding/release direction and plug access with both NP-F packs.
6. Fit main PCB and sensor boards. Use edge lands, mounting holes and light ties;
   do not bend the PCB or strap across components, antennas or lenses.
7. Insert UWB tenons, retain with pins, tie boards through their existing holes.
8. Route cables in the open central corridor and along deck edges. The added
   paired slots locate ties without enclosing cables in permanent tunnels.
9. Lower the passive frame onto four pads, strap it, and insert existing Tags.
   Release the frame straps and lift vertically for service. No wiring passes
   onto the frame; future switch is intentionally unmodeled.

Raw1.75 filament retention: modeled bore2.1, trial side clearance0.3. Form one
head, insert through both receiver cheeks and tongue, then form the second head.
Support the joint while heating and keep heat away from boards/cables. Cut a
head and replace the sacrificial pin for service. Filament is not the sole
wheel-torque or structural load path. Validate coupons before large prints.
Original method: https://www.instructables.com/How-to-Make-3D-Filament-Rivets/

PRINT REVIEW
Print the base flat. Print the Tag frame upright, rotated90 degrees on the bed;
321.8 x270.8 plus3 mm outer brim becomes327.8 x276.8 within330 x320.
Print caster roof down, phone shoes on their outer broad sides, and UWB posts
flat on their broad webs. Motor trays have broad flat undersides.
Four frame landing pads need small, accessible underside supports. A few
horizontal pin holes and shoe details also require checking in the slice.
Never fill Tag sliding gaps with inaccessible support; inspect the actual paths.
Offline projects use the prior saved A2L0.4 PLA profile,0.20 layer,4 walls,
5 top/bottom,25% infill, with5 mm brim for base and3 mm for frame/small parts.
These are UNSLICED REVIEW projects. The initial custom3MF configuration was
rejected by Bambu Studio; corrected packages have not been reopened/validated.
At the user's request, all Bambu Studio interaction stopped during their active
print. No further slicer checks are being performed in this session. G-code,
actual support-path inspection and material/time estimates are NOT delivered.
R10 comparison is chassis-only383.87 g,8.98 g support,10h20m. Compare chassis
with chassis; a whole9-piece assembly total is a different scope.
No device commands, print submission or active-job changes were issued.

LIMITS OF CAD COMPLETION
Native solids and geometric checks are not physical fit, RF or stability tests.
Plug bend radii, unmodeled populated-board parts, caster flange and phone optics
remain unmeasured. No RF-optimal spacing, universal phone fit or loaded stability pass
is claimed. Phone lens should be checked above/in the opening between front
Tags; the exact compatible lens position is not known from a phone box.
Keep the first hardware trial reversible. Unknown interfaces use replaceable
parts; confirmed PCB/Tag dimensions are not being requested again.

ACTUAL PCB INTERFACES AND SERVICE SPACE
Source: ../../Robot_V1.kicad_pcb (exact path/hash in pcb_actual_interfaces.json).
Front edge faces vehicle front; component side faces up. KiCad-to-review mapping:
X=128-PCB_X, Y=PCB_Y-34. See pcb_connector_map.png and pcb_connector_table.csv.
Front: J17/J18 ToF; J8 I2C expansion DNP; SW1 RESET/SW2 BOOT nearby.
Vehicle left: J21 USB-C, J14 UWB, J12 left encoder, J9 left motor.
Vehicle right: J15 UWB, J13 right encoder, J10 right motor.
Rear: J1 fused battery, J2 external main switch, J3 external6 V converter.
Top/interior: J20 UART debug, J22 camera A, J23 camera B DNP, J24 UWB regulator,
JP1/JP2 camera power (JP2 DNP), JP3 UART routing, JP4 UWB3V3.
Pin headers mate vertically; horizontal screw terminals take wires at the edge
and require a screwdriver from above. Do not confuse edge location with mating
direction. PS1 DFR0570 and PS2 DFR0753 have no linked3D models; D1's VRML was not
exported. The175 imported KiCad bodies represent only available library models.
Nominal board thickness is1.6; the exported bare substrate body measures1.51.

Provisional service envelopes are hidden REF_CLEAR components in Fusion:
- USB-C:15 wide x12 high outward corridor to outside the frame.
- Rear power terminals:25 outward wire depth,20 above board top.
- Motor terminals:30 outward wire depth.
- Pin headers:30 above board top,2 planar margin.
- Terminal screwdriver access:30 above connector; buttons:top finger access.
- ESP32 antenna footprint keepout extends ahead of board; battery, converter and
  example phone envelopes do not intersect this reserved volume.
These are design allowances, not measurements of actual plugs or bend radii.
The PCB moved12 forward and8 vehicle-left; side Tags moved25 rearward. This
opens the USB route and separates rear power harnesses from the rear camera.
Frame pads now occupyZ3..4.5, below side Tag carrier bottomZ5. Locked rails and
all46 existing Tag STL files are unchanged.
Final native check:100 candidate assembly pairs, zero positive-volume overlaps,
zero feature errors. Scope and nominal envelopes are recorded in
native_final_checks.json; no physical insertion, RF or stability test is implied.

DELIVERABLES AND REPRODUCIBILITY
ECE445_M02_complete_chassis.f3d: final native design, reopened successfully;
877 timeline items,21 user parameters,9 printed components. Sketch dimensions
are editable, but not every anchor is coupled to a global user parameter.
ECE445_M02_complete_chassis.step: assembly interchange, including hardware and
clearance references; do not use the whole assembly as one printable object.
stl_print_oriented/:9 individual current parts, normalized to the print bed.
dimensioned_layout.png / pcb_connector_map.png: placement and connector review.
ECE445_M02_fit_coupons.f3d and coupons_print_oriented/:10 separate test pieces;
four filament bore sizes,three socket clearances,one tongue,two original rails.
All coupons are single watertight meshes; none have been printed or trial fitted.

To reproduce in a new Fusion document: generate fusion_build_complete.py using
prepare_native_build.py, then execute the generated script in Fusion, followed
by fusion_complete_references.py, fusion_pcb_service_volumes.py and
fusion_final_check.py. The updated recipe already includes the PCB shift and
lowered frame pads: do NOT also rerun the historical shift/pad edit scripts.
package_and_audit.py regenerates mesh checks and basic review3MF; optional
bambu_projects.py reconstructs the saved A2L profile container. Neither slices.
Older failure/error logs record resolved development attempts. Current status
is native_final_checks.json, mesh_audit.json and fusion_reopen_check.json.
