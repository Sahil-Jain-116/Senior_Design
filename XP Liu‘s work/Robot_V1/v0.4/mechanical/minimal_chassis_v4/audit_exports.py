"""Audit and orient current meshes; no slicer or device operations."""
from pathlib import Path
import importlib.util,json,trimesh,math
OUT=Path(__file__).parent
spec=importlib.util.spec_from_file_location('prior_audit',OUT.parent/'minimal_chassis_v2/package_and_audit.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a);a.OUT=OUT
report=[]
for p in sorted((OUT/'stl_review_only').glob('*.stl')):
    mesh=trimesh.load_mesh(p);source=mesh.copy()
    if p.stem.startswith('07_'):source.apply_transform(trimesh.transformations.rotation_matrix(math.pi,[1,0,0]))
    pm=a.orient(source,p.stem);pm.export(OUT/'stl_print_oriented'/p.name)
    report.append({'part':p.stem,'watertight':bool(mesh.is_watertight),'connected_components':len(mesh.split()),'assembly_bounds_mm':mesh.bounds.tolist(),'print_size_mm':pm.extents.tolist(),'volume_mm3':float(mesh.volume)})
assert len(report)==11
assert all(r['watertight'] and r['connected_components']==1 for r in report),report
(OUT/'mesh_audit.json').write_text(json.dumps(report,indent=2))
rails=a.validate_rails();tags=a.audit_tags()
assert all(r['pass'] for r in rails)
print(json.dumps({'parts':11,'all_single_closed':True,'rails_pass':True,'unchanged_Tag_files':len(tags)},indent=2))
