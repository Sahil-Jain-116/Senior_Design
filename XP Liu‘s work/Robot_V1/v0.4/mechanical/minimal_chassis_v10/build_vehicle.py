"""Build M10 from a new perimeter, frame and explicitly retained fit interfaces."""
from pathlib import Path
import json
import cadquery as cq
import trimesh
from shapely.geometry import Polygon
import numpy as np

P=Path(__file__).resolve().parent
OLD=P.parent/"minimal_chassis_v8"
OUT=P/"vehicle"
OUT.mkdir(exist_ok=True)
V=cq.Vector
def box(x,X,y,Y,z,Z):
    return cq.Solid.makeBox(X-x,Y-y,Z-z,V(x,y,z))
def xy(poly,z,Z):
    w=cq.Wire.makePolygon([V(x,y,z) for x,y in poly],close=True)
    return cq.Solid.extrudeLinear(w,[],V(0,0,Z-z))
def yz(poly,x,X):
    w=cq.Wire.makePolygon([V(x,y,z) for y,z in poly],close=True)
    return cq.Solid.extrudeLinear(w,[],V(X-x,0,0))
def postwire(x,y,z,w=8):
    return cq.Wire.makePolygon([V(x+i*w/2,y+j*w/2,z) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],close=True)
def cut_patch(base,patch,window):
    return base.cut(window).fuse(patch.intersect(window)).clean()
def stl_mesh(s):
    vs,fs=s.tessellate(.025,.1)
    return trimesh.Trimesh([v.toTuple() for v in vs],fs)
def save(s,name):
    s=s.clean()
    assert s.isValid() and len(s.Solids())==1,(name,"CAD",[(round(q.Volume(),2),sbounds(q).round(2).tolist()) for q in s.Solids()])
    m=stl_mesh(s)
    assert m.is_volume and m.is_watertight and len(m.split())==1,(name,"mesh")
    m.apply_translation(-m.bounds[0])
    m.export(OUT/(name+".stl"))
    return s
def sbounds(s):
    b=s.BoundingBox()
    return np.array([b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax])
def identify(bounds):
    hits=[s for s in source if np.max(np.abs(sbounds(s)-bounds))<.04]
    assert len(hits)==1,(bounds,len(hits))
    return hits[0]

source=cq.importers.importStep(str(OLD/"ECE445_M08_fit_revision.step")).solids().vals()
oldbase=identify([11,8,0,243,305,57.1]); oldshell=identify([11,5,.25,243,305,78])
station=cq.importers.importStep(str(P/"M10_drive_battery_fit_station.step")).val()
outline=Polygon([(53,42),(201,42),(243,88),(243,305),(11,305),(11,88)])
def footprint(inset,z,Z):
    return xy(list(outline.buffer(-inset,join_style=2).exterior.coords)[:-1],z,Z)
# 0.45 mm runs along the low sill. Only short seating lands control position.
base=footprint(2.85,0,3)
for x,X in [(10,46),(208,244)]:
    base=base.cut(box(x,X,88.5,159.5,-1,4))
base=cut_patch(base,station,box(45.5,208.5,81.2,153,-1,15))
# Isolate the original caster openings / pin cheeks and their true bearing surfaces.
base=cut_patch(base,oldbase,box(88,166,236,285.3,-1,10))
# Preserve the contact geometry from the verified M08 export at four PCB hooks.
for side in [-1,1]:
    x=127+side*66
    head=oldbase.intersect(box(x-10,x+10,155,172,44,58))
    leg=cq.Solid.makeLoft([postwire(127+side*33,149,3),postwire(x,163,45)],True)
    rear=oldbase.intersect(box(x-10,x+10,266,291.2,3,58))
    foot_x=127+side*33
    pad=box(foot_x-6,foot_x+6,139.5,154,0,3)
    base=base.fuse(pad,leg,head,rear)
    ux=127+side*92
    base=base.fuse(oldbase.intersect(box(ux-10.1,ux+10.1,256.9,273.1,3,23)))
