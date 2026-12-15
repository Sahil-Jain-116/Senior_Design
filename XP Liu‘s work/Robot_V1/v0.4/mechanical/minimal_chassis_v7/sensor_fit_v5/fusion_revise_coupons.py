"""Native V5 fit coupons; preserve the V4 chassis and submitted print job."""
from pathlib import Path
import adsk.core as c, adsk.fusion as f, json, traceback
Q=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/sensor_fit_v5')
try:
    app=c.Application.get()
    doc=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(Q.parent/'sensor_fit_v4/ECE445_SENSOR_FIT_V4.f3d')))
    doc.name='ECE445 SENSOR FIT V5 - ToF25.9x1.5 CAM27.3x1.0 - trial'
    d=f.Design.cast(app.activeProduct);d.designType=f.DesignTypes.ParametricDesignType
    def value(v):return c.ValueInput.createByString(str(v)+' mm')
    def pt(x,y):return c.Point3D.create(x/10,y/10,0)
    rows=[]
    for prefix,center,board_w,bottom,grip,lip,reduction,gap in [
        ('11_',16.4,25.4,20,12,.5,.1,1.5),
        ('12_',66.2,27,12,8,4,.3,1.0)]:
        occ=next(o for o in d.rootComponent.occurrences if o.component.name.startswith(prefix))
        co=occ.component
        label='tof' if prefix=='11_' else 'cam'
        d.userParameters.add(label+'_slot_width',value(board_w+.6-reduction),'mm','User-requested total lateral clear width')
        d.userParameters.add(label+'_slot_thickness',value(gap),'mm','User-requested trial gap; CAM conflicts with prior nominal1.5 mm PCB')
        def add_rect(name,x,y,w,h):
            pi=co.constructionPlanes.createInput();pi.setByOffset(co.xYConstructionPlane,value(bottom));plane=co.constructionPlanes.add(pi)
            sk=co.sketches.add(plane);sk.name=name+' profile'
            sk.sketchCurves.sketchLines.addTwoPointRectangle(pt(x,y),pt(x+w,y+h))
            inp=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.JoinFeatureOperation)
            inp.setDistanceExtent(False,value(grip));ex=co.features.extrudeFeatures.add(inp);ex.name=name
            sk.isVisible=False;plane.isLightBulbOn=False
        half=(board_w+.6)/2
        add_rect('V5 '+label+' left lateral bearing',center-half,0,reduction/2,6)
        add_rect('V5 '+label+' right lateral bearing',center+half-reduction/2,0,reduction/2,6)
        delta=(1.6-gap)/2
        for side in [-1,1]:
            xx=center+board_w/2-lip if side>0 else center-board_w/2-2.3
            add_rect('V5 '+label+' front thickness bearing',xx,2.2,lip+2.3,delta)
            add_rect('V5 '+label+' rear thickness bearing',xx,3.8-delta,lip+2.3,delta)
        assert co.bRepBodies.count==1 and co.bRepBodies.item(0).isSolid
        rows.append(dict(part=co.name,slot_width_mm=board_w+.6-reduction,slot_thickness_mm=gap,nominal_pcb_thickness_mm=1.5,physical_fit_validated=False))
    d.computeAll()
    errors=[]
    for i in range(d.timeline.count):
        e=d.timeline.item(i).entity
        if e and hasattr(e,'healthState') and e.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:errors.append(e.name)
    assert not errors,errors
    (Q/'stl').mkdir(exist_ok=True)
    for occ in d.rootComponent.occurrences:
        opts=d.exportManager.createSTLExportOptions(occ,str(Q/'stl'/(occ.component.name+'.stl')))
        opts.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;d.exportManager.execute(opts)
    archive=Q/'ECE445_SENSOR_FIT_V5.f3d'
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(archive)))
    d.exportManager.execute(d.exportManager.createSTEPExportOptions(str(Q/'ECE445_SENSOR_FIT_V5.step'),d.rootComponent))
    reopened=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(archive)))
    reopened.name=doc.name
    check=f.Design.cast(app.activeProduct)
    assert check.rootComponent.occurrences.count==2
    assert all(o.component.bRepBodies.count==1 and o.component.bRepBodies.item(0).isSolid for o in check.rootComponent.occurrences)
    cam=app.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;app.activeViewport.camera=cam
    app.activeViewport.fit();app.activeViewport.refresh()
    (Q/'native_revision.json').write_text(json.dumps(dict(parts=rows,feature_errors=errors,archive_reopened=True,chassis_updated=False,print_submitted=False),indent=2))
    print('V5 sensor coupons exported and reopened. ToF25.9x1.5 mm; ESP27.3x1.0 mm. No printer actions.')
except:
    (Q/'build_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
