"""M12 full-depth clamshell and two positively captured double-shear slide keys."""
from pathlib import Path
import json
import cadquery as cq
import numpy as np
import trimesh
from shapely.geometry import Polygon

P=Path(__file__).resolve().parent
D=P/"vehicle"
D.mkdir(exist_ok=True)
OLD=P.parent/"minimal_chassis_v11/vehicle"
V=cq.Vector
def box(x,X,y,Y,z,Z):
    return cq.Solid.makeBox(X-x,Y-y,Z-z,V(x,y,z))
def prism(points,vec):
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(*v) for v in points],close=True),[],V(*vec))
def xy(points,z,Z):
    return prism([(x,y,z) for x,y in points],(0,0,Z-z))
def xz(points,y,Y):
    return prism([(x,y,z) for x,z in points],(0,Y-y,0))
def yz(points,x,X):
    return prism([(x,y,z) for y,z in points],(X-x,0,0))
def rounded_window(a,b,lo,hi,r):
    return [(a,lo+r),(a+r,lo),(b-r,lo),(b,lo+r),(b,hi-r),(b-r,hi),(a+r,hi),(a,hi-r)]
outline=Polygon([(53,42),(201,42),(243,88),(243,305),(11,305),(11,88)])
def panel(offset,z,Z):
    return xy(list(outline.buffer(offset,join_style=2).exterior.coords)[:-1],z,Z)
def check(s):
    assert s.isValid() and len(s.Solids())==1
def mesh(s):
    vs,fs=s.tessellate(.025,.1)
    return trimesh.Trimesh([v.toTuple() for v in vs],fs)
def output(s,name,flip=False):
    s=s.clean()
    check(s)
    cq.exporters.export(s,str(D/(name+".step")))
    if flip:s=s.rotate((0,0,0),(1,0,0),180)
    m=mesh(s);assert m.is_volume and m.is_watertight and len(m.split())==1
    m.apply_translation(-m.bounds[0]);m.export(D/(name+".stl"))
    return m.extents.round(3).tolist()
base=cq.importers.importStep(str(OLD/"01_M11_chassis.step")).val()
roof=cq.importers.importStep(str(OLD/"02_M11_drop_on_lid.step")).val()
# The lap skin sits outside the existing post profile, including during removal.
# Only an annulus is added to the roof, so the previous ventilation slots stay open.
cap=panel(2.35,98,99.8).cut(panel(-1,97,101))
wall=panel(2.35,.55,98).cut(panel(.55,0,99))
roof=roof.fuse(cap,wall)
# Bottom-open Tag bays print without a 93.5 mm bridge. The matching fixed sills
# close the bottom in service and leave the full quiet field visible.
for x in [60.875,193.125]:
    roof=roof.cut(box(x-46.75,x+46.75,305.35,308,-1,90.35))
    base=base.fuse(box(x-46.35,x+46.35,303.8,307.35,0,3.15))
for x,X,ix,iX in [(8.4,10.6,8.65,12.2),(243.4,245.6,241.8,245.35)]:
    roof=roof.cut(box(x,X,205.125,298.625,-1,90.35))
    base=base.fuse(box(ix,iX,205.525,298.225,0,3.15))
# The front and its inclined shoulders are closed right down to the floor.
# Optical cut-outs are unglazed to avoid reflecting ToF light into its receiver.
for a,b,lo,hi in [(81.0,106.7,18,41.5),(110.6,143.4,14.5,57.5),(147.3,173.0,18,41.5)]:
    roof=roof.cut(xz(rounded_window(a,b,lo,hi,2.4),38.9,41.7))
roof=roof.cut(xz(rounded_window(109.5,144.5,14,53.5,2.4),305.3,307.7))
roof=roof.cut(yz(rounded_window(171.5,192.5,50.5,68.5,2),243.3,245.7))
# Low side intakes feed the existing roof outlets over the converter and PCB.
for x in [8.3,243.3]:
    for y in [161.8,167.5,173.2,178.9,184.6,190.3]:
        roof=roof.cut(yz([(y,22),(y+2.4,22),(y+7.8,40),(y+5.4,40)],x,x+2.5))
