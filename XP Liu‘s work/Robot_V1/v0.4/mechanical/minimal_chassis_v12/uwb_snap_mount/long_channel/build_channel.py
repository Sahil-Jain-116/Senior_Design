"""M12 UWB straight channel. Dimensions in mm, modeled at the existing board datum."""
from pathlib import Path
import cadquery as cq
import trimesh

HERE = Path(__file__).resolve().parent
VEHICLE = HERE.parent.parent / "vehicle"
GAP = 1.60
LENGTH = 32.43
DEPTH = 2.15
WALL = 1.6
END = 1.2
BOARD_BACK = 3
SEAT = 30
V = cq.Vector

def box(x, X, y, Y, z, Z):
    return cq.Solid.makeBox(X-x,Y-y,Z-z,V(x,y,z))

def prism(points,direction):
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(*p) for p in points],close=True),[],V(*direction))

def overlap(s,t):
    return sum(a.Volume() for a in s.intersect(t).Solids())

old = cq.importers.importStep(str(HERE.parent/"M12_UWB_snap_mount.step")).val()
foot = old.intersect(box(-12,12,-8,4,2,22.45))
y = LENGTH/2
outside = y+END
x0 = BOARD_BACK + (1.60-GAP)/2
x1 = x0+GAP
# Widen the web towards the seat. Keep the lands continuous for the full board width.
web = prism([(0,-4,22),(0,4,22),(0,outside,27.8),(0,outside,SEAT+.05),
             (0,-outside,SEAT+.05),(0,-outside,27.8)],(x1+WALL,0,0))
top = SEAT+DEPTH
outer = box(x0-WALL,x1+WALL,-outside,outside,SEAT-.5,top)
s = foot.fuse(web,outer)
lead = .35
slot = prism([(x0,-y,SEAT),(x1,-y,SEAT),(x1,-y,top-lead),
              (x1+lead,-y,top),(x1+lead,-y,top+1),(x0-lead,-y,top+1),
              (x0-lead,-y,top),(x0,-y,top-lead)],(0,LENGTH,0))
s = s.cut(slot).clean()
assert s.isValid() and len(s.Solids())==1
blank=box(3,4.6,-16,16,30,70)
header=box(-.5,16,-8,8,32.73,35.27)
for other in [blank,header]:
    assert overlap(s,other)<.0001
for fname in ["01_M12_chassis","02_M12_full_shell"]:
    other=cq.importers.importStep(str(VEHICLE/(fname+".step"))).val()
    for base_x in [35,219]:
        assert overlap(s.translate((base_x,267,0)),other)<.001
cq.exporters.export(s,str(HERE/"UWB_channel_v1.step"))
vertices,faces=s.tessellate(.015,.08)
m=trimesh.Trimesh([p.toTuple() for p in vertices],faces)
assert m.is_volume and m.is_watertight and len(m.split())==1
m.apply_translation(-m.bounds[0])
m.export(HERE/"UWB_channel_v1.stl")
# Test the mesh cross-section along the constant-width segment.
import numpy as np
from shapely.geometry import Polygon, LineString
path=m.section(plane_origin=[0,0,SEAT-3+.8],plane_normal=[0,0,1])
section=Polygon()
for ring in path.discrete: section=section.symmetric_difference(Polygon(ring[:,:2]))
for fraction in [.1,.5,.9]:
    h=END+fraction*LENGTH
    free=LineString([(x0+10-.5,h),(x1+10+.5,h)]).difference(section)
    assert abs(free.length-GAP)<.001
print("Verified straight groove",LENGTH,GAP,DEPTH,"mesh size",m.extents.round(2))

