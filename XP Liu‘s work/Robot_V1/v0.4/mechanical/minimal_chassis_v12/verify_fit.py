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
names={"chassis":"01_M12_chassis","lid":"02_M12_full_shell"}
cad={n:cq.importers.importStep(str(D/(file+".step"))).val() for n,file in names.items()}
solids={n:mesh(s) for n,s in cad.items()}
cards=json.loads((D/"card_bounds.json").read_text())
refs={}
for path in (OLD/"reference_stl").glob("*.stl"):
    n=path.stem
    if n.startswith("REF_TAG_"):continue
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
for face,(lo,hi) in cards.items():
    lo,hi=np.array(lo),np.array(hi)
    card=trimesh.creation.box(hi-lo);card.apply_translation((lo+hi)/2)
    refs["M12_tag_"+face]=[card]
out={};hits={}
for n,parts in refs.items():
    out[n]={key:round(checkparts(mesh_,parts),4) for key,mesh_ in solids.items()}
    if max(out[n].values())>.02:hits[n]=out[n]
lift={}
targets={"chassis":[solids["chassis"]],**{n:p for n,p in refs.items() if not n.startswith("REF_CLEAR")}}
for dz in [0,.2,.5,1,2,3,4,5,6,10,20,40,65,90,100]:
    m=solids["lid"].copy();m.apply_translation([0,0,dz])
    lift[dz]={name:round(v,5) for name,p in targets.items() if (v:=checkparts(m,p))>.015}
sweeps={}
for name,(lo,hi) in cards.items():
    lo,hi=np.array(lo),np.array(hi)+[0,0,100]
    m=trimesh.creation.box(hi-lo);m.apply_translation((hi+lo)/2)
    sweeps[name]={n:round(v,5) for n,p in targets.items() if n!="M12_tag_"+name and n!="lid" and (v:=checkparts(m,p))>.015}
old=json.loads((P.parent/"minimal_chassis_v10/vehicle/assembly_fit_checks.json").read_text())["pairs"]
increased={n:r for n,r in hits.items() if r["lid"]>.02 or r["chassis"]-old.get(n,{}).get("chassis",0)>.02}
report=dict(units="mm and mm3",service_and_hardware=out,increased_over_M10=increased,
 lid_release_samples_mm=lift,tag_continuous_100mm_extraction=sweeps,
 base_to_lid_brep_overlap_mm3=round(cad["chassis"].intersect(cad["lid"]).Volume(),5),
 limits="Nominal CAD assembly and populated-board proxies. Static interference-fit values retained for cameras and ToF. No RF, motion, thermal or as-printed qualification.")
(D/"fit_check.json").write_text(json.dumps(report,indent=2))
print("new hits",increased,"lift",lift,"card sweep",sweeps,"base/lid",report["base_to_lid_brep_overlap_mm3"])
assert not increased and not any(lift.values()) and not any(sweeps.values()) and report["base_to_lid_brep_overlap_mm3"]<.01

