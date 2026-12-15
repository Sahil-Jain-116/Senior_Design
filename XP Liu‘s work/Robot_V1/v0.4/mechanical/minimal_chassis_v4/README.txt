ECE445 M04 - STRAIGHT PCB POSTS AND EXPLICIT HARDWARE RETENTION
2026-11-03 | Units:mm | CAD review; physical fit and slicing not yet validated.

FINAL FILE VERIFICATION
Final F3D reopened successfully: 1300 timeline items, 21 user parameters,
11 printed components. All 11 exported meshes are single closed solids.
112 candidate interference pairs checked: zero positive overlaps within the
documented reference geometry and service allowances; zero active feature errors.
Six obsolete development features remain suppressed in the editable history.
All 46 existing Tag STL files and the source PCB are unchanged; five rail
cross-section checks pass. See final_validation.json for file hashes and limits.

LAYOUT REVIEW BEFORE BUILD
X vehicle-left; Y rearward; Z above deck underside. Fusion X=X+127,Y=Y+145.
Main flat deck254 x305 x3. Four coplanar frame-bearing ears extend total width
to270.8. Passive Tag frame270.8 x321.8, unchanged Tag slide cross-sections.
PCB140 x120: X+/-70,Y=-51..69,bottom52. Holes atX+/-66,Y=-47/65.
Four straight8 x8 columns,49 high above floor. No offset caps or hanging ledges.
Each has a verticalD3.6 passage for a2.5-wide nylon tie through the PCB'sD3.2
mounting hole. Return slot lies outside the board. Use a soft insulating washer
under the tie head and tighten gently; no support is applied to components.
Battery43 x84 seat:X=-84..-41,Y74..158,installed top74.
Converter39 x70 nominal:X38..77,Y74..144,top35. Independent ties remain.
Motor/wheel poses and inward-facing30 mm connector reserves unchanged from M03.
Phone shoes and UWB locations unchanged. Phone bands now pass front-to-rear.

PRINTED BOM - ELEVEN STANDARD PIECES
1 base: straight PCB supports, sensor edge guides, power stops and frame ears
are integral because they rise from the same flat print face.
2 motor trays: replaceable for measured motor/hub fit, seated directly on floor.
1 caster saddle: replaceable height/flange interface; inverted flat printing.
2 phone shoes: independent width adjustment and future phone/case replacement.
2 UWB posts: lie flat for printing and can be replaced without the chassis.
2 motor snap covers: detachable cages; print upside-down with a flat roof on
the bed and the long latch arms growing upward. The motor must remain removable.
1 passive Tag frame: remains removable for wiring/servicing; lifting it does
not pull on boards or cables. A monolithic chassis/frame would obstruct service.
Optional Pololu sensor adapter is only for the one narrower sensor, if required;
it is not an extra part on the five Adafruit positions.

MOTOR FIXING - NO MOTOR TIES
Each FIT0450 gearbox sits in a19.2-wide pocket, with0.3 nominal side clearance
against the18.6 vendor gearbox. Each motor receives one printed snap cover, anchored to the chassis itself.
The cover has a25 x36 x3 roof, two1.5-thick / about21 mm long latch arms,
and1 mm inward hooks. Integral base posts guide the arms;8.6-long latch windows have
horizontal roofs that capture the hooks. Nominal hook/roof clearance0.2 mm. Each outer arm has aD5.3 blind relief
for the vendor side boss,0.65 deep; residual web0.85 mm. Printed flex durability
requires a fit trial.
Top clearance0.3 mm; the roof prevents lift, sidewalls prevent sideways motion.
The cover's front gate (Y=-91..-89.5,Z20 upward) and tray rear shoulder stops
capture the gearbox fore/aft. Neither the encoder PCB nor headers carry load.
Press the cover downward until both hooks engage. To release, flex both arms
outward about0.8 mm, then lift. Remove a wheel first if real clearance/access
is insufficient. The nominal outer arm-to-wheel gap is1 mm before release.
The0.3/0.2 mm fits and PLA flex durability are untested; do a small fit coupon
before committing the full chassis. A retention model is not a load test.
No nylon tie, rubber band, or metal screw is required to retain the motor.
Tray tongue/cheeks locate the replaceable seat and prevent rotation. The cover
locks to the BASE posts, trapping both motor and tray on the floor. The earlier
filament-pin interface remains optional, but no pin is needed for this cap load path.
Install motor plugs before fixing down the main PCB. Actual wire bends unknown.

