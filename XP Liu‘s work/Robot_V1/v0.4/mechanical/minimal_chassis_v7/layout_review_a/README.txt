M07 LAYOUT REVIEW A - APPROVED 2026-11-03
Historical proposal below. User subsequently requested CAD construction; see
../approved_layout_a for implementation, checks and documented refinements.
2026-11-03 | Units mm | Two-dimensional packaging proposal, not released CAD.

SCOPE
User requested a layout sketch before any further 3D chassis modeling.
No Fusion geometry or printer state was changed by this layout work.
V2 battery/converter trial mounts were already submitted to A2L in the prior
turn. Their fit is still pending; this sketch uses their actual exported bounds.
This review supersedes the old unexecuted rotated-PCB M07 proposal.

COORDINATES
Drawing horizontal X increases toward vehicle-right; Y increases from nose
toward rear; Z=0 is deck underside. Convert prior review coordinates by
drawing X=-legacy X, drawing Y=legacy Y+140. This coordinate conversion is
NOT a rotation of the physical main PCB.

PROPOSED PACKAGE
Overall shell target 232 wide x 300 long, versus M06 270.8 x 321.8.
Width reduction14.3%, length6.8%, rectangular footprint20.1%.
Main deck target224 x294 x3, inside the shell. Wheel reliefs and shell bearing
seats will be developed after approval. Outline is not a certified final bound.
PCB140 x120: center(0,149), bottomZ52, hole/support centers(+/-66,93/205).
Four straight8x8 post envelopes; mounting pitch132x112. Original M06 facing.
Wheel centers(+/-86,119), D65x25, axleZ18.65, nominal groundZ-13.85.
FIT0450 vendor geometry translated26 inward and52 rearward from M06.
Motor body top33.60; PCB bottom52 gives18.4 nominal vertical gap.
Motor cap front atY101 clears front post rear atY97 by4.
Motor power/encoder sockets retain30 inward plug insertion reserve per side.
Provisional caster saddle64x46 at(-32,181); center(0,204). The saddle is below
the PCB. Clearance from motor plug reserve rear177.2 to saddle front181 is3.8.
Caster saddle rear227 to battery frame front230.2 is3.2.

Phone example165x75x12, landscape, at(-82.5,45), bottomZ18. Actual phone/case
and camera positions are not measured. Adjustable shoes at nominal+/-72;
65-tall backs reachZ83. Two elastic bands avoid lens/buttons/ports.
Front sensor PCB planes atY5; x=-32.8/0/+32.8 for ToF/CAM/ToF. Straight rear
headers have provisional20 insertion depth,Y7.5..27.5. Front Tag rail faceY32;
nominal rail forward reach29.5 leaves2 beyond the plug reserve. Shoes startY38,
nominal rail inward reach37.7: only0.3 plan clearance, to review in detailed CAD.
The phone front face isY45, with9.8 to Tag carrier rear35.2. For each phone,
the lens must sit above the front Tag/rail or within the central viewing gap.
Do not claim an optical field-of-view validation from these rectangles.

Battery V2 frame: X10.4..103, Y230.2..287.8, bottomZ3.
Battery plate84x43 centered(56.7,259), bearingZ5.4. Prior installed height71.
Two ties pass through the frame AND future deck. Short-side cable exit faces
the central corridor. No locating holes are cut into its inner bearing rim.
Converter V2 frame: X-103..-24, Y235..283, bottomZ3. Actual70x39 metal plate
approximately1 thick, nominal overall height32. Its release tab faces vehicle-left.
Central power corridor34.4 wide. Rear CAM provision centeredX-5.8, PCB Y283.
Power retention details remain device-specific removable parts. Future outer
keys/bearing faces carry lateral loads, transverse filament pins prevent lift/
withdrawal. Aim for approximately+/-2 lateral adjustment if the finished joint
permits; do not claim a validated travel range before CAD and fit checks.
Do not route the motor harness through the battery tie loops or spring catch.

UWB carrier centersX+/-92, Y195, board bottomZ90, antenna tipZ140.5.
Same carrier orientation on both sides; leave antenna regions exposed.
Front pair of small Tags: centersX+/-75, faceY32. Side pair: outer faces near
X+/-113, centerY240. Rear pair: centersX+/-60, rear-facing planeY296.
All use original small68.5 carrier,50 detection square,69 slide width and full
original retaining lip section. Existing front small Tags remain unchanged.
Side/rear IDs need new small-size carriers/inlays; do not scale large Tag STL.
Tag supports are integral with the ONE passive removable shell. Four broad
deck seats/locators and transverse raw1.75 filament pins retain the shell;
add both-end pin retention, not an unheaded loose rod. All electronics stay on
the chassis when the shell lifts. Switch location awaits actual selected part.

