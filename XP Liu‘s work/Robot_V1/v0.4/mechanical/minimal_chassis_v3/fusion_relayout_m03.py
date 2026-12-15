"""Revise native M02 features: raised front PCB and rear power, motor plug access."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v3')
OLD=OUT.parent/'minimal_chassis_v2'
try:
    exec((OUT/'fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get()
    doc=APP.importManager.importToNewDocument(APP.importManager.createFusionArchiveImportOptions(str(OLD/'ECE445_M02_complete_chassis.f3d')))
    doc.name='ECE445 M03 - front PCB above motors - rear power'
    D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    base=next(o.component for o in ROOT.occurrences if o.component.name=='01_BASE_flat_integral')
    changes=[]
    D.userParameters.itemByName('pcb_bottom').expression='48 mm'
    work=[]
    for sk in base.sketches:
        n=sk.name
        if n.startswith(('PCB corner seat','PCB locator','PCB edge tie slot','Battery ','Converter ','Continuous shallow rib')):work.append(sk)
    for sk in sorted(work,key=lambda q:q.timelineObject.index):
        sk.timelineObject.rollTo(False)
        if sk.name.startswith('Continuous shallow rib'):
            sk.sketchDimensions.item(1).parameter.expression='94 mm';changes.append({'name':sk.name,'rib_length_mm':94});continue
        anchor=sk.sketchCurves.sketchCircles.item(0).centerSketchPoint if sk.sketchCurves.sketchCircles.count else sk.sketchCurves.sketchLines.item(0).startSketchPoint
        before=anchor.geometry.asArray();xx=before[0]*10-127;yy=before[1]*10-145
        if sk.name.startswith('Battery '):dx,dy=-31,136
        elif sk.name.startswith('Converter '):dx,dy=22,145
        else:
            dx,dy=-8,-92
            if sk.name.startswith('PCB corner seat') and yy<70:dy-=8
            if sk.name.startswith('PCB edge tie slot'):dx+=11 if xx<0 else -11
        anchor.isFixed=False;assert anchor.move(c.Vector3D.create(dx/10,dy/10,0));anchor.isFixed=True
        changes.append({'name':sk.name,'delta_mm':[dx,dy],'before_cm':before,'after_cm':anchor.geometry.asArray()})
    D.timeline.moveToEnd()
    # The two front columns finish4 mm below board; an8 mm overhang reaches holes.
    for ex in base.features.extrudeFeatures:
        if ex.name.startswith('PCB corner seat'):
            sk=ex.profile.parentSketch;yy=sk.sketchCurves.sketchLines.item(0).startSketchPoint.geometry.y*10-145
            if yy<0:
                ex.timelineObject.rollTo(True)
                f.DistanceExtentDefinition.cast(ex.extentOne).distance.expression='pcb_bottom-4 mm-floor_t'
    D.timeline.moveToEnd();D.computeAll()
    for x in [-66,66]:rect(base,'PCB short offset bearing cap',x-4,-84,8,16,'pcb_bottom-4 mm',4)
    # Preserve the frame-reaching USB sweep after centering the PCB.
    usb=next(o.component for o in ROOT.occurrences if o.component.name=='REF_CLEAR_J21')
    sk=usb.sketches.item(0);sk.timelineObject.rollTo(False)
    sk.sketchDimensions.item(0).parameter.expression='64.195 mm'
    D.timeline.moveToEnd()
    moved=[]
    for o in ROOT.occurrences:
        n=o.component.name;delta=None
        if n.startswith(('REF_PCB_','REF_CLEAR_')):delta=(-8,-92,30)
        elif n.startswith('REF_BATTERY'):delta=(-31,136,0)
        elif n.startswith('REF_CONVERTER'):delta=(22,145,0)
        if delta:
            m=o.transform2;t=m.translation;m.translation=c.Vector3D.create(t.x+delta[0]/10,t.y+delta[1]/10,t.z+delta[2]/10);o.transform2=m
            moved.append({'name':n,'delta_mm':delta,'transform':m.asArray()})
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    access=json.loads((OUT/'pcb_connector_service.json').read_text())
    for row in access['service_volumes']:
        if not row['name'].startswith('CLEAR_MOTOR_PLUG_'):continue
        co=comp('REF_'+row['name']);a=row['min_mm'];b=row['max_mm']
        rect(co,row['purpose'],a[0],a[1],b[0]-a[0],b[1]-a[1],a[2],b[2]-a[2])
        for body in co.bRepBodies:body.name=co.name
        PARTS[-1].isLightBulbOn=False;co.description=row['status']
    D.computeAll();parts=[];refs=[];issues=[]
    for o in ROOT.occurrences:
        co=o.component
        if co.name.startswith('REF_'):
            refs.append({'name':co.name,'transform':o.transform2.asArray()})
            if not co.name.startswith(('REF_CLEAR_','REF_FIT0450','REF_PCB_ACTUAL')):
                opts=D.exportManager.createSTLExportOptions(co,str(OUT/'reference_stl'/(co.name+'.stl')));opts.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(opts)
            if co.name.startswith(('REF_CLEAR_','REF_PCB_140x120')):o.isLightBulbOn=False
        else:
            assert co.bRepBodies.count==1 and co.bRepBodies.item(0).isSolid,co.name
            co.description='M03 raised front PCB/rear power; see README.txt. Physical cable fit untested.'
            parts.append({'name':co.name,'bodies':co.bRepBodies.count,'volume_mm3':co.bRepBodies.item(0).volume*1000})
            opts=D.exportManager.createSTLExportOptions(co,str(OUT/'stl_review_only'/(co.name+'.stl')));opts.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(opts)
    for i in range(D.timeline.count):
        en=D.timeline.item(i).entity
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:issues.append({'name':en.name,'message':en.errorOrWarningMessage})
    (OUT/'native_revision_report.json').write_text(json.dumps({'sketch_changes':changes,'moved_references':moved,'parts':parts,'references':refs,'feature_errors':issues,'timeline':D.timeline.count},indent=2))
    assert not issues,issues
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M03_front_PCB_rear_power.f3d')))
    D.exportManager.execute(D.exportManager.createSTEPExportOptions(str(OUT/'ECE445_M03_front_PCB_rear_power.step'),ROOT))
    cam=APP.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isSmoothTransition=False;cam.isFitView=True;APP.activeViewport.camera=cam;APP.activeViewport.fit();APP.activeViewport.refresh()
    print('M03 native layout saved: PCB bottom48; rear power; two inward30 mm motor plug corridors.')
except:
    (OUT/'relayout_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
