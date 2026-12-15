"""Extract small motor fit coupons and verify the completed M08 interfaces."""
from pathlib import Path
import trimesh,numpy as np,json,zipfile
from shapely.geometry import Polygon,Point,LineString
P=Path(__file__).parent
mesh=trimesh.load_mesh(next((P/'stl_assembly').glob('01_*.stl')))
trial=P/'fit_trials';trial.mkdir(exist_ok=True)
rows=[]
for side,cx in [('right',67),('left',187)]:
    m=mesh.copy()
    for origin,normal in [([cx-15,0,0],[1,0,0]),([cx+15,0,0],[-1,0,0]),([0,108,0],[0,1,0]),([0,155,0],[0,-1,0])]:
        m=m.slice_plane(origin,normal,cap=True,engine='earcut')
    m.merge_vertices();m.remove_unreferenced_vertices()
    assert m.is_watertight and len(m.split())==1,(side,m.is_watertight,len(m.split()))
    m.apply_translation(-m.bounds[0]);m.export(trial/f'M08_MOTOR_{side}_fit_coupon.stl')
    rows.append({'part':side,'dimensions_mm':m.extents.tolist(),'watertight':True})

def sec(z):
    s=mesh.section(plane_origin=[0,0,z],plane_normal=[0,0,1]);g=Polygon()
    for ring in s.discrete:
        q=Polygon(ring[:,:2])
        if q.area>1e-8:g=g.symmetric_difference(q)
    return g.buffer(0)
floor=sec(1);above=sec(5)
for x in [55,199]:
    assert floor.contains(Point(x,69)),(x,'old phone slot not filled')
    assert not above.contains(Point(x,48)),(x,'old phone rail remains')
caster=trimesh.load_mesh(P/'stl_assembly/03_CASTER_20mm_low_saddle.stl')
path=caster.section(plane_origin=[0,260,0],plane_normal=[0,1,0]);g=Polygon()
for ring in path.discrete:
    q=Polygon(ring[:,[0,2]])
    if q.area>1e-8:g=g.symmetric_difference(q)
vertical=g.intersection(LineString([(127,0),(127,20)]))
assert abs(vertical.bounds[1]-6.15)<.01,vertical.bounds
assert abs(vertical.bounds[3]-9.15)<.01,vertical.bounds
report={'motor_coupons':rows,'phone_rails_removed':True,'phone_slots_filled':True,
        'caster_bearing_z_mm':vertical.bounds[1],'caster_measured_total_height_mm':20,
        'nominal_caster_contact_z_mm':vertical.bounds[1]-20}
(P/'interface_verification.json').write_text(json.dumps(report,indent=2))
with zipfile.ZipFile(P/'M08_STL_AND_FIT_TRIALS.zip','w',zipfile.ZIP_DEFLATED) as z:
    for folder in ['stl_print_oriented','fit_trials']:
        for p in (P/folder).glob('*.stl'):z.write(p,p.relative_to(P))
print(json.dumps(report,indent=2))
