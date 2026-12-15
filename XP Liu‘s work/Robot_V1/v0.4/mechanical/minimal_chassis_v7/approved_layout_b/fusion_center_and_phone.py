"""Final user steering: both PCB and battery centered; horizontal phone slots.

Runs on the reopened M07B checkpoint. Retains antenna keepout as an explicit
RF-review reference, rather than treating its conservative extent as hardware.
"""
from pathlib import Path
import json,traceback,math
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_b')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    assert 'M07B' in APP.activeDocument.name
    base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_'))
    assert not any(e.name.startswith('FINAL centered battery') for e in base.features.extrudeFeatures),'Final steering already applied'
    src=(P.parent/'approved_layout_a/fusion_build.py').read_text();h=src[src.index('    def hz('):src.index('    def move_last(')]
    exec('\n'.join(line[4:] if line.startswith('    ') else line for line in h.splitlines()))
    def progress(s):
        with (P/'final_progress.txt').open('a') as q:q.write(s+'\n')
        print(s);adsk.doEvents()
    def capture():
        if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    def shift(o,dx=0,dy=0,dz=0):
        m=o.transform2;t=m.translation;t.x+=dx/10;t.y+=dy/10;t.z+=dz/10;m.translation=t;o.transform2=m;capture()
    pcb_services={r['name'] for r in json.loads((P.parent.parent/'minimal_chassis_v4/pcb_connector_service.json').read_text())['service_volumes'] if not r['name'].startswith('CLEAR_MOTOR_PLUG')}
    for o in ROOT.occurrences:
        n=o.component.name
        if n.startswith(('08_','REF_BATTERY_')) or n in ['REF_PIN_power_0','REF_PIN_power_1']:shift(o,dx=9)
        elif n.startswith(('05_UWB_','REF_UWB_','REF_PIN_UWB_','REF_PCB_ACTUAL')) or n.removeprefix('REF_') in pcb_services:shift(o,dy=5)
        elif n in ['REF_CAMERA_rear_outline','REF_CLEAR_CAM_rear_headers']:shift(o,dx=-5.8,dz=-6)
    progress('Battery and PCB now share centerlineX127; PCB aft65; rear camera centered and lowered6')
    selected=[]
    for e in list(base.features.extrudeFeatures)+list(base.features.loftFeatures):
        name=e.name
        skname=''
        try:skname=e.profile.parentSketch.name
        except:pass
        if name.startswith(('PCB front','PCB rear','UWB socket','UWB mortise','UWB transverse','Rear ESP','Battery outer','Battery through','Power frame','Power lower','Phone elastic front return')) or skname.startswith('PCB rear'):
            selected.append(e)
    for e in sorted(selected,key=lambda e:e.timelineObject.index,reverse=True):e.isSuppressed=True
    # Centered board, fixed four hole locations. Front feet stay outboard of motors.
    for sign in [-1,1]:
        profiles=[]
        for x,y,z in [(sign*84,30,3),(sign*66,18,48)]:
            sk=base.sketches.add(plane(base,z));sk.name='FINAL front strut section'
            ls=sk.sketchCurves.sketchLines.addTwoPointRectangle(p(x+123,y+141),p(x+131,y+149))
            for ln in ls:ln.isFixed=True
            profiles.append(sk.profiles.item(0));sk.isVisible=False
        inp=base.features.loftFeatures.createInput(f.FeatureOperations.JoinFeatureOperation)
        for profile in profiles:inp.loftSections.add(profile)
        inp.isSolid=True;base.features.loftFeatures.add(inp).name='FINAL front sloped PCB support'
        x=sign*66
        rect(base,'FINAL front PCB head',x-4,14,8,8,48,4)
        hz(base,'FINAL front PCB vertical tie bore',x,18,3.6,11,42)
        hole_y(base,'PCB front accessible tie exit B',x,18,44,3.6,14)
        y=130
        rect(base,'FINAL rear straight PCB column',x-4,y-4,8,8,3,'pcb_bottom-floor_t')
        hz(base,'FINAL rear PCB retention bore',x,y,3.6,52)
        rect(base,'FINAL rear PCB tie return',x-10 if x>0 else x+7,y-2.5,3,5,0,3,'cut')
        pi=base.constructionPlanes.createInput();pi.setByOffset(base.yZConstructionPlane,val(x-4+127));pl=base.constructionPlanes.add(pi);pl.isLightBulbOn=False
        sk=base.sketches.add(pl);sk.name='FINAL rear PCB triangular floor gusset'
        pts=[sk.modelToSketchSpace(p(x-4+127,279,3)),sk.modelToSketchSpace(p(x-4+127,291,3)),sk.modelToSketchSpace(p(x-4+127,279,29))]
        for i in range(3):sk.sketchCurves.sketchLines.addByTwoPoints(pts[i],pts[(i+1)%3]).isFixed=True
        inp=base.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.JoinFeatureOperation);inp.setDistanceExtent(False,val(8));base.features.extrudeFeatures.add(inp).name='FINAL rear PCB triangular rib';sk.isVisible=False
        x=sign*92
        rect(base,'FINAL UWB socket shoulder',x-10,112,20,16,3,17)
        rect(base,'FINAL UWB mortise',x-6.3,116.7,12.6,6.6,3,18,'cut')
        hole_y(base,'FINAL UWB transverse pin',x,120,12,'pin_bore',20)
    progress('Rebuilt25.7-degree front struts, rear posts and UWB sockets')
    # Rear camera fits in the gap between rear Tag rails; its headers pass below
    # the rear PCB. The camera slots themselves retain the requested dimensions.
    x=0;y=151;w=27.3;ow=32;wall=(ow-w)/2;capture_width=4.15
    rect(base,'FINAL centered rear ESP footing',-16,y,32,6,3,3)
    for sign in [-1,1]:
        xx=w/2 if sign>0 else -ow/2;lx=w/2-capture_width if sign>0 else -ow/2
        rect(base,'FINAL rear ESP lateral guide',xx,y,wall,6,6,8)
        for yy in [y,y+3.5]:rect(base,'FINAL rear ESP edge capture',lx,yy,wall+capture_width,2.5,6,8)
    # New centerline battery locators and deck ties align to the untouched frame.
    x0,x1,y0,y1=98.2,155.8,61.7,154.3
    for xx in [x0-2.3,x1+.3]:
        for yy in [y0+5,y1-11]:rect(base,'FINAL centered battery side locator',xx-127,yy-145,2,6,3,2)
    for yy in [y0-2.3,y1+.3]:rect(base,'FINAL centered battery end locator',-9,yy-145,18,2,3,2)
    def battery_map(x,y):return 127-(y-264),108+(x-70.3)
    for xx in [-79.7,-33.7]:
        for yy in [91.2,141.8]:
            coords=[battery_map(x,y) for x in [xx-1.8+127,xx+1.8+127] for y in [yy+145,yy+150]]
            rect(base,'FINAL battery deck tie route',min(q[0] for q in coords)-127,min(q[1] for q in coords)-145,5,3.6,0,3,'cut')
    for x,y in [battery_map(28,238),battery_map(112.6,290),(93,188.2),(160,231.8)]:
        hz(base,'FINAL power frame pin',x-127,y-145,'pin_bore',3)
        hz(base,'FINAL power lower head recess',x-127,y-145,3.4,.7)
    progress('Centered battery locators and low centered rear camera built')
    # Remove the old vertical strap passages and provide two horizontal slots
    # through each tall backrest. The width adjustment/key/pin interfaces remain.
    for o in ROOT.occurrences:
        if not o.component.name.startswith('04_PHONE_'):continue
        co=o.component
        for e in reversed(list(co.features.extrudeFeatures)):
            if e.name.startswith('Phone band path'):e.isSuppressed=True
        cx=72 if 'left' in co.name else -72
        for z in [32,58]:
            rect(co,'PHONE exterior rear strap groove3x1p2',cx-14.1,-76.2,28.2,1.4,z,3,'cut')
            xx=cx+12.8 if cx>0 else cx-14.1
            rect(co,'PHONE exterior outer-edge strap groove3x1p2',xx,-79.1,1.3,4.3,z,3,'cut')
    progress('Phone strap passages removed; four exterior horizontal retaining grooves built')
    capture();D.computeAll()
    meta=json.loads((P/'layout_parameters.json').read_text())
    meta.update(pcb_aft_translation_mm=65,battery_frame_center_mm=[127,108],uwb_aft_translation_mm=65,rear_camera_translation_mm=[-5.8,10,-6],front_strut_head_mm=[[61,163,48],[193,163,48]],front_strut_angle_from_vertical_deg=math.degrees(math.atan(math.hypot(18,12)/45)),phone_horizontal_slots_mm=[14,3],phone_slot_bottom_heights_mm=[32,58],rf_keepout='Retained conservative antenna reserve; battery proximity reported separately per user centered layout decision')
    meta.pop('phone_horizontal_slots_mm',None)
    meta['phone_strap_grooves']=dict(type='Exterior horizontal recessed channels, rear face and outer side edge; no through hole',height_mm=3,depth_mm=1.2,minimum_rear_wall_mm=2.8,bottom_heights_mm=[32,58],function='Lower shoulder prevents strap sliding downward')
    (P/'layout_parameters.json').write_text(json.dumps(meta,indent=2))
    exec(compile((P/'fusion_export_final.py').read_text(),'final_center_export','exec'))
    (P/'final_finished.txt').write_text('Centered battery and PCB, horizontal phone slots: exported and reopened for native checks.')
    progress('Final centered layout exported and reopened')
except:
    (P/'final_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
