"""M11 shared corner slides and drop-on roof. Coordinates in assembly millimetres."""
import json
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh
from shapely.geometry import Polygon
P=Path(__file__).resolve().parent
OUT=P/"vehicle"
OUT.mkdir(exist_ok=True)
M10=P.parent/"minimal_chassis_v10/vehicle"
V=cq.Vector
def box(x,X,y,Y,z,Z):
    return cq.Solid.makeBox(X-x,Y-y,Z-z,V(x,y,z))
def xy(poly,z,Z):
    wire=cq.Wire.makePolygon([V(x,y,z) for x,y in poly],close=True)
    return cq.Solid.extrudeLinear(wire,[],V(0,0,Z-z))
def yz(points,x,X):
    wire=cq.Wire.makePolygon([V(x,y,z) for y,z in points],close=True)
    return cq.Solid.extrudeLinear(wire,[],V(X-x,0,0))
def round_box(x,X,y,Y,z,Z,r):
    s=box(x,X,y,Y,z,Z)
    return s.fillet(r,[e for e in s.Edges() if abs(e.tangentAt().z)>.99])
def cylinder(x,y,z,Z,r):
    return cq.Solid.makeCylinder(r,Z-z,V(x,y,z))
def stl(s):
    v,f=s.tessellate(.025,.1)
    return trimesh.Trimesh([p.toTuple() for p in v],f)
def save(shape,name,invert=False):
    shape=shape.clean()
    assert shape.isValid() and len(shape.Solids())==1,(name,len(shape.Solids()))
    cq.exporters.export(shape,str(OUT/(name+".step")))
    if invert:shape=shape.rotate((0,0,0),(1,0,0),180)
    m=stl(shape)
    assert m.is_volume and m.is_watertight and len(m.split())==1,name
    m.apply_translation(-m.bounds[0]);m.export(OUT/(name+".stl"))
def mirror(s):
    return s.mirror("YZ",(127,0,0))
outline=Polygon([(53,42),(201,42),(243,88),(243,305),(11,305),(11,88)])
def floor(i,z,Z):
    return xy(list(outline.buffer(-i,join_style=2).exterior.coords)[:-1],z,Z)
base=cq.importers.importStep(str(M10/"chassis.step")).val()
old_shell=cq.importers.importStep(str(M10/"shell.step")).val()
# Remove obsolete rear pin cheeks. Fill only the perimeter, with open wheel bays.
for x,X in [(10,24),(230,244)]:base=base.cut(box(x,X,287,300,3,16))
rim=floor(0,0,3).cut(floor(4.6,-1,4))
for x,X in [(13.4,46),(208,240.6)]:
    rim=rim.cut(box(x,X,88.5,159.5,-1,4))
base=base.fuse(rim,old_shell.intersect(box(10,244,41,198,-1,52)))
for x,X in [(11,22),(232,243)]:base=base.fuse(box(x,X,199,302,0,3))
base=base.fuse(box(16.5,237.5,294.7,305,0,3))
# Flat support floor up to the purchase interfaces, leaving the rear camera in place.
for x in (68,186):
    base=base.fuse(round_box(x-7,x+7,62,76,3,7,2))
    if x==68: bore=cylinder(x,69,-.1,7.1,2.9)
    else:
        bore=cylinder(x-.8,69,-.1,7.1,2.9).fuse(cylinder(x+.8,69,-.1,7.1,2.9),box(x-.8,x+.8,66.1,71.9,-.1,7.1))
    base=base.cut(bore)
# One physical corner post per side carries both slots. Each inner rear post
# and each forward side post carries the opposite edge of a single card.
end_z=94.5
corner=box(11,19.25,293.5,305,3,end_z)
rear_inner=box(102.5,108,296.4,304.0,3,end_z)
side_front=box(11,19.25,204.75,210.25,3,end_z)
# Keep directional channels distinct, with 2.7 mm of PLA between their ends.
rear_slot=box(17,104.75,298.45,301.85,3.15,end_z+1)
side_slot=box(13.9,17.3,208,295.75,3.15,end_z+1)
posts=corner.fuse(rear_inner,side_front)
# Low continuous bearing rails locate the card bottoms. Diagonal ribs contact
# only the back of each channel; the front white quiet field stays exposed.
rests=box(13,107,297.8,302.1,3,3.15).fuse(box(13,18.1,205.7,299,3,3.15))
def rear_brace(side=False):
    center=251.875 if side else 60.875
    sections=[]
    for sign in (-1,1):
        az=[(center-2*sign,3),(center+2*sign,3),(center+44.8*sign,57),
            (center+44.8*sign,65),(center+41.8*sign,62),(center-2*sign,9)]
        if side:sections.append(yz(az,17.55,19.2))
        else:
            w=cq.Wire.makePolygon([V(u,296.5,z) for u,z in az],close=True)
            sections.append(cq.Solid.extrudeLinear(w,[],V(0,1.65,0)))
    return sections
