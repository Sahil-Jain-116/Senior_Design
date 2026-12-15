"""Embed checked assembly meshes and actual bracket print-plate geometry."""
from pathlib import Path
import json
import numpy as np
import trimesh
ROOT=Path(__file__).resolve().parent
DEST=Path('C:/Users/xpliu/.codex/visualizations/2026/11/02/01a19dc6-1a91-7511-bf3a-cf667ff3a522/robot-shell-r07.html')
scene=json.loads((ROOT/'assembly_mesh.json').read_text())
for p in scene:p['vertices']=[round(v,2) for v in p['vertices']]
plates=json.loads((ROOT/'plate_checks.json').read_text())
plate=next(p for p in plates if p['file']=='R07_BRACKETS_01.3mf')
flat=[]
for p in plate['layout']:
    mesh=trimesh.load_mesh(ROOT/'stl'/(p['part']+'.stl'))
    v=mesh.vertices+np.array([p['x_mm']-165,p['y_mm']-160,0])
    flat.append(dict(name=p['part'],group='printview',vertices=v.round(2).flatten().tolist(),indices=mesh.faces.flatten().tolist()))
s=(ROOT/'preview_template.html').read_text(encoding='utf-8')
s=s.replace('__ASSEMBLY_DATA__',json.dumps(scene,separators=(',',':'))).replace('__PRINT_DATA__',json.dumps(flat,separators=(',',':')))
assert len(s.encode())<1000000 and '__ASSEMBLY_DATA__' not in s
DEST.write_text(s,encoding='utf-8')
print(DEST,len(s.encode()),'bytes; print parts',len(flat))
