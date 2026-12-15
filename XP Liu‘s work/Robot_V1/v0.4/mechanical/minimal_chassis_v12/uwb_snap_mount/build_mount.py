"""Removable M12 MAUWBM carrier mount, defined in the right socket's local frame (mm)."""
from pathlib import Path
import json
import cadquery as cq
import trimesh
from shapely.geometry import Polygon, LineString

HERE = Path(__file__).resolve().parent
VEHICLE = HERE.parent / "vehicle"
V = cq.Vector
PCB_WIDTH = 32
PCB_THICKNESS = 1.60
WIDTH_RATIO = (27.3 / 27.0 + 25.8 / 25.4) / 2
OPENING = round(PCB_WIDTH * WIDTH_RATIO, 2)
GAP = PCB_THICKNESS + .25
BACK = 3.0
BOTTOM = 30.0
ORIGINS = [(35,267,0), (219,267,0)]


def box(x, X, y, Y, z, Z):
    return cq.Solid.makeBox(X-x, Y-y, Z-z, V(x,y,z))


def side_spring(profile, sign):
    wire = cq.Wire.makePolygon([V(1.7,sign*y,z) for y,z in profile], close=True)
    return cq.Solid.extrudeLinear(wire, [], V(4.3,0,0))


def mesh(s):
    verts, faces = s.tessellate(.015, .08)
    return trimesh.Trimesh([v.toTuple() for v in verts], faces)


def shape_file(name):
    return cq.importers.importStep(str(VEHICLE / (name + ".step"))).val()


def overlap(a, b):
    return sum(s.Volume() for s in a.intersect(b).Solids())


assembly = shape_file("M12_assembly")
posts = sorted([s for s in assembly.Solids() if abs(s.BoundingBox().xlen-20)<.01],
               key=lambda s:s.BoundingBox().xmin)
assert len(posts)==2
lower = box(-15,15,-22,22,2,24)
feet = [p.translate((-x,-y,0)).intersect(lower) for p,(x,y,z) in zip(posts,ORIGINS)]
def vertex_set(shape):
    return {tuple(round(a,4) for a in v.toTuple()) for v in shape.Vertices()}
assert vertex_set(feet[0]) == vertex_set(feet[1])
assert abs(feet[0].Volume()-feet[1].Volume()) < .001
# Copy the printed chassis interface including the pin bore and bearing shoulder.
half = OPENING/2
preload = .20  # per edge of the nominal board
contact_y = PCB_WIDTH/2-preload
beam_y = half+1.55
beam_wall = 1.75
outer = beam_y+beam_wall
parts = [feet[0], box(-1,6.8,-outer,outer,22.5,24.5)]
springs = []
for sign in [-1,1]:
    def span(a,b):
        return sorted((sign*a,sign*b))
    # Solid stops beneath the PCB, with short 32.43 mm lateral lead guides.
    parts.append(box(1.1,6.5,*span(half-2.05,half+.65),24.45,BOTTOM))
    parts.append(box(1.1,6.5,*span(half,half+.65),BOTTOM-.05,32.5))
    for x, X in [(1.1,BACK-.1),(BACK-.1+GAP,6.5)]:
        parts.append(box(x,X,*span(half-2.05,half+.60),BOTTOM-.05,33.4))
        parts.append(box(x,X,*span(half-2.05,half-1.30),33.35,37.2))
    # Flat bearing against the sawn outer PCB edge, with ramps in both directions.
    # The rails beside the two faces remain independent of the outward-moving beam.
    springs.append(side_spring([(beam_y,24.35),(outer,24.35),(outer,40),
                                (beam_y,40),(contact_y,38.15),(contact_y,36.1),
                                (beam_y,34.15)],sign))
