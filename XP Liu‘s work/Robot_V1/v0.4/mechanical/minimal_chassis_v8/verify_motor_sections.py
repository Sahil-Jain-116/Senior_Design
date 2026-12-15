"""Offline section checks of proposed clip profiles against vendor motor meshes."""
from pathlib import Path
import json,trimesh,numpy as np
from shapely.geometry import Polygon,box
P=Path(__file__).parent
OLD=P.parent/'minimal_chassis_v7/approved_layout_b/reference_stl'
rows=[]
for side in [-1,1]:
    cx=127+side*60;seat=7.3 if side>0 else 7.5;roof=seat+22.5
    mesh=trimesh.load_mesh(OLD/f'REF_FIT0450_OFFICIAL_{side}.stl')
    fixed=[(-12.5,3),(-9.5,3),(-9.5,roof+.2),(-8.5,roof+.2),(-8.5,roof+1.2),(-10.3,roof+3),(-12.5,roof+3)]
    spring=[(9.5,3),(12.5,3),(12.5,6),(11.3,8),(11.3,roof+3),(10.3,roof+3),(8.5,roof+1.2),(8.5,roof+.2),(9.5,roof+.2)]
    shapes=[Polygon([(cx-side*a,z) for a,z in pts]) for pts in [fixed,spring]]
    maximum=0
    for cy in [117,142]:
        for y in np.linspace(cy-2.99,cy+2.99,25):
            sec=mesh.section(plane_origin=[0,y,0],plane_normal=[0,1,0]);g=Polygon()
            for ring in sec.discrete:
                q=Polygon(ring[:,[0,2]])
                if q.is_valid and q.area>1e-8:g=g.symmetric_difference(q)
            for profile in shapes:maximum=max(maximum,profile.intersection(g).area)
    assert maximum<.002,(side,maximum)
    rows.append(dict(side=side,vendor_sections=50,max_overlap_area_mm2=maximum,passed=True))
(P/'motor_section_check.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows))
