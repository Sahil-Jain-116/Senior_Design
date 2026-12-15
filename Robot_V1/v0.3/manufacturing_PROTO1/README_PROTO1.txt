TEAM 55 - ROBOT V1 v0.3 - PROTO1 - ENGINEERING SAMPLE
Date: 2026-10-08

Owner-authorized first prototype run: five bare PCBs and one top stencil.
See ../review/Prototype1_Release.txt and PCB_Review_Report.txt for open risks.

Nominal PCB: 100 x 100 mm, 2 copper layers, 1.6 mm FR4, 35 um copper.
Confirm the actual fabricator stackup before ordering. No controlled impedance
has been certified. Minimum track/clearance setting is 0.16 mm; minimum plated
drill is 0.30 mm. Four 3.2 mm NPTH mounting holes on a 92 x 80 mm pattern. Excellon files separate plated
and nonplated holes; USB shell slots are plated. Do not mirror Gerber layers.
All layers/drills use the same absolute coordinate origin.

Included: front/back copper, mask, silk, paste, Edge.Cuts, Gerber job file,
PTH and NPTH Excellon and drill maps. Empty back paste/silk are intentional.
The full top paste layer includes optional DNP apertures. For the default BOM,
use ../stencil_PROTO1/Robot_V1_Default_F_Paste.gtp, which omits all six DNP
resistors. No bottom stencil is needed. Reflow is required for exposed
pads. There are no specified filled/capped via-in-pad holes.

The project silkscreen identifies PROTO1 / TEAM 55. This package is for the
first engineering iteration. TA ordering and fabricator DFM acceptance remain
part of order processing. Physical component/harness matching precedes assembly.
Power-sequence, thermal, stopping and USB/RF tests follow assembly and gate use.
J22/J23 and JP1/JP2/JP3 headers are fitted; shunt caps absent by default.
R11..R14 and R44/R45 remain DNP. No order placed.
