"""M12 UWB end channels and cable opening, in mm in the previous PCB datum."""
from pathlib import Path
import cadquery as cq
import trimesh
from shapely.geometry import Polygon,LineString

P=Path(__file__).resolve().parent
V=cq.Vector
def box(x,X,y,Y,z,Z):
    return cq.Solid.makeBox(X-x,Y-y,Z-z,V(x,y,z))
def prism(pts,vector):
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(*a) for a in pts],close=True),[],V(*vector))
def overlap(a,b):
    return sum(s.Volume() for s in a.intersect(b).Solids())

GAP=1.60
SPAN=32.43
DEPTH=6.40
OPENING=20.0
seat_z=30.
top=seat_z+DEPTH
outside=SPAN/2+1.2
x0=3.
x1=x0+GAP
old=cq.importers.importStep(str(P.parent/"long_channel/UWB_channel_v1.step")).val()
foot=old.intersect(box(-12,12,-8,4,2,22.45))
# Lower the bridge below the board to give wires a front-to-back exit.
bridge=box(1.4,6.2,-outside,outside,22.35,24.4)
body=foot.fuse(bridge)
for sign in [-1,1]:
    low,high=sorted((sign*OPENING/2,sign*outside))
    body=body.fuse(box(1.4,6.2,low,high,24.3,top))
lead=.35
y=-SPAN/2
slot=prism([(x0,y,seat_z),(x1,y,seat_z),(x1,y,top-lead),(x1+lead,y,top),
            (x1+lead,y,top+1),(x0-lead,y,top+1),(x0-lead,y,top),(x0,y,top-lead)],(0,SPAN,0))
body=body.cut(slot).clean()
assert body.isValid() and len(body.Solids())==1
for space in [box(-10,18,-10,10,24.4,41),box(3,4.6,-16,16,30,70)]:
    assert overlap(body,space)<1e-6
vehicle=P.parent.parent/"vehicle"
for name in ["01_M12_chassis","02_M12_full_shell"]:
    fixed=cq.importers.importStep(str(vehicle/(name+".step"))).val()
    for x in [35,219]:
        assert overlap(body.translate((x,267,0)),fixed)<1e-5
vertices,faces=body.tessellate(.015,.08)
mesh=trimesh.Trimesh([v.toTuple() for v in vertices],faces)
for z in [30.5,33,35.9]:
    section=Polygon()
    for loop in mesh.section(plane_origin=(0,0,z),plane_normal=(0,0,1)).discrete:
        section=section.symmetric_difference(Polygon(loop[:,:2]))
    for pos in [-13,13]:
        assert abs(LineString([(2,pos),(6,pos)]).difference(section).length-GAP)<.001
    assert abs(LineString([(2,-12),(2,12)]).difference(section).length-OPENING)<.001
mesh.apply_translation(-mesh.bounds[0])
mesh.export(P/"UWB_end_channels_v2.stl")
loaded=trimesh.load_mesh(P/"UWB_end_channels_v2.stl")
assert loaded.is_watertight and loaded.is_volume and len(loaded.split())==1
cq.exporters.export(body,str(P/"UWB_end_channels_v2.step"))
print("UWB verified:",SPAN,GAP,DEPTH,OPENING)