base=base.fuse(oldbase.intersect(box(76,178,7.9,14.1,3,54)).translate((0,37,0)),
               oldbase.intersect(box(110.9,143.1,295.9,302.1,3,52)))
# Recess only the backs of the front camera guides behind the slot contact face.
base=base.cut(box(114.1,139.9,49.4,69.6,14.4,55.1))
# Preserve V4 plate bearing / corner profiles; slots run beside it and keep its
# end-arm relief free at the root. The straps hold the device to the main floor.
converter=identify([88.8,186,3,168,234,9.6])
for x,y in [(93,188.2),(160,231.8)]:
    converter=converter.fuse(box(x-1.9,x+1.9,y-1.9,y+1.9,3,5.4))
for x,X in [(88.9,93.2),(160.8,164.9)]:
    for y,Y in [(190.8,207.8),(212.2,229.2)]:
        base=base.cut(box(x,X,y,Y,-1,3.01))
for y,Y in [(193.5,197),(203,217),(223,226.5)]:
    base=base.cut(box(95.5,158.5,y,Y,-1,3.01))
base=base.fuse(converter)
for y in [200,220]:
    for x in [84.5,169.1]:
        base=base.cut(box(x,x+2.4,y-2.2,y+2.2,-1,4))
    base=base.cut(box(84.5,171.5,y-2.2,y+2.2,-1,1.5))
# Weight relief with rounded corners; retain transverse webs and side spars.
for x,X,y,Y in [(34,78,187,214),(176,220,187,214),(45,79,230,251),(175,209,230,251),
                (74,109,56,73),(145,180,56,73),(83,171,153,159),(100,154,285.8,293)]:
    hole=box(x,X,y,Y,-1,4)
    hole=hole.fillet(2.5,[e for e in hole.Edges() if abs(e.tangentAt().z)>.9])
    base=base.cut(hole)
# Low, direct deck-to-caster and deck-to-wheel load paths.
for x in [74,176]:
    base=base.fuse(box(x,x+3,163,184,3,7),box(x,x+3,215,228,3,7))
# Small independent harness tie points at the front and rear, away from tires.
for x,y in [(68,74),(184,74),(88,157),(164,161),(77,225),(177,225)]:
    for dx in [-4,4]:
        base=base.cut(box(x+dx-1.2,x+dx+1.2,y-2.5,y+2.5,-1,4))
shell=footprint(0,.25,9.25).cut(footprint(2.4,0,10))
# Two side cheeks are printed upright with flat lower edges; they guard the
# wheel envelope while leaving the electronics, antennas and optical paths open.
for x in [11,240.6]:
    shell=shell.fuse(yz([(88,.25),(195,.25),(195,11),(174,17),(151,41),
                         (138,49),(112,49),(96,41),(88,33)],x,x+2.4))
    # Strength comes from a return on the top of each long fender.
    shell=shell.fuse(box(x if x<100 else x-1.8,x+4.2 if x<100 else x+2.4,113,137,46.8,49))
    # Closed, self-supporting triangular sight/clearance windows.
    for y in [100,124,148]:
        shell=shell.cut(yz([(y,10),(y+17,10),(y+8.5,23)],x-.1,x+2.5))
# Recover all four measured rail sections, stop and keeper openings verbatim.
for w in [box(10.9,20.2,204.25,285.75,0,80),box(233.8,243.1,204.25,285.75,0,80),
          box(26.25,107.75,294.9,305.1,0,80),box(146.25,227.75,294.9,305.1,0,80)]:
    shell=cut_patch(shell,oldshell,w)
    base=base.cut(w)
