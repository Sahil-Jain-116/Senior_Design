# M11 shared rear posts and lift-off roof

A candidate for design review. The assembly footprint is 232 × 263 mm. Z0 is the underside of the chassis. The roof's exterior is at Z99.8. M10 remains the previous 50 mm option. The M11 files were generated offline as CAD solids and meshes. No M11 native Fusion timeline, physical fit result or submitted printer job exists.

## Assembly and service

The motor, battery, converter, PCB, sensors and removable caster/UWB interfaces come from M10. The floor, wheel guards and four Tag slides form a single structural print. The two aft corners each carry the ends of two perpendicular cards, giving six Tag posts instead of eight. All cards load from above. The shared corner leaves 2.7 mm of material between its independent channels. The pilot dimensions are 3.4 mm channel depth for a 3.2 mm plate and 0.25 mm lateral clearance per end. The full-size M10 carriers are too small for the M11 rail spacing.

Lower the roof vertically. The front legs have tapered guide pins: one round receiver and one elongated receiver accommodate width variation. The rear corner guides and flat seats on the posts steady the roof. Stops leave 1 mm vertical play above the cards when seated. Lift using the two finger openings. Before lifting the robot, grasp the chassis; the lid is gravity-seated. Shake retention, print warpage and thermal performance have not been tested.

| Uniform black square | Carrier width | Clear span between rear inner posts | Remaining clearance per side of 32 mm camera foot |
|---|---:|---:|---:|
| 60 mm | 81 mm | 50.5 mm | 9.25 mm |
| 65 mm, modeled | 87.25 mm | 38 mm | 3 mm |
| 70 mm | 93.5 mm | 25.5 mm | 3.25 mm overlap |

These figures assume the M11 corner datum, inner post thickness and existing white margin ratio. The 65 mm target yields 30% more image pixels per edge than 50 mm for identical camera, range and pose. Tracking performance still requires real footage. The four candidate faces use unique existing IDs. Nominal optical face centers are in vehicle/tag_layout_proposal.json. The painted cards and electronics in the preview are illustrative. The mechanical STEP has five printed components, with the three small caster/UWB parts reused from M08. Dedicated M11 full-size printed Tag artwork is outside this vehicle review.

## Geometry and printing

Open vehicle/M11_assembly.step for the assembled solids. The two standalone STEP files share the original assembly coordinate system. The chassis STL is flat side down; the lid STL is exterior face down so the legs, perimeter and ribs grow up from the skin. The two 0.4 mm-nozzle A2L plate projects and slices are in vehicle/print. Chassis: 232.38 g and 8 h 13 min. Lid: 164.39 g and 4 h 3 min. These figures cover only the new structural prints. Both final slices returned success with no slicer warning.

The 27 × 26 × 24 mm shared-corner specimen is cropped from the vehicle CAD. It can exercise two 3.2 mm plate edges simultaneously before committing a full chassis. It measures corner engagement, not full-width fit or full post stiffness.

Each new printed part is one valid closed solid. The installed lid has zero computed volumetric overlap with the base. The lid was tested with installed hardware and cards at 15 vertical positions from seated through +100 mm. With it off, each card's continuous +100 mm withdrawal prism clears the other three cards, the modeled base and hardware. The existing camera/ToF slot interference fits are carried over and reported separately. The RF keep-out, USB and plug/tool proxy checks show no increased overlap; these proxies do not determine real RF, optical or heat-transfer performance. The M10 battery latch travel limitation also carries over. Numeric results are in vehicle/fit_check.json.

