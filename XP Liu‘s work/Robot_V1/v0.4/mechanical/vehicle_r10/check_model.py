"""Validate printable meshes, and decode every actual CAD tag face."""
import json
from pathlib import Path
import numpy as np
import trimesh
import cv2
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parent
checks=[]
for p in sorted((ROOT/'stl').glob('*.stl')):
    m=trimesh.load_mesh(p,process=True)
    checks.append(dict(file=p.name,watertight=bool(m.is_watertight),winding_consistent=bool(m.is_winding_consistent),components=len(m.split()),positive_volume=bool(m.volume>0),fits_A2L=bool(np.all(m.extents<=[330,320,325])),bounds_mm=m.extents.tolist()))
(ROOT/'mesh_checks.json').write_text(json.dumps(checks,indent=2))
bad=[c for c in checks if not(c['watertight'] and c['winding_consistent'] and c['components']==1 and c['positive_volume'] and c['fits_A2L'])]
print('Checked meshes:',len(checks),'invalid:',bad);assert not bad
manifest=json.loads((ROOT/'parts_manifest.json').read_text());layout=json.loads((ROOT/'tag_layout.json').read_text())['tags']
detector=cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11))
report=[]
for tag in layout:
    tid=tag['id'];im=Image.new('L',(740,740),255);d=ImageDraw.Draw(im)
    for item in manifest:
        if not item['name'].startswith(f'tag_{tid:02d}_black_'):continue
        mesh=trimesh.load_mesh(ROOT/'stl'/(item['name']+'.stl'),process=True)
        v=mesh.vertices+np.array(item['print_origin_mm']);xy=np.column_stack([370+v[:,0]*5,370-v[:,1]*5])
        for tri in mesh.faces:
            if np.max(np.abs(v[tri,2]))<.001:d.polygon([tuple(p) for p in xy[tri]],fill=0)
    _,ids,_=detector.detectMarkers(np.array(im));found=[] if ids is None else ids.flatten().tolist();assert found==[tid],(tid,found)
    im.save(ROOT/'tag_sources'/f'cad_tag_{tid:02d}_check.png')
    R=np.array(tag['R_CAD_from_tag']);assert np.allclose(R.T@R,np.eye(3)) and np.isclose(np.linalg.det(R),1)
    report.append(dict(id=tid,face=tag['face'],decoded_id=found[0],tag_size_m=tag['tag_size_m'],source='actual STL upper face triangles'))
# Also decode projected assembly faces, testing orientation and placement of all six views.
scene=json.loads((ROOT/'assembly_mesh.json').read_text())
for tag in layout[:6]:
    tid=tag['id'];R=np.array(tag['R_CAD_from_tag']);center=np.array(tag['center_CAD_m'])*1000
    im=Image.new('L',(740,740),255);d=ImageDraw.Draw(im)
    for item in scene:
        if not item['name'].startswith(f'tag_{tid:02d}_black_'):continue
        v=(np.array(item['vertices']).reshape(-1,3)-center)@R
        xy=np.column_stack([370+v[:,0]*5,370+v[:,1]*5])
        for tri in np.array(item['indices']).reshape(-1,3):
            if np.max(np.abs(v[tri,2]))<.01:d.polygon([tuple(p) for p in xy[tri]],fill=0)
    _,ids,_=detector.detectMarkers(np.array(im));assert ids is not None and ids.flatten().tolist()==[tid]
(ROOT/'tag_decode_checks.json').write_text(json.dumps(report,indent=2))
print('All 18 STL tag faces and all six assembly-facing projections decode correctly.')
