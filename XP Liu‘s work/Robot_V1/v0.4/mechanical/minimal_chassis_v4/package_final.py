"""Verify final files, orient the optional pieces, and record provenance."""
from pathlib import Path
import json,hashlib,shutil,math,trimesh,runpy
P=Path(__file__).parent
runpy.run_path(str(P/'audit_exports.py'),run_name='__main__')
extra=[]
for source,target,angle in [('optional_pololu/Pololu3692_adapter_assembly_coords.stl','optional_pololu/Pololu3692_adapter_flat_print.stl',math.pi/2),('fit_test/chassis_coupon_assembly_coords.stl','fit_test/chassis_coupon_flat_print.stl',0)]:
    m=trimesh.load_mesh(P/source)
    assert m.is_watertight and len(m.split())==1,source
    if angle:m.apply_transform(trimesh.transformations.rotation_matrix(angle,[1,0,0]))
    m.apply_translation(-m.bounds[0]);m.export(P/target)
    extra.append({'file':target,'watertight':True,'components':1,'print_size_mm':m.extents.tolist()})
for name in ['02_MOTOR_left_vendor_seat.stl','07_MOTOR_left_snap_cover.stl']:shutil.copy2(P/'stl_print_oriented'/name,P/'fit_test'/name)
pcb=json.loads((P/'pcb_actual_interfaces.json').read_text());actual=hashlib.sha256(Path(pcb['source']).read_bytes()).hexdigest();assert actual==pcb['sha256']
checks=json.loads((P/'native_final_checks.json').read_text());assert checks['candidate_pairs_checked']>100 and not checks['interferences'] and not checks['feature_errors']
reopen=json.loads((P/'fusion_reopen_check.json').read_text());assert not reopen['feature_errors']
files={str(f.relative_to(P)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [P/'ECE445_M04_straight_posts_secure_mounts.f3d',P/'ECE445_M04_straight_posts_secure_mounts.step',*sorted((P/'stl_print_oriented').glob('*.stl'))]}
report={'native_reopened':True,'timeline':reopen['timeline'],'parameters':reopen['parameters'],'printed_parts':11,'candidate_pairs_checked':checks['candidate_pairs_checked'],'positive_interferences':0,'active_feature_errors':0,'suppressed_development_features':checks.get('suppressed_features',[]),'main_PCB_source_unchanged':True,'Tag_files_unchanged':46,'extra_prints':extra,'sha256':files,'printing':'No slicer or printer operations. Physical fit, snap fatigue and bridging remain untested.'}
(P/'final_validation.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='sha256'},indent=2))
