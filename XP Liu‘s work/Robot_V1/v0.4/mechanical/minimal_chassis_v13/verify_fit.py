"""Assembly-space geometry and access audit; physical fittings remain provisional."""
from pathlib import Path
import json
import cadquery as cq
import trimesh
import numpy as np
from build_vehicle import ear_tie_reference, mirror, Z_SEAT, FRONT_BOARD_SHIFT, REAR_BOARD_OFFSET, motor_stop_blocks, motor_side_locators, motor_front_fit_pads, sensor_cradles, GEARBOX_REAR_Y, MOTOR_CAN_INBOARD_SHIFT, prism, box
from build_vehicle import UWB_BOARD_X, UWB_BOARD_Y, MOTOR_FRONT_TIE_Y

P=Path(__file__).resolve().parent
D=P
OLD=P.parent/"minimal_chassis_v8"
pose={r["name"]:np.array(r["native_world_bounds_mm"]) for r in json.loads((OLD/"exported_occurrence_poses.json").read_text())}
def mesh(s,linear=.025,angular=.1):
    vs,fs=s.tessellate(linear,angular)
    m=trimesh.Trimesh([v.toTuple() for v in vs],fs)
    m.update_faces(m.nondegenerate_faces() & m.unique_faces())
    m.remove_unreferenced_vertices()
    return m
def intersects(a,b):
    if np.min(np.minimum(a.bounds[1],b.bounds[1])-np.maximum(a.bounds[0],b.bounds[0]))<.0001:return 0.
    hit=trimesh.boolean.intersection([a,b],engine="manifold")
    return max(0,float(hit.volume)) if len(hit.faces) else 0.
def checkparts(part,other):
    return sum(intersects(part,s) for s in other)
names={"chassis":"01_M13_tub","lid":"02_M13_flat_lid"}
cad={n:cq.importers.importStep(str(D/(file+".step"))).val() for n,file in names.items()}
solids={n:mesh(s) for n,s in cad.items()}
cards=json.loads((P/"card_bounds.json").read_text())
refs={"M13_caster_saddle":[mesh(cq.importers.importStep(str(D/"03_M13_caster_saddle.step")).val())]}
refs["FIT0007_photo_reference"]=[mesh(cq.importers.importStep(str(D/"FIT0007_photo_reference.step")).val().translate((127,260,Z_SEAT)))]
tie=ear_tie_reference()
refs["ear_ties"]=[mesh(tie),mesh(mirror(tie))]
def fitted_motor_parts(parts,side):
    # Keep the gearbox and wheel shaft on their original datums. Register only
    # the part behind the gearbox against the two flush faces of the user's motor.
    divider=trimesh.creation.box([400,200,200])
    divider.apply_translation([127,GEARBOX_REAR_Y-100,15])
    # The nominal can penetrates the gearbox and protrudes 0.05 mm below the
    # flats even inside that joint. Bound the front half by the physical flat seat.
    seat=7.5 if side<0 else 7.3
    front_envelope=trimesh.creation.box([400,200,100])
    front_envelope.apply_translation([127,GEARBOX_REAR_Y-100,seat+50])
    adjusted=[]
    for part in parts:
        if part.bounds[1,1]<=GEARBOX_REAR_Y:
            adjusted.append(part)
            continue
        if part.bounds[0,1]<GEARBOX_REAR_Y:
            front=trimesh.boolean.intersection([part,front_envelope],engine="manifold")
            if len(front.faces):
                adjusted.append(front)
            part=trimesh.boolean.difference([part,divider],engine="manifold")
        else:
            part=part.copy()
        part.apply_translation([-side*MOTOR_CAN_INBOARD_SHIFT,0,.05])
        adjusted.append(part)
    return adjusted

for path in (OLD/"reference_stl").glob("*.stl"):
    n=path.stem
    if n.startswith("REF_TAG_"):continue
    m=trimesh.load_mesh(path)
    if n.startswith(("REF_TOF","REF_CAMERA_front")):m.apply_translation([0,FRONT_BOARD_SHIFT,0])
    if n.startswith("REF_UWB_"):
        if "_-1_" in n:
            m.apply_translation([UWB_BOARD_X-38,UWB_BOARD_Y-267,0])
        else:
            # Turn the right PCB around so both cable headers point inboard.
            m.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[0,0,1],[222.8,267,0]))
            m.apply_translation([254-UWB_BOARD_X-.8-222.8,UWB_BOARD_Y-267,0])
    if n.startswith("REF_CAMERA_rear"):m.apply_translation(REAR_BOARD_OFFSET)
    if n.startswith(("REF_FIT0450","REF_WHEEL")):m.apply_translation([-9 if "_-1" in n else 9,0,0])
    if n.startswith("REF_BATTERY"):
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,0,1],[127,108,0]))
        m.apply_translation([0,2,0])
    refs[n]=[s for s in m.split(only_watertight=False) if s.is_volume]
    if n.startswith("REF_FIT0450_OFFICIAL_"):
        refs[n]=fitted_motor_parts(refs[n],int(n.rsplit("_",1)[1]))
    assert refs[n],n
