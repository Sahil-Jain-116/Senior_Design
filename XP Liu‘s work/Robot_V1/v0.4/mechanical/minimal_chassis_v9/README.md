# M09 motor retention and shell registration

Status: compatible-size base STEP/STL generated and checked offline. The native Fusion update script is prepared but has not been executed; no M09 F3D or compact chassis has been generated. No print was sent for this revision.

## Implemented base revision

- Motor fore/aft clearance decreases from 37.4 to 37.1 mm: each stop moves inward 0.15 mm. Lateral clearance remains 19 mm.
- Tall motor snap hooks are removed. Low rigid side walls and front/rear stops locate each motor, and two zip ties retain it against the saddle.
- Each saddle has two transverse tunnels, 4.2 mm wide by 2 mm high, intended for 2.5–3.6 mm wide ties. The underside remains flat, with 3.4 mm of material below the tunnels. The roof bridges only the 4.2 mm channel width.
- Route ties through the saddle, wrap over the motor, and keep locking heads inboard away from wheels, leads and encoder parts. Install the motors and ties before the removable battery frame. Verify physical insertion, tool access and retention before printing a complete replacement base.
- Front and side floor registration lands reduce the local shell gap from 0.60 to 0.25 mm. These are integrated extensions of the 3 mm floor, not thin vertical fins. Existing shell, bearing ears, pins and Tag slide profiles are retained. The smaller gap still requires a physical fit check for the printer/material.
- PCB height/orientation, tested battery and converter holders, and the 20 mm caster arrangement are retained.

## Files

- `01_BASE_M09_tie_saddles_shell_registers.step`: revised base solid in original assembly coordinates.
- `stl_print_oriented/01_BASE_M09_tie_saddles_shell_registers.stl`: complete revised base, flat underside on Z=0, millimetres.
- `stl_assembly/`: same base in original assembly coordinates.
- `fit_trials/M09_MOTOR_right_tie_fit.stl` and `M09_MOTOR_left_tie_fit.stl`: small isolated saddle trials, approximately 27.5 × 47 × 13.5/13.3 mm. These are sacrificial fit coupons, not detachable production mounts.
- `fusion_apply_m09.py`: unexecuted native Fusion reproduction script. It imports the preserved M08 F3D into a separate document; successful execution is recorded separately. Syntax checking does not validate Fusion execution.
- `revision_check.json`: geometry checks and remaining physical uncertainties.

The base is a valid single BRep solid and the exported mesh is watertight. Comparing 221 relevant BRep pairs against M08 found no new/increased intersections; the retained shell has zero overlap volume. Existing intentional press fits are not cleared by this comparison. The full nominal converter envelope is excluded as in the prior comparison. These checks do not establish printed strength, motor lead access or tie-head fit.

## Further compact packaging proposals (not print geometry)

The layout image is a top-view packaging study; it does not show every retaining feature or connector.

| Option | Width × length | Changes |
|---|---|---|
| Existing | 232 × 300 mm | Current compatible envelope |
| A | 232 × 275 mm | Retain battery direction; move front sensors rearward 25 mm |
| B target | 224 × 255 mm | Rotate battery frame 90° in plan; move front sensors rearward 45 mm; move side Tag supports inward 4 mm each |

Both options keep the battery and PCB centred, PCB orientation and Z=52, wheel/motor/caster positions, and a 20 mm rear sensor-header reserve. The nose tapers to 160 mm. B reduces bounding-rectangle area about 17.9%; this is not a material or print-time estimate.

Option B is a useful next design target but has only 1.2 mm between the battery frame and motor saddles, and about 1.4 mm provisional clearance between translated side Tag rails and UWB supports. The battery pack stays upright; only its plan orientation changes. The sensor-header reserve ends 9 mm before the battery body. The body ends 8.75 mm before the old antenna reserve in plan, which does not establish RF performance.

Before making a compact print: rebuild base and shell together, relocate battery locating/pin/tie interfaces, validate complete Tag/UWB joints and tie heads, preserve physical connector bend space, and update Tag extrinsics for moved carriers. Do not scale the current mesh: this would invalidate all hardware fits.
