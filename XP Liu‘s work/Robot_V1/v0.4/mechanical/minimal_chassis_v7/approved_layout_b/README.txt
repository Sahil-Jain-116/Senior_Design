M07B - CENTRAL BATTERY / CENTERED REAR PCB
Native Fusion revision; no printer operations or print submission.

APPROVED LAYOUT AND DETAILED REFINEMENTS
Overall shell232 x300 mm; flat deck224 x294 x3 mm.
Coordinates below are native assembly millimeters; shell frontY5, centerlineX127.
Main PCB and battery both stay centeredX127, as requested.
Main PCB orientation is unchanged, undersideZ52. PCB moves65 mm aft.
Substrate:X57..197,Y159..279. Two front8x8 mm supports slope from
(43,175,3)/(211,175,3) to(61,163,48)/(193,163,48), then rise to52.
The slope is25.7 degrees from vertical. Two rear columns remain straight.
All four seats now have integral side snap clips. PCB mounting screws and ties
are not required; obsolete support bores and floor tie returns are absent.
The seats carry the board weight. Each existing tall post has one compact,
6 mm-wide top hook with0.6 mm edge overlap and a45-degree insertion ramp.
No separate spring arms or release ears are present. The existing8x8 mm posts
flex laterally during insertion. Hook tops areZ55.9; the seat-to-lip gap is
1.7 mm for a nominal1.6 mm PCB, with0.3 mm lateral clearance per edge.
Four joined solid transitions run from the original post atZ44 toZ48, with
full-width bearing collars atZ48..50. Maximum edge growth is2 mm over4 mm rise.
The front/rear locator feet also have joined underside slopes fromZ44 to48.5.
To remove the PCB, gently spread the post tops and lift one edge at a time.
Whole-post flex, insertion force and retention require a physical PLA trial.
Battery frame rotates90 degrees in the floor plane, center(127,108).
Converter metal center(127,210), under main PCB. Its mount remains removable.
Caster shifts51 mm aft: nominal contact(127,260).
UWB supports and boards shift65 mm aft; antenna top remains80.5.
Rear camera is centered, shifted10 mm aft and6 mm lower than LOW.
Its header reserve passes below the main board; actual plug size is unmeasured.
Phone shoes retain their width adjustment and tall backrests. Vertical strap
cuts, matching floor returns and horizontal through-holes are removed. Each
backrest has two exterior horizontal grooves atZ32..35 and58..61. Grooves are
3 mm high and1.2 mm deep, wrap the rear and outward-side faces, and leave2.8 mm
of rear-wall thickness. The lower shoulders prevent the strap sliding downward.
Front sensors, wheel/motor locations and all four Tag rail sections stay fixed.
The battery enters part of the conservative ESP32 antenna RF reserve. This is
reported separately from physical collisions; RF performance requires testing.

TERMINAL ROUTING
User directs terminal wires toward the PCB. Five terminal service reserves
now extend8 mm outward and16 mm inboard. Those are provisional bend allowances,
not measured wire radii. Actual terminal solids, USB-C service path, vertical
pin-header access and screwdriver approach reserves have not been reduced.

PRINTED PARTS:13, SAME AS PREVIOUS REVISION
1 integral base: flat floor, PCB supports, motor docks, power locators,
  sensor guides, phone rails, UWB sockets and shell bearing interfaces.
1 shell: all four small Tag rails integral; removable for service.
2 motor trays: replaceable interfaces to the purchased motors.
2 motor caps: allow motor installation and positive printed retention.
1 caster saddle: replaceable because actual flange geometry remains unmeasured.
2 phone shoes: permit phone-width adjustment and separate flat-oriented printing.
2 UWB supports: removable antenna/carrier interfaces, suitable flat orientation.
1 battery frame: retained tested cavity; removable using ties and optional pins.
1 converter frame: one piece with integral dual-end clips; removable by two pins.
No additional printed bridge or PCB support part is introduced.

FIT VALUES RETAINED
Battery cavity83.8 x43.5; short-end cable exit16.
Converter metal70 x39 x1, clip gap1.2; complete module height32 is provisional.
ToF lateral25.8, thickness gap1.4; rear contact extension and header relief.
ESP lateral27.3, thickness gap1.0; grip bottom8; no removed tie holes restored.
Filament pin bore2.0, raw filament1.75. A1.9 trial was discussed, not applied.
Nominal PCB reference thickness1.5 is preserved even in intentionally tight slots.

VALIDATION / LIMITS
Consult reopened_native_checks.json and interface_verification.json for results.
Expected sensor press-fit overlaps are reported separately, never hidden.
Total center of mass, dynamic stability, caster flange, wheel hub offsets,
actual wire bends, unmodeled PCB population and battery removal remain physical
trial items. No RF-optimal positioning or zero-support slicing result is claimed.
The complete old LOW revision is preserved in the sibling assembly_trial_low folder.
Native files and exports in this folder supersede that layout for future review.

REPRODUCIBLE NATIVE BUILD
Run fusion_layout_b.py, then fusion_center_and_phone.py, then
fusion_rebuild_final_base.py in the reopened M07B document. The final rebuild
uses final_base_geometry.py to replace the entire intermediate base with fresh
features, including four compact post-top hooks. Export/reopen checks follow.
construction_checkpoint_pre_center_battery.f3d and history_separate_spring_clips
are historical, not for printing.
