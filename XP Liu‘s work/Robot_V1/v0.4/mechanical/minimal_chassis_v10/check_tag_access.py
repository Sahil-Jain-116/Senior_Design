"""Check vertical card withdrawal and the lateral battery release envelope."""
import json
from pathlib import Path
import cadquery as cq

P=Path(__file__).resolve().parent
D=P/"vehicle"
old=P.parent/"minimal_chassis_v8"
poses={r["name"]:r["native_world_bounds_mm"] for r in json.loads((old/"exported_occurrence_poses.json").read_text())}
def box(lo,hi):
    return cq.Solid.makeBox(*(b-a for a,b in zip(lo,hi)),cq.Vector(*lo))
base=cq.importers.importStep(str(D/"chassis.step")).val()
shell=cq.importers.importStep(str(D/"shell.step")).val()
fitted={k:box(*b) for k,b in poses.items() if k.startswith(("REF_UWB_","05_UWB","REF_CAMERA_rear","REF_CLEAR_CAM_rear","REF_CLEAR_J1","REF_CLEAR_J9","REF_CLEAR_J10"))}
data={}
for n,(lo,hi) in poses.items():
    if not n.startswith("REF_TAG_"):continue
    sweep=box(lo,[hi[0],hi[1],hi[2]+85])
    pairs={k:round(s.intersect(sweep).Volume(),5) for k,s in {"base":base,"shell":shell,**fitted}.items()}
    assert max(pairs.values())<.01,(n,pairs)
    data[n]=max(pairs.values())
# Unknown removal stroke; map the assumed 71 x 38 pack above its stationary
# plate. Model the pack separately from the plate for this release test.

# Use the translated motor meshes for the shaft/boss; the owner's two packs may differ.
import trimesh
import numpy as np
def msolid(s):
    v,f=s.tessellate(.025,.1);return trimesh.Trimesh([p.toTuple() for p in v],f)
motor=trimesh.load_mesh(old/"reference_stl"/"REF_FIT0450_OFFICIAL_1.stl")
motor.apply_translation([9,0,0])
targets={"chassis":[msolid(base)],"shell":[msolid(shell)],"motor":motor.split(only_watertight=False)}
first={}
for dx in range(0,51):
    body=trimesh.creation.box([71,38,65])
    body.apply_translation([126.7+dx,110,11.4+32.5])
    for name,items in targets.items():
        if name in first:continue
        for m in items:
            if np.all(np.minimum(m.bounds[1],body.bounds[1])-np.maximum(m.bounds[0],body.bounds[0])>.0001):
                h=trimesh.boolean.intersection([body,m],engine="manifold")
                if len(h.faces) and h.volume>.02:
                    first[name]=dx;break
vertical_pack=box([84.9,88.5,5.4],[168.5,131.5,176.4])
vertical_hits={n:round(s.intersect(vertical_pack).Volume(),5) for n,s in {"chassis":base,"shell":shell}.items()}
sweep_mesh=msolid(vertical_pack)
for side in [-1,1]:
    motor_ref=trimesh.load_mesh(old/"reference_stl"/f"REF_FIT0450_OFFICIAL_{side}.stl")
    motor_ref.apply_translation([9*side,0,0])
    vertical_hits[f"motor_{side}"]=sum(round(trimesh.boolean.intersection([sweep_mesh,b],engine="manifold").volume,5) for b in motor_ref.split(only_watertight=False))
assert max(vertical_hits.values())<.02,vertical_hits
data={"pack_and_plate_100mm_vertical_sweep_mm3":vertical_hits,"card_sweep_85_mm_max_intersection_mm3":data,"provisional_pack_first_overlap_mm_at_1mm_steps":first,
      "pack_test":"71 x 38 x 65 envelope; Z11.4 bottom assumed from measured combined height. Slides toward +X while plate stays fixed. Actual latch stroke is unmeasured."}
(D/"removal_checks.json").write_text(json.dumps(data,indent=2))
print(data)