# Brace the eight tall uprights behind the cards. Each shallow V grows from
# the bottom stop at its centre to both uprights, avoiding horizontal bridges.
for side in [-1,1]:
    def brace(cx,cy,tangent,inward):
        for sign in [-1,1]:
            uv=[(-2,.25),(2,.25),(39,46),(39,52),(35,51),(-2,5)]
            pts=[V(cx+tangent[0]*sign*u+inward[0]*3.75,
                   cy+tangent[1]*sign*u+inward[1]*3.75,z) for u,z in uv]
            w=cq.Wire.makePolygon(pts,close=True)
            yield cq.Solid.extrudeLinear(w,[],V(inward[0]*1.8,inward[1]*1.8,0))
    shell=shell.fuse(*brace(127+side*60,301,(1,0),(0,-1)))
    shell=shell.fuse(*brace(127+side*113,245,(0,1),(-side,0)))
# Keep the entire white quiet field exposed from the outside.
for x in [67,187]:
    shell=shell.cut(box(x-31.35,x+31.35,301.1,305.1,3.8,70))
for x,X in [(10.9,13.9),(240.1,243.1)]:
    shell=shell.cut(box(x,X,213.65,276.35,3.8,70))
# Front seating pockets / lands. Vertical shell removal clears fitted sensors.
for x in [67,173]:
    floor=box(x,x+14,42,49,0,3)
    base=base.fuse(floor,box(x+3,x+11,44.85,48,3,7.5))
    shell=shell.cut(box(x-.4,x+14.4,41.9,49.1,-1,3))
# Rear retention: broad floor pads take load; two short transverse pins retain.
for s in [-1,1]:
    def pair(a,b):
        return (a,b) if s<0 else (254-b,254-a)
    def sidebox(a,b,y,Y,z,Z):
        return box(*pair(a,b),y,Y,z,Z)
    shell=shell.fuse(sidebox(11,16.6,289,297,.25,14))
    shell=shell.cut(sidebox(10.9,20.1,287.65,298.35,-1,3))
    base=base.fuse(sidebox(11,22.2,288,298,0,3),sidebox(17.05,21.6,289,297,3,14))
    # Clear the deck under the shell tongue outside the bearing pad as required.
    shaft=cq.Solid.makeCylinder(1.05,13,V(pair(10,23)[0],293,9),V(1,0,0))
    base=base.cut(shaft);shell=shell.cut(shaft)
# Shaft-to-side clearance is controlled by the two short registration tabs.
# Inboard lips are clear of the PCB USB service corridor.
base=save(base,"01_M10_chassis");shell=save(shell,"02_M10_shell")
caster=identify([95,237,.3,159,283,9.15]); ur=identify([25,249,3,45,285,45]);ul=identify([209,249,3,229,285,45])
assembly=cq.Assembly(name="M10_mechanical")
for name,s,color in [("chassis",base,(.78,.8,.78)),("shell",shell,(.22,.41,.51)),("caster",caster,(.8,.66,.4)),
                     ("UWB_right",ur,(.4,.7,.63)),("UWB_left",ul,(.4,.7,.63))]:
    assembly.add(s,name=name,color=cq.Color(*color))
assembly.save(str(OUT/"M10_mechanical_assembly.step"))
for name,s in [("chassis",base),("shell",shell)]:
    cq.exporters.export(s,str(OUT/(name+".step")))
report={"base_volume_cm3":round(base.Volume()/1000,2),"shell_volume_cm3":round(shell.Volume()/1000,2),
        "base_bounds":sbounds(base).round(3).tolist(),"shell_bounds":sbounds(shell).round(3).tolist(),
        "static_overlap_mm3":{}}
for a,b,n in [(base,shell,"base_shell"),(base,caster,"base_caster"),(base,ur,"base_uwb_right"),(base,ul,"base_uwb_left"),
              (shell,caster,"shell_caster"),(shell,ur,"shell_uwb_right"),(shell,ul,"shell_uwb_left")]:
    report["static_overlap_mm3"][n]=round(a.intersect(b).Volume(),5)
for n in ["01_M10_chassis","02_M10_shell"]:
    mesh=trimesh.load_mesh(OUT/(n+".stl"));assert mesh.is_volume and len(mesh.split())==1
(OUT/"vehicle_check.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report))
assert max(report["static_overlap_mm3"].values())<.02,report





