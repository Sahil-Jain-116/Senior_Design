M07 APPROVED COMPACT CHASSIS - NATIVE FUSION MODEL
2026-11-03 | mm | User approved layout_review_a and requested CAD construction.

DESIGN
232 wide x 300 long shell; nominal 224 x 294 x 3 main floor, local shell seats.
Main PCB keeps the approved orientation: 140 x 120, underside Z52, four straight
8 x 8 posts at legacy (+/-66,-47/65), with 132 x 112 mounting pitch.
Official FIT0450 motor STEP geometry is used to check the replaceable printed
trays/covers beneath the PCB. No motor zip ties. Wheel D65 x25 is user supplied;
hub offset remains provisional. Motor cable reserves extend inward30 per side.
Battery and converter are transverse, side by side at the rear, separately
removable. V3 incorporates the physical V2 trial feedback; chassis attachment holes remain compatible.
Phone has two adjustable shoes with65-tall backs, nominal width indexing in
5 mm increments. Elastic bands remain necessary; avoid phone optics/buttons.
Front ToF/CAM/ToF and rear CAM edge guides are integral with the base. Straight
rear header insertion volumes are reserved. No unconfirmed CAM-MB is modeled.
UWB supports are separate for flat printing and remain on the chassis.
Four SMALL Tag rails (two sides, two rear) and uprights form ONE removable passive shell.

PRINTED PARTS -14, EXCLUDING TAG CARRIERS AND INLAYS
01 Base x1: flat main underside, straight PCB posts, bearing sockets, sensor
   edge guides, wiring slots, power locators and shell bearings integrated.
02 Motor tray x2: separately replaceable for actual gearbox/axle-height fit.
07 Motor cap x2: must lift off to install/remove each motor; roof-down printing.
03 Caster saddle x1: separately replaceable because flange and height unmeasured.
04 Phone shoe x2: separate for width changes, different phones and side printing.
05 UWB support x2: separate for flat printing and service replacement.
08 Battery frame x1: V3, long clearance reduced0.6 mm; two ties retain pack and frame.
09 Converter frame x1: V3, separately removable; thick fixed short-end lips.
10 Converter lock x1: rigid removable short-end wall, two horizontal filament
   pins. Separate to permit insertion/removal without a weak flexure.
06 Tag shell x1: lifts for electronics access; Tag supports stay integral.

JOINTS AND ASSEMBLY
Broad bearing faces/socket walls carry weight and lateral forces. Raw1.75
filament pins in nominal2.1 bores retain joints; they are not primary beams.
Pin shafts need end retention. pin_schedule.json gives nominal lengths and
formed-head clearances; loose straight rods can migrate. Replace pins on
disassembly when end retention cannot be released intact.
Four shell pins are transverse. Separate motor-cover, caster, phone and UWB
pins are modeled. An extra motor tray pin is optional: the pinned cover retains
the installed motor/tray. Assemble electronics before fitting the Tag shell.
Main PCB uses existing mounting holes and vertical posts; tie returns are
provided inboard. Route ties to avoid board components and solder pads.
Battery short-end cable opening faces the central corridor. Route two ties
through BOTH the V2 frame and matching deck slots; tie stations are46 apart.
Converter has fixed capture lips at one short end and a rigid lock at the
other. Remove the shell for access to the two short transverse lock pins.
Nominal metal gap1.2 mm for~1 mm plate;3 mm-thick lips replace the thin flexure.
The battery trial had~1 mm total long play. The inner length is reduced from
84.6 to84.0; target remaining physical play~0.4. Effective battery plate length
83.6 is inferred from that trial, not remeasured. External frame/ties unchanged.

DETAILED-DESIGN REFINEMENTS FROM THE APPROVED SKETCH
Phone front pin rail nests in a pocket under its shoe to clear the front Tag.
Deck reliefs accommodate the unchanged low Tag stops and rail section.
Power mounts use their EXISTING vertical V2 holes with recessed lower pin
heads, rather than introducing transverse joints incompatible with those
trial parts. Battery pins are optional with the two through-deck ties.
Power frames are removable but their deck locations are fixed by outer
registration. The sketch's optional +/-2 lateral adjustment is not implemented.
Change the deck locators parametrically if trial wiring requires repositioning.

COORDINATES
Legacy design X points vehicle-left; Y negative is front; Z0 is deck underside.
Fusion model uses global X=legacyX+127, Y=legacyY+145, unchanged Z, all mm.
The sketch display uses X=-legacyX,Y=legacyY+140. This is not a PCB rotation.
PCB substrate expected global bounds: (57,94,52) to (197,214,53.51).
Wheel contact nominal legacy (+/-86,-21); caster contact (0,64).
Power frame centers: battery(-56.7,119), converter(62,119), bottomZ3.