for n,b0 in pose.items():
    if not n.startswith("REF_CLEAR_"):continue
    b=b0.copy()
    if n.endswith("_headers") and ("front" in n or "TOF" in n):b+=np.array([0,FRONT_BOARD_SHIFT,0])
    if n=="REF_CLEAR_CAM_rear_headers":b+=REAR_BOARD_OFFSET
    if n.startswith("REF_CLEAR_MOTOR"):b+=np.array([-9 if "right" in n else 9,0,0])
    m=trimesh.creation.box(b[1]-b[0]);m.apply_translation(b.mean(axis=0));refs[n]=[m]
for face,(lo,hi) in cards.items():
    lo,hi=np.array(lo),np.array(hi)
    card=trimesh.creation.box(hi-lo);card.apply_translation((lo+hi)/2)
    refs["M12_tag_"+face]=[card]
# Inboard connector approach, an upward cable turn and the vertical PCB insertion sweep.
uwb_clearance={}
x,y=UWB_BOARD_X,UWB_BOARD_Y
for side,place in (("left",lambda s:s),("right",mirror)):
    obstacles=[solids["chassis"]]+[part for name,group in refs.items()
               if not name.startswith(("REF_UWB_","REF_CLEAR_")) for part in group]
    for label,gauge in (("plug",box(x+1.6,x+25.6,y-12,y+12,24,42)),
                        ("cable_turn",box(x+16,x+25.6,y-10,y+10,25,75)),
                        ("back_pins",box(x-4,x,y-8,y+8,32.73,35.27)),
                        ("board_entry",box(x,x+1.6,y-16,y+16,30,110))):
        q=mesh(place(gauge))
        overlap=checkparts(q,obstacles+([] if label=="board_entry" else [solids["lid"]]))
        assert overlap<.001,(side,label,overlap)
        uwb_clearance[side+"_"+label]=round(overlap,5)
out={};hits={}
for n,parts in refs.items():
    out[n]={key:round(checkparts(mesh_,parts),4) for key,mesh_ in solids.items()}
    if max(out[n].values())>.02:hits[n]=out[n]
lift={}
targets={"chassis":[solids["chassis"]],**{n:p for n,p in refs.items() if not n.startswith("REF_CLEAR")}}
for dz in [0,.2,.5,1,1.5,2,2.5,3,3.2,3.5,4,5,6,10,20,40,65,90,100]:
    m=solids["lid"].copy()
    m.apply_translation([0,0,dz])
    lift[dz]={name:round(v,5) for name,p in targets.items() if (v:=checkparts(m,p))>.015}
sweeps={}
for name,(lo,hi) in cards.items():
    lo,hi=np.array(lo),np.array(hi)+[0,0,100]
    m=trimesh.creation.box(hi-lo);m.apply_translation((hi+lo)/2)
    sweeps[name]={n:round(v,5) for n,p in targets.items() if n!="M12_tag_"+name and n!="lid" and (v:=checkparts(m,p))>.015}
old=json.loads((P.parent/"minimal_chassis_v12/vehicle/fit_check.json").read_text())["service_and_hardware"]
cradles=sensor_cradles()
# The M12 contact jaws intentionally overlap the simple rectangular PCB proxies.
# Isolate those original contacts from checks of the rest of the assembled tub.
without_cradle=[mesh(cad["chassis"].cut(c)) for c in cradles]
front_insert={}
for n,parts in refs.items():
    if n.startswith(("REF_TOF","REF_CLEAR_TOF")):
        lo,hi=parts[0].bounds.copy()
        hi[2]+=100
        swept=trimesh.creation.box(hi-lo)
        swept.apply_translation((lo+hi)/2)
        front_insert[n]=round(intersects(without_cradle[0 if lo[0]<127 else 2],swept),5)