# The inner geometry of both bumper locks is identical. The rear end is reflected
# about the transverse mid-plane. No new metal hardware is required.
def rear(s):
    return s.mirror("XZ",(0,173.5,0))
def lugbox(x,X,q,Q,z,Z):
    return box(x,X,42-Q,42-q,z,Z)
def lug_profile(pts,x,X):
    return yz([(42-q,z) for q,z in pts],x,X)
outer_profile=[(-4,0),(11.9,0),(12.6,1.3),(12.6,10.8),(11.5,12.1),
               (.2,12.1),(-.3,10.8),(-.3,3),(-4,3)]
bore=lugbox(105,154,2.9,10.7,4.1,8.7)
for x,X in [(112,118.5),(135.5,142)]:
    ear=lug_profile(outer_profile,x,X).cut(bore)
    base=base.fuse(ear,rear(ear))
    notching=lugbox(x-.4,X+.4,-.4,13.4,-1,12.65)
    roof=roof.cut(notching,rear(notching))
# Shared pin passes through both base ears and the lid tongue; its shank bears
# against the tongue in two shear planes. The thumb barb prevents axial loss.
tongue=lug_profile([(.65,1.55),(11.5,1.55),(12.2,2.4),(12.2,10.9),
                    (2.2,20.9),(.65,20.9)],119,135).cut(bore)
roof=roof.fuse(tongue,rear(tongue))
# Recess the upper tip of the tapered latch root where it meets the camera window.

# Keep the camera sightlines clear all the way through the outward-projecting root.
roof=roof.cut(xz(rounded_window(110.6,143.4,14.5,57.5,2.4),28,41.7),
              xz(rounded_window(109.5,144.5,14,53.5,2.4),305.3,319))
def key_polygon():
    # Integral head, solid shank, a fixed inner tail and a slender exterior
    # tongue. Rounded slit root reduces stress concentration in in-plane flexure.
    pts=[(107.8,-3.7),(111.75,-3.7),(111.75,-3.5),(150,-3.5),
         (150.6,-2.8),(150.6,-1.6),(149.9,-.9),(125,-.9)]
    # Semicircular end of the open slot, radius 1.2.
    import math
    pts.extend([(125-1.2*math.cos(t),.3+1.2*math.sin(t))
                for t in np.linspace(-math.pi/2,math.pi/2,17)[1:]])
    pts.extend([(151,1.5),(151,3.0),(147,5.05),(142.35,5.05),
                (142.35,3.5),(111.75,3.5),(111.75,6.3),(108.2,6.3),(107.8,5.9)])
    return pts
key=xy([(x,42-(6.8+q)) for x,q in key_polygon()],4.4,8.4).clean()
rear_key=rear(key)
# The rear key has identical geometry after a 180 degree rotation around its
# long axis followed by translation. Either printed key fits either station.
base=base.clean();roof=roof.clean()
sizes={n:output(s,n,flip) for n,s,flip in [
    ("01_M12_chassis",base,False),("02_M12_full_shell",roof,True),("03_M12_lock_key",key,False)]}
old_parts=cq.importers.importStep(str(OLD/"M11_assembly.step")).solids().vals()
parts={"chassis":base,"shell":roof,"front_key":key,"rear_key":rear_key}
for s in old_parts:
    bb=s.BoundingBox()
    if abs(bb.xlen-64)<.05:parts["caster"]=s
    if abs(bb.xlen-20)<.05:parts["uwb_"+("right" if bb.xmin<127 else "left")]=s
assert len(parts)==7
assembly=cq.Assembly(name="M12_full_shell_locked")
for n,s in parts.items():
    col=(.42,.59,.62) if n=="shell" else ((.88,.48,.14) if "key" in n else (.42,.47,.46))
    assembly.add(s,name=n,color=cq.Color(*col))
assembly.save(str(D/"M12_assembly.step"))
(D/"card_bounds.json").write_bytes((OLD/"card_bounds.json").read_bytes())
(D/"part_sizes.json").write_text(json.dumps(sizes,indent=2))
print(sizes)


