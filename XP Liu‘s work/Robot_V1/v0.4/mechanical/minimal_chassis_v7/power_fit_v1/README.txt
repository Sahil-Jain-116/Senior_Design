SUPERSEDED FOR PRINTING BY ../power_fit_v2 (battery thin-ligament correction).
Do not use the V1 sliced G-code for the revised trial.

POWER FIT V1 - TWO INDEPENDENT TRIAL MOUNTS
2026-11-03. Units mm. Fit test only; no print job submitted.

LATEST MEASURED INPUTS
Battery plate84x43; converter70x39; metal edge about1 thick.
User confirms both undersides are flat. No standoff feet are needed.
Battery: shallow planar locating frame plus TWO cable ties through the chassis.
Converter: capture from the SHORT end with a releasable printed latch.
Chassis PCB retains its existing orientation. Motors will move underneath it.

PF01 BATTERY FRAME
Outer92.6x57.6x8; nominal inner84.6x43.6 gives0.3 clearance per side.
Flat bearing frame thickness2.4, locating walls rise5.6 above the bearing plane.
Two tie stations46 apart; four3.6x5 tie openings pass through the frame and wall.
The compact chassis must provide matching slots so ties wrap below the chassis,
not just around the loose frame. For standalone fit testing, thread the ties
through this frame and verify seating and cable clearance without overtightening.
Short-end cable opening16 wide, open at the top. Battery latch and contacts stay
uncovered. Tie position on the installed battery must clear its release latch.
Two optional2.1 bores and shallow-key openings provide later removable location.
The battery is retained by the ties; the printed walls only locate it in plan.

PF02 CONVERTER FRAME
Nominal70x39 flat metal edge, open frame about79x48x6 including finger tab.
Left short end has two fixed capture lips. Slide that end underneath first,
then lower the opposite end until the long in-plane spring catch seats over it.
Pull the outer finger tab outward to release, then lift the short end.
Clamp gap1.5 above the bearing face:1 nominal metal+0.5 trial clearance.
Long-edge guide spacing39.4; short-end datum spacing70.4.
The central opening63x33 leaves the underside exposed; short-end notch reliefs
avoid the PCB visible in the supplied photos. Actual notch positions are not
precision measured. Check those areas during fitting.
Spring thickness1.2; free arm approximately34 long. The catch overlaps the metal
edge about0.8. Elastic response and repeated use are not validated.
Mounting-pin holes are optional for the bench test; the final chassis needs
matching broad bearing surfaces and locating keys rather than pins carrying load.

WHY TWO SEPARATE PARTS
Each hardware item can be fitted, replaced and repositioned independently.
Neither device-specific retaining geometry is built into the future chassis.
The converter latch is integral with its small frame, not an extra loose part.

TRIAL PRINT AND FIT
Flat underside on the build plate, PLA,0.4 nozzle,0.20 layers,4 walls.
Do not place supports in the1.5 capture gaps or the long spring-arm relief.
Fixed capture lips have approximately1 mm local overhangs; inspect the underside
after printing. A physical trial is needed before releasing the full chassis.
Confirm battery drops in without force; confirm16 cable exit clears the lead;
check converter seats flat, latch closes, no PCB edge is pinched, and latch releases.
This package does not include printed Tag replacements or a revised full chassis.

FILES
ECE445_POWER_FIT_V1.f3d: native editable Fusion design.
ECE445_POWER_FIT_V1.step: assembly exchange.
stl/: original native exports. stl_print_oriented/: normalized flat-side parts.
Native dimensions are present on features. Some layout positions and ramp points
are fixed in sketches; changing one user parameter does not relocate all features.
