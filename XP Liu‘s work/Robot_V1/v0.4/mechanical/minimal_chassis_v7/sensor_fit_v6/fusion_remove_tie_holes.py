"""Remove obsolete tie paths from the user's latest V5 sensor fit coupons."""
from pathlib import Path
import adsk.core as c,adsk.fusion as f,json,traceback
Q=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/sensor_fit_v6')
try:
    app=c.Application.get()
    doc=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(Q.parent/'sensor_fit_v5/ECE445_SENSOR_FIT_V5.f3d')))
    doc.name='ECE445 SENSOR FIT V6 - no tie holes - ToF25.9x1.5 CAM27.3x1.0'
    d=f.Design.cast(app.activeProduct);rows=[]
    for prefix,center,pitch,bottom in [('11_',16.4,10.16,20),('12_',66.2,8,12)]:
        occ=next(o for o in d.rootComponent.occurrences if o.component.name.startswith(prefix));co=occ.component
        before=co.bRepBodies.item(0).volume*1000
        for side in [-1,1]:
            for name,y,depth,height in [('vertical tie hole',.5,1.4,bottom),('rear tie return',9,3,3)]:
                x=center+side*pitch-1.25
                sk=co.sketches.add(co.xYConstructionPlane);sk.name='V6 close '+name+' profile'
                sk.sketchCurves.sketchLines.addTwoPointRectangle(c.Point3D.create(x/10,y/10,0),c.Point3D.create((x+2.5)/10,(y+depth)/10,0))
                inp=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.JoinFeatureOperation)
                inp.setDistanceExtent(False,c.ValueInput.createByString(str(height)+' mm'))
                co.features.extrudeFeatures.add(inp).name='V6 remove '+name;sk.isVisible=False
        assert co.bRepBodies.count==1 and co.bRepBodies.item(0).isSolid
        increase=co.bRepBodies.item(0).volume*1000-before
        assert abs(increase-(2*2.5*1.4*bottom+2*2.5*3*3))<.001,increase
        rows.append(dict(part=co.name,filled_volume_mm3=increase,removed_vertical_holes=2,removed_return_holes=2))
    d.computeAll()
    errors=[d.timeline.item(i).entity.name for i in range(d.timeline.count) if d.timeline.item(i).entity and hasattr(d.timeline.item(i).entity,'healthState') and d.timeline.item(i).entity.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState]
    assert not errors,errors
    (Q/'stl').mkdir(exist_ok=True)
    for occ in d.rootComponent.occurrences:
        opts=d.exportManager.createSTLExportOptions(occ,str(Q/'stl'/(occ.component.name+'.stl')));opts.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;d.exportManager.execute(opts)
    archive=Q/'ECE445_SENSOR_FIT_V6.f3d'
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(archive)))
    d.exportManager.execute(d.exportManager.createSTEPExportOptions(str(Q/'ECE445_SENSOR_FIT_V6.step'),d.rootComponent))
    reopened=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(archive)));reopened.name=doc.name
    check=f.Design.cast(app.activeProduct)
    assert check.rootComponent.occurrences.count==2
    assert all(o.component.bRepBodies.count==1 and o.component.bRepBodies.item(0).isSolid for o in check.rootComponent.occurrences)
    cam=app.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;app.activeViewport.camera=cam
    app.activeViewport.fit();app.activeViewport.refresh()
    (Q/'native_revision.json').write_text(json.dumps(dict(parts=rows,feature_errors=errors,archive_reopened=True,slot_dimensions_unchanged_from_v5=True,chassis_updated=False),indent=2))
    print('V6: two vertical tie holes and two rear returns removed from each coupon; V5 slots preserved.')
except:
    (Q/'build_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
