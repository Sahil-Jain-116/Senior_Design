"""Purchased hardware and service-space references for M07, not printed parts."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_a')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    OUT=P;APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    assert 'M07' in APP.activeDocument.name
    def progress(s):(P/'reference_progress.txt').write_text(s);print(s);adsk.doEvents()
    def boxref(name,a,size,visible=True):
        co=comp(name);rect(co,'Reference envelope only',a[0],a[1],size[0],size[1],a[2],size[2]);PARTS[-1].isLightBulbOn=visible;PARTS[-1].opacity=.45;return co
    for s in [-1,1]:
        o=ROOT.occurrences.addNewComponent(c.Matrix3D.create());o.component.name='REF_FIT0450_OFFICIAL_'+str(s)
        APP.importManager.importToTarget(APP.importManager.createSTEPImportOptions(str(P.parent.parent/'minimal_chassis_v1/sources/FIT0450_official/FIT0450.STEP')),o.component)
        if s<0:a=[0,1,0,(127-60-36.920457797177)/10,0,0,1,(145-21-39.5997568611464)/10,1,0,0,(7.5-13.8330753525661)/10,0,0,0,1]
        else:a=[0,-1,0,(127+60+36.920457797177)/10,0,0,1,(145-21-39.5997568611464)/10,-1,0,0,(7.3+36.3330753525661)/10,0,0,0,1]
        m=c.Matrix3D.create();m.setWithArray(a);o.transform2=m
        if D.snapshots.hasPendingSnapshot:D.snapshots.add()
        co=comp('REF_WHEEL_'+str(s)+'_D65_W25_hub_offset_provisional')
        pi=co.constructionPlanes.createInput();pi.setByOffset(co.yZConstructionPlane,val(s*86+127));pl=co.constructionPlanes.add(pi);pl.isLightBulbOn=False
        sk=co.sketches.add(pl);sk.sketchCurves.sketchCircles.addByCenterRadius(sk.modelToSketchSpace(p(s*86+127,124,18.65)),3.25)
        ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.NewBodyFeatureOperation);ii.setSymmetricExtent(val(25),True);co.features.extrudeFeatures.add(ii);sk.isVisible=False;PARTS[-1].opacity=.45
    progress('Official motors and nominal wheel placement loaded')
    o=ROOT.occurrences.addNewComponent(c.Matrix3D.create());o.component.name='REF_PCB_ACTUAL_v04_incomplete_population'
    APP.importManager.importToTarget(APP.importManager.createSTEPImportOptions(str(P.parent.parent/'minimal_chassis_v4/PCB_v04_actual_populated.step')),o.component)
    bbodies=list(o.component.bRepBodies)
    for child in o.component.allOccurrences:bbodies.extend(list(child.bRepBodies))
    substrate=[]
    for b in bbodies:
        bb=b.boundingBox;lo=[v*10 for v in bb.minPoint.asArray()];hi=[v*10 for v in bb.maxPoint.asArray()];ex=[hi[i]-lo[i] for i in range(3)]
        if abs(ex[0]-140)<.2 and abs(ex[1]-120)<.2 and 1.4<ex[2]<1.7:substrate.append((b,lo,hi))
    assert len(substrate)==1,[(b.name,a,z) for b,a,z in substrate]
    b,lo,hi=substrate[0];m=c.Matrix3D.create();m.setWithArray([-1,0,0,(57+hi[0])/10,0,-1,0,(94+hi[1])/10,0,0,1,(52-lo[2])/10,0,0,0,1]);o.transform2=m
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    (P/'pcb_pose_source.json').write_text(json.dumps({'substrate_min':lo,'substrate_max':hi,'transform':m.asArray(),'expected_substrate_bounds':[[57,94,52],[197,214,52+hi[2]-lo[2]]]},indent=2))
    o.opacity=.65
    boxref('REF_BATTERY_fit_inferred83p6x43_height71',[-98.2,97.5,5.4],[83.6,43,71])
    boxref('REF_CONVERTER_metal_70x39x1',[27,99.5,5.4],[70,39,1])
    boxref('REF_CONVERTER_packaging_envelope_only',[27,99.5,5.4],[70,39,32],False)
    boxref('REF_PHONE_example165x75x12',[-82.5,-95,18],[165,12,75])
    for s in [-1,1]:
        boxref('REF_UWB_'+str(s)+'_carrier',[s*92-16,50.4,90],[32,1.6,40])
        boxref('REF_UWB_'+str(s)+'_antenna',[s*92-8,50.4,130],[16,1.6,10.5])
    for x in [-32.8,32.8]:
        co=boxref('REF_TOF_5396_'+str(x),[x-12.7,-134.75,20],[25.4,1.5,17.78])
        for xx in [x-10.16,x+10.16]:
            for zz in [22.54,35.24]:hole_y(co,'ToF nominal mounting hole',xx,-134,zz,2.5,4)
    boxref('REF_CAMERA_front_outline',[-13.5,-134.75,12],[27,1.5,40.5])
    boxref('REF_CAMERA_rear_outline',[-7.7,143.25,12],[27,1.5,40.5])
    layouts=json.loads((P/'tag_layout_interfaces.json').read_text())
    tagrows=[]
    for k,(label,origin,angle) in enumerate(layouts):
        co=comp('REF_TAG_'+label+'_small68p5')
        rail_rect(co,'Locked small Tag carrier envelope',origin,angle,-34.25,34.25,0,3.2,1.75,68.5);PARTS[-1].opacity=.4
        for bot in range(3):tagrows.append({'id':6*bot+{'right':0,'left':1,'rear_right':3,'rear_left':4}[label],'robot':chr(65+bot),'face':label,'origin_legacy_mm':origin,'angle_deg':angle,'detection_square_mm':50,'carrier_mm':68.5,'new_small_print_needed':label.startswith('rear'), 'installed':True,'extrinsics_status':'Nominal placement, not calibration'})
    (P/'tag_layout.json').write_text(json.dumps(tagrows,indent=2))
    # Service blocks hidden in assembly view and included in clearance checks.
    sv=json.loads((P.parent.parent/'minimal_chassis_v4/pcb_connector_service.json').read_text())['service_volumes']
    for row in sv:
        a=row['min_mm'][:];b=row['max_mm'][:]
        if row['name'].startswith('CLEAR_MOTOR_PLUG'):
            dx=-26 if 'left' in row['name'] else 26
            a[0]+=dx;b[0]+=dx;a[1]+=52;b[1]+=52
        boxref('REF_'+row['name'],a,[b[i]-a[i] for i in range(3)],False)
    for label,a,b in [('TOF_right_headers',[-44.3,-132.5,22.5],[-21.3,-112.5,39]),('TOF_left_headers',[21.3,-132.5,22.5],[44.3,-112.5,39]),('CAM_front_headers',[-12.8,-132.5,14.5],[12.8,-112.5,55]),('CAM_rear_headers',[-7,121,14.5],[18.6,140.5,55])]:boxref('REF_CLEAR_'+label,a,[b[i]-a[i] for i in range(3)],False)
    for name,x,y in [('REF_CLEAR_CAM_front_headers',0,-132.5),('REF_CLEAR_CAM_rear_headers',5.8,121)]:
        co=next(o.component for o in ROOT.occurrences if o.component.name==name)
        for xx in [x-12.8,x+9.2]:rect(co,'Confirmed lower edge grip zone excluded from cable envelope',xx,y,3.6,20,14.5,5.8,'cut')
    progress('PCB, power, phone, sensors, locked Tags and service corridors complete')
    # Filament pins are references; broad printed faces carry weight and torque.
    pins=[]
    def cyl(co,name,axis,xyz,diam,length,op):
        x,y,z=xyz;pi=co.constructionPlanes.createInput()
        if axis=='X':pi.setByOffset(co.yZConstructionPlane,val(x+127))
        elif axis=='Y':pi.setByOffset(co.xZConstructionPlane,val(-(y+145)))
        else:pi.setByOffset(co.xYConstructionPlane,val(z))
        pl=co.constructionPlanes.add(pi);pl.isLightBulbOn=False;sk=co.sketches.add(pl)
        sk.sketchCurves.sketchCircles.addByCenterRadius(sk.modelToSketchSpace(p(x+127,y+145,z)),diam/20)
        ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.NewBodyFeatureOperation if op=='new' else f.FeatureOperations.JoinFeatureOperation);ii.setSymmetricExtent(val(length),True);co.features.extrudeFeatures.add(ii).name=name;sk.isVisible=False
    def pin(label,axis,xyz,span,cut,optional=False):
        co=comp('REF_PIN_'+label);shaft=span+.4;cyl(co,'Raw1.75 filament shaft',axis,xyz,1.75,shaft,'new')
        for sign in [-1,1]:
            q=xyz[:];q['XYZ'.index(axis)]+=sign*(shaft/2+.249);cyl(co,'Nominal D3 formed end stop',axis,q,3,.5,'join')
        PARTS[-1].isLightBulbOn=False
        pins.append({'joint':label,'axis':axis,'center_legacy_mm':xyz,'bearing_span_mm':span,'stock_cut_mm':cut,'raw_diameter_mm':1.75,'hole_diameter_mm':2.1,'formed_head_diameter_mm':3,'optional':optional,'note':'Nominal head clearance only; hand forming and strength require trial.'})
    for s in [-1,1]:
        for yy in [-85,151]:pin('shell_'+str(s)+'_'+str(yy),'X',[s*107.55,yy,15],6.5,10)
        pin('motor_'+str(s),'Y',[s*48.25,-9,11.5],12,18)
        pin('caster_'+str(s),'X',[s*29,45,6],14,18)
        pin('phone_'+str(s),'Y',[s*72,-85.35,5],32.7,37)
        pin('UWB_'+str(s),'Y',[s*92,55,12],16,22)
    for k,(x,y) in enumerate([(-99,93),(-14.4,145),(28,97.2),(95,140.8)]):pin('power_'+str(k),'Z',[x,y,3.15],4.5,10,k<2)
    for yy in [-14,14]:pin('converter_lock_'+str(yy),'X',[100.65,119+yy,11.4],5.7,10)
    (P/'pin_schedule.json').write_text(json.dumps(pins,indent=2))
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    D.computeAll();APP.activeViewport.refresh();adsk.doEvents()
    (P/'reference_stl').mkdir(exist_ok=True)
    for o in ROOT.occurrences:
        if o.component.name.startswith('REF_'):
            op=D.exportManager.createSTLExportOptions(o,str(P/'reference_stl'/(o.component.name+'.stl')));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementMedium;D.exportManager.execute(op)
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(P/'ECE445_M07_compact_chassis.f3d')))
    D.exportManager.execute(D.exportManager.createSTEPExportOptions(str(P/'ECE445_M07_compact_chassis.step'),ROOT))
    cam=APP.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;APP.activeViewport.camera=cam;APP.activeViewport.fit();APP.activeViewport.refresh()
    progress('Reference assembly exported; ready for interference validation')
except:
    (P/'reference_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
