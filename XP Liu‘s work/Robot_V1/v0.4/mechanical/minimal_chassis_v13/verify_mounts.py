"""Check the bottom-bearing joint, locator travel, tie routes and the gravity lid."""
import json
from build_vehicle import (P, M11, M12, X_PINS, cylinder, box, tag_locations, mirror,
                          FLANGE, Z_SEAT, POWER_BAYS, M12_CRADLES, CORNER_WIDTH, SEAT, RIM, card_bounds,
                          REAR_BOARD_OFFSET,tub_wall,deck_ribs)
from math import tan,radians
import cadquery as cq
from build_vehicle import PIN_DIAMETER, flange_locators, PIN_TIP_Z, TIE_STOP_X, PIN_OFFSET, TIE_X, TIE_WIDTH, ear_tie_reference, ear_tie_loop, PILOT_TOP
from fit0007_reference import flange_outline,RIM_RADIUS,HALF_PITCH
from build_vehicle import POCKET_CLEARANCE, panel, tag_frames, MOTOR_REAR_TIE_Y, REAR_TIE_LEG_OFFSET
from build_vehicle import MOTOR_FRONT_TIE_Y, FRONT_TIE_LEG_OFFSET
from build_vehicle import UWB_BOARD_X, UWB_BOARD_Y, uwb_cradle
from build_vehicle import lid_guides

def read(path):
    return cq.importers.importStep(str(path)).val()

def vol(a,b):
    return sum(s.Volume() for s in a.intersect(b).Solids())

tub=read(P/"01_M13_tub.step")
lid=read(P/"02_M13_flat_lid.step")
saddle=read(P/"03_M13_caster_saddle.step")
old=read(M11/"01_M11_chassis.step")
deck=tub.intersect(box(80,174,232,288,-10,15))
result={}
guide_pockets=lid_guides(pockets=True)
for recess in guide_pockets:
    assert vol(tub,recess)<1e-5
    b=recess.BoundingBox()
    bottom=box(b.center.x-.2,b.center.x+.2,b.center.y-.2,b.center.y+.2,b.zmin-.5,b.zmin)
    assert abs(vol(tub,bottom)-bottom.Volume())<1e-5
for peg in lid_guides():
    assert abs(vol(lid,peg)-peg.Volume())<1e-5
for dx,dy in ((.22,0),(-.22,0),(0,.2),(0,-.2)):
    assert vol(lid.translate((dx,dy,0)),tub)>.001
for place in (lambda s:s,mirror):
    cradle=place(uwb_cradle())
    assert abs(vol(tub,cradle)-cradle.Volume())<1e-5
    old_socket=place(box(25,45,257,273,3.001,20))
    assert vol(tub,old_socket.cut(cradle))<1e-5
    for dy in (-14,14):
        seat=place(box(UWB_BOARD_X,UWB_BOARD_X+1.6,UWB_BOARD_Y+dy-.5,UWB_BOARD_Y+dy+.5,29.8,30))
        assert abs(vol(tub,seat)-seat.Volume())<1e-5
# Probe material from the actual exterior plane on all four edges, then probe
# beyond the same plane. The lip may hold a card, but may not protrude or sit back.
for fixed,span in [(tub,(-42.85,-42.35,12,85)),(tub,(42.35,42.85,12,85)),
                   (tub,(-41,41,4,4.9)),(lid,(-38,38,89.2,90.2))]:
    u,U,z,Z=span
    for probe in tag_locations(box(u,U,-.10,0,z,Z)):
        assert abs(vol(fixed,probe)-probe.Volume())<1e-5
    for probe in tag_locations(box(u,U,0,.10,z,Z)):
        assert vol(fixed,probe)<1e-5
for empty in tag_locations(box(-38,38,-10,0,9,88)):
    assert vol(tub,empty)+vol(lid,empty)<1e-5
corner=box(9.55,9.55+CORNER_WIDTH,306.45-CORNER_WIDTH,306.45,9,SEAT)
slots=tag_locations(box(-43.875,43.875,-4.7,-1.20,3.15,100))
for blank in (corner,mirror(corner)):
    expected=blank.cut(*slots,*guide_pockets)
    assert abs(vol(tub,blank)-expected.Volume())<1e-4
    assert abs(vol(tub,expected)-expected.Volume())<1e-4
