TEAM 55 - ROBOT V1 v0.3 - DEFAULT-POPULATION TOP STENCIL - PROTO1

Stencil aperture file: Robot_V1_Default_F_Paste.gtp
Board outline reference: Robot_V1-Edge_Cuts.gm1 (100 x 100 mm).
Use this top stencil file instead of manufacturing_PROTO1/Robot_V1-F_Paste.gtp.
The manufacturing folder retains the complete native paste layer for reference.
No bottom stencil is required; there are no bottom-side paste apertures.

R11, R12, R13, R14, R44 and R45 are DNP: their 12 openings are omitted.
All other paste geometry, including segmented exposed-pad windows, is unchanged.
Through-hole terminals and headers are soldered separately after SMT reflow.
Gerber coordinates match the PCB exports. Do not mirror, scale, add a global
aperture reduction, or replace segmented exposed-pad windows with a solid opening.
Top_Stencil_Preview.png is a visual reference, not manufacturing artwork.

Confirm stencil foil thickness, frame/outer size, alignment method and aperture
release with the stencil provider before ordering. These mechanical/process
parameters are not specified by a paste Gerber. Follow PCB_Review_Report.txt
and Prototype1_Release.txt for the owner-authorized five-board prototype scope.
Regenerate with tools/build_v03_stencil.py after native PCB or population changes.
