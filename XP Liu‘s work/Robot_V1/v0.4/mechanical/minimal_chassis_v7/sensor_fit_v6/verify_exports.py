"""Measure exported V6 mesh cross sections independently of Fusion parameters."""
from pathlib import Path
import json,trimesh
Q=Path(__file__).parent
(Q/'stl_print_oriented').mkdir(exist_ok=True)
rows=[]
def intercepts(segments,axis,fixed):
    out=[];other=1-axis
    for a,b in segments:
        if abs(b[axis]-a[axis])<1e-8:continue
        t=(fixed-a[axis])/(b[axis]-a[axis])
        if -1e-7<=t<=1+1e-7:out.append(round(float(a[other]+t*(b[other]-a[other])),5))
    return sorted(set(out))
for path in sorted((Q/'stl').glob('*.stl')):
    mesh=trimesh.load_mesh(path)
    assert mesh.is_volume and mesh.is_watertight and len(mesh.split())==1
    mesh.apply_translation(-mesh.bounds[0])
    tof=path.stem.startswith('11_')
    target_w,target_t,z,offset=(25.9,1.5,25,12.45) if tof else (27.3,1.0,16,11.5)
    section=trimesh.intersections.mesh_plane(mesh,[0,0,1],[0,0,z])
    xx=intercepts(section,1,3)
    assert len(xx)==4,xx
    width=xx[2]-xx[1]
    assert abs(width-target_w)<.001,(path.name,width)
    thickness=[]
    for side in [-1,1]:
        yy=intercepts(section,0,float(mesh.extents[0]/2+side*offset))
        assert len(yy)==4,yy
        gap=yy[2]-yy[1];assert abs(gap-target_t)<.001,(path.name,gap)
        thickness.append(gap)
    # Both former tie routes must be solid at their centerlines.
    pitch=10.16 if tof else 8
    for zz in [1,10 if tof else 6]:
        ss=trimesh.intersections.mesh_plane(mesh,[0,0,1],[0,0,zz])
        for side in [-1,1]:
            hits=intercepts(ss,0,float(mesh.extents[0]/2+side*pitch))
            assert len(hits)==2,(path.name,zz,hits)
    mesh.export(Q/'stl_print_oriented'/path.name)
    rows.append(dict(part=path.stem,slot_width_mm=width,slot_thickness_mm=thickness,single_watertight=True))
assert len(rows)==2
(Q/'mesh_validation.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
