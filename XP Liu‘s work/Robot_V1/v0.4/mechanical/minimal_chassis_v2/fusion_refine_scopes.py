"""Scope cuts to their owning parts; close power-stop corner contacts."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v2')
try:
    app=c.Application.get();d=f.Design.cast(app.activeProduct);r=d.rootComponent;changes=[]
    cuts=[]
    for o in r.occurrences:
        for ex in o.component.features.extrudeFeatures:
            if ex.operation==f.FeatureOperations.CutFeatureOperation:cuts.append((ex.timelineObject.index,ex,o.component))
    for index,ex,co in sorted(cuts,key=lambda a:a[0]):
        ex.timelineObject.rollTo(True);ex.participantBodies=list(co.bRepBodies)
        changes.append({'feature':ex.name,'component':co.name})
    d.timeline.moveToEnd()
    base=next(o.component for o in r.occurrences if o.component.name=='01_BASE_flat_integral')
    for sk in base.sketches:
        if sk.name in ['Battery end datum profile','Converter end datum profile']:
            sk.timelineObject.rollTo(False)
            anchor=sk.sketchCurves.sketchLines.item(0).startSketchPoint
            before=anchor.geometry.asArray();anchor.isFixed=False;anchor.move(c.Vector3D.create(-.2,0,0));anchor.isFixed=True
            sk.sketchDimensions.item(0).parameter.expression='47 mm' if sk.name.startswith('Battery') else '43 mm'
            changes.append({'sketch':sk.name,'anchor_before_cm':before,'anchor_after_cm':anchor.geometry.asArray()})
    d.timeline.moveToEnd();d.computeAll()
    for o in r.occurrences:
        if o.component.name.startswith('REF_'):continue
        co=o.component
        for b in co.bRepBodies:b.name=co.name
        opt=d.exportManager.createSTLExportOptions(co,str(OUT/'stl_review_only'/(co.name+'.stl')));opt.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;d.exportManager.execute(opt)
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M02_complete_chassis.f3d')))
    (OUT/'scope_refinement.json').write_text(json.dumps(changes,indent=2));print('Cut scopes and power wall corners refined; meshes exported.')
except:
    (OUT/'refine_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
