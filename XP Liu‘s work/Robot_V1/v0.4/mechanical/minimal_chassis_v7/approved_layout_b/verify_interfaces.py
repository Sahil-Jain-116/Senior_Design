"""Verify exported fit dimensions with mesh sections; no printer access."""
from pathlib import Path
import json,numpy as np,trimesh
from shapely.geometry import Polygon,LineString,box
P=Path(__file__).parent
def mesh(prefix):return trimesh.load_mesh(next((P/'stl_assembly').glob(prefix+'*.stl')))
def section(m,z):
    path=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1]);g=Polygon()
    for ring in path.discrete:
        q=Polygon(ring[:,:2])
        if q.area>1e-8:g=g.symmetric_difference(q)
    return g.buffer(0)
def free_span(g,ends,expected):
    result=LineString(ends).difference(g)
    segments=list(result.geoms) if hasattr(result,'geoms') else [result]
    lengths=sorted((r.length for r in segments),reverse=True)
    assert abs(lengths[0]-expected)<.025,(lengths,expected)
    return lengths[0]
bm=mesh('08_');assert abs(bm.bounds.mean(axis=0)[0]-127)<.02
mat=np.array([[0,1,0,70.3-108],[-1,0,0,264+127],[0,0,1,0],[0,0,0,1]]);bm.apply_transform(mat);bat=section(bm,8)
# Battery local datum is translated by(-56.7,119,3), plus sketch offset(127,145).
bcx=70.3;bcy=264
length=free_span(bat,[(bcx-44,bcy+15),(bcx+44,bcy+15)],83.8)
width=free_span(bat,[(bcx,bcy-23),(bcx,bcy+23)],43.5)
exit_width=free_span(bat,[(bcx+43,bcy-21),(bcx+43,bcy+21)],16)
base=mesh('01_');slots=[]
for x,y,w,z,gap,label in [(-32.8,-137,25.8,25,1.4,'ToF right'),(32.8,-137,25.8,25,1.4,'ToF left'),(0,-137,27.3,16,1,'Front ESP'),(0,151,27.3,10,1,'Rear ESP')]:
    g=section(base,z);xc=x+127;yc=y+145
    lateral=free_span(g,[(xc-15,yc+3),(xc+15,yc+3)],w)
    # Thickness slot runs under the edge capture lips, inside lateral walls.
    thickness=free_span(g,[(xc+w/2-.2,yc+.2),(xc+w/2-.2,yc+5.8)],gap)
    slots.append(dict(sensor=label,lateral_mm=lateral,thickness_gap_mm=thickness))
poses=json.loads((P/'exported_occurrence_poses.json').read_text())
uwb=[r for r in poses if r['name'].startswith('REF_UWB_')]
assert abs(max(r['native_world_bounds_mm'][1][2] for r in uwb)-80.5)<.001
native=json.loads((P/'reopened_native_checks.json').read_text())
assert not native['feature_errors'],native['feature_errors']
expected=[];unexpected=[];rf_review=[]
for hit in native['interferences']:
    if hit['a'].startswith('01_') and hit['b'].startswith(('REF_CAMERA_','REF_TOF_')) and hit['scope']=='printed part vs hardware/service/pin':expected.append(hit)
    elif hit['a']=='REF_CLEAR_ESP32_ANTENNA' and hit['b'].startswith('REF_BATTERY_'):rf_review.append(hit)
    else:unexpected.append(hit)
assert not unexpected,unexpected
for bb in native['pcb_substrate_bounds_mm']:
    assert abs((bb[0][0]+bb[1][0])/2-127)<.001
    assert abs(bb[0][2]-52)<.001
phone=[]
from shapely.geometry import Point
for label,cx in [('right',55),('left',199)]:
    m=mesh('04_PHONE_'+label)
    ss=m.section(plane_origin=[0,69.4,0],plane_normal=[0,1,0]);g=Polygon()
    for ring in ss.discrete:
        q=Polygon(ring[:,[0,2]])
        if q.area>1e-8:g=g.symmetric_difference(q)
    g=g.buffer(0)
    for z in [32,58]:
        height_slot=free_span(g,[(cx,z-1),(cx,z+4)],3)
        xy=section(m,z+1.5)
        rear_wall=LineString([(cx,66),(cx,70)]).intersection(xy).length
        assert abs(rear_wall-2.8)<.025,(label,z,rear_wall)
        assert xy.contains(Point(cx,67.5)), 'Backrest must remain solid behind groove'
        outer=(cx-14) if label=='right' else (cx+14)
        probe=outer+.6 if label=='right' else outer-.6
        assert not xy.contains(Point(probe,67.5)), 'Outer-side groove missing'
        assert section(m,z-.2).contains(Point(probe,67.5)), 'Lower retaining shoulder missing'
        assert section(m,z+3.2).contains(Point(probe,67.5)), 'Upper retaining shoulder missing'
        phone.append(dict(shoe=label,height_mm=height_slot,depth_mm=4-rear_wall,remaining_wall_mm=rear_wall,bottom_z_mm=z,through_hole=False))
    assert section(m,40).contains(Point(cx-9.5,69)), 'Old vertical rear band slit remains'
    assert section(m,20).contains(Point(cx-9.5,46.5)), 'Old vertical front band slit remains'
report=dict(battery_cavity_mm=[length,width],battery_cable_exit_mm=exit_width,sensor_slots=slots,phone_exterior_grooves=phone,pcb_and_battery_centerline_x_mm=127,uwb=uwb,feature_errors=0,expected_experimental_sensor_interferences=expected,rf_proximity_review=rf_review,unexpected_interferences=unexpected,pcb_substrate_bounds_mm=native['pcb_substrate_bounds_mm'],native_body_pairs=native['tested_body_pairs'])
(P/'interface_verification.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
