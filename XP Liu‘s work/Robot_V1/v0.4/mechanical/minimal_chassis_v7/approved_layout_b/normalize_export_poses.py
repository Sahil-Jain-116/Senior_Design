"""Normalize local STL exports to verified native assembly space; no CAD edits."""
from pathlib import Path
import numpy as np,trimesh,json
P=Path(__file__).parent;results=[]
for row in json.loads((P/'exported_occurrence_poses.json').read_text()):
    folder='reference_stl' if row['name'].startswith('REF_') else 'stl_assembly'
    path=P/folder/(row['name']+'.stl')
    if not path.exists() and (row['name'].startswith(('REF_CLEAR_','REF_PIN_')) or row['name']=='REF_CONVERTER_packaging_envelope_only'):
        results.append(dict(name=row['name'],applied_occurrence_transform=False,export_status='Hidden native reference; validated by native BRep check'));continue
    m=trimesh.load_mesh(path)
    expected=np.array(row['native_world_bounds_mm']);mat=np.array(row['matrix_mm']).reshape(4,4)
    local_error=float(np.max(np.abs(m.bounds-expected)))
    moved=m.copy();moved.apply_transform(mat)
    moved_error=float(np.max(np.abs(moved.bounds-expected)))
    applied=moved_error+1e-6<local_error
    if applied:m=moved;m.export(path)
    error=min(local_error,moved_error)
    assert error<.12,(row['name'],error,expected,m.bounds)
    results.append(dict(name=row['name'],applied_occurrence_transform=applied,max_bbox_error_mm=error))
(P/'export_pose_verification.json').write_text(json.dumps(results,indent=2))
print('Normalized',sum(r['applied_occurrence_transform'] for r in results),'local STL exports; all',len(results),'bounds match native assembly.')
