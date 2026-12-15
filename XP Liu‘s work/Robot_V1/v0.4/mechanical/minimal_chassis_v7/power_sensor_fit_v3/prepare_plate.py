"""Five fit parts on one A2L plate, using the previously used local PLA profile."""
from pathlib import Path
import json,shutil,trimesh,numpy as np
Q=Path(__file__).parent;M=Q.parent.parent;A=Q.parent/'approved_layout_a'
(Q/'stl_print_oriented').mkdir(exist_ok=True);(Q/'print_projects').mkdir(exist_ok=True)
for f in (Q.parent/'power_fit_v3/stl').glob('*.stl'):shutil.copy2(f,Q/'stl'/f.name)
positions={'08_':[65,120,0],'09_':[180,120,0],'10_':[275,125,0],'11_':[90,200,0],'12_':[145,200,0]}
rows=[];layout=[]
for f in sorted((Q/'stl').glob('*.stl')):
    m=trimesh.load_mesh(f);assert m.is_watertight and m.is_volume and len(m.split())==1
    m.apply_translation(-m.bounds[0]);m.export(Q/'stl_print_oriented'/f.name)
    pos=positions[f.stem[:3]];hi=(np.array(pos)+m.extents).tolist()
    assert hi[0]<320 and hi[1]<310 and hi[2]<325
    layout.append(dict(part=f.stem,min=pos,max=hi));rows.append(dict(part=f.stem,dimensions_mm=m.extents.tolist(),volume_mm3=float(m.volume),single_watertight=True))
assert len(rows)==5
(Q/'mesh_audit.json').write_text(json.dumps(rows,indent=2));(Q/'plate_layout.json').write_text(json.dumps({'POWER_SENSOR_FIT_V3_A2L':layout},indent=2))
source=(M/'minimal_chassis_v2/bambu_projects.py').read_text().replace('OUT=Path(__file__).parent','OUT=Path('+repr(str(Q))+')').replace("OUT.parent/'vehicle_r10/R10_CHASSIS_A2L_PLA.3mf'",repr(str(M/'vehicle_r10/R10_CHASSIS_A2L_PLA.3mf'))).replace('M02','POWER SENSOR FIT V3')
source=source.replace("settings['brim_width']='5' if '01_CHASSIS' in name else '3'","settings['brim_width']='0';settings['brim_type']='no_brim';settings['enable_support']='0';settings['layer_height']='0.2';settings['wall_loops']='4';settings['sparse_infill_density']='25%'")
exec(compile(source,'A2L_fit_packager','exec'))
(Q/'README.txt').write_text('''POWER AND SENSOR FIT V3 - FIVE PARTS
Battery frame, rigid converter base, removable converter lock, ToF5396 coupon,
and ESP32-CAM coupon. User explicitly requested this trial print2026-11-03.
Sensor coupons are exact Boolean crops of the final native M07 base. They
retain the actual seating heights, grip geometry and rear wiring/tie openings.
CAM board27 mm wide: bottom8 mm grip,4 mm each edge, central19 mm opening.
Power revision details:../power_fit_v3/README.txt. Use two short raw1.75 mm
filament pins with retained ends for the converter lock; stock~10 mm each.
PLA0.20 mm,4 walls,25% infill; no support/brim selected. Verify slicer preview.
Physical V3 fit is untested. See slicing_status.json for actual submission.
''')
print(json.dumps(rows,indent=2))
