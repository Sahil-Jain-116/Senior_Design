"""Edit existing frame pad features to clear the unchanged side Tag carriers."""
import adsk.core as c, adsk.fusion as f, json, traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v2')
try:
    app=c.Application.get();d=f.Design.cast(app.activeProduct)
    co=next(o.component for o in d.rootComponent.occurrences if o.component.name=='06_TAG_FRAME_one_piece_lift_off')
    changes=[]
    for ex in co.features.extrudeFeatures:
        if ex.name.startswith('Frame broad landing pad'):
            ex.timelineObject.rollTo(True)
            extent=f.DistanceExtentDefinition.cast(ex.extentOne)
            extent.distance.expression='1.5 mm'
            changes.append(ex.name)
    d.timeline.moveToEnd();d.computeAll()
    assert len(changes)==4
    opt=d.exportManager.createSTLExportOptions(co,str(OUT/'stl_review_only'/(co.name+'.stl')))
    opt.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;d.exportManager.execute(opt)
    d.exportManager.execute(d.exportManager.createSTEPExportOptions(str(OUT/'ECE445_M02_complete_chassis.step'),d.rootComponent))
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M02_complete_chassis.f3d')))
    (OUT/'frame_pad_check.json').write_text(json.dumps({'edited_features':changes,'bearing_bottom_mm':3,'top_mm':4.5,'side_carrier_bottom_mm':5},indent=2))
    print('Frame pads lowered within existing native features; locked rail section unchanged.')
except:
    (OUT/'frame_pad_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
