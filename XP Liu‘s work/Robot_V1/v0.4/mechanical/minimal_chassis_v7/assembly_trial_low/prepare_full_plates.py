"""Prepare three offline A2L review projects; never contact a printer."""
from pathlib import Path
import json, trimesh, numpy as np
P=Path(__file__).parent; M=P.parent.parent
(P/'print_projects').mkdir(exist_ok=True)
meshes={q.stem:trimesh.load_mesh(q) for q in (P/'stl_print_oriented').glob('*.stl')}
layout={}
for prefix,label in [('01_','M07_01_BASE_A2L'),('06_','M07_02_SHELL_A2L')]:
    name=next(n for n in meshes if n.startswith(prefix));m=meshes[name]
    pos=[(330-m.extents[0])/2,(320-m.extents[1])/2,0]
    layout[label]=[dict(part=name,min=pos,max=(np.array(pos)+m.extents).tolist())]
positions={
 '02_MOTOR_left':[20,25,0], '02_MOTOR_right':[70,25,0],
 '03_':[120,25,0], '07_MOTOR_left':[200,25,0], '07_MOTOR_right':[240,25,0],
 '04_PHONE_left':[20,90,0], '04_PHONE_right':[120,90,0],
 '05_UWB_left':[230,90,0], '05_UWB_right':[280,90,0],
 '08_':[20,145,0], '09_':[125,145,0], '10_':[200,215,0]}
rows=[]
for name,m in meshes.items():
    if name.startswith(('01_','06_')):continue
    pos=next(v for k,v in positions.items() if name.startswith(k))
    hi=(np.array(pos)+m.extents).tolist();assert hi[0]<325 and hi[1]<315
    rows.append(dict(part=name,min=pos,max=hi))
for i,a in enumerate(rows):
    for b in rows[i+1:]:
        assert not all(min(a['max'][k],b['max'][k])-max(a['min'][k],b['min'][k])>-6 for k in [0,1]),(a,b)
layout['M07_03_ACCESSORIES_A2L']=rows
(P/'plate_layout.json').write_text(json.dumps(layout,indent=2))
source=(M/'minimal_chassis_v2/bambu_projects.py').read_text().replace('OUT=Path(__file__).parent','OUT=Path('+repr(str(P))+')').replace("OUT.parent/'vehicle_r10/R10_CHASSIS_A2L_PLA.3mf'",repr(str(M/'vehicle_r10/R10_CHASSIS_A2L_PLA.3mf'))).replace('M02','M07')
source=source.replace("settings['brim_width']='5' if '01_CHASSIS' in name else '3'","settings.update(brim_width='5' if '01_BASE' in name else '3', brim_type='outer_only', enable_support='1', support_type='tree(auto)', support_threshold_angle='30', support_on_build_plate_only='1',layer_height='0.2',wall_loops='4',sparse_infill_density='25%')")
exec(compile(source,'A2L_full_offline_packager','exec'))
print('Three offline projects prepared. No printer access.')
