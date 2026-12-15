ECE445 M03 - FRONT PCB ABOVE MOTORS / REAR POWER
2026-11-03 | Units:mm | Replaces M02 packaging, not a physical-fit release.

The user found that the M02 battery/converter obstructed motor plugs. M03 moves
both power items rearward and raises the main PCB over the front motor area.
This uses the clean native sketch recipe; no legacy R01-R10 chassis solids.
The M02 native archive and all existing printed Tag files remain unchanged.

DATUM AND CURRENT PLACEMENTS
Review X is vehicle-left, Y rearward, Z above deck underside.
Fusion coordinates Xf=X+127,Yf=Y+145,Zf=Z. Nominal ground Z=-13.85.
Deck:254 x305 x3. Passive Tag frame:270.8 x321.8, topZ116.
PCB:140 x120, X=-70..70,Y=-76..44,bottomZ52,nominal top53.6.
PCB mounting holes:D3.2 at X=+/-66,Y=-72/40. FRONT still faces vehicle front.
Battery plate:43 x84, X=-84..-41,Y=64..148,bottomZ3,installed topZ74.
DFR0946 converter:39 x70 nominal, X=38..77,Y=64..134,bottomZ3,topZ35.
FIT0450 gearbox centers:X+/-86; wheel centersX+/-112,Y=-73,Z18.65.
Vendor motor maximumZ33.635; nominal PCB underside is18.365 higher. Available
KiCad underside models extend below the substrate; actual native checking
includes those models, not only the board outline.
Caster remains atX0,Y135; roof topZ13.15. Both power items are outside its roof.
Phone shoes, front/rear sensor mounts, UWB posts and all six Tag rails unchanged.

MOTOR PLUG ACCESS
The official STEP contains two connector bodies with sourceY55.0067..63.0067.
In the installed poses, their mating faces point toward the center of the car:
right motor toward+X; left motor toward-X. Previous power blocks occupied these
inboard paths. They are now completely in the rear power region.
Two hidden REF_CLEAR_MOTOR_PLUG components reserve30 mm inward from these faces:
right X=-59.91375..-29.91375; left X=29.91375..59.91375;
both Y=-34.4..-14.8,Z=9.6..27.7. This includes a provisional margin around both
power and encoder sockets. It is not a measured mating plug or wire bend radius.
Connect the motor plugs before tying the PCB down. Route wires inward under the
raised board and then toward the matching side headers. The center is open;
no permanently enclosed wiring tunnel or new printed cover is required.
The PCB retains its original orientation, so left/right motor labels are not
swapped. Battery and converter each have independent accessible strap slots.

PCB SUPPORTS AND PRINTING IMPLICATION
Four locating supports remain integral with the base. Front columns stand at
X+/-66,Y=-80,with8 x8 sections,topZ48. Each8 x16 x4 cap extends8 mm rearward
to its board hole atY=-72. This avoids the removable motor tongue/socket at
Y=-75..-53. Rear supports are directly under the rear mounting holes atY40.
PCB tie slots are moved11 mm inward to avoid closing them beneath the columns.
The two shallow base ribs now end atY54, before power seats begin atY64.
The8 mm front cap overhangs need support/bridging review in a later slice; their
undersides are open for removal before motor installation. No slicing performed.

PRINTED BOM:9 PIECES (UNCHANGED COUNT)
Base x1: integral PCB supports, power stops, motor sockets, sensor seats, wire slots.
Motor trays x2: small replaceable interfaces for actual motor/hub fit.
Caster saddle x1: replaceable flange/height interface; direct floor bearing.
Phone jaws x2: lateral adjustment and replaceable phone/case interfaces.
UWB posts x2: flat-print webs and replaceable supports.
Passive Tag frame x1: lifts away while electronics remain on chassis.
Raw1.75 filament pins are secondary retention; bearing faces/tenons carry loads.
Existing pin/rail coupons and detailed retention notes remain in minimal_chassis_v2.

PCB CONNECTORS
Front:J17/J18 ToF,J8 expansion DNP,RESET/BOOT nearby.
Left:J21 USB-C,J14 UWB,J12 left encoder,J9 left motor.
Right:J15 UWB,J13 right encoder,J10 right motor.
Rear:J1 battery,J2 external main switch,J3 external6 V converter.
Top:J20 UART,J22 camera A,J23 camera B DNP,J24 regulator,JP1..JP4 jumpers.
Headers mate upward; horizontal terminals require side wire access and a top
screwdriver approach. Nominal clearances follow the new board placement:
headers30 mm upward,rear terminals25 mm outward,motor terminals30 mm outward,
USB corridor15 mm wide x12 mm high through the left side.
KiCad mapping:reviewX=120-PCB_X,reviewY=PCB_Y-126. Actual available STEP models
are included. PS1/PS2 have no library models; D1 VRML is omitted. Actual hardware,
plug sizes and phone case/lens are still unmeasured. Antenna keepout is a layout
allowance and is not RF certification for different phone positions/cases.

DELIVERABLES AND CHECKS
ECE445_M03_front_PCB_rear_power.f3d: editable native assembly.
ECE445_M03_front_PCB_rear_power.step: assembly including hardware/service refs;
do not print this whole assembly as a single object.
stl_print_oriented/:nine individual meshes; physical fit untested.
native_final_checks.json:printed parts versus hardware and service volumes,
plus service volumes versus nearby hardware. Scope and any overlaps are explicit.
mesh_audit.json / rail_section_verification.json / tag_file_hashes.json:
closed-mesh and original Tag-interface checks. Tag poses have not changed.
dimensioned_layout.png / pcb_connector_map.png:current packaging and interfaces.
No G-code or sliced-project release. Bambu Studio and the active printer job
were not operated during this revision.

REPRODUCTION
Run fusion_build_complete.py in a new Fusion design, followed by
fusion_complete_references.py and fusion_pcb_service_volumes.py.
Run fusion_finalize_pose.py after service-volume generation and before the final
interference check to capture and verify the PCB assembly pose at52 mm.
The main recipe already contains all geometry changes. The earlier exploratory
fusion_relayout_m03.py is not part of the reproduction path. Layout anchors are
editable sketches; not every coordinate is driven by a global user parameter.

FINAL VALIDATION
Native:892 timeline items,21 user parameters,9 printed components,0 feature issues.
83 AABB candidate pairs checked by native interference analysis:0 overlaps.
Nine STL files:watertight and one connected solid each. Five rail section checks
pass;46 original Tag files retain their prior SHA-256 hashes. PCB bottom52 mm.
The initial48 mm proposal was raised4 mm to clear the phone jaw from the
provisional antenna keepout. No change to phone or Tag geometry was required.
