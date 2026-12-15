"""Use two front locators; rear ears support without approaching Tag stops."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v4')
try:
    app=c.Application.get();d=f.Design.cast(app.activeProduct);r=d.rootComponent
    base=next(o.component for o in r.occurrences if o.component.name=='01_BASE_flat_integral')
    frame=next(o.component for o in r.occurrences if o.component.name=='06_TAG_FRAME_one_piece_lift_off')
    for ex in frame.features.extrudeFeatures:
        if ex.name in ['External retention slot after rail construction','External retention slot after rail construction (2)']:ex.isSuppressed=True
        elif ex.name.startswith('Frame locating through clearance') and ex.profile.parentSketch.sketchCurves.sketchLines.item(0).startSketchPoint.geometry.y>20:ex.isSuppressed=True
    for ex in base.features.extrudeFeatures:
        if ex.name.startswith('Frame locating tenon') and ex.profile.parentSketch.sketchCurves.sketchLines.item(0).startSketchPoint.geometry.y>20:ex.isSuppressed=True
    d.computeAll();app.activeViewport.refresh();adsk.doEvents();r=d.rootComponent
    for o in r.occurrences:
        if o.component.name.startswith(('01_','06_')):
            assert o.component.bRepBodies.count==1
            op=d.exportManager.createSTLExportOptions(o.component,str(OUT/'stl_review_only'/(o.component.name+'.stl')));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;d.exportManager.execute(op)
    (OUT/'frame_locator_update.json').write_text(json.dumps({'front_locators':2,'rear_locators':0,'bearing_ears':4,'retention_ties':4,'reason':'Two widely spaced front locators constrain XY/yaw. Rear ears and ties support and retain without changing the locked Tag bottom bearing surface.'},indent=2))
    print('Frame finished: two front locators, four direct-bearing ears, four external ties.')
except:
    (OUT/'finish_frame_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
