"""Audit final M07 meshes and preserve locked Tag sections; offline only."""
from pathlib import Path
import json, math, importlib.util, hashlib
import trimesh
from shapely.geometry import box
P=Path(__file__).parent
spec=importlib.util.spec_from_file_location('legacy_audit',P.parent.parent/'minimal_chassis_v2/package_and_audit.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a);a.OUT=P;a.OLD=P.parent.parent/'vehicle_r10'
(P/'stl_print_oriented').mkdir(exist_ok=True)
rows=[]
for path in sorted((P/'stl_assembly').glob('*.stl')):
    m=trimesh.load_mesh(path)
    pm=m.copy()
    if path.stem.startswith('07_'):pm.apply_transform(trimesh.transformations.rotation_matrix(math.pi,[1,0,0]))
    
    if path.stem.startswith('10_'):pm.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,[0,1,0]))
    pm=a.orient(pm,path.stem);pm.export(P/'stl_print_oriented'/path.name)
    rows.append(dict(part=path.stem,watertight=bool(m.is_watertight),components=len(m.split()),volume_mm3=float(m.volume),assembly_bounds_mm=m.bounds.tolist(),print_dimensions_mm=pm.extents.tolist()))
(P/'mesh_audit.json').write_text(json.dumps(rows,indent=2))
assert len(rows)==13 and all(r['watertight'] and r['components']==1 for r in rows),rows
frame=trimesh.load_mesh(P/'stl_assembly/06_SHELL_one_piece_all_small_tags.stl')
checks=[]
for label,origin,angle in json.loads((P/'tag_layout_interfaces.json').read_text()):
    ang=math.radians(angle);ca=round(math.cos(ang),8);sa=round(math.sin(ang),8)
    def conv(v):
        x=v[0]-127-origin[0];y=v[1]-145-origin[1]
        return ca*x+sa*y,sa*x-ca*y
    for height in [10,25,35,50,65]:
        actual=a.sect(frame,2,height,conv).intersection(box(32.25,-5.6,40.75,2.4))
        err=actual.symmetric_difference(a.expected(50)).area
        checks.append(dict(rail=label,height_mm=height,symmetric_difference_mm2=err,passed=err<.003))
(P/'rail_section_verification.json').write_text(json.dumps(checks,indent=2))
assert all(x['passed'] for x in checks),checks
baseline=json.loads((P.parent.parent/'minimal_chassis_v1/tag_preservation_audit.json').read_text())
previous={x['file']:x['file_sha256'] for x in baseline['files']}
tags=[]
for source in sorted((P.parent.parent/'vehicle_r10/stl').glob('tag_*.stl')):
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    tags.append(dict(file=source.name,sha256=digest,unchanged=digest==previous[source.name]))
assert len(tags)==46 and all(x['unchanged'] for x in tags)
(P/'tag_file_hashes.json').write_text(json.dumps(tags,indent=2))
print(json.dumps(dict(parts=len(rows),single_watertight=True,rail_checks=len(checks),tag_hashes=len(tags)),indent=2))
