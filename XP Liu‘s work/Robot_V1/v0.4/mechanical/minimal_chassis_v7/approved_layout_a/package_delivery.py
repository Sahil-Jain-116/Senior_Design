"""Package final verified CAD and three revised power trial parts; no printer API."""
from pathlib import Path
import json,zipfile,shutil
P=Path(__file__).parent
check=json.loads((P/'reopened_native_checks.json').read_text())
mesh=json.loads((P/'mesh_audit.json').read_text())
rails=json.loads((P/'rail_section_verification.json').read_text())
assert check['printed_parts']==14 and not check['interferences'] and not check['feature_errors']
assert all(x['watertight'] and x['components']==1 for x in mesh)
assert len(rails)==20 and all(x['passed'] for x in rails)
trial=P.parent/'power_fit_v3';(trial/'stl').mkdir(parents=True,exist_ok=True)
power=[x for x in mesh if x['part'].startswith(('08_','09_','10_'))]
for row in power:shutil.copy2(P/'stl_print_oriented'/(row['part']+'.stl'),trial/'stl'/(row['part']+'.stl'))
(trial/'README.txt').write_text('''POWER FIT V3 - PHYSICAL V2 TRIAL FEEDBACK
2026-11-03 | mm | Three printed pieces, no new print submitted.
Battery V2 trial had~1 mm total long clearance. V3 reduces cavity length0.6,
84.6 to84.0, targeting~0.4 mm remaining fit clearance. External frame, tie
routes and chassis holes unchanged. Hardware effective83.6 length is inferred
from trial play, not a caliper measurement. Width remains43.6 internal.
Converter nominal70x39 with~1 mm metal uses1.2 mm vertical capture gap.
The weak thin spring arm is replaced by a3 mm-thick rigid wall and3 mm lips.
The separate lock needs two short1.75 mm raw filament pins in2.1 mm bores,
nominal stock length10 mm each. Both ends require retention. Bearing span5.7.
Remove the lock, insert the metal under fixed lips, lower opposite end onto
the frame, fit the rigid lock, then retain the pins. Do not force the metal.
Base and battery frame print flat down. Lock prints on its broad outer face;
the STL files are already placed in these candidate orientations.
Physical V3 fit and pin-end forming still need trial. No slice/support claim.
Native editable geometry lives in../approved_layout_a/ECE445_M07_compact_chassis.f3d.
''')
(trial/'mesh_audit.json').write_text(json.dumps(power,indent=2))
with zipfile.ZipFile(trial/'POWER_FIT_V3_STL.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted((trial/'stl').glob('*.stl')):z.write(f,'stl/'+f.name)
    z.write(trial/'README.txt','README.txt')
with zipfile.ZipFile(P/'M07_PRINT_PARTS_STL.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted((P/'stl_print_oriented').glob('*.stl')):z.write(f,'stl/'+f.name)
    z.write(P/'README.txt','README.txt');z.write(P/'pin_schedule.json','pin_schedule.json')
result=dict(printed_parts=14,watertight_parts=14,native_interferences=0,active_feature_errors=0,reopened_pcb_substrate_bounds_mm=check['pcb_substrate_bounds_mm'],locked_rail_checks_passed=len(rails),tag_files_unchanged=46,front_tags=0,side_tags=2,rear_tags=2,power_trial_parts=3,new_print_submitted=False,physical_fit_status='V3 untested; caster/hub/CG and actual cables remain physical checks')
(P/'final_validation.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
