"""Check the joined hook root at 0.2 mm layers, allowing 45-degree growth."""
from pathlib import Path
import json,numpy as np,trimesh
from shapely.geometry import Polygon,box
P=Path(__file__).parent;m=trimesh.load_mesh(next((P/'stl_assembly').glob('01_*.stl')))
def section(z):
    s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1]);g=Polygon()
    for ring in s.discrete:g=g.symmetric_difference(Polygon(ring[:,:2]))
    return g.buffer(0)
rows=[]
for z in np.arange(44.1,50,.2):
    now=section(z);below=section(z-.2)
    for side in [-1,1]:
        xx=(54,63) if side<0 else (191,200)
        for name,yy in [('front',(156,169)),('rear',(269,282))]:
            region=box(xx[0],yy[0],xx[1],yy[1])
            err=now.intersection(region).difference(below.buffer(.205)).area
            assert err<.005,(side,name,z,err)
            rows.append(dict(side=side,position=name,z_mm=round(float(z),2),area_outside_45deg_support_mm2=err))
report=dict(scope='Hook root only, Z43.9..49.9; not a full print/slicer certification',layer_height_mm=.2,checks=len(rows),maximum_excess_area_mm2=max(r['area_outside_45deg_support_mm2'] for r in rows),rows=rows)
(P/'hook_root_layer_verification.json').write_text(json.dumps(report,indent=2))
print('Hook roots:',len(rows),'layer/position checks passed at0.2 mm with45-degree growth limit')