assert max(front_insert.values())<.001,front_insert
camera_path={}
for face,inward,lens in (("front",1,[[117,37.4,25],[137,47.4,45]]),
                         ("rear",-1,[[117,299.75+REAR_BOARD_OFFSET[1],23.5],
                                     [137,309.75+REAR_BOARD_OFFSET[1],43.5]])):
    board=f"REF_CAMERA_{face}_outline"
    route=np.array([[0,14*inward,100],[0,14*inward,9],[0,0,9],[0,0,0]])
    components={"PCB":refs[board][0].bounds,"headers":refs[f"REF_CLEAR_CAM_{face}_headers"][0].bounds,
                "lens_envelope":np.array(lens)}
    path={}
    for label,(lo,hi) in components.items():
        volumes=[]
        for start,end in zip(route,route[1:]):
            a=lo+np.minimum(start,end)
            b=hi+np.maximum(start,end)
            segment=trimesh.creation.box(b-a)
            segment.apply_translation((a+b)/2)
            # Rear camera and harness go in before the mainboard.
            shell=without_cradle[1 if face=="front" else 3] if label!="lens_envelope" else solids["chassis"]
            volumes.append(intersects(shell,segment)+sum(checkparts(segment,items) for name,items in targets.items()
                               if name!="chassis"
                               if name!=board and not (face=="rear" and name.startswith("REF_PCB"))))
        path[label]=[round(v,5) for v in volumes]
    assert all(max(v)<.001 for v in path.values()),(face,path)
    camera_path[face]=dict(swept_overlap_mm3=path,offsets_mm=route.tolist(),lens_bounds_mm=lens)
rear_header=refs["REF_CLEAR_CAM_rear_headers"][0]
for name in ("M13_caster_saddle","REF_PCB_ACTUAL_v04_incomplete_population"):
    assert checkparts(rear_header,refs[name])<.001,name
motor_guard={}
for side in (-1,1):
    motor=refs[f"REF_FIT0450_OFFICIAL_{side}"]
    overlaps=[]
    for stop in motor_stop_blocks():
        b=stop.BoundingBox()
        if (b.xmin<127)!=(side<0):
            continue
        # Sweeping downward from each new top simulates lowering the motor into place.
        lo=np.array([b.xmin-.25,b.ymin-.25,-5])
        hi=np.array([b.xmax+.25,b.ymax+.25,b.zmax+.25])
        guard=trimesh.creation.box(hi-lo)
        guard.apply_translation((lo+hi)/2)
        overlaps.append(checkparts(guard,motor))
    motor_guard[side]=round(max(overlaps),6)
side_pad_entry={}
for side in (-1,1):
    motor=refs[f"REF_FIT0450_OFFICIAL_{side}"]
    interference=[]
    for pad in motor_side_locators():
        b=pad.BoundingBox()
        if (b.xmin<127)!=(side<0):
            continue
        lo=np.array([b.xmin,b.ymin,-5])
        hi=np.array([b.xmax,b.ymax,b.zmax])
        sweep=trimesh.creation.box(hi-lo)
        sweep.apply_translation((lo+hi)/2)
        interference.append(checkparts(sweep,motor))
    side_pad_entry[side]=round(max(interference),6)
