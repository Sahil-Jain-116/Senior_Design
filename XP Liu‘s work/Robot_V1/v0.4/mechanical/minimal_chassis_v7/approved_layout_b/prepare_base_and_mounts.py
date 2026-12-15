"""Pack the latest M07B base plus eight mounts within the saved A2L bed."""
from pathlib import Path
import json,hashlib,math,numpy as np,trimesh
P=Path(__file__).parent;M=P.parent.parent;Q=P/'print_base_with_mounts'
(Q/'stl_print_oriented').mkdir(parents=True,exist_ok=True)
(Q/'print_projects').mkdir(exist_ok=True)
positions={
 '01_':[7,11.5,0],
 '04_PHONE_left':[255.5,15,0], '04_PHONE_right':[255.5,112,0],
 '02_MOTOR_left':[252,212,0], '02_MOTOR_right':[252,267,0],
 '05_UWB_left':[303,15,0], '05_UWB_right':[303,73,0],
 '07_MOTOR_left':[298.5,134,0], '07_MOTOR_right':[298.5,186,0]}
rows=[];manifest=[]
for path in sorted((P/'stl_print_oriented').glob('*.stl')):
    key=next((k for k in positions if path.stem.startswith(k)),None)
    if key is None:continue
    mesh=trimesh.load_mesh(path)
    if key.startswith('04_'):mesh.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,[0,0,1]))
    mesh.apply_translation(-mesh.bounds[0]);assert mesh.is_watertight and len(mesh.split())==1
    mesh.export(Q/'stl_print_oriented'/path.name)
    pos=positions[key];hi=(np.array(pos)+mesh.extents).tolist()
    assert min(pos[:2])>=4 and hi[0]<=326 and hi[1]<=316,(path.name,pos,hi)
    rows.append(dict(part=path.stem,min=pos,max=hi))
    manifest.append(dict(part=path.stem,source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),extra_z_rotation_deg=90 if key.startswith('04_') else 0))
assert len(rows)==9
for i,a in enumerate(rows):
    for b in rows[i+1:]:
        assert not all(min(a['max'][k],b['max'][k])-max(a['min'][k],b['min'][k])>-8 for k in [0,1]),(a,b)
name='M07B_BASE_8_MOUNTS_A2L'
(Q/'plate_layout.json').write_text(json.dumps({name:rows},indent=2))
(Q/'source_manifest.json').write_text(json.dumps(manifest,indent=2))
source=(M/'minimal_chassis_v2/bambu_projects.py').read_text().replace('OUT=Path(__file__).parent','OUT=Path('+repr(str(Q))+')').replace("OUT.parent/'vehicle_r10/R10_CHASSIS_A2L_PLA.3mf'",repr(str(M/'vehicle_r10/R10_CHASSIS_A2L_PLA.3mf'))).replace('M02','M07B')
source=source.replace("settings['brim_width']='5' if '01_CHASSIS' in name else '3'", "settings.update(brim_width='3',brim_type='outer_only',enable_prime_tower='0',enable_support='1',support_type='tree(auto)',support_threshold_angle='30',support_on_build_plate_only='1',layer_height='0.2',wall_loops='4',sparse_infill_density='15%',sparse_infill_pattern='gyroid',top_shell_layers='4',bottom_shell_layers='4',print_sequence='by layer')")
source=source.replace("name+' | OFFLINE REVIEW'","name").replace("A2L PLA 0.20 4 walls","A2L PLA 0.20 4 walls 15pct")
exec(compile(source,'A2L_base_mounts_packager','exec'))
print(json.dumps(dict(project=str(Q/'print_projects'/(name+'.3mf')),parts=len(rows),bed_mm=[330,320],layer_height=.2,wall_loops=4,infill='15% gyroid',brim_mm=3),indent=2))
