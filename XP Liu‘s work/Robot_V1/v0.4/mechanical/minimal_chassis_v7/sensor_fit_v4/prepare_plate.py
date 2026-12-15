"""Package only the two revised sensor coupons for the user's fit trial."""
from pathlib import Path
import json, trimesh, numpy as np
Q=Path(__file__).parent; M=Q.parent.parent
(Q/'stl_print_oriented').mkdir(exist_ok=True)
(Q/'print_projects').mkdir(exist_ok=True)
positions={'11_':[125,145,0],'12_':[175,145,0]}
rows=[]; layout=[]
for path in sorted((Q/'stl').glob('*.stl')):
    assert path.stem[:3] in positions
    mesh=trimesh.load_mesh(path)
    assert mesh.is_watertight and mesh.is_volume and len(mesh.split())==1
    mesh.apply_translation(-mesh.bounds[0])
    mesh.export(Q/'stl_print_oriented'/path.name)
    # Intersect a line through each gripping edge, in the thickness direction.
    z=25 if path.stem.startswith('11_') else 16
    half_width=12.45 if path.stem.startswith('11_') else 11.5
    segments=trimesh.intersections.mesh_plane(mesh,[0,0,1],[0,0,z])
    gaps=[]
    for side in [-1,1]:
        x=float(mesh.extents[0]/2+side*half_width)
        yy=[]
        for a,b in segments:
            if abs(b[0]-a[0])<1e-8:continue
            t=(x-a[0])/(b[0]-a[0])
            if -1e-7<=t<=1+1e-7:yy.append(round(float(a[1]+t*(b[1]-a[1])),5))
        yy=sorted(set(yy))
        assert len(yy)==4,(path.name,x,yy)
        gap=yy[2]-yy[1]
        assert abs(gap-1.6)<0.001,(path.name,gap)
        gaps.append(gap)
    pos=positions[path.stem[:3]]
    layout.append(dict(part=path.stem,min=pos,max=(np.array(pos)+mesh.extents).tolist()))
    rows.append(dict(part=path.stem,dimensions_mm=mesh.extents.tolist(),slot_gaps_mm=gaps,single_watertight=True))
assert len(rows)==2
(Q/'mesh_audit.json').write_text(json.dumps(rows,indent=2))
(Q/'plate_layout.json').write_text(json.dumps({'SENSOR_FIT_V4_A2L':layout},indent=2))
source=(M/'minimal_chassis_v2/bambu_projects.py').read_text().replace('OUT=Path(__file__).parent','OUT=Path('+repr(str(Q))+')').replace("OUT.parent/'vehicle_r10/R10_CHASSIS_A2L_PLA.3mf'",repr(str(M/'vehicle_r10/R10_CHASSIS_A2L_PLA.3mf'))).replace('M02','SENSOR FIT V4')
source=source.replace("settings['brim_width']='5' if '01_CHASSIS' in name else '3'","settings['brim_width']='0';settings['brim_type']='no_brim';settings['enable_support']='0';settings['layer_height']='0.2';settings['wall_loops']='4';settings['sparse_infill_density']='25%'")
source=source.replace("name+' | OFFLINE REVIEW'","name")
exec(compile(source,'A2L_sensor_fit_packager','exec'))
(Q/'README.txt').write_text('SENSOR FIT V4: ToF and ESP32-CAM coupons only. Exact Boolean crops of revised native M07 chassis. Both PCB-thickness slots are 1.6 mm for nominal 1.5 mm boards. Lateral widths unchanged. PLA, 0.20 mm layers, 4 walls, 25% infill, no support or brim. Physical fit pending. See slicing_status.json for actual printer submission.\n')
print(json.dumps(rows,indent=2))
