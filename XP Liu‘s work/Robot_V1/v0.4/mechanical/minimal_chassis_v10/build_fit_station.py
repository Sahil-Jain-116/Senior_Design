"""Build an M10 bench specimen, not the vehicle. Requires cadquery, trimesh, manifold3d."""
import json
from pathlib import Path
import cadquery as cq
import trimesh
from shapely.geometry import LineString, Polygon

OUT = Path(__file__).resolve().parent
M08 = OUT.parent / "minimal_chassis_v8"
V = cq.Vector

def block(x0,x1,y0,y1,z0,z1):
    return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))

def slot(points, y, width):
    loop = cq.Wire.makePolygon([V(x,y,z) for x,z in points],close=True)
    return cq.Solid.extrudeLinear(loop, [], V(0,width,0))

def solid_mesh(shape):
    verts, faces = shape.tessellate(.025,.1)
    return trimesh.Trimesh([v.toTuple() for v in verts],faces)

def print_mesh(shape,name):
    shape=shape.clean()
    assert shape.isValid() and len(shape.Solids())==1
    mesh=solid_mesh(shape)
    assert mesh.is_watertight and mesh.is_volume and len(mesh.split())==1
    mesh.apply_translation(-mesh.bounds[0])
    path=OUT/(name+".stl")
    mesh.export(path)
    reopened=trimesh.load_mesh(path)
    assert reopened.is_volume and reopened.is_watertight and len(reopened.split())==1
    return [round(i,3) for i in reopened.extents]

def section_width(mesh, z, a,b,target):
    cut=mesh.section(plane_normal=[0,0,1],plane_origin=[0,0,z])
    shapes=sorted([Polygon(r[:,:2]) for r in cut.discrete],key=lambda s:-s.area)
    shape=Polygon()
    for p in shapes:
        shape=shape.symmetric_difference(p)
    seg=LineString([a,b]).difference(shape)
    lengths=[g.length for g in getattr(seg,"geoms",[seg])]
    measured=min(lengths,key=lambda n:abs(n-target))
    assert abs(measured-target)<.01,(z,a,b,target,lengths)
    return round(measured,3)

# Extract the actual V4 positive bearing and wall geometry. The two unused
# fixing bores are plugged at the 2.4 mm bearing rim only, outside the cavity.
parts=cq.importers.importStep(str(M08/"ECE445_M08_fit_revision.step")).solids().vals()
battery,=[s for s in parts if abs(s.BoundingBox().xlen-57.6)<.01 and
          abs(s.BoundingBox().ylen-92.6)<.01 and abs(s.BoundingBox().zlen-8)<.01]
battery=battery.rotate((127,108,0),(127,108,1),90).translate((0,2,0))
for x,y in [(169.3,136),(84.7,84)]:
    battery=battery.fuse(block(x-1.9,x+1.9,y-1.9,y+1.9,3,5.4))
# Wheel openings establish the same physical tire-to-wall clearances as the sketch.
deck=block(11,243,81.2,165,0,3)
for x0,x1 in [(13.4,46),(208,240.6)]:
    deck=deck.cut(block(x0,x1,88.5,159.5,-1,4))
for x0,x1 in [(89.8,100),(108,146),(154,164.2)]:
    deck=deck.cut(block(x0,x1,92.2,127.8,-1,4))
deck=deck.cut(block(83,171,143,158,-1,4))
# Crop the front tips of the two temporary outriggers to lie within the tapered shell.
for poly in [[(11,81.2),(17.21,81.2),(11,88)],[(243,81.2),(236.79,81.2),(243,88)]]:
    w=cq.Wire.makePolygon([V(x,y,-1) for x,y in poly],close=True)
    deck=deck.cut(cq.Solid.extrudeLinear(w,[],V(0,0,6)))
trial=deck.fuse(battery)
for x in [104,150]:
    for y in [82.2,132.8]:
        trial=trial.cut(block(x-1.8,x+1.8,y,y+5,-1,12))
    trial=trial.cut(block(x-1.9,x+1.9,82.2,137.8,-1,1.5))
for lo in [11,240.6]:
    trial=trial.fuse(block(lo,lo+2.4,90,159,3,26))
