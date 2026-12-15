"""Rebuild the deck, power modules and shell; retain verified removable M06 parts.
Run in Fusion's Python command console. No slicer or printer operations.
"""
from pathlib import Path
import json, traceback, math
raise RuntimeError('Superseded before execution: main PCB must not rotate. See LATEST_DECISIONS.txt and power_fit_v1.')
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7')
try:
    exec((P.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    OUT=P; APP=c.Application.get()
    doc=APP.importManager.importToNewDocument(APP.importManager.createFusionArchiveImportOptions(str(P.parent/'minimal_chassis_v6/ECE445_M06_integral_tag_shell_filament_pins.f3d')))
    doc.name='ECE445 M07 COMPACT - small Tags - removable transverse power'
    D=f.Design.cast(APP.activeProduct); ROOT=D.rootComponent; PARTS=[]
    def progress(s):
        (P/'build_progress.txt').write_text(s)
        print(s); adsk.doEvents()
    def hole_z(co,name,x,y,z,diam,height):
        sk=co.sketches.add(plane(co,z)); sk.name=name+' profile'
        ci=sk.sketchCurves.sketchCircles.addByCenterRadius(p(x+127,y+145),ev(diam)/20)
        ci.centerSketchPoint.isFixed=True
        sk.sketchDimensions.addDiameterDimension(ci,p(x+132,y+150)).parameter.expression=str(diam) if isinstance(diam,str) else str(diam)+' mm'
        ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation)
        ii.setDistanceExtent(False,val(height)); ii.participantBodies=list(co.bRepBodies)
        co.features.extrudeFeatures.add(ii).name=name; sk.isVisible=False
    def hole_x(co,name,x,y,z,diam,length):
        pi=co.constructionPlanes.createInput(); pi.setByOffset(co.yZConstructionPlane,val(x+127)); pl=co.constructionPlanes.add(pi); pl.isLightBulbOn=False
        sk=co.sketches.add(pl); sk.name=name+' profile'; pt=sk.modelToSketchSpace(p(x+127,y+145,z))
        ci=sk.sketchCurves.sketchCircles.addByCenterRadius(pt,ev(diam)/20); ci.centerSketchPoint.isFixed=True
        sk.sketchDimensions.addDiameterDimension(ci,c.Point3D.create(pt.x+.4,pt.y+.4,0)).parameter.expression=str(diam) if isinstance(diam,str) else str(diam)+' mm'
        ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation)
        ii.setSymmetricExtent(val(length),True); ii.participantBodies=list(co.bRepBodies)
        co.features.extrudeFeatures.add(ii).name=name; sk.isVisible=False
    def shift(o,dx=0,dy=0,dz=0):
        m=o.transform2; t=m.translation; t.x+=dx/10; t.y+=dy/10; t.z+=dz/10; m.translation=t; o.transform2=m
    def rotate_pcb(o):
        # World X/Y are review coordinates translated by (127,145).
        # (x,y) -> (9-y, x-21), a +90 degree rotation about the board center.
        a=o.transform2.asArray(); rows=[a[i:i+4] for i in range(0,16,4)]
        new=[[-v for v in rows[1]],rows[0][:],rows[2][:],rows[3][:]]
        new[0][3]+=28.1; new[1][3]-=.3
        m=c.Matrix3D.create();m.setWithArray(sum(new,[]));o.transform2=m
    progress('Preparing retained motor, phone, UWB and caster parts')
    poses={}
    for o in list(ROOT.occurrences):
        n=o.component.name
        if n.startswith(('01_','06_','REF_BATTERY','REF_CONVERTER','REF_TAG_','REF_STRAP_','REF_PIN_shell_')):
            o.deleteMe();continue
        if n.startswith(('02_MOTOR_','07_MOTOR_')):
            shift(o,-14 if 'left' in n else 14)
        elif n.startswith(('REF_FIT0450','REF_WHEEL_')):
            side=-1 if '_-1' in n else 1;shift(o,-side*14)
        elif n.startswith('REF_CLEAR_MOTOR_PLUG_'):
            shift(o,-14 if 'left' in n else 14)
        elif n.startswith('REF_PIN_motor_cap_'):
            side=int(n.rsplit('_',1)[1]);shift(o,-side*14)
        elif n.startswith(('03_','REF_PIN_caster_')):shift(o,dy=-88)
        elif n.startswith(('05_UWB_','REF_UWB_','REF_PIN_UWB_')):
            side=1 if ('left' in n or n.endswith('_1') or n.startswith('REF_UWB_1_')) else -1
            shift(o,-side*5,dy=-22)
        elif n.startswith('REF_TOF_') or n.startswith('REF_CAMERA_front') or n.startswith(('REF_CLEAR_TOF_','REF_CLEAR_CAM_front')):
            shift(o,dy=5)
        elif n.startswith(('REF_CAMERA_rear','REF_CLEAR_CAM_rear')):shift(o,dy=-36)
        elif n.startswith('REF_PCB_') or n.startswith(('REF_CLEAR_J','REF_CLEAR_SW','REF_CLEAR_TOOL','REF_CLEAR_ESP32')):
            if n.startswith('REF_PCB_ACTUAL'):
                m=o.transform2;t=m.translation;t.z=5.2;m.translation=t;o.transform2=m
            rotate_pcb(o)
        poses[n]=o.transform2.asArray()
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    for name,value in [('deck_width',226),('deck_length',267),('battery_w',84),('battery_l',43),('converter_w',70),('converter_l',39)]:D.userParameters.itemByName(name).expression=str(value)+' mm'
    for name,value,note in [('power_floor_t',2,'Removable power tray floor'),('power_key_h',1.6,'Shallow generic deck locating keys'),('power_index_pitch',5,'Lateral power tray index spacing'),('tag_small_size',50,'All six detection squares, not a scale factor'),('pcb_plan_rotation',90,'Layout record; feature coordinates are individually dimensioned')]:
        D.userParameters.add(name,val(value),'mm',note) if name!='pcb_plan_rotation' else D.userParameters.add(name,c.ValueInput.createByString('90 deg'),'deg',note)
    progress('Building compact flat deck and straight PCB posts')
    base=comp('01_BASE_compact_integral')
    rect(base,'Compact flat deck',-113,-140,'deck_width','deck_length',0,'floor_t')
    for s in [-1,1]:rect(base,'Wheel opening',85 if s>0 else -113,-109,28,72,0,3,'cut')
    for x in [-56,56]:
        for y in [-87,45]:
            rect(base,'Straight rotated PCB corner column',x-4,y-4,8,8,3,'pcb_bottom-floor_t')
            hole_z(base,'PCB mounting hole tie passage',x,y,0,3.6,'pcb_bottom')
            rect(base,'PCB tie return',x+(7 if x>0 else -10),y-2.5,3,5,0,3,'cut')
    for s in [-1,1]:
        cx=s*72;dx=-s*14;seat=7.3 if s>0 else 7.5
        x0=(60 if s>0 else -73.7)+dx
        for yy in [-75,-55.7]:rect(base,'Motor socket bearing cheek',x0,yy,13.7,2.7,3,9)
        rect(base,'Motor socket inner stop',(58 if s>0 else -60)+dx,-75,2,22,3,9)
        hole_y(base,'Motor tray optional pin',s*54,-64,6,'pin_bore',26)
        for xx in [cx-12.6,cx+9.6]:rect(base,'Integral motor cover bearing cheek',xx,-67,3,12,3,seat+3)
        for xx in [cx-13,cx+10.8]:rect(base,'Motor cover leg insertion pocket',xx,-65.3,2.2,8.6,8.5,8,'cut')
        px=s*60.25
        rect(base,'Rigid motor cover pin boss clearance',px-2.2,-65.3,4.4,8.6,9,7,'cut')
        hole_y(base,'Motor cover pin passage',px,-61,11.5,'pin_bore',20)
        for yy in [-67.45,-54.55]:hole_y(base,'Motor pin formed head recess',px,yy,11.5,3.4,1.1)
    progress('Phone, caster and sensor interfaces')
    for x in [-101,46]:
        for y in [-117,-94]:rect(base,'Phone transverse keyway',x,y,55,3.6,0,3,'cut')
        rect(base,'Phone elastic return',x,-118,55,3,0,3,'cut')
    for s in [-1,1]:
        lo=56 if s>0 else -88
        for yy,dep in [(-125,5.7),(-89.7,3.7)]:rect(base,'Phone indexed pin rail',lo,yy,32,dep,3,4)
        for off in [-10,-5,0,5,10]:hole_y(base,'Phone width pin index',s*72+off,-105.5,5,'pin_bore',42)
    rect(base,'Caster ball opening',-19,28,38,38,0,3,'cut')
    for x in [-27,23]:rect(base,'Caster flange access',x,30,4,30,0,3,'cut')
    for x in [-29,29]:rect(base,'Caster saddle mortise',x-2.3,24.7,4.6,6.6,0,3,'cut')
    for x in [-23,19]:rect(base,'Caster tie access',x,33,4,28,0,3,'cut')
    for s in [-1,1]:
        for a,b in [(22,25.7),(32.3,36)]:
            lo,hi=(a,b) if s>0 else (-b,-a)
            rect(base,'Caster pin bearing cheek',lo,24,hi-lo,8,3,6)
        hole_x(base,'Caster saddle pin',s*29,28,6,'pin_bore',18)
    for x,w,label in [(-32.8,25.4,'ToF right'),(0,27,'Front ESP'),(32.8,25.4,'ToF left')]:
        bottom=20 if 'ToF' in label else 12
        rect(base,label+' bottom seat',x-w/2-2.5,-137,w+5,6,3,bottom-3)
        for s in [-1,1]:
            xx=x+s*(w/2+.3);rect(base,label+' outside edge guide',xx if s>0 else xx-2,-137,2,6,bottom,12)
            lx=x+w/2-.5 if s>0 else x-w/2-2.3
            for yy in [-137,-132.6]:rect(base,label+' edge capture',lx,yy,2.8,1.6,bottom,12)
        pitch=10.16 if 'ToF' in label else 8
        for xx in [x-pitch,x+pitch]:
            for yy in [-140,-128]:rect(base,label+' retention slot',xx-1.25,yy,2.5,3,0,3,'cut')
    rect(base,'Rear ESP bottom seat',-16,116,32,6,3,9)
    for s in [-1,1]:
        xx=s*13.8;rect(base,'Rear ESP side guide',xx if s>0 else xx-2,116,2,6,12,12)
        lx=13 if s>0 else -15.8
        for yy in [116,120.4]:rect(base,'Rear ESP edge capture',lx,yy,2.8,1.6,12,12)
    for x in [-8,8]:
        for yy in [115,121]:rect(base,'Rear ESP band return',x-1.25,yy,2.5,3,0,12,'cut')
    for s in [-1,1]:
        x=s*94
        rect(base,'UWB socket shoulder',x-10,47,20,16,3,17)
        rect(base,'UWB mortise',x-6.3,51.7,12.6,6.6,3,18,'cut')
        hole_y(base,'UWB filament pin',x,55,12,'pin_bore',20)
    for y in [-32,-4,73]:
        for x in [-4,6]:rect(base,'Central wire tie access',x,y,2.5,6,0,3,'cut')
    progress('Two independently removable transverse power trays')
    power=[]
    for label,x,w,h,indices in [('BATTERY',-99,84,43,[0,-5]),('CONVERTER',19,70,39,[0,5,10])]:
        y=79;co=comp('08_'+label+'_indexed_removable_tray')
        rect(co,label+' removable flat tray',x-8,y-3,w+16,h+6,3,'power_floor_t')
        # Low edge stops leave the entire top and front available for removal.
        for xx in [x-2.5,x+w+.5]:rect(co,label+' low side datum',xx,y,2,h,5,4)
        rect(co,label+' rear end datum',x-.5,y+h+.5,w+1,2,5,4)
        for yy in [y+7,y+h-10]:
            for xx in [x-6.5,x+w+3]:rect(co,label+' hook-and-loop strap slot',xx,yy,3.5,10,3,2,'cut')
        for yy in [y+3,y+h-5]:
            rect(base,label+' generic shallow locating key',x+12,yy,w-24,2,'floor_t','power_key_h')
            rect(co,label+' adjustable key opening',x+1,yy-.3,w-2,2.6,3,2,'cut')
        for xx in [x-4,x+w+4]:
            hole_z(co,label+' tray vertical filament pin',xx,y+h/2,3,'pin_bore',2)
            for dx in indices:hole_z(base,label+' deck index hole',xx+dx,y+h/2,0,'pin_bore',3)
        power.append({'name':label,'hardware_origin':[x,y,5],'hardware_size':[w,h,71 if label=='BATTERY' else 32],'indices_x_mm':indices,'pin_centers':[[x-4,y+h/2,2.5],[x+w+4,y+h/2,2.5]]})
        ref=comp('REF_'+label+'_transverse_'+('confirmed_plate_envelope' if label=='BATTERY' else 'nominal_unmeasured'))
        rect(ref,'Hardware envelope; terminal and latch details unmeasured',x,y,w,h,5,71 if label=='BATTERY' else 32)
        PARTS[-1].opacity=.35
    (P/'power_layout.json').write_text(json.dumps(power,indent=2))
    progress('One-piece shell with six original small-Tag rail sections')
    frame=comp('06_TAG_FRAME_small_one_piece_lift_off')
    rect(frame,'Left perimeter bearing beam',-121.4,-148.4,7.4,279.8,.25,4)
    rect(frame,'Right perimeter bearing beam',114,-148.4,7.4,279.8,.25,4)
    rect(frame,'Front perimeter beam',-121.4,-148.4,242.8,2.4,.25,4)
    rect(frame,'Rear perimeter beam',-121.4,129,242.8,2.4,.25,4)
    for s in [-1,1]:
        def span(a,b):return (a,b) if s>0 else (-b,-a)
        for yy in [-125,110]:
            a,b=span(107,121.4);rect(base,'Integral shell bearing ear',a,yy-9,b-a,18,0,3)
            a,b=span(113.8,121.7);rect(frame,'Shell underside bearing pocket',a,yy-9.3,b-a,18.6,.25,2.75,'cut')
            a,b=span(107,110.7);rect(base,'Integral shell pin cheek',a,yy-5,b-a,10,3,21)
            a,b=span(111,115);rect(frame,'Shell tongue horizontal root',a,yy-4,b-a,8,3.3,2)
            a,b=span(111,113.5);rect(frame,'Shell rigid vertical tongue',a,yy-4,b-a,8,5.3,20.7)
            for member in [base,frame]:hole_x(member,'Shell 1.75 filament cross pin',s*110.25,yy,15,'pin_bore',10)
    layouts=[('front_left',[80,-146],0),('front_right',[-80,-146],0),('right',[-119,65],270),('rear_right',[-70,129],180),('rear_left',[70,129],180),('left',[119,65],90)]
    for label,origin,angle in layouts:
        make_rail(frame,label,50,origin,angle,'tag_front_z')
        for s in [-1,1]:
            lo,hi=(36.95,39.55) if s>0 else (-39.55,-36.95)
            rail_rect(frame,label+' Tag elastic anchor',origin,angle,lo,hi,-2.5,5.7,71,3,'cut')
        ref=comp('REF_TAG_'+label+'_SMALL_68p5_carrier')
        rail_rect(ref,'Unscaled original small carrier envelope',origin,angle,-34.25,34.25,0,3.2,1.75,68.5)
        PARTS[-1].opacity=.3
    tagrows=[]
    for robot in range(3):
        for k,(label,origin,angle) in enumerate(layouts):
            a=math.radians(angle);u=[round(math.cos(a),8),round(math.sin(a),8),0];inside=[-u[1],u[0],0]
            tagrows.append({'id':robot*6+k,'robot':chr(65+robot),'face':label,'tag_size_m':.05,'white_field_m':.0625,'carrier_m':.0685,'center_CAD_m':[origin[0]/1000,origin[1]/1000,.036],'R_CAD_from_tag':[[u[0],0,inside[0]],[u[1],0,inside[1]],[0,-1,0]],'new_small_print_required':k>=2,'status':'Nominal CAD extrinsic, not camera calibration'})
    (P/'tag_layout.json').write_text(json.dumps(tagrows,indent=2))
    progress('Persisting component placements and exporting review geometry')
    D.computeAll();APP.activeViewport.refresh();adsk.doEvents()
    for o in ROOT.occurrences:
        if o.component.name in poses:
            m=c.Matrix3D.create();m.setWithArray(poses[o.component.name]);o.transform2=m
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    APP.activeViewport.refresh();adsk.doEvents()
    (P/'stl_assembly').mkdir(exist_ok=True);(P/'reference_stl').mkdir(exist_ok=True)
    report=[]
    for o in ROOT.occurrences:
        co=o.component;n=co.name
        if not n.startswith('REF_'):
            assert co.bRepBodies.count==1,(n,co.bRepBodies.count)
            assert co.bRepBodies.item(0).isSolid,n
            for b in co.bRepBodies:b.name=n
            folder='stl_assembly';report.append({'part':n,'volume_mm3':co.bRepBodies.item(0).volume*1000,'transform':o.transform2.asArray()})
        else:
            if n.startswith(('REF_CLEAR_','REF_PCB_140')):o.isLightBulbOn=False
            folder='reference_stl'
        op=D.exportManager.createSTLExportOptions(o,str(P/folder/(n+'.stl')));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementMedium;D.exportManager.execute(op)
    assert len(report)==13,len(report)
    (P/'parts.json').write_text(json.dumps(report,indent=2))
    (P/'retained_poses.json').write_text(json.dumps(poses,indent=2))
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(P/'ECE445_M07_compact_small_tags_removable_power.f3d')))
    D.exportManager.execute(D.exportManager.createSTEPExportOptions(str(P/'ECE445_M07_compact_small_tags_removable_power.step'),ROOT))
    cam=APP.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;APP.activeViewport.camera=cam;APP.activeViewport.fit();APP.activeViewport.refresh()
    progress('Build exported; interference validation pending')
except:
    (P/'build_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
