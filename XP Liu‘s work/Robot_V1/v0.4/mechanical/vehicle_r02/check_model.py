"""Validate R02 topology, print bounds and reconstructed tag faces."""
import json
from pathlib import Path
import numpy as np
import trimesh
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parent
checks=[]
for p in sorted((ROOT/'stl').glob('*.stl')):
    m=trimesh.load_mesh(p,process=True)
    checks.append(dict(file=p.name,watertight=bool(m.is_watertight),winding_consistent=bool(m.is_winding_consistent),components=len(m.split()),positive_volume=bool(m.volume>0),fits_A2L=bool(np.all(m.extents<=[330,320,325])),bounds_mm=m.extents.tolist()))
(ROOT/'mesh_checks.json').write_text(json.dumps(checks,indent=2))
bad=[c for c in checks if not(c['watertight'] and c['winding_consistent'] and c['components']==1 and c['positive_volume'] and c['fits_A2L'])]
print('Checked meshes:',len(checks),'invalid:',bad)
assert not bad
scene=json.loads((ROOT/'assembly_mesh.json').read_text())
patterns=json.loads((ROOT/'tag_patterns.json').read_text())
# Rasterize actual front triangles in outside-facing coordinates, then decode.
import cv2
detector=cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11))
report=[]
for tag_id,face in enumerate(['front','right','rear','left']):
    im=Image.new('L',(740,740),255);d=ImageDraw.Draw(im)
    for item in scene:
        if not item['name'].startswith(f'tag_{tag_id:02d}_black_'):continue
        v=np.array(item['vertices']).reshape(-1,3)
        u=[v[:,0],v[:,1],-v[:,0],-v[:,1]][tag_id]
        depth=[-v[:,1]-127,v[:,0]-112,v[:,1]-127,-v[:,0]-112][tag_id]
        xy=np.column_stack([370+u*5,370-(v[:,2]-112.5)*5])
        for tri in np.array(item['indices']).reshape(-1,3):
            if np.max(np.abs(depth[tri]))<.01:d.polygon([tuple(p) for p in xy[tri]],fill=0)
    corners,ids,_=detector.detectMarkers(np.array(im))
    found=[] if ids is None else ids.flatten().tolist()
    assert found==[tag_id],(face,found)
    im.save(ROOT/f'tag_face_{face}_check.png')
    report.append(dict(face=face,expected_id=tag_id,decoded_id=found[0],source='actual CAD face triangles'))
# All twelve source patterns are decoded independently; CAD export uses these exact cells.
for pat in patterns:
    im=Image.open(ROOT/'tag_sources'/f'tag36_11_{pat["id"]:05d}.png').convert('L').resize((600,600),Image.Resampling.NEAREST)
    _,ids,_=detector.detectMarkers(np.array(im));assert ids is not None and ids.flatten().tolist()==[pat['id']]
(ROOT/'tag_decode_checks.json').write_text(json.dumps(report,indent=2))
print('CAD outside views decode 0,1,2,3; all 12 official input patterns decode correctly.')