assert max(side_pad_entry.values())<.001,side_pad_entry
assert max(motor_guard.values())<.001,motor_guard
# Wrap a 2.5 mm strap in the leading part of the 3 mm slots. Both legs
# descend vertically along the can flats. Only the wheel side has a shoulder.
from shapely.geometry import LineString
rear_tie_clearance={}
front_tie_clearance={}
rear_tie_shoulder_contact={}
for sign,x,seat in ((-1,58,7.5),(1,196,7.3)):
    motor=refs[f"REF_FIT0450_OFFICIAL_{sign}"]
    wheel=next(p for name,p in refs.items() if name.startswith(f"REF_WHEEL_{sign}_"))
    # A 2.5 x 0.8 mm strap around the middle of the gearbox, including its underside return.
    y=MOTOR_FRONT_TIE_Y
    wrap=box(x-10.15,x+10.15,y-1.25,y+1.25,.5,seat+23.35).cut(
        box(x-9.35,x+9.35,y-1.5,y+1.5,1.3,seat+22.55))
    front_overlap=checkparts(mesh(wrap),motor+wheel+[solids["chassis"]]+refs["REF_PCB_ACTUAL_v04_incomplete_population"])
    assert front_overlap<.001,(sign,front_overlap)
    front_tie_clearance[sign]=round(front_overlap,6)
    radius=11.30+.40+.025
    start=np.arccos(9.055/radius)
    can_x=x-sign*MOTOR_CAN_INBOARD_SHIFT
    crown=[(radius*np.cos(t),11.30+radius*np.sin(t)) for t in np.linspace(start,np.pi-start,65)]
    leg=[(9.055,-7)]
    route=leg+crown+[(-dx,dz) for dx,dz in reversed(leg)]
    band=LineString(route).buffer(.40,cap_style=2)
    wire=[(can_x+sign*dx,GEARBOX_REAR_Y,seat+dz) for dx,dz in list(band.exterior.coords)[:-1]]
    gauge=mesh(prism(wire,(0,2.5,0)))
    overlap=checkparts(gauge,motor+wheel+[solids["chassis"]]+refs["REF_PCB_ACTUAL_v04_incomplete_population"])
    assert overlap<.001,(sign,overlap)
    rear_tie_clearance[sign]=round(overlap,6)
    # Advancing the tie 0.05 mm must catch the wheel-side shoulder only.
    forward=gauge.copy()
    forward.apply_translation([0,-.05,0])
    contact={}
    for label,direction in (("wheel",sign),("inboard",-sign)):
        cx=can_x+direction*9.055
        witness=mesh(box(cx-.25,cx+.25,GEARBOX_REAR_Y-.05,GEARBOX_REAR_Y,seat+10,seat+14))
        assert intersects(witness,forward)>.095
        contact[label]=round(checkparts(witness,motor),6)
    assert contact["wheel"]>.095 and contact["inboard"]<.001,contact
    rear_tie_shoulder_contact[sign]=contact
# The fit trial deliberately overlaps the nominal motor only at the rigid
# front stop face. Keep the full measured overlap in the hardware report.
trial_overlap={}
for side in (-1,1):
    name=f"REF_FIT0450_OFFICIAL_{side}"
    trial_overlap[name]=sum(checkparts(mesh(pad),refs[name]) for pad in motor_front_fit_pads())
    assert trial_overlap[name]>0
# Bound mesh discretisation at the tangent, then check the measured pose
# again on a fine tessellation of the complete local saddle.
rear_contact={}
for side,x in ((-1,58),(1,196)):
    name=f"REF_FIT0450_OFFICIAL_{side}"
    region=cad["chassis"].intersect(box(x-15,x+15,149.5,157.45,0,13))
    rear_contact[name]=checkparts(mesh(region),refs[name])
    assert checkparts(mesh(region.copy(mesh=False),.00005,.008),refs[name])<.001
increased={n:r for n,r in hits.items() if r["lid"]>.02 or r["chassis"]-trial_overlap.get(n,0)-rear_contact.get(n,0)-old.get(n,{}).get("chassis",0)>.02}
report=dict(integrated_uwb_access_overlap_mm3=uwb_clearance,units="mm and mm3",service_and_hardware=out,increased_over_M12=increased,
 lid_release_samples_mm=lift,tag_continuous_100mm_extraction=sweeps,
 base_to_lid_brep_overlap_mm3=round(cad["chassis"].intersect(cad["lid"]).Volume(),5),
 front_board_and_header_insertion_mm3=front_insert,
 camera_installation=camera_path,
 motor_stop_025mm_expanded_top_entry_overlap_mm3=motor_guard,
 motor_side_pad_top_entry_mm3=side_pad_entry,
 front_motor_tie_route_overlap_mm3=front_tie_clearance,rear_motor_tie_route_overlap_mm3=rear_tie_clearance,
 rear_tie_forward_005mm_shoulder_witness_mm3=rear_tie_shoulder_contact,
 motor_front_trial_nominal_interference_mm3=trial_overlap,
 rear_stop_mesh_tangency_overlap_mm3=rear_contact,
 fitted_can_inboard_shift_mm=MOTOR_CAN_INBOARD_SHIFT,
 limits="Nominal CAD assembly, PCB outlines, header envelopes and provisional camera lens envelopes. Rear camera installed before the mainboard. Snap forces and printed fit have not been measured.")
(D/"fit_check.json").write_text(json.dumps(report,indent=2))
print("new hits",increased,"lift",lift,"card sweep",sweeps,"base/lid",report["base_to_lid_brep_overlap_mm3"])
assert not increased and not any(lift.values()) and not any(sweeps.values()) and report["base_to_lid_brep_overlap_mm3"]<.01