PCB INTERFACE ACCESS (CURRENT V0.4 SOURCE, NOT GENERIC BOARD ASSUMPTIONS)
Front: J17/J18 ToF headers, upward insertion; J8 is DNP expansion.
Vehicle-left: J21 USB-C outward; J9 motor terminal outward; J14 UWB and J12
encoder headers insert from above. USB plug path extends outside the shell,
so preserve a side opening and removable-shell access.
Vehicle-right: J10 motor terminal outward; J15 UWB and J13 encoder upward.
Rear: J1 battery/fuse, J2 external switch, J3 external6V converter, rearward.
Top: J20 debug, J22 CAM-A, J23 CAM-B DNP, jumpers and SW1/SW2 service access.
J24 regulator header is not a required fitted part; use current electrical docs.
Rear power service reserve up toY231.125 lies above the low converter module,
and outside the tall battery footprint. Route wires from the open rear/top.
Front ESP32 antenna keep-out is retained. PCB PS1/PS2 populated models are
incomplete; top clearance remains open rather than a tightly enclosing roof.
No ESP32-CAM-MB board is inferred: order record identified MCW32CESP camera.

PRINTED PART LIST - PROVISIONAL13 PIECES, EXCLUDING SIX TAG CARRIERS/INLAYS
1 Base: flat underside, straight PCB posts, motor sockets, sensor edge seats,
  phone/UWB sockets, cable guides and shell bearing seats integral.
1 Tag shell: all perimeter members, Tag uprights/rails/stops integral; separate
  so the electronics can be serviced and the shell can print in a useful pose.
2 Motor trays: replaceable fit/axle-height correction until physical vendor
  geometry and wheel/hub fit are verified; broad socket faces carry load.
2 Motor covers: removable to insert/remove motors; printed mechanical capture,
  filament cross-pins, no motor zip ties. Flat roof-down print candidate.
1 Caster saddle: replaceable height/flange fit, which is not yet measured.
2 Phone shoes: adjustable width and replaceable padded contact; side-flat print.
2 UWB supports: flat printing and independent replacement, remain on chassis.
1 Battery frame: already printing V2; removable/adjustable independently.
1 Converter frame: already printing V2; test short-end latch and replace alone.
Front/rear sensor guides are integral with the base; Pololu variant adapter only
if the actual installed board requires it. Do not assume every robot uses it.

REVIEW LIMITS / NEXT GATE
Approve or revise layout first. Then create clean parameterized chassis parts,
preserve locked small Tag fit, and check full3D interference and service access.
2D rectangles do not certify fit or dynamics. In particular, a rear heavy battery
overhangs the caster contact. The loaded centre of gravity must lie within the
triangle of wheel contacts(+/-86,119) and caster(0,204), with dynamic margin.
At any longitudinal CG between119 and204, lateral half-width is
86*(204-Ycg)/85. Actual masses/CG and acceleration are not yet known; measure
or estimate from weighed parts before releasing a chassis print. Move caster/
power placement if margin is inadequate; the proposed outline may change.
Hub offset, caster height/flange, terminal wire bend radii, phone optics, PCB
population and V2 latch/strap fit remain physical checks. Do not re-ask settled
requirements; no additional measurements are needed to discuss this sketch.
No further chassis3D modeling or chassis print authorization is implied.

SOURCES
../LATEST_DECISIONS.txt and user messages override the original redesign brief.
../../MINIMAL_CHASSIS_REDESIGN_SPEC.txt
../../minimal_chassis_v6/README.txt and mesh_audit.json
../../minimal_chassis_v4/FIT0450_local_reference.stl and motor_poses.json
../../minimal_chassis_v4/pcb_connector_service.json
../power_fit_v2/native_report.json and fusion_build_power_fit.py
../../../Engineering.txt; ../../../../UWB_Carrier/README.txt

FILES
layout_top.png / .svg: dimensioned hardware plan and notes.
layout_side.png / .svg: layered heights and nominal wheel/caster contacts.
layout_dimensions.json: proposed positions and unresolved qualifications.
draw_layout.py: reproducible2D drawing only; no CAD/printer calls.
