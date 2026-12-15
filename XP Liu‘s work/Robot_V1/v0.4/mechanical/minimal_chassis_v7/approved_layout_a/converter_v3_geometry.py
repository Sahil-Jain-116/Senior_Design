"""Rigid converter end lock; execute with the native Fusion construction helpers."""
converter=comp('09_CONVERTER_V3_rigid_base')
cx=115
rect(converter,'Continuous flat converter bearing frame',cx-38,-24,79,48,0,2.4)
rect(converter,'Open metal underside',cx-31.5,-16.5,63,33,0,2.4,'cut')
for yy in [-21.3,19.7]:rect(converter,'Long-edge location',cx-33,yy,66,1.6,2.4,1.8)
for yy in [-18,10]:
    rect(converter,'Thick fixed short-end wall',cx-38,yy,2.8,8,2.4,4.2)
    rect(converter,'Thick fixed capture lip',cx-38,yy,5,8,3.6,3)
    rect(converter,'Rigid outboard pin bearing',cx+39.1,yy,2.4,8,2.4,9)
    rect(converter,'Broad short-end datum under lock',cx+35.2,yy,3.6,8,2.4,1)
for x,y in [(cx-34,-21.8),(cx+33,21.8)]:
    hz(converter,'Existing frame-to-chassis pin',x,y,2.1,10)
    hz(converter,'Formed chassis pin head clearance above bearing floor',x,y,3.4,4,2.4)
for yy in [-14,14]:hx(converter,'Short transverse lock pin',cx+38.65,yy,8.4,2.1,8)
converter_cap=comp('10_CONVERTER_V3_rigid_end_lock')
rect(converter_cap,'Rigid removable short-end wall',cx+35.8,-18,3,36,3.4,8)
for yy in [-18,10]:rect(converter_cap,'Thick metal-edge capture pad',cx+33,yy,5.8,8,3.6,3)
for yy in [-14,14]:hx(converter_cap,'Short transverse lock pin',cx+38.65,yy,8.4,2.1,8)
