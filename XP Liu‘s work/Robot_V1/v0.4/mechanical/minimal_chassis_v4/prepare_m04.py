"""Prepare a clean M04 recipe with explicit retention and straight PCB supports."""
from pathlib import Path
import shutil,json
OUT=Path(__file__).parent;PREV=OUT.parent/'minimal_chassis_v3'
for folder in ['stl_review_only','stl_print_oriented','reference_stl']:(OUT/folder).mkdir(exist_ok=True)
for name in ['PCB_v04_actual_populated.step','pcb_actual_interfaces.json','PCB_actual_local_reference.stl','FIT0450_local_reference.stl','motor_poses.json']:
    shutil.copy2(PREV/name,OUT/name)
def common(s):
    return s.replace('minimal_chassis_v3','minimal_chassis_v4').replace('M03','M04').replace('front_PCB_rear_power','straight_posts_secure_mounts').replace('front PCB above motors - rear power','straight posts - secure mounts')
s=common((PREV/'fusion_build_complete.py').read_text())
a=s.index('        # Front columns stand');b=s.index('        for label,x,y,w,h',a)
s=s[:a]+'''        # Straight through-bored columns: ties pass through PCB mounting holes.
        for x in [-66,66]:
            for y in [-47,65]:
                rect(base,'Straight PCB corner column',x-4,y-4,8,8,'floor_t','pcb_bottom-floor_t')
                sk=base.sketches.add(base.xYConstructionPlane);sk.name='PCB through-column retention bore'
                sk.sketchCurves.sketchCircles.addByCenterRadius(p(x+127,y+145),.18)
                ii=base.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation);ii.setDistanceExtent(False,val('pcb_bottom'));ii.participantBodies=list(base.bRepBodies);base.features.extrudeFeatures.add(ii);sk.isVisible=False
                rect(base,'PCB corner tie return outside board',(-76.5 if x<0 else 73.5),y+(3 if y<0 else -7),3,5,0,'floor_t','cut')
''' + s[b:]
s=s.replace("('Battery',-84,64,43,84),('Converter',38,64,39,70)","('Battery',-84,74,43,84),('Converter',38,74,39,70)")
s=s.replace('for yy in [-78,-51]:','for yy in [-82,-54]:').replace("xx,yy,3,5,0,'floor_t','cut'","xx,yy,3,4,0,'floor_t','cut'").replace("xx,yy,3,5,3,6,'cut'","xx,yy,3,4,3,seat+'+3 mm','cut'")
a=s.index('        # Open edge supports');b=s.index('        for s in [-1,1]:\n            x=s*99',a)
s=s[:a]+'''        # Open-backed edge guides; no PCB/header is used as a structural post.
        for x,w,label in [(-32.8,25.4,'ToF right'),(0,27,'Front ESP'),(32.8,25.4,'ToF left')]:
            bottom=20 if 'ToF' in label else 12
            rect(base,label+' bottom seat',x-w/2-2.5,-142,w+5,6,3,bottom-3)
            for sign in [-1,1]:
                xx=x+sign*(w/2+.3)
                rect(base,label+' outside locating wall',xx if sign>0 else xx-2,-142,2,6,bottom,12)
                # Narrow lips touch only the board edge; rear is open for headers.
                lx=x+w/2-.5 if sign>0 else x-w/2-2.3
                rect(base,label+' front edge capture',lx,-142,2.8,1.6,bottom,12)
                rect(base,label+' rear edge capture',lx,-137.6,2.8,1.6,bottom,12)
            # Two independent retention paths. ToF: narrow ties through corner
            # mounting holes. ESP: soft bands over the top, away from lens.
            pitch=10.16 if 'ToF' in label else 8
            for xx in [x-pitch,x+pitch]:
                for yy in [-145,-133]:rect(base,label+' retention floor slot',xx-1.25,yy,2.5,3,0,'floor_t','cut')
        # Rear camera holds the purchased ESP32-CAM itself, without an invented MB.
        rect(base,'Rear camera bottom seat',-16,152,32,6,3,9)
        for sign in [-1,1]:
            xx=sign*13.8
            rect(base,'Rear camera outside wall',xx if sign>0 else xx-2,152,2,6,12,12)
            lx=13 if sign>0 else -15.8
            for yy in [152,156.4]:rect(base,'Rear camera edge capture',lx,yy,2.8,1.6,12,12)
        for x in [-8,8]:
            for yy in [151,157]:rect(base,'Rear camera band anchor',x-1.25,yy,2.5,3,0,12,'cut')
''' + s[b:]
# Gearbox shoulder is narrower immediately behind Y=-47.5 in vendor CAD.
anchor="            # Clearance extends from19.2 nominal width, not a copied negative shell."
s=s.replace(anchor,'''            for xx in [s*86-12,s*86+9.6]:rect(co,'Gearbox rear shoulder bearing wing',xx,-48,2.4,3.5,3,seat+'+3 mm')
            for xx in [s*86-9.6,s*86+9]:rect(co,'Gearbox rearward positive stop',xx,-47.2,.6,2.7,3,seat+'+3 mm')
''' + anchor)
# Replace ambiguous phone holes with front/rear paths through both shoe and deck.
s=s.replace("            for xx in [x+3,x+22]:rect(co,'Phone strap access',xx,-109,3,10,3,'phone_seat_z-3 mm','cut')","            for xx in [x+3,x+22]:\n                for yy in [-118,-94]:rect(co,'Phone vertical band guide',xx,yy,3,3,0,55,'cut')")
s=s.replace("        for x in [-101,46]:rect(base,'Phone strap passage across adjustment range',x,-106,55,2.5,0,'floor_t','cut')","        for x in [-101,46]:rect(base,'Phone band front return aligned with open keyway',x,-118,55,3,0,'floor_t','cut')")
a=s.index('        for x in [-42.96');b=s.index('        for y in [-32,4,24]:',a);s=s[:a]+s[b:]
# Replace the frame's 11 mm cantilever landing pads with undercut bridge sockets.
a=s.index('        for side in [-1,1]:\n            for yy in [-125,145]:');b=s.index('        layouts=',a)
s=s[:a]+'''        for side in [-1,1]:
            for yy in [-125,145]:
                # Integral chassis ears print flat; frame pockets bridge18.6 mm.
                rect(base,'Flat outboard frame bearing ear',121 if side>0 else -133.4,yy-9,12.4,18,0,3)
                rect(frame,'Frame underside socket for chassis ear',127.8 if side>0 else -133.7,yy-9.3,5.9,18.6,.25,2.75,'cut')
                xx=side*131
                rect(base,'Frame locating tenon',xx-1.5,yy,3,4,3,3)
                rect(frame,'Frame locating through clearance',xx-1.8,yy-.3,3.6,4.6,.25,6,'cut')
                rect(base,'Frame retention tie floor slot',xx-1.3,yy-7,2.6,4,0,3,'cut')
                rect(frame,'Frame retention tie upper slot',xx-1.3,yy-7,2.6,4,.25,6,'cut')
''' +s[b:]
(OUT/'fusion_build_complete.py').write_text(s)
s=common((PREV/'fusion_complete_references.py').read_text()).replace('-70,-76,140,120,52','-70,-51,140,120,52').replace('[-72,40]','[-47,65]').replace('-84,64,43,84','-84,74,43,84').replace('38,64,39,70','38,74,39,70')
(OUT/'fusion_complete_references.py').write_text(s)
s=common((PREV/'fusion_pcb_service_volumes.py').read_text()).replace('0,-1,0,6.9','0,-1,0,9.4')
(OUT/'fusion_pcb_service_volumes.py').write_text(s)
for name in ['fusion_check_m03.py','fusion_finalize_pose.py','fusion_reopen_verify.py','audit_exports.py']:
    (OUT/name.replace('m03','m04')).write_text(common((PREV/name).read_text()))
d=json.loads((PREV/'pcb_connector_service.json').read_text());d['mounting']=d['mounting'].replace('PCB_Y-126','PCB_Y-101')
for r in d['interfaces']:r['review_pin1_xy_mm'][1]+=25
for r in d['service_volumes']:
    if not r['name'].startswith('CLEAR_MOTOR_PLUG_'):
        r['min_mm'][1]+=25;r['max_mm'][1]+=25
(OUT/'pcb_connector_service.json').write_text(json.dumps(d,indent=2))
print('M04 recipe prepared.')
