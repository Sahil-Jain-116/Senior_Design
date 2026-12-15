"""Assembly-space geometry and access audit; physical fittings remain provisional."""
from pathlib import Path
import json
import cadquery as cq
import trimesh
import numpy as np

P=Path(__file__).resolve().parent
D=P/"vehicle"
OLD=P.parent/"minimal_chassis_v8"
pose={r["name"]:np.array(r["native_world_bounds_mm"]) for r in json.loads((OLD/"exported_occurrence_poses.json").read_text())}
def mesh(s):
    vs,fs=s.tessellate(.025,.1)
    return trimesh.Trimesh([v.toTuple() for v in vs],fs)
def intersects(a,b):
    if np.min(np.minimum(a.bounds[1],b.bounds[1])-np.maximum(a.bounds[0],b.bounds[0]))<.0001:return 0.
    hit=trimesh.boolean.intersection([a,b],engine="manifold")
    return max(0,float(hit.volume)) if len(hit.faces) else 0.
def checkparts(part,other):
    return sum(intersects(part,s) for s in other)
solids={n:mesh(cq.importers.importStep(str(D/(n+".step"))).val()) for n in ["chassis","shell"]}
refs={}
for path in (OLD/"reference_stl").glob("*.stl"):
    n=path.stem
    m=trimesh.load_mesh(path)
    if n.startswith(("REF_TOF","REF_CAMERA_front")):m.apply_translation([0,37,0])
    if n.startswith(("REF_FIT0450","REF_WHEEL")):m.apply_translation([-9 if "_-1" in n else 9,0,0])
    if n.startswith("REF_BATTERY"):
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,0,1],[127,108,0]))
        m.apply_translation([0,2,0])
    refs[n]=[s for s in m.split(only_watertight=False) if s.is_volume]
    assert refs[n],n
for n,b0 in pose.items():
    if not n.startswith("REF_CLEAR_"):continue
    b=b0.copy()
    if n.endswith("_headers") and ("front" in n or "TOF" in n):b+=np.array([0,37,0])
    if n.startswith("REF_CLEAR_MOTOR"):b+=np.array([-9 if "right" in n else 9,0,0])
    m=trimesh.creation.box(b[1]-b[0]);m.apply_translation(b.mean(axis=0));refs[n]=[m]
for name in ["03_CASTER","05_UWB_left","05_UWB_right"]:
    m=trimesh.load_mesh(next((OLD/"stl_assembly").glob(name+"*.stl")));refs[name]=[m]
out={};hits={}
for n,parts in refs.items():
    out[n]={key:round(checkparts(mesh_,parts),4) for key,mesh_ in solids.items()}
    if max(out[n].values())>.02:hits[n]=out[n]
# Straight vertical shell removal: interval samples include the highest service reserve.
trajectory={}
for delta in [1,3,6,10,16,22,32,48,64,84,100]:
    lifted=solids["shell"].copy();lifted.apply_translation([0,0,delta])
    objs={"chassis": [solids["chassis"]],**{k:v for k,v in refs.items() if not k.startswith(("REF_TAG","REF_CLEAR"))}}
    trajectory[delta]={n:round(h,4) for n,parts in objs.items() if (h:=checkparts(lifted,parts))>.02}
report=dict(units="mm / mm3",pairs=out,overlap_above_0p02=hits,vertical_removal_samples_mm=trajectory,
            limitations="The PCB is only partially populated. Leads and moving battery latch are not modeled. Tag cards lift with the shell.")
(D/"assembly_fit_checks.json").write_text(json.dumps(report,indent=2))
print("overlaps",json.dumps(hits),"lift",json.dumps(trajectory),flush=True)