# Detect any arms of the previous corner that protrude beyond the smaller square.
removed=box(9.55,22.55,293.45,306.45,9,SEAT).cut(corner)
assert vol(tub,removed)+vol(tub,mirror(removed))<1e-4
cards=card_bounds()
rear_bite=corner.BoundingBox().xmax-cards['rear_right'][0][0]
side_bite=cards['right'][1][1]-corner.BoundingBox().ymin
assert min(rear_bite,side_bite)>1.7
for x,X in [(74,109),(145,180),(62.8,65.2),(70.8,73.2),(178.8,181.2),(186.8,189.2)]:
    y,Y=(56,73) if X-x>30 else (71.5,76.5)
    patch=box(x,X,y,Y,0,3)
    assert abs(vol(tub,patch)-patch.Volume())<1e-5
for x in (104,150):
    assert vol(tub,box(x-1.45,x+1.45,82.5,137.5,.05,1.45))<1e-5
for y in (200,220):
    for x,X in ((84.5,88.9),(93.2,101.4),(152.6,160.8),(164.9,171.5)):
        fill=box(x,X,y-2.2,y+2.2,0,3)
        assert abs(vol(tub,fill)-fill.Volume())<1e-5
    for x,X in ((88.9,93.2),(160.8,164.9)):
        assert vol(tub,box(x,X,y-2.2,y+2.2,0,2.99))<1e-5
for x,y in ((84,157),(92,157),(160,161),(168,161),(73,225),(81,225),(173,225),(181,225)):
    fill=box(x-1.2,x+1.2,y-2.5,y+2.5,0,3)
    assert abs(vol(tub,fill)-fill.Volume())<1e-5
for x,X,y,Y in POWER_BAYS:
    assert vol(tub,box(x,X,y,Y,0,4.46))<1e-5
donor=read(M12/"vehicle/01_M12_chassis.step")
wall=tub_wall()
for corner in (box(53.1,62,42.15,45.46,3,9.25),box(192,200.9,42.15,45.46,3,9.25)):
    assert vol(tub,corner.cut(wall))<1e-5
# Check the entire former 0.20 mm rim band, excluding the actual lid supports
# and Tag hardware. No material should project into this band above Z91.5.
rim_band=panel(-.15,91.5,RIM).cut(panel(-.35,91.4,RIM+.1))
front_seats=[box(x,x+15,41,48,88,SEAT) for x in (58,181)]
side_region=box(10.9,16.81,140.5,155.5,88.85,SEAT)
assert vol(tub,rim_band.cut(tag_frames(),*front_seats,side_region,mirror(side_region)))<1e-5
for flip in (lambda body:body,mirror):
    seat=flip(box(11.80,16.79,140.5,155.5,SEAT-.01,SEAT).cut(*guide_pockets))
    assert abs(vol(tub,seat)-seat.Volume())<1e-5
    assert abs(vol(lid,seat.translate((0,0,.01)))-seat.Volume())<1e-5
    above=flip(box(11.15,16.81,140.5,155.5,SEAT+.01,RIM))
    assert vol(tub,above)<1e-5
result.update(side_lid_support_count=2,side_lid_seat_probe_mm2_each=round(seat.Volume()/.01,2),
              lid_guide_pins=6,lid_guide_diameter_mm=2.8,lid_guide_depth_mm=3.2)
assert not any(f.BoundingBox().zlen<1e-6 and abs(f.Center().z-91.5)<1e-5 for f in tub.Faces())
# Measure the blank lid edge against a bare straight section of the sidewall.
gauge=box(8,20,151,153,SEAT+.2,SEAT+1.2)
lid_gap=tub.intersect(gauge).distance(lid.intersect(gauge))
assert abs(lid_gap-.65)<1e-5
# No ledge above the seat or beside either ramp on the front inner wall.
for x in (55,74,177,198):
    assert vol(tub,box(x,x+1,42.15,42.36,89,RIM-.01))<1e-6