fixed = parts[0].fuse(*parts[1:]).clean()
part = fixed.fuse(*springs).clean()
assert part.isValid() and len(part.Solids())==1
# Use a solid blank so the entire insertion test also applies to a hole-free board.
pcb = box(BACK,BACK+PCB_THICKNESS,-PCB_WIDTH/2,PCB_WIDTH/2,BOTTOM,BOTTOM+40)
assert overlap(fixed,pcb)<1e-5
for sign,arm in zip([-1,1],springs):
    contact = arm.intersect(pcb)
    assert contact.Volume()>.25
    assert abs(sign*contact.Center().y)>15.7
    # Moving the bearing region aside by the prescribed preload frees the board.
    relieved=arm.translate((0,sign*(preload+.001),0))
    for dz in [0,1,3,5,7,9,12,35]:
        board=pcb.translate((0,0,dz))
        assert overlap(relieved,board)<1e-5 and overlap(fixed,board)<1e-5
    # Check the post clearance with the maximum outward displacement envelope.
    upper = arm.intersect(box(-2,8,-20,20,30.1,41))
    assert overlap(upper.translate((0,sign*preload,0)), fixed)<1e-5
for center_y in [-12.5,12.5]:
    hole = cq.Solid.makeCylinder(1.6,PCB_THICKNESS,V(BACK,center_y,33.5),V(1,0,0))
    assert overlap(part,hole)<1e-5
# KiCad J1 six-pin body with an allowance for solder and the mated plug.
plug = box(BACK-3.2,BACK+16,-9,9,30.5,37.5)
antenna = box(BACK-1,BACK+5,-9,9,69.5,80.5)
assert overlap(part,plug)<1e-5 and overlap(part,antenna)<1e-5
# Lower edge of the printed skirt and side cards are close to the socket region.
cards = json.loads((VEHICLE/"card_bounds.json").read_text())
obstacles = {n:box(lo[0],hi[0],lo[1],hi[1],lo[2],hi[2]) for n,(lo,hi) in cards.items()}
base = shape_file("01_M12_chassis")
shell = shape_file("02_M12_full_shell")
obstacles.update(chassis=base,shell=shell)
checks = {}
for origin in ORIGINS:
    installed = part.translate(origin)
    checks[str(origin[0])] = {name:round(overlap(installed,s),6) for name,s in obstacles.items()}
    # Turn the left PCB over so each cable plugs in from the vehicle interior.
    plug_here = plug if origin == ORIGINS[0] else plug.rotate((BACK+PCB_THICKNESS/2,0,0),(BACK+PCB_THICKNESS/2,0,1),180)
    assert overlap(part,plug_here)<1e-5
    for obstacle in obstacles.values():
        assert overlap(plug_here.translate(origin),obstacle)<.001
    assert max(checks[str(origin[0])].values())<.001, checks
# Independent sections from the actual M12 chassis export, at the lateral guide height.
cad_mesh=mesh(base)
def opening_at(x,y,z):
    path=cad_mesh.section(plane_origin=(0,0,z),plane_normal=(0,0,1))
    solid=Polygon()
    for ring in path.discrete:
        poly=Polygon(ring[:,:2])
        if poly.area>1e-8: solid=solid.symmetric_difference(poly)
    free=LineString([(x-14.9,y),(x+14.9,y)]).difference(solid)
    return round(max(g.length for g in getattr(free,"geoms",[free])),3)
cam=opening_at(127,48,16)
tof=opening_at(94.2,48,25)
assert abs(cam-27.3)<.02 and abs(tof-25.8)<.02, (cam,tof)
cq.exporters.export(part,str(HERE/"M12_UWB_snap_mount.step"))
printed=mesh(part)
assert printed.is_volume and printed.is_watertight and len(printed.split())==1
# Place the spring arms parallel to the bed. Use build-plate support beneath the head.
printed.apply_transform(trimesh.transformations.rotation_matrix(3.14159265359/2,[0,1,0]))
printed.apply_translation(-printed.bounds[0])
printed.export(HERE/"M12_UWB_snap_mount.stl")
reloaded=trimesh.load_mesh(HERE/"M12_UWB_snap_mount.stl")
assert reloaded.is_watertight and len(reloaded.split())==1
print("Rigid guide",OPENING,"free spring span",2*contact_y,"thickness slot",GAP,"overlaps",checks)



