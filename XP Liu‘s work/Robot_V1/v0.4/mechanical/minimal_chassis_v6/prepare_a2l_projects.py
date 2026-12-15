"""Prepare three A2L plates from audited M06 meshes and the saved A2L profile."""
from pathlib import Path
import json,trimesh
P=Path(__file__).parent
layout={};small=[];xx=20;yy=20;rh=0
for path in sorted((P/'stl_print_oriented').glob('*.stl')):
    m=trimesh.load_mesh(path);w,h,z=map(float,m.extents)
    if path.stem.startswith(('01_','06_')):
        name='M06_01_CHASSIS_A2L' if path.stem.startswith('01_') else 'M06_03_TAG_SHELL_A2L'
        x=(330-w)/2;y=(320-h)/2
        layout[name]=[{'part':path.stem,'min':[x,y,0],'max':[x+w,y+h,z]}]
    else:
        if xx+w>310:xx=20;yy+=rh+16;rh=0
        small.append({'part':path.stem,'min':[xx,yy,0],'max':[xx+w,yy+h,z]});xx+=w+16;rh=max(rh,h)
layout['M06_02_MOUNTS_A2L']=small
assert len(small)==9
for name,parts in layout.items():
    brim=5 if 'CHASSIS' in name else 3
    for p in parts:
        assert p['min'][0]>=brim and p['min'][1]>=brim and p['max'][0]<=330-brim and p['max'][1]<=320-brim
(P/'plate_layout.json').write_text(json.dumps(layout,indent=2));(P/'print_projects').mkdir(exist_ok=True)
source=(P.parent/'minimal_chassis_v2/bambu_projects.py').read_text().replace('OUT=Path(__file__).parent','OUT=Path('+repr(str(P))+')').replace('M02','M06').replace(' | OFFLINE REVIEW',' | M06 current geometry')
exec(compile(source,'a2l_packager','exec'))
print('Three plates ready for slicing. No device submission performed.')