for x in (58,181):
    assert vol(tub,box(x,x+15,42.15,42.35,SEAT+.01,RIM-.01))<1e-6
    assert vol(tub,box(x,x+15,42.17,42.35,82.65,82.66))<1e-6
    seat=box(x,x+15,42.9,47.7,SEAT-.1,SEAT).cut(*guide_pockets)
    assert abs(vol(tub,seat)-seat.Volume())<1e-5
    assert abs(vol(lid,seat.translate((0,0,.1)))-seat.Volume())<1e-5
for i,bounds in enumerate(M12_CRADLES):
    rear=i==3
    offset=REAR_BOARD_OFFSET if rear else (0,.15,0)
    crop=box(*bounds)
    source=donor.intersect(crop)
    actual=tub.intersect(crop.translate(offset)).translate(tuple(-v for v in offset))
    assert len(actual.Solids())==1 and source.cut(actual).Volume()+actual.cut(source).Volume()<1e-5
    assert abs(actual.translate(offset).distance(wall)-3)<1e-5
    x=(bounds[0]+bounds[1])/2
    out,facing=(1,299.75+REAR_BOARD_OFFSET[1]) if rear else (-1,47.4)
    z,w,h,hf,vf,distance=(35,12,22,40,32,20) if x==127 else (29,10,12,30,25,12)
    if out>0:
        z,w,h=33.5,9,19
    sections=[]
    for d in (0,distance):
        u,v=w/2+d*tan(radians(hf)),h/2+d*tan(radians(vf))
        pts=[cq.Vector(x+i*u,facing+out*d,z+j*v) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        sections.append(cq.Wire.makePolygon(pts,close=True))
    assert vol(tub,cq.Solid.makeLoft(sections,True))<1e-5
for y in (165,273):
    for flip in (lambda a:a,mirror):
        throat=flip(box(57,58.5,y-1,y+1,52,54.2))
        assert vol(tub,throat)<1e-5
        # Tip the 1.51 mm reference board edge under the tooth about its lower edge.
        edge=box(57,62,y-1,y+1,52,53.51)
        for angle in (0,-5,-10):
            assert vol(tub,flip(edge.rotate((57,y,52),(57,y+1,52),angle)))<1e-5
        for z,Z in [(51.5,52),(54.2,54.8)]:
            retained=flip(box(57,58.5,y-1,y+1,z,Z))
            assert abs(vol(tub,retained)-retained.Volume())<1e-5
        region=flip(box(52,67,y-12,y+12,49,58))
        new_head=tub.intersect(region).clean()
        old_head=old.intersect(region).clean()
        assert len(new_head.Solids())==1 and len(new_head.Faces())<len(old_head.Faces())
        result["clip_head_faces_old_new"]=[len(old_head.Faces()),len(new_head.Faces())]
flat=box(91,163,94,126,3.01,4.45)
assert vol(tub,flat)<1e-5
assert abs(vol(tub,deck_ribs())-deck_ribs().Volume())<1e-4
for x in (51.5,200.1):
    assert vol(lid,box(x,x+2.4,64,284,92.2,94.5))<1e-5
result.update(sensor_cradles="M12 translated solids",sensor_to_shell_clearance_mm=[3]*4,
              front_camera_guide_mm=8,rear_camera_guide_mm=8,tof_guide_mm=12,
              longitudinal_ribs=2,transverse_ribs=1,
              pcb_clip_throat_mm=2.2,pcb_clip_overlap_mm=1.5)
for x,seat in ((58,7.5),(196,7.3)):
    outward=-1 if x<127 else 1
    can_x=x-outward*.67
    for dx in (-7.3,7.3):
        gauge=box(x+dx-.01,x+dx+.01,111,151,seat+1.5,seat+1.52)
        stops=sorted((q.BoundingBox() for q in tub.intersect(gauge).Solids()),key=lambda b:b.ymin)
        assert len(stops)==2 and abs(stops[1].ymin-stops[0].ymax-36.75)<1e-5
    assert vol(tub,box(x-9,x+9,110.65,110.75,seat+.01,seat+12))<1e-5
    for y in (120,125,129.9,133,139,142,144.7):
        section=tub.intersect(box(x-13,x+13,y,y+.02,seat+2,seat+2.02))
        faces=sorted((q.BoundingBox() for q in section.Solids()),key=lambda b:b.xmin)
        assert len(faces)==2 and abs(faces[1].xmin-faces[0].xmax-18.70)<1e-5
        assert abs((faces[1].xmin-x if x<127 else x-faces[0].xmax)-9.30)<1e-5
    for dx in (-1,1):
        inboard=(x<127 and dx==1) or (x>127 and dx==-1)
        face=9.30 if inboard else 9.40
        a,b=sorted((x+dx*face,x+dx*12.5))
        start=119.6 if inboard else 127.5
        for lo,hi in ((start,MOTOR_FRONT_TIE_Y-1.5),(MOTOR_FRONT_TIE_Y+1.5,144.8)):
            land=box(a,b,lo,hi,seat+.01,seat+7.5)
            assert abs(vol(tub,land)-land.Volume())<1e-5
        if not inboard:
            assert vol(tub,box(a,b,119.6,127.5,seat+3,seat+10))<1e-5
            sill=box(a,b,119.6,127.5,seat,seat+3)
            assert abs(vol(tub,sill)-sill.Volume())<1e-5
    assert vol(tub,box(x-12.5,x+12.5,145,149.5,seat,seat+9))<1e-5
    # Check exported sections across the can, including the curved central surface.
    for offset in (-10,-8,-4,0,4,8,10):
        gauge=box(can_x+offset-.0001,can_x+offset+.0001,154,156,3,seat+12.1)
        actual=tub.intersect(gauge).BoundingBox().zmax
        expected=min(seat+4.5,seat+11.360752688-(11.360752688**2-offset**2)**.5)
        assert abs(actual-expected)<.001
    for y in (145,149.65,150,153.65,157):
        centerline=tub.intersect(box(can_x-.001,can_x+.001,y,y+.01,2.9,seat+5))
        assert abs(centerline.BoundingBox().zmax-seat)<1e-5
    # Full thickness below the slot and on both sides of it up to the top.
    for lo,hi,bottom,top in ((-9,9,0,8),(-9,-2,8,12),(2,9,8,12)):
        land=box(x+lo,x+hi,110.75,113.10,seat+bottom,seat+top)
        assert abs(vol(tub,land)-land.Volume())<1e-5
    assert vol(tub,box(x-9,x+9,113.10,113.3,seat,seat+12))<1e-5
    assert vol(tub,box(x-2,x+2,110.75,113.10,seat+8,seat+12.1))<1e-5
    assert vol(tub,box(x-9,x+9,110.75,113.10,seat+12,seat+12.1))<1e-5
    restored=box(x-12.5,x+12.5,139.8,144.2,0,seat)
    assert abs(vol(tub,restored)-restored.Volume())<1e-5
    old_front=box(x-12.5,x+12.5,115.5,118.5,0,seat)
    assert abs(vol(tub,old_front)-old_front.Volume())<1e-5
    for y,datum,leg in ((MOTOR_FRONT_TIE_Y,x,FRONT_TIE_LEG_OFFSET),(MOTOR_REAR_TIE_Y,can_x,REAR_TIE_LEG_OFFSET)):
        assert vol(tub,box(datum-leg,datum+leg,y-1.5,y+1.5,0,2))<1e-5
        bridge=box(x-5,x+5,y-1.5,y+1.5,2,2.2)
        assert abs(vol(tub,bridge)-bridge.Volume())<1e-5
        for sign in (-1,1):
            center=datum+sign*leg
            assert vol(tub,box(center-1,center+1,y-1.5,y+1.5,0,seat+12))<1e-5
            for a,b in ((center-1.2,center-1),(center+1,center+1.2)):
                side=box(a,b,y-1.49,y+1.49,2 if y==MOTOR_REAR_TIE_Y else 3.5,seat-.1)
                assert abs(vol(tub,side)-side.Volume())<1e-5
            for front,back in ((y-1.65,y-1.5),(y+1.5,y+1.65)):
                stop=box(center-.4,center+.4,front,back,.1,2.9)
                assert abs(vol(tub,stop)-stop.Volume())<1e-5
result.update(front_stop_height_above_seat_mm=12.0,front_wall_thickness_mm=2.35,middle_side_stop_length_mm=25.2,
              wheel_side_step_mm=1.34,rear_tie_leg_angle_from_vertical_deg=0,
              motor_tie_centers_y_mm=[MOTOR_FRONT_TIE_Y,MOTOR_REAR_TIE_Y],motor_tie_slot_mm=[3.0,2.0],motor_tie_return_depth_mm=2.0,
              front_boss_slot_width_mm=4.0,wheel_wall_slot_length_mm=7.9,wheel_wall_slot_depth_mm=4.5,
              rear_stop_height_above_seat_mm=4.5,rear_motor_can_radius_cut_mm=11.360753,cradle_to_gearbox_floor_step_mm=0,
              motor_shoulder_length_mm=36.75,motor_datum_width_mm=18.70,tag_frame_setback_mm=0,tag_face_setback_mm=1.35,
              verified_clear_center_mm=[76,79],front_openings_filled=6,
              rear_corner_square_mm=CORNER_WIDTH, rear_corner_slot_width_mm=3.5,
              rear_card_bite_mm=round(rear_bite,2), side_card_bite_mm=round(side_bite,2))
for x in (94,160):
    patch=box(x-11.5,x+11.5,141.5,161,0,3)
    assert abs(vol(tub,patch)-patch.Volume())<.0001
    result[f"strut_{x}_filled_mm3"]=round(patch.Volume()-vol(old,patch),2)
    assert result[f"strut_{x}_filled_mm3"]>60
for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
    assert vol(lid.translate((dx,dy,0)),tub)>5
assert vol(lid.translate((0,0,-.3)),tub)>4
assert vol(saddle,deck)<1e-5
for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
    assert vol(saddle.translate((dx,dy,0)),deck)>.1
for z in (-20,-10,-6,-3.5,-2,-1,-.25,0):
    assert vol(saddle.translate((0,0,z)),deck)<1e-5
for x in (87,165):
    pad=box(x,x+2,245.5,274.5,-.1,0)
    assert abs(vol(saddle,pad)-pad.Volume())<1e-5
    assert abs(vol(deck,pad.translate((0,0,.1)))-pad.Volume())<1e-5
# Each witness crosses the full width/length between adjacent witnesses at Z0.
# The outer strips on the two sides run clear of both tie slots and locating holes.
for x,X,y,Y in ((87.5,166.5,235.5,236.9),(87.5,166.5,283.1,284.5),
                (87.5,88.9,235.5,284.5),(165.1,166.5,235.5,284.5),
                (101,153,234.6,239.6),(101,153,280.4,285.4)):
    witness=box(x,X,y,Y,-.10,0)
    assert abs(vol(saddle,witness)-witness.Volume())<1e-5
    assert abs(vol(deck,witness.translate((0,0,.10)))-witness.Volume())<1e-5
def seating_faces(part,normal):
    return [f for f in part.Faces() if f.BoundingBox().zlen<1e-5 and
            abs(f.Center().z)<1e-5 and normal*f.normalAt().z>.99]
contact=sum(a.intersect(b).Area() for a in seating_faces(saddle,1) for b in seating_faces(deck,-1))
assert contact>1200
result.update(caster_flange_contact_mm2=round(contact,2),caster_bearing_edges=4,
              caster_pilot_clearance_xy_per_side_mm=[.65,.25],caster_pocket_width_mm=2*(RIM_RADIUS+POCKET_CLEARANCE))
for x in (91.8,162.2):
    # A 3.6 x 1.3 strap passes through both parts, with its head on the inside.
    for y in (251,269):
        strap=box(x-1.8,x+1.8,y-.65,y+.65,-4.4,4.4)
        assert vol(deck,strap)+vol(saddle,strap)<1e-5
    for z in (-4.3,3):
        strap=box(x-1.8,x+1.8,250.35,269.65,z,z+1.3)
        assert vol(deck,strap)+vol(saddle,strap)<1e-5
    head=box(x-3.75,x+3.75,249,256,3,8.5)
    assert vol(deck,head)+vol(saddle,head)<1e-5
ball=read(P/"FIT0007_photo_reference.step").translate((127,260,Z_SEAT))
pins=flange_locators()
nominal_overlap=sum(vol(ball,pin) for pin in pins)
assert nominal_overlap>0 and abs(vol(ball,saddle)-nominal_overlap)+vol(ball,deck)<1e-5
result["nominal_caster_ear_pin_interference_mm3"]=round(nominal_overlap,4)
# Sweep the entire photographed flange from below. The cup and ball lie inside
# its projected outline. The real holes remain empty throughout the approach.
sweep=flange_outline(.30).extrude(30).val()
sweep=sweep.translate((127,260,Z_SEAT-30))
for half_pitch in (HALF_PITCH,PIN_OFFSET):
    holes=[cylinder(2,-25,7,x,260) for x in (127-half_pitch,127+half_pitch)]
    approach=sweep.cut(*holes)
    expected=sum(vol(approach,pin) for pin in pins)
    assert abs(vol(approach,saddle)-expected)+vol(approach,deck)<1e-5
    if half_pitch==PIN_OFFSET:
        assert expected<1e-5
    else:
        assert expected>0
# Intersect the exported saddle along the hole axis to measure the two end walls.
walls=saddle.intersect(box(101,153,259.999,260.001,3.8,3.9)).Solids()
outer=sorted((s.BoundingBox() for s in walls),key=lambda b:b.xmin)
left,right=outer[0].xmax,outer[-1].xmin
assert abs(left-(127-25.18))<.001 and abs(right-(127+25.18))<.001
result["caster_pocket_length_along_ears_mm"]=round(right-left,2)
cup=ball.intersect(box(95,159,234,286,-20,Z_SEAT-FLANGE-.0001))
tie=ear_tie_reference()
cup_gap=tie.distance(cup)
assert cup_gap>.55
for x in X_PINS:
    section=saddle.intersect(box(x-2.1,x+2.1,257.9,262.1,Z_SEAT-.5,Z_SEAT-.4)).BoundingBox()
    assert abs(section.xlen-PIN_DIAMETER)+abs(section.ylen-PIN_DIAMETER)<1e-5
    assert abs(section.center.x-x)+abs(section.center.y-260)<1e-5
    tip=saddle.intersect(cylinder(1.9,0,Z_SEAT+.01,x,260))
    assert abs(tip.BoundingBox().zmin-PIN_TIP_Z)<1e-5
for sign,flip in ((1,lambda a:a),(-1,mirror)):
    band=flip(tie)
    assert vol(band,saddle)+vol(band,deck)+vol(band,ball)<1e-5
    # The pin, rather than a sidewall of the tie passage, arrests outward slip.
    lower=flip(ear_tie_loop(TIE_WIDTH).intersect(box(140,151,259,261,4.14,5.14)))
    assert vol(lower.translate((sign*.50,0,0)),saddle)>.1
    assert vol(band,ball.translate((0,0,-.4)))>.4
    for y in (249.90,270.10):
        thread=flip(box(127+TIE_X-1.25,127+TIE_X+1.25,y-.5,y+.5,-3.02,15))
        assert vol(thread,saddle)+vol(thread,ball)+vol(thread,deck)<1e-5
result.update(nominal_hardware_pitch_mm=40,locator_pitch_mm=round(2*PIN_OFFSET,2),
              ear_cable_ties=2,ear_tie_section_mm=[TIE_WIDTH,1.0],locator_diameter_mm=PIN_DIAMETER,
              outer_ear_hooks=0,plain_locating_posts=2,locking_part_count=0,
              outward_travel_before_pin_contact_mm=round(TIE_STOP_X-TIE_X-TIE_WIDTH/2,2),
              locator_projection_below_ear_mm=round(Z_SEAT-FLANGE-PIN_TIP_Z,2),
              centered_tie_to_cup_gap_mm=round(cup_gap,2),
              tested_hole_pitches_mm=[2*PIN_OFFSET,2*HALF_PITCH])
result.update(lid_clearance_per_side_mm=round(lid_gap,2), lid_seated_depth_mm=3,
              wheel_seat_z_mm=Z_SEAT, tie_test_section_mm=[3.6,1.3],
              tie_head_envelope_mm=[7.5,7,5.5], stop_checks="passed",
              strut_floor_thickness_mm=3)
(P/"mount_checks.json").write_text(json.dumps(result,indent=2))
print(result)