for cx,seat in [(58,7.5),(196,7.3)]:
    trial=trial.fuse(block(cx-12.5,cx+12.5,113,149.5,0,seat))
    for dx in [-9,5]:
        trial=trial.fuse(block(cx+dx,cx+dx+4,110.8,112.75,3,seat+6))
    for dx in [-11.5,8.7]:
        trial=trial.fuse(block(cx+dx,cx+dx+2.8,149.85,152.5,3,seat+6))
    for lo,hi in [(-12.5,-9.5),(9.5,12.5)]:
        for y0,y1 in [(121,137.5),(145,149.5)]:
            trial=trial.fuse(block(cx+lo,cx+hi,y0,y1,seat,seat+4))
    for y in [117,142]:
        # Accessible bottom return; 45-degree lead-ins at both turns.
        trial=trial.cut(block(cx-11.8,cx+11.8,y-2.2,y+2.2,-1,1.6))
        for sign in [-1,1]:
            # Open the wheel side where the saddle meets the wheel arch. This
            # removes a fragile narrow fence at the outer edge of the notch.
            outboard=(cx==58 and sign==-1) or (cx==196 and sign==1)
            outer=13.0 if outboard else 11.8
            xz=[(8.15,-1),(outer,-1),(outer,seat+1),
                (9.6,seat+1),(9.6,3.05),(8.15,1.6)]
            trial=trial.cut(slot([(cx+sign*x,z) for x,z in xz],y-2.2,4.4))
trial=trial.clean()
name="M10_drive_battery_fit_station"
mesh=solid_mesh(trial)
# Check the assembled position before normalizing print exports.
dims={}
checks={}
for side,cx,num in [(-1,58,"right"),(1,196,"left")]:
    for component,pattern in [("motor",f"REF_FIT0450_OFFICIAL_{side}.stl"),
                              ("wheel",f"REF_WHEEL_{side}_D65*.stl")]:
        part=trimesh.load_mesh(next((M08/"reference_stl").glob(pattern)))
        part.apply_translation([side*9,0,0])
        bodies=part.split(only_watertight=False)
        hits=[]
        for body in bodies:
            assert body.is_volume
            hits.append(trimesh.boolean.intersection([mesh,body],engine="manifold").volume)
        checks[f"{num}_{component}"]={"bodies":len(bodies),"overlap_mm3":round(sum(hits),4)}
        assert sum(hits)<.03,(component,sum(hits))
    # Include the nominal 30 mm inward plug sweep behind the encoder.
    x0,x1=(84.09,114.09) if side<0 else (139.91,169.91)
    assert trial.intersect(block(x0,x1,162.6,182.2,9.6,27.7)).Volume()<.001
    for y in [117,142]:
        for dx in [-10.7,10.7]:
            assert trial.intersect(block(cx+dx-.85,cx+dx+.85,y-1.8,y+1.8,0,seat+1)).Volume()<.001
        assert trial.intersect(block(cx-10.7,cx+10.7,y-1.8,y+1.8,.05,1.55)).Volume()<.001
    crop=trial.intersect(block(cx-12.5 if side<0 else cx-14,cx+14 if side<0 else cx+12.5,108,155,-1,36))
    dims[num+"_isolated"]=print_mesh(crop,"M10_"+num+"_saddle")
    checks[num+"_fore_aft"]=section_width(mesh,seat+2,(cx+8.85,110),(cx+8.85,154),37.1)
    checks[num+"_side_opening"]=section_width(mesh,seat+2,(cx-14,130),(cx+14,130),19)
checks["battery_cavity_long"]=section_width(mesh,8,(80,123),(174,123),83.8)
checks["battery_cavity_short"]=section_width(mesh,8,(127,80),(127,140),43.5)
checks["battery_exit"]=section_width(mesh,8,(84,86),(84,134),16)
for x in [104,150]:
    for y in [84.7,135.3]:
        assert trial.intersect(block(x-1.5,x+1.5,y-2,y+2,0,11)).Volume()<.001
dims["combined"]=print_mesh(trial,name)
cq.exporters.export(trial,str(OUT/(name+".step")))
restored=cq.importers.importStep(str(OUT/(name+".step"))).val()
assert restored.isValid() and len(restored.Solids())==1
report=dict(units="mm",scope="Bench station only. No complete chassis/shell or native Fusion build.",
            file_dimensions=dims,measurements=checks,station_volume_cm3=round(trial.Volume()/1000,2),
            drive_tie_slot_mm=[4.4,2.2],drive_bottom_recess_mm=1.6,battery_slot_mm=[3.6,5],
            drive_candidate_tie_width_mm=[2.5,3.6],suggested_battery_tie_width_mm=2.5,
            wheel_side_wall_clearance_mm=6.1,encoder_service_sweep="30 mm along X; checked against station",
            exclusion="No flexible strap, wheel wobble, cutting tool, cable bends, converter population, weight or thermal test.")
(OUT/"fit_check.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps(report,indent=2))