rails=posts.fuse(rests,*rear_brace(),*rear_brace(True)).cut(rear_slot,side_slot).clean()
base=base.fuse(rails,mirror(rails)).clean()
# Roof: top face is the bed face for printing. A shallow underside perimeter
# and internal ribs reinforce the skin without an enclosed support cavity.
roof=floor(0,98,99.8)
skirt=floor(.1,94.5,98).cut(floor(2.3,94.4,98.1))
roof=roof.fuse(skirt)
for x in (86,127,168):
    roof=roof.fuse(box(x-1,x+1,58,292,95.6,98))
for y in (80,168,232,286):
    roof=roof.fuse(box(27,227,y-1,y+1,95.6,98)) if y>88 else roof.fuse(box(56,198,y-1,y+1,95.6,98))
# Cooling slots above the converter/PCB and side finger grips for roof removal.
for x in (65,92,135,162):
    for y in (183,193,203,213,243,253):
        roof=roof.cut(round_box(x,x+21,y,y+4.4,94,101,2.1))
for x in (25,217):roof=roof.cut(round_box(x,x+12,153,179,94,101,5.9))
# The front guide pair is round/oblong to tolerate width variation. A lead-in
# taper on each pin starts engagement before the leg shoulder touches its seat.
for x in (68,186):
    roof=roof.fuse(round_box(x-4.5,x+4.5,64.5,73.5,7,98,1.5),
                   yz([(70,7),(73,7),(101,93),(101,98),(70,98)],x-1.3,x+1.3),
                   cylinder(x,69,4,7,2.5),cq.Solid.makeCone(1.6,2.5,1,V(x,69,3)))
# Landing pads at the six posts. Local tabs above each card limit upward play
# to one mm with the roof on, while slides remain open when the roof is lifted.
for a,b,c,d in [(11.2,19,293.6,304.8),(102.6,107.9,296.5,303.9),(11.2,19,204.9,210.1)]:
    pad=box(a,b,c,d,94.5,98);roof=roof.fuse(pad,mirror(pad))
for a,b,c,d in [(28,36,298.5,302),(13.9,17.3,221,229)]:
    keeper=box(a,b,c,d,91.4,98);roof=roof.fuse(keeper,mirror(keeper))
# A pair of aft guide fences engages the inboard face of the shared corners.
for a,b in [(19.95,22.35),(231.65,234.05)]:
    roof=roof.fuse(box(a,b,295.8,301,90.5,98))
roof=roof.clean()
save(base,"01_M11_chassis");save(roof,"02_M11_drop_on_lid",True)
parts={"chassis":base,"lid":roof}
old=cq.importers.importStep(str(M10/"M10_mechanical_assembly.step")).solids().vals()
for s in old:
    bb=s.BoundingBox()
    if abs(bb.xlen-64)<.05:parts["caster"]=s
    if abs(bb.xlen-20)<.05:parts["uwb_"+("right" if bb.xmin<127 else "left")]=s
assert len(parts)==5
assembly=cq.Assembly(name="M11_shared_corners_65mm")
for n,s in parts.items():assembly.add(s,name=n,color=cq.Color(*((.23,.42,.51) if n=="lid" else (.72,.73,.66))))
assembly.save(str(OUT/"M11_assembly.step"))
left_rear=([17.25,298.55,3.15],[104.5,301.75,90.4])
left_side=([14,208.25,3.15],[17.2,295.5,90.4])
def reflected(bounds):
    lo,hi=bounds
    return ([254-hi[0],lo[1],lo[2]],[254-lo[0],hi[1],hi[2]])
cards={"rear_right":left_rear,"right":left_side,"rear_left":reflected(left_rear),"left":reflected(left_side)}
(OUT/"card_bounds.json").write_text(json.dumps(cards,indent=2))
print("Base and lid solid volumes in cm3",base.Volume()/1000,roof.Volume()/1000)

