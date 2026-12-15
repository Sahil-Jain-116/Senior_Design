M07 ASSEMBLY TRIAL - LOWER SIDE-FACING UWB AND POWER V4
Latest user decisions: 2026-11-03. Units: mm.

This folder is an isolated revision of the checked approved_layout_a native
assembly. That previous archive is preserved. No printer job is submitted by
these scripts. Exported artifacts are valid only after native and mesh checks.

CHANGES
- Main PCB underside remains52. Preserve its orientation, four straight posts,
  gussets and USB-C access. The earlier proposed42 height is rejected.
- Both UWB boards remain vertical, yaw90 degrees about the vertical axis, then
  lower60. Carrier bottom30, carrier top70, antenna top80.5. Small Tag top70.25.
  Carrier heads also move2 aft to clear J9's modeled service reserve. The tenons
  retain their original socket positions. This is not an RF-performance claim.
- Raw1.75 filament pin bores shrink2.1 to2.0, including both mating parts.
  Keep existing head recesses, seating shoulders and bearing surfaces.
- Battery cavity84.0x43.6 becomes83.8x43.5. Keep the16 short-end wire exit,
  continuous bearing lands, two tie paths and removable chassis attachment.
- Converter retains70x39x1 nominal metal plate and1.2 capture gap. Both short
  ends have integral elastic arms; no loose end lock or lock pins remain.
  Arm thickness2, free length15, clip overlap on nominal plate0.5. Lead-ins
  and through-floor relief provide in-plane flex. New clip strength/fit still
  needs a physical trial; the previous V3 fit was confirmed by the user.
- Latest sensor trial slots: ToF25.8 lateral x1.4 thickness; ESP27.3 x1.0.
  ToF rear capture lips extend1 inward on each side; front lips stay short.
  Rear lip corners are locally relieved for the existing ToF header reserves;
  the full extension is retained at the PCB-contact face. Keep232x300 overall
  footprint and existing front-row position for rear headers and cable routing.
  Remove the obsolete vertical tie and rear return holes. The nominal camera
  PCB reference remains1.5 thick, so its experimental1.0 slot is an intentional
  interference condition and must be reported, not disguised as zero overlap.
  ToF1.4 also intentionally overlaps its nominal1.5 reference by0.1 total.
- Four small Tags: two sides and two rear. Printed Tag geometry and rail
  sections are unchanged; no front Tag is added.

PRINTED PARTS - EXPECTED13
1 flat chassis with mounting sockets/posts/sensor mounts and shell seats.
1 shell with four integrated Tag supports; separate for equipment access.
2 motor trays and2 caps; separate for motor insertion and replacement.
1 caster saddle; replaceable while caster interface remains provisional.
2 phone shoes; separate for adjustable phone width and printable high backs.
2 UWB supports; separate for print orientation and service/reorientation.
1 battery frame; removable power module retention and trial adjustment.
1 converter frame with integral clips; removable, independently replaceable.

VALIDATION LIMITS
Native checks cover represented solids, hardware envelopes and service reserves.
Actual cable bends, missing PCB population, caster flange, hub offset, phone
optical position, snap fatigue and RF behavior require an assembly trial.
Do not print stale projects from approved_layout_a in place of this revision.

REPRODUCTION
Run fusion_revise.py once in the Fusion Python console to import the preserved
baseline and build the intermediate revision. Then run fusion_finish.py once
to apply the final ToF trial, J9 clearance and corner clip geometry. Finally run
fusion_tof_header_relief.py once to restore the complete header service reserve.
Never repeat
the finish operation on an already finished document. Native scripts export
and reopen the archive. Offline follow-up: normalize_export_poses.py,
audit_exports.py, verify_interfaces.py, prepare_full_plates.py, render_review.py.
The three A2L projects are unsliced until opened and reviewed in Bambu Studio.
