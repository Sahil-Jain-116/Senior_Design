"""Check actual front/rear closed geometry, key stops, removal paths and functional view openings."""
from pathlib import Path
import json
import math
import cadquery as cq
import numpy as np
import trimesh
P=Path(__file__).resolve().parent;D=P/"vehicle"
def load(name):return cq.importers.importStep(str(D/(name+".step"))).val()
base=load("01_M12_chassis");shell=load("02_M12_full_shell");front=load("03_M12_lock_key")
def rear(s):return s.mirror("XZ",(0,173.5,0))
def box(x,X,y,Y,z,Z):
    return cq.Solid.makeBox(X-x,Y-y,Z-z,cq.Vector(x,y,z))
def vol(a,b):return round(a.intersect(b).Volume(),5)
def mesh(s):
    v,f=s.tessellate(.025,.1);return trimesh.Trimesh([p.toTuple() for p in v],f)
def lo_wire(vertices):return cq.Wire.makePolygon([cq.Vector(*v) for v in vertices],close=True)
def optical(x,y,z,direction,w,h,hf,vf,travel):
    normal=np.array(direction,dtype=float);side=np.array([-normal[1],normal[0],0]);centre=np.array([x,y,z])
    sections=[]
    for dist in (0.001,travel):
        a=w/2+dist*math.tan(math.radians(hf));b=h/2+dist*math.tan(math.radians(vf))
        sections.append(lo_wire([centre+dist*normal+sx*a*side+[0,0,sz*b] for sx,sz in [(-1,-1),(1,-1),(1,1),(-1,1)]]))
    return cq.Solid.makeLoft(sections,True)
results={}
for name,fn in [("front",lambda s:s),("rear",rear)]:
    k=fn(front)
    # A squeezed 1.35 mm barb fits within this conservative rectangular
    # shank sweep. The wider head only travels on the entry side of the clevis.
    sweep=fn(box(64,151.1,42-10.55,42-3.29,4.39,8.41))
    head=fn(box(62,111.75,42-13.11,42-3.09,4.39,8.41))
    r=dict(locked_key_vs_base=vol(k,base),locked_key_vs_shell=vol(k,shell),
           lift_1mm_fixed_key_block_volume=vol(k,shell.translate((0,0,1))),
           pull_1mm_unpressed_barb_block_volume=vol(k.translate((-1,0,0)),base),
           released_shank_sweep_vs_base=vol(sweep,base),released_shank_sweep_vs_shell=vol(sweep,shell),
           head_sweep_vs_base=vol(head,base),head_sweep_vs_shell=vol(head,shell))
    assert r["lift_1mm_fixed_key_block_volume"]>1 and r["pull_1mm_unpressed_barb_block_volume"]>1,r
    assert all(v<=.005 for n,v in r.items() if "block_volume" not in n),r
    results[name]=r
# Window sizing uses an entrance-pupil location range, not a claim about a fitted lens.
optics={}
for name,o in [
        ("front_camera",optical(127,47.25,35,(0,-1,0),12,22,40,32,20)),
        ("rear_camera",optical(127,299.75,32.5,(0,1,0),9,19,40,32,20)),
        ("front_ToF_Xmin",optical(94.2,47.25,29,(0,-1,0),10,12,30,25,12)),
        ("front_ToF_Xmax",optical(159.8,47.25,29,(0,-1,0),10,12,30,25,12))]:
    optics[name]={"shell_mm3":vol(o,shell),"chassis_mm3":vol(o,base),"keys_mm3":vol(o,front)+vol(o,rear(front))}
    assert optics[name]["shell_mm3"]<.01 and optics[name]["keys_mm3"]<.01,optics[name]
views={}
for face,(lo,hi) in json.loads((D/"card_bounds.json").read_text()).items():
    norm={"left":(1,0,0),"right":(-1,0,0),"rear_left":(0,1,0),"rear_right":(0,1,0)}[face]
    centre=(np.array(lo)+hi)/2+np.array(norm)*1.6
    for hf in (0,20,30,45):
        o=optical(*centre,norm,81.25,81.25,hf,20,12)
        views[f"{face}_yaw{hf}"]={"shell_mm3":vol(o,shell),"rails_mm3":vol(o,base)}
        assert vol(o,shell)<.01
# Trial parts are exact crops, with the same upside-down shell print orientation.
specimens=[]
for shape,flip,shift in [(base,False,0),(shell,True,31),(front,False,66)]:
    cut=shape if shape is front else shape.intersect(box(104,153,28,48,-.05,27)).clean()
    # The camera holder lies behind the bumper; omit disconnected non-lock scraps.
    cut=max(cut.Solids(),key=lambda s:s.Volume())
    if flip:cut=cut.rotate((0,0,0),(1,0,0),180)
    m=mesh(cut);m.apply_translation(-m.bounds[0]+[0,shift,0])
    assert m.is_volume and len(m.split())==1
    specimens.append(m)
trimesh.util.concatenate(specimens).export(D/"04_M12_lock_trial.stl")
k=trimesh.load_mesh(D/"03_M12_lock_key.stl")
duplicate=k.copy();duplicate.apply_translation([0,17,0]);trimesh.util.concatenate([k,duplicate]).export(D/"03_M12_two_keys.stl")
report={"units":"mm3 unless specified","retention":results,"optics_provisional":optics,"tag_white_field_clearance":views}
(D/"lock_and_optics_check.json").write_text(json.dumps(report,indent=2))
print(results, optics, views)

