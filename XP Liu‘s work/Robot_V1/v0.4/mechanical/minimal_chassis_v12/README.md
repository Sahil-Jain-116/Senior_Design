# M12 wraparound shell with front and rear locking keys

Open vehicle/M12_assembly.step to review the seven printed components in their locked positions. The preview adds illustrative hardware and Tag faces. CAD and meshes were generated offline. The native Fusion design has not been updated. All print jobs remain unsent.

## Enclosure and access

The one-piece roof extends down both flanks, around the beveled nose and across the rear. The nominal skin is 1.8 mm thick. Each front sensor has its own unglazed aperture. A rear camera opening, USB-C access and ventilation slots remain. Each Tag bay opens at the bottom of the removable shell to avoid bridging the full window while printing. A chassis-mounted sill closes the bottom edge in assembly. The shell-to-chassis nominal skirt clearance is 0.55 mm per side. This is a ventilated enclosure.

The chassis rails carry four equal 65 mm black squares on 87.25 × 87.25 × 3.2 mm carriers. The M11 electronics layout, shared Tag posts, splash/drive wheel guards and detachable caster mount carry forward. The dark artwork in the preview stands in for the four installed cards. The skin outline is 236.7 × 267.7 mm in plan. The front and rear locks locally increase overall length to 289.2 mm. The top is 99.8 mm above the chassis underside. These dimensions exclude the distance down to the tire contact plane.

Lower the shell on its guides. At each bumper, pass a key through the first chassis ear, shell lug and second chassis ear. Check the barbed shoulder has emerged and springs back beyond the far ear. The shoulder retains the key axially. The solid shank carries vertical loads across two shear planes. Both ends use the same key, turned over at the rear. For service disconnect any plugged-in USB cable, squeeze each fork at its exposed tip and slide the key out by its head. Lift the shell vertically. All four Tag cards stay in their chassis slots.

## Checks and trial

Installed key cross-section is 7 × 4 mm through a 7.8 × 4.6 mm opening. The shoulder overlaps the far ear opening by 1.15 mm. CAD checks physically obstruct both a 1 mm lift against either locked key and a 1 mm axial key pull with its barb relaxed. A conservative envelope for the squeezed key cleared the withdrawal path. With both keys removed the shell cleared 15 positions over a 100 mm vertical lift. See vehicle/fit_check.json and vehicle/lock_and_optics_check.json. The camera and ToF openings clear the provisional optical cones used in that report. The actual lens positions, powered sensor behavior, cooling, hand access and shock loads still need bench verification. At the sampled oblique views, the inherited Tag rails encroach on the outer white margin. The new shell clears the sampled white-field envelopes through 45 degrees horizontal and 20 degrees vertical. Detection range and angular coverage depend on the actual tracking setup.

The lock trial plate contains a matching chassis crop, inverted shell crop and one full-size key. Remove supports and check that the key can be inserted, springs out completely beyond the far ear and can be removed by hand after squeezing the fork. Tug the assembled crop apart with the key locked, cycle it repeatedly and inspect the fork root and ears. On a full assembly repeat the front and rear pull check and test low-speed starts, stops and turns. Retention force, fatigue and driving behavior have not been physically measured.

## Offline print plates

Each editable A2L PLA project in vehicle/print has its own sliced archive. Use a 0.4 mm nozzle, 0.20 mm layers and four walls. The chassis is flat side down, the cover is roof face down and both identical keys print flat. The chassis, cover and fit trial use build-plate tree support. Estimates include startup overhead. All four final slices returned success without warnings. Archive integrity and embedded G-code were verified in vehicle/print/slice_check.json.

| Plate | Estimated time | Filament |
|---|---:|---:|
| Chassis | 8 h 33 min | 238.87 g |
| Full shell | 7 h 00 min | 293.42 g |
| Two keys | 12 min | 2.31 g |
| Independent lock trial | 41 min | 10.82 g |

