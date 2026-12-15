"""Clear vendor side bosses and retain the original Tag bearing surface."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v4')
try:
    exec((OUT/'fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    base=next(o.component for o in ROOT.occurrences if o.component.name=='01_BASE_flat_integral')
    frame=next(o.component for o in ROOT.occurrences if o.component.name=='06_TAG_FRAME_one_piece_lift_off')
    for ex in base.features.extrudeFeatures:
        if ex.name.startswith('Frame locating tenon'):
            sk=ex.profile.parentSketch
            if sk.sketchCurves.sketchLines.item(0).startSketchPoint.geometry.y>20:
                f.DistanceExtentDefinition.cast(ex.extentOne).distance.expression='0.4 mm'
    # These holes are outside the Tag carrier face, so the original bearing
    # surface and sliding lips are retained; do not recut the rear locator holes.
    for side in [-1,1]:
        for yy in [-125,145]:rect(frame,'External retention slot after rail construction',side*134-.7,yy-7,1.4,4,.25,6,'cut')
    for side in [-1,1]:
        co=next(o.component for o in ROOT.occurrences if o.component.name=='07_MOTOR_'+('left'if side>0 else 'right')+'_snap_cover')
        pi=co.constructionPlanes.createInput();pi.setByOffset(co.yZConstructionPlane,val(side*97+127));pl=co.constructionPlanes.add(pi);pl.isLightBulbOn=False
        sk=co.sketches.add(pl);sk.name='Vendor side boss clearance'
        pt=sk.modelToSketchSpace(p(side*97+127,83.1595519623,18.55));sk.sketchCurves.sketchCircles.addByCenterRadius(pt,.265)
        ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation);ii.setSymmetricExtent(val(1.3),True);ii.participantBodies=list(co.bRepBodies);co.features.extrudeFeatures.add(ii).name='Blind round relief for vendor gearbox boss';sk.isVisible=False
    D.computeAll();APP.activeViewport.refresh();adsk.doEvents();ROOT=D.rootComponent
    parts=[]
    for o in ROOT.occurrences:
        co=o.component
        if co.name.startswith('REF_'):continue
        assert co.bRepBodies.count==1,co.name
        parts.append({'part':co.name,'bodies':1,'volume_mm3':co.bRepBodies.item(0).volume*1000})
        if co.name.startswith(('01_','06_','07_')):
            op=D.exportManager.createSTLExportOptions(co,str(OUT/'stl_review_only'/(co.name+'.stl')));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(op)
    (OUT/'final_parts.json').write_text(json.dumps(parts,indent=2));print('Vendor boss reliefs and rear locator clearance completed.')
except:
    (OUT/'fit_corrections_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
