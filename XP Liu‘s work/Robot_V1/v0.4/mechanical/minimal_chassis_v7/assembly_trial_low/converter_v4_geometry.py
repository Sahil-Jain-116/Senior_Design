"""Integral side arms; corner lips avoid the photographed short-edge notches."""
converter=comp('09_CONVERTER_V4_integral_dual_end_clips');cx=115
rect(converter,'Flat removable bearing frame',cx-38,-24,79,48,0,2.4)
rect(converter,'Open metal underside',cx-31.5,-16.5,63,33,0,2.4,'cut')
for s in [-1,1]:
    rect(converter,'Full-depth arm clearance',cx+34.1 if s>0 else cx-38.1,-19,4,38,0,2.4,'cut')
    rect(converter,'Broad central arm root',cx+33.8 if s>0 else cx-38,-2,4.2,4,0,2.4)
    rect(converter,'Two integral short-end cantilevers',cx+35.2 if s>0 else cx-37.2,-18,2,36,0,6.6)
    for t in [-1,1]:
        # R1 horizontal root blend, approximated by12 short sketch segments.
        pts=[(37.2+1-math.cos(k*math.pi/24),3-math.sin(k*math.pi/24)) for k in range(13)]
        pts += [(37.2,2)]
        poly_z(converter,'R1 root blend',[(cx+s*xx,t*yy) for xx,yy in pts],0,2.4)
        pts=[(35.3,3.6),(34.5,3.6),(34.5,4.5),(35.2,5.2),(35.3,5.2)]
        profile_xz(converter,'Corner capture lip outside metal notch',[(cx+s*xx,z) for xx,z in pts],t*14,8)
for yy in [-21.3,19.7]:rect(converter,'Long-edge datum',cx-33,yy,66,1.6,2.4,1.8)
for x,y in [(cx-34,-21.8),(cx+33,21.8)]:
    hz(converter,'Existing frame-to-chassis pin',x,y,2,10)
    hz(converter,'Chassis pin head clearance',x,y,3.4,4,2.4)
m=c.Matrix3D.create();m.translation=c.Vector3D.create(-5.3,11.9,.3);PARTS[-1].transform2=m;capture()