PHONE
Two front/rear band passages in each shoe align with open floor keyways. Use
one or two soft elastic loops or hook-and-loop straps per shoe over the phone,
with pads at hard contacts. Move the bands clear of camera lenses/buttons.
The shoes support weight and locate the lower edge; the straps prevent lift-out
and clamp the shoes to the deck. No rigid clamp is fitted to an unmeasured phone.

SENSORS AND PURCHASE EVIDENCE
Local saved paid order000029667 lists Makerfabs MCW32CESP x3 (ESP32-CAM board
with camera). It does not list an ESP32-CAM-MB USB programmer base. Evidence:
C:/Users/xpliu/ECE445/NAS-Codex-Records-2026-10-08/makerfabs-camera-processing-2026-10-20.png
The saved processing status is historical, not a current delivery assertion.
https://www.makerfabs.com/esp32-cam-development-board-with-camera.html
The camera board itself is27 x40.5; the camera connects to it by FFC. The FFC
and electrical headers must not carry mounting loads. No imaginary MB mount.
Front ToF: edge guides and seat atZ20. Adafruit outline25.4 x17.78; use narrow
ties through the upperD2.5 mounting holes, with front/back floor returns.
Front ESP: open-backed side guides and seat atZ12; two soft bands nearX+/-8
pass over the board's top, clear of the central lens. Keep bands clear of the
FFC latch and populated parts; received population must be visually checked.
Rear ESP: matching edge guide and independent soft-band anchors, bottomZ12.
Rear inserted-header clearance remains open. Sensors are removed upward after
releasing straps. No press-fit grip on headers and no solder-joint load path.
Pololu3692 has a different narrower PCB and2.2 holes; never force it into an
Adafruit hole pattern. Vendor resource: https://www.pololu.com/product/3692/resources

FRAME GAPS, LOCATING AND FIXING
The visible large plates are the removable Tag carriers, not separate printed
shell wall panels. The printed passive frame remains one piece.
The open front center is for sensors/phone sightlines; side openings ahead of
the side Tags clear wheels, wiring and access. This is not a sealed dust shell.
Main deck edgeX127 to ring innerX128 leaves1 mm assembly clearance, except at
four bearing ears. Wheel outer faceX124.5 to ring inner128 gives3.5 nominal gap.
AtX+/-131,Y=-125/145: chassis ears bear directly under the frame. Frame underside
pockets fit around them; two front3 x4 x1.4 locating tenons prevent in-plane movement and yaw. Rear
ears bear directly without rear pegs near the locked Tag bottom stops.
Four1.4 x4 tie slots atX+/-134 (outside the Tag face) retain against lifting. Remove these ties, then lift
the frame; the electronics stay on the chassis. No long horizontal locking pin.
The frame's previous11 mm cantilever pads are removed. Its local underside
pockets use18.6 mm bridges, with accessible underside; verify actual bridging.
The0.25 lateral clearance per Tag side and full original lip profile are locked.

PRINT ORIENTATION / LIMITS
Base flat underside down: vertical columns, vertical bores and open slots.
Motor trays bearing face down; motor covers roof-down; phone shoes and UWB posts on their flat sides;
caster saddle upside-down; frame upright with90-degree bed rotation.
Small horizontal holes/bridges remain. No claim of zero support or released
G-code without actual slicing. Bambu Studio and the printer are not operated.
Printed clearance, strap dimensions, motor torque retention, lens view, phone
case/controls, caster and populated-board fit require physical verification.

REPRODUCTION
Run fusion_build_complete.py in Fusion, then fusion_complete_references.py,
fusion_pcb_service_volumes.py, fusion_retention_references.py (which anchors
the caps to the base), fusion_fit_corrections.py, fusion_finish_frame.py, fusion_finalize_pose.py,
and fusion_check_m04.py. Run each construction step once in a fresh design.
Run audit_exports.py outside Fusion for mesh/locked-Tag checks and orientation.
The prepare_m04.py script is a development recipe, not needed to open the model.

SMALL FIT TEST AND OPTIONAL SENSOR ADAPTER
fit_test/: a41 x47 mm chassis coupon reproduces one motor dock and both latch
posts. Pair it with the LEFT tray and LEFT cap before printing the whole base.
No test has physically run; nothing was sliced or sent to a printer.
optional_pololu/: one flat-print adapter for the narrower Pololu3692 only. The
official DXF establishes twoD2.2 holes at(10.16,2.54)/(10.16,15.24) from its
lower-left corner. Narrow1.5 ties attach the board; two outer holes tether the
adapter to existing chassis slots. Header side remains open. Standard Adafruit
positions do not need this part. Pololu board bottom22 versus Adafruit20; its
front plane isY=-138.8 versus-140, so calibrate the actual sensor extrinsic.
