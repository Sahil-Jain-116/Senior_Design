ECE445 M05 - INTERNAL FRAME CLIPS AND TALLER PHONE SUPPORTS
2026-11-03 | Units: mm | Native CAD revision; physical fit remains untested.

CHANGES FROM M04
Phone: two existing adjustable shoes retain their 28 mm wide, 4 mm thick back
supports. Back height increases from35 to65 above the seat (top Z53 to83).
The lower seat, front lip, lateral adjustment and17 mm nominal phone gap stay
unchanged. This supports more of the phone back; it does not independently
clamp the phone. Soft elastic bands still prevent tipping and lift-out.
The middle remains open. Check camera islands and side buttons for each phone;
no unmeasured phone-specific lens clearance is claimed. Add thin soft pads.
Shoes print on their existing outer flat side, so the taller back lies on the
bed instead of requiring a tall unsupported print. Two pieces remain adjustable.

Frame: four external nylon ties are replaced by four integral internal snap
arms. Each arm is8 wide x1.5 thick; its free region is approximately21 long.
Arms rise from the low perimeter toZ26 and have inward hooks nearZ22.
The chassis has four matching catch pillars toZ24. Hooks engage positive
windows with0.3 mm nominal vertical clearance; retention overlap is1 mm.
The hooks use a45-degree insertion ramp. Local clip roots project3 mm inward
from the perimeter; actual bridging and snap fit need a printed trial.
All clips are inside the existing outer envelope, below the Tag panels.
No separate caps, visible tie heads, or additional printed components.
The old tie cuts are suppressed and old schematic frame ties hidden.
Four existing bearing ears and two front locators still carry/locate the frame;
the snaps only prevent lift-off. Do not lift the loaded vehicle by the frame.
To remove: flex each tongue outward about1 mm, lift that corner slightly to
keep its hook disengaged, then release the other corners. Do not pull the Tag.

UNCHANGED
Eleven printed parts: base1, motor trays2, motor snap covers2, caster saddle1,
phone shoes2, UWB posts2, passive Tag frame1. All reasons for these removable
interfaces remain as described in ../minimal_chassis_v4/README.txt.
Motors use printed covers, with no motor ties. PCB remains on four straight
supports, battery/converter behind it. PCB, power and sensor ties remain where
documented; this change removes only exterior frame ties.
Tag carrier files, rail lip geometry and slot fit are preserved.

FILES AND REPRODUCTION
ECE445_M05_internal_clips_tall_phone.f3d: editable native assembly.
ECE445_M05_internal_clips_tall_phone.step: interchange assembly.
stl_print_oriented/: 11 print-oriented meshes, not sliced or sent to a printer.
fusion_update_m05.py imports the verified M04 archive into a new document and
applies this revision. It leaves the M04 archive untouched.
fusion_check_m05.py checks solid interference against existing reference models.
audit_exports.py verifies closed meshes, five rail sections and46 Tag hashes.
No Bambu Studio or printer interaction. Snap fatigue, phone stability under
motion, strap routing on the actual phone and manufacturing fit remain untested.
