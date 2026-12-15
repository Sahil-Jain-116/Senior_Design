# M08 hardware-fit revision — 2026-11-20

This revision follows physical feedback on the M07B print. M07B is preserved. The design is not a released physical-fit result, and no print job has been submitted for M08.

## Changes

| Interface | M08 geometry | Reason |
|---|---|---|
| Caster | Ground-to-mount height 20 mm; mount bearing plane Z6.15 mm, 4 mm below M07B | Match the user's measured total caster height |
| Motors | Two integral saddles, each with two fixed outboard hooks and two accessible inboard snap fingers | Replace separate trays, covers and pins with a direct installation |
| Phone | Both supports and their dedicated deck rails, slots and pin holes removed | User requested removal |
| Main PCB | Hook overlap increased from 0.6 to 1.5 mm; seat Z52 and 1.7 mm seat-to-lip gap retained | Improve capture without lowering the PCB into the USB-C clearance |

The 20 mm caster height is measured. The 13.85 mm nominal ground clearance still derives from the existing 65 mm drive-wheel envelope and axle height, not a new physical wheel measurement. The caster flange outline remains unmeasured; its universal attachment slots are retained.

## Motor installation

Place the gearbox on the broad bearing seat. Engage its outer top edge under the two fixed hooks, then press the inner edge down until both inner fingers engage. The seat carries vertical load; front/rear stops and side datums constrain translation. Release the two accessible inner fingers toward the chassis center and lift the inner motor edge. No motor zip ties, cover pieces or filament pins are required.

Nominal gearbox side opening is 19.0 mm for the imported 18.6 mm gearbox, with 0.8 mm hook overlap and 0.2 mm roof clearance. Spring walls are 1.8 mm thick and 6 mm wide. These values require a physical insertion, release and retention trial in the intended material. Do not infer holding force or fatigue life from the geometry checks.

## Printed parts

1. Main base, including motor saddles and PCB posts.
2. Caster saddle: separate to permit fitting and underside access; existing chassis pin attachment retained.
3–4. Two UWB supports: separate for mounting and printable orientation.
5. Outer shell with integral Tag posts: removable for access; the four existing small-Tag slides are retained.
6. Battery locator: separate to retain the previously tested removable mounting.
7. Converter holder: separate to retain the previously tested dual-end clips and removable mounting.

The battery and converter fits, sensor fits, main-board orientation, UWB arrangement and Tag geometry are otherwise unchanged. The new motor trials are cropped from the completed base geometry, not separate approximations. They are optional fit specimens, not additional vehicle components.

## Files and verification

- `ECE445_M08_fit_revision.f3d`: native editable assembly.
- `ECE445_M08_fit_revision.step`: neutral assembly geometry.
- `stl_print_oriented/`: seven individual printable parts.
- `fit_trials/`: separate left/right motor fit coupons; small physical trials are recommended before reprinting the base.
- `M08_STL_AND_FIT_TRIALS.zip`: print-oriented meshes and motor coupons.
- `native_checks.json`: Fusion body interference and feature-health report, including intentional press-fit overlaps and inherited reserve conflicts.
- `mesh_audit.json`: closed-manifold and connected-component checks.
- `pcb_snap_section_verification.json`: measurements of all four hooks from exported geometry.
- `motor_section_check.json`: static motor-envelope section checks.
- `interface_verification.json`: caster height, removed phone features and motor coupon checks.
- `rail_section_verification.json`, `tag_file_hashes.json`: retained Tag-interface checks.

This revision does not certify physical cable routing, unmodeled PCB population, snap strength, caster flange fit or mass distribution. The old checkpoint archive is intermediate, not the final M08 model.

## Completed checks

- The exported native archive was reopened successfully: seven single-solid printed components, no active feature errors.
- Fusion checked 540 body pairs. No motor, caster, PCB-hook or printed-joint collisions were reported. The five retained overlaps are two ToF interference fits, two camera interference fits, and the battery envelope against the ESP32 antenna reserve. The antenna-reserve conflict remains unresolved.
- All seven printed meshes and both motor coupons are single connected, watertight meshes.
- All four PCB-hook sections retain a 1.7 mm seat-to-lip gap. The caster bearing plane measures Z6.15 mm in the final exported mesh.
- Twenty Tag slide cross-sections match the locked interface, and all 46 original Tag mesh hashes are unchanged.