LOCKED TAG INTERFACE
Original68.5 small carrier,69 slide width and full original retaining-lip
section are preserved. No old Tag meshes are scaled or overwritten.
Four rails are checked at five heights against the locked section formula.
Reuse the original front small Tags on the side rails: right IDs0/6/12, left
IDs1/7/13. Rear IDs3/4,9/10,15/16 need new SMALL carriers/inlays. Existing large
Tags will not fit these rails. Update detector extrinsics to the new layout.
tag_layout.json records nominal face positions for three robots, not calibration.

VALIDATION / LIMITS
Final native_checks.json and reopened_native_checks.json report exact BRep
interferences, feature health, body counts and the persisted PCB placement.
mesh_audit.json checks14 single connected watertight exported printed meshes.
rail_section_verification.json and tag_file_hashes.json check the locked fit
and preservation of46 original Tag source STL files.
Reference hardware is not included in the printed STL folder. Hidden service
volumes and pin references remain in the native document for review.
The PCB source lacks full PS1/PS2/D1 population. Caster flange/height, wheel hub
offset, real connector bends, spring behavior and phone optics need hardware
trial. Pololu3692 requires its own adapter if installed instead of Adafruit5396.
Actual loaded CG must lie within the wheel/caster contact triangle with margin;
the rear battery overhang makes a weighed stability check necessary before a
full-chassis print release. CAD interference does not validate strength or CG.
Print-oriented meshes are orientation candidates, not support-free certification.
No full chassis slice or printer command is issued by this modeling task.

FILES
ECE445_M07_compact_chassis.f3d: editable native features and reference assembly.
ECE445_M07_compact_chassis.step: exchange assembly, includes reference geometry.
stl_assembly/:14 printable parts at assembled positions, no hardware meshes.
stl_print_oriented/:individual meshes positioned on a build plane.
reference_stl/:nonprinted hardware, keep-outs and nominal pin geometry.
review_*.png: review views drawn directly from final exported meshes.
fusion_build.py: clean construction recipe; no old chassis solid imports.
fusion_references.py / fusion_check.py / fusion_export_final.py: native checks.

USER UPDATES INCORPORATED DURING MODELING
ESP32-CAM width27 mm confirmed; bottom8 mm retained,4 mm inward per side.
Front/rear guides leave19 mm central width open, provisional20 mm rear cable
space, and no clamps above the bottom8 mm. Header/cable reference respects
these user-confirmed grip zones.
User approved omission of both front Tags. Their rails/uprights and obsolete
base reliefs are suppressed in native history; no front Tag remains installed.
front_optical_review.png documents the former projected occlusion and removal.
Side lower perimeter slots clear unchanged Tag carriers without altering rails.
V2 converter trial was loose and its thin flexure weak. V3 uses a rigid
3 mm wall, thick lips and two short retaining pins. Physical V3 fit remains
untested; no new print has been submitted.

2026-11-03 SENSOR FIT FEEDBACK - V4 PENDING DESKTOP EXECUTION
User confirms left/right guide width fits, but PCB-thickness slot is too loose.
Ruler-measured PCB thickness is approximately1.5 mm. Change net slot2.8 to
1.7 mm (0.2 total clearance), thickening each inner lip face0.55 mm symmetrically.
Apply to both front ToF guides and front/rear ESP32-CAM guides. Keep lateral
widths, ESP bottom8 mm grip,4 mm per edge and cable openings unchanged.
Clean-build source and a pending native revision script are updated. Fusion
archive/STL have NOT yet been updated because user paused desktop use while
gaming. Do not reprint the existing base G-code or V3 sensor coupons. Preserve
prior trial files and printer state. Run fusion_sensor_slot_v4.py after desktop
use resumes, verify/export new V4 coupons, and reslice the base.

2026-11-03 LATEST SENSOR SLOT TARGET - SUPERSEDES1.7 MM PROPOSAL
User requests both ToF and ESP32-CAM thickness slots at1.6 mm for tighter fit.
Nominal PCB thickness remains~1.5 mm; total nominal clearance0.1 mm.
Each old2.8 mm slot inner face moves inward0.6 mm symmetrically.
ESP lateral27 mm board width and bottom8 mm /4 mm-per-side grip unchanged.
Pending native script and clean-build recipe updated; native Fusion archive,
STL and slicing remain pending until desktop use resumes. Fit not validated.

2026-11-03 V4 native update APPLIED: sensor slots now1.6 mm. Reopened assembly0 interference/feature errors;14 watertight parts,20 Tag section checks. Two exact coupons exported and actual mesh slots verified1.6 mm. Full-base sliced files remain stale; see print_projects/PRINT_STATUS.txt.
