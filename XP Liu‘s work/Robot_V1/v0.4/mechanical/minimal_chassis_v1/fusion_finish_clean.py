"""Revise named sketch dimensions after native fit inspection, then export."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v1')
try:
    app=c.Application.get();design=f.Design.cast(app.activeProduct);root=design.rootComponent
    for o in root.occurrences:
        for sk in o.component.sketches:
            if sk.name=='Broad gearbox bearing profile':sk.sketchDimensions.item(1).parameter.expression='36.5 mm'
            if sk.name=='Broad caster flange bearing roof profile':sk.sketchDimensions.item(1).parameter.expression='39 mm'
    design.computeAll()
    report=[];errors=[]
    for o in root.occurrences:
        if o.component.name.startswith('REF_'):continue
        co=o.component
        report.append({'name':co.name,'bodies':co.bRepBodies.count,'all_solid':all(b.isSolid for b in co.bRepBodies),'volume_mm3':sum(b.volume for b in co.bRepBodies)*1000,'features':co.features.count})
        opts=design.exportManager.createSTLExportOptions(co,str(OUT/'stl_review_only'/(co.name+'.stl')));opts.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;design.exportManager.execute(opts)
    for i in range(design.timeline.count):
        en=design.timeline.item(i).entity
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:errors.append({'name':en.name,'message':en.errorOrWarningMessage})
    design.exportManager.execute(design.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M01B_clean_chassis.f3d')))
    (OUT/'fusion_build_report.json').write_text(json.dumps({'parts':report,'timeline_items':design.timeline.count,'feature_errors':errors,'legacy_chassis_imports':0,'official_motor_references':2,'status':'INTERFACE REVIEW - not production release'},indent=2))
    cam=app.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh();adsk.doEvents()
    print('Revised dimensions and exported native archive. Capture image after viewport refresh.')
except:
    (OUT/'fusion_finish_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
