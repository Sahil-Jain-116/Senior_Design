"""Add clearly labeled hardware envelopes and save/validate the native assembly."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback,math
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v4')
try:
    # Reuse only the helpers from the clean native recipe, never run its build.
    exec((OUT/'fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    assert any(o.component.name=='06_TAG_FRAME_one_piece_lift_off' for o in ROOT.occurrences)
    def drill_z(co,x,y,z,d,h):
        sk=co.sketches.add(plane(co,z));sk.name='Reference hole'
        sk.sketchCurves.sketchCircles.addByCenterRadius(p(x+127,y+145),d/20)
        ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation);ii.setDistanceExtent(False,val(h));ii.participantBodies=list(co.bRepBodies);co.features.extrudeFeatures.add(ii);sk.isVisible=False
    co=comp('REF_PCB_140x120_confirmed_outline')
    rect(co,'PCB outline only - population excluded',-70,-51,140,120,52,1.6)
    for x in [-66,66]:
        for y in [-47,65]:drill_z(co,x,y,52,3.2,1.6)
    for s in [-1,1]:
        co=comp('REF_UWB_'+str(s)+'_outline_population_excluded');xx=s*99
        rect(co,'Carrier 32x40',xx-16,72.4,32,1.6,90,40)
        rect(co,'Antenna extension envelope 10.5',xx-8,72.4,16,1.6,130,10.5)
        for x in [xx-12.5,xx+12.5]:hole_y(co,'Carrier hole',x,73.2,93.5,3.2,4)
    co=comp('REF_BATTERY_plate_and_height_confirmed_envelope')
    rect(co,'Worst footprint envelope - plate body thickness unknown',-84,74,43,84,3,71)
    co=comp('REF_CONVERTER_nominal_unmeasured')
    rect(co,'DFR0946 prior envelope only',38,74,39,70,3,32)
    co=comp('REF_PHONE_165x75x12_example_only')
    rect(co,'Example landscape phone - camera and case not validated',-82.5,-112,165,12,'phone_seat_z',75)
    for s in [-1,1]:
        co=comp('REF_WHEEL_'+str(s)+'_measured_D65_W25_hub_offset_unknown')
        pi=co.constructionPlanes.createInput();pi.setByOffset(co.yZConstructionPlane,val(s*112+127));pl=co.constructionPlanes.add(pi);pl.isLightBulbOn=False
        sk=co.sketches.add(pl);pt=sk.modelToSketchSpace(p(s*112+127,72,18.65));sk.sketchCurves.sketchCircles.addByCenterRadius(pt,3.25)
        ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.NewBodyFeatureOperation);ii.setSymmetricExtent(val(25),True);co.features.extrudeFeatures.add(ii);sk.isVisible=False
    layouts=[('front_left',50,[89,-151],0,'tag_front_z'),('front_right',50,[-89,-151],0,'tag_front_z'),('right',80,[-133,108],270,'tag_large_z'),('rear_right',80,[-60,166],180,'tag_large_z'),('rear_left',80,[60,166],180,'tag_large_z'),('left',80,[133,108],90,'tag_large_z')]
    layout=[]
    for index,(label,size,origin,angle,zp) in enumerate(layouts):
        half=(1.25*size+6)/2;co=comp('REF_TAG_'+label+'_locked_carrier_envelope')
        rail_rect(co,'Original carrier blank for clearance only',origin,angle,-half,half,0,3.2,zp+' - '+str(half)+' mm',half*2)
        a=math.radians(angle);u=[round(math.cos(a),8),round(math.sin(a),8),0];into=[-u[1],u[0],0]
        for robot in range(3):layout.append({'id':index+robot*6,'robot':chr(65+robot),'face':label,'tag_size_m':size/1000,'white_field_m':size*1.25/1000,'carrier_m':half*2/1000,'center_CAD_m':[origin[0]/1000,origin[1]/1000,ev(zp)/1000],'R_CAD_from_tag':[[u[0],0,into[0]],[u[1],0,into[1]],[0,-1,0]],'status':'nominal CAD extrinsic, not sensor calibration'})
    (OUT/'tag_layout.json').write_text(json.dumps(sorted(layout,key=lambda x:x['id']),indent=2))
    refs=[];parts=[]
    (OUT/'reference_stl').mkdir(exist_ok=True)
    for o in ROOT.occurrences:
        co=o.component
        if co.name.startswith('REF_'):
            if not co.name.startswith('REF_FIT0450'):
                for b in co.bRepBodies:b.name=co.name
                opts=D.exportManager.createSTLExportOptions(co,str(OUT/'reference_stl'/(co.name+'.stl')));opts.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(opts)
            refs.append({'name':co.name,'transform':o.transform2.asArray()})
            o.opacity=.35
        else:parts.append({'name':co.name,'bodies':co.bRepBodies.count,'solid':all(b.isSolid for b in co.bRepBodies),'volume_mm3':sum(b.volume for b in co.bRepBodies)*1000})
    D.computeAll();issues=[]
    for i in range(D.timeline.count):
        en=D.timeline.item(i).entity
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:issues.append({'name':en.name,'message':en.errorOrWarningMessage})
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M04_straight_posts_secure_mounts.f3d')))
    D.exportManager.execute(D.exportManager.createSTEPExportOptions(str(OUT/'ECE445_M04_straight_posts_secure_mounts.step'),ROOT))
    (OUT/'assembly_report.json').write_text(json.dumps({'parts':parts,'references':refs,'timeline_items':D.timeline.count,'user_parameters':D.userParameters.count,'feature_errors':issues},indent=2))
    cam=APP.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;APP.activeViewport.camera=cam;APP.activeViewport.fit();APP.activeViewport.refresh();adsk.doEvents()
    print('M04 reference geometry, archive and STEP saved.')
except:
    (OUT/'references_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
