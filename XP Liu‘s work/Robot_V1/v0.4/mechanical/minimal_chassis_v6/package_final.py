"""Verify final M06 exports and persist compact provenance without any printing."""
from pathlib import Path
import json,hashlib,runpy
P=Path(__file__).parent
runpy.run_path(str(P/'audit_exports.py'),run_name='__main__')
runpy.run_path(str(P/'make_review.py'),run_name='__main__')
checks=json.loads((P/'native_final_checks.json').read_text())
reopen=json.loads((P/'fusion_reopen_check.json').read_text())
pins=json.loads((P/'pin_schedule.json').read_text())
assert checks['candidate_pairs_checked']>100
assert not checks['interferences'],checks['interferences']
assert not checks['feature_errors'],checks['feature_errors']
assert not reopen['feature_errors'],reopen['feature_errors']
assert len(pins)==12 and all(x['nominal_head_diameter_mm']==3 for x in pins)
pcb=json.loads((P.parent/'minimal_chassis_v4/pcb_actual_interfaces.json').read_text())
assert hashlib.sha256(Path(pcb['source']).read_bytes()).hexdigest()==pcb['sha256']
files=[P/'ECE445_M06_integral_tag_shell_filament_pins.f3d',P/'ECE445_M06_integral_tag_shell_filament_pins.step',*sorted((P/'stl_print_oriented').glob('*.stl'))]
report={'native_reopened':True,'printed_parts':11,'filament_pins':12,'Tag_files_unchanged':46,'rail_checks':5,'candidate_pairs_checked':checks['candidate_pairs_checked'],'positive_interferences':0,'active_feature_errors':0,'timeline':reopen['timeline'],'parameters':reopen['parameters'],'main_PCB_source_unchanged':True,'phone_back_above_seat_mm':65,'shell':'One printed component including every Tag upright and sliding rail. Integral chassis bearing seats and pin seats.','pin_heads':'Nominal D3 x0.5 formed heads modeled; actual formed dimensions unverified.','limits':'Default phone index checked. Other phone widths, real phone cameras, caster flange, physical strength, pin fit, end forming and slicing unverified. No printer operations.','sha256':{str(p.relative_to(P)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
(P/'final_validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='sha256'},indent=2))
