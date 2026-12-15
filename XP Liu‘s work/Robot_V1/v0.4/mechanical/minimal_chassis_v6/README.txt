ECE445 M06 - ONE-PIECE TAG SHELL, CHASSIS SEATS AND FILAMENT PINS
2026-11-03 | Units: mm | CAD fit review; physical assembly untested.

STRUCTURAL SPLIT
The complete Tag shell is ONE printed component: perimeter ring, all Tag
uprights, retaining lips, bottom stops and shell mounting tongues are integral.
Tag uprights do not stay on the chassis when the shell is lifted. The46 already
printed Tag files remain unchanged; their carriers still slide into the original
rail cross-section. A Tag carrier is not a new printed shell wall section.
The chassis incorporates four broad shell bearing ears, two front locators and
four inner pin seats. Set the shell onto the ears, align the tongues and insert
four short transverse filament pins. Broad faces carry weight; pins prevent
lift-off. No external shell ties and no loose printed Tag support posts.
The shell stays passive. Main PCB, phone, motor mounts, sensors, UWB and power
remain on the chassis. Remove the four retaining pins to lift the shell.

PHONE
Two28-wide,4-thick split backs now rise65 above the seat, top Z83 rather than53.
Phone gap17 remains provisional, with thin soft padding. Back support is not a
substitute for elastic retention around the actual phone. Keep bands away from
camera lenses, buttons and ports. The center is open; no unknown phone camera
location is certified clear. For each different phone check the actual camera.
Two integral chassis rails support each shoe's pin on both sides. One long
filament pin passes through the front rail, shoe and rear rail atZ5. The shoe
rests directly on the deck; its sliding keys prevent yaw. Five index positions
per side,5 mm pitch, give centers62..82 and-82..-62. The nominal symmetric
outer-stop contact width is146..186. Pads and case shape reduce usable width.
Only the default centers+/-72 have full assembly interference verification;
verify hardware and optical clearance after choosing a different index.
Shoes remain separate for size adjustment and flat-side printing.

OTHER PRINTED JOINTS
Motor caps: the snap hooks are removed. Each cap has a reinforced inner pin
boss captured between integral chassis cheeks; one transverse filament pin
retains it. The outer leg slides in its guide. The roof, axial gate, tray cheeks
and floor carry motor loads; the encoder and connectors carry no structural load.
The cap traps the replaceable tray. Existing tray cross-pin holes remain optional.
No motor zip ties and no repeated snap-arm bending are required.
Caster saddle: two integral pairs of chassis cheeks flank its bearing legs.
Two cross-pins retain the saddle; its legs bear on the floor. The actual metal
caster still needs its separate flange retention. Real FIT0007 flange details
remain unmeasured; these pins only secure printed saddle to printed chassis.
UWB: the existing mortise, shoulder and two transverse filament pins remain.
PCB, sensor boards, power equipment and phone are purchased items, not printed
joints; their documented soft retention remains. Do not use headers as supports.

PIN SCHEDULE - RAW1.75 FILAMENT, NOMINAL2.1 BORES
Shell:4 x10 mm stock; motor cap:2 x18; caster saddle:2 x18;
phone shoe:2 x43; UWB support:2 x22. Twelve required pins total.
Lengths are trial cut lengths with allowance for end retention, not toleranced
finished-rivet dimensions. See pin_schedule.json for exact axis locations.
A loose straight rod in a clearance hole can walk out. Provide a stop at BOTH
ends, for example small formed filament heads; confirm that the finished heads
do not contact the Tag, wheel, converter, wires or slide travel. The straight
CAD includes nominal D3 x0.5 end heads with0.2 axial play per side. These are
clearance-check targets, not a claim that hand forming produces exact heads.
Rear shell pins must stay inside the Tag inner face atX+/-129.8. Caster outer
ends must stay insideX+/-38, beside the power seats. Keep finished outer heads
within the available clearance. Do not heat filament against electronics.
For removable service, cut one sacrificial head and replace that cheap pin.
If a reusable push-fit pin is preferred, tune a small fit coupon first; the
2.1 bores are not validated friction fits for1.75 stock.

ELEVEN PRINTED PIECES
Base1: all mounting seats and pin cheeks integral, flat print-facing underside.
Motor trays2: replaceable for unknown real hub/fit corrections.
Motor covers2: removable for motor assembly; roof-down printing.
Caster saddle1: replaceable for real caster height/flange geometry.
Phone shoes2: width adjustment, tall backs printed on their outer flat sides.
UWB posts2: flat printing and replacement while keeping electronics on chassis.
Tag shell1: integral uprights/rails/ring; removable for service.
No new metal screws or separately printed pin caps are required.

FILES AND LIMITS
ECE445_M06_integral_tag_shell_filament_pins.f3d is the editable native assembly.
Matching STEP and stl_print_oriented/ contain the revision's exports.
fusion_update_m06.py imports M05 into a fresh document; M04/M05 files are retained.
Run fusion_finish_m06.py once after construction to complete the motor passages,
add nominal filament end heads and export the archive. Run
fusion_caster_head_clearance.py once for the small right-side head recess. Then run
fusion_check_m06.py, fusion_reopen_verify.py and fusion_check_m06.py again on the
reopened archive. Run package_final.py outside Fusion for the mesh/file audit.
audit_exports.py checks11 single closed meshes,5 rail sections and46 Tag hashes.
Native interference checks include raw filament envelopes and existing service
reserves, followed by the finished nominal shaft and head envelopes. Actual
phone variants, caster flange, hand-formed pin heads, cable bending,
fatigue, shock loading and print tolerances remain unverified.
No slicer or printer operations are authorized or performed by these scripts.

Assembly-method reference by the maker of the tutorial:
https://www.instructables.com/How-to-Make-3D-Filament-Rivets/
https://paperstatic.com/barb-makes-things-how-to-3d-filament-rivets/
This is a method reference, not a load rating for this chassis.
