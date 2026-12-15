"""Recess the right caster pin head beside the converter's integral side stop."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v6')
try:
    app=c.Application.get();d=f.Design.cast(app.activeProduct);r=d.rootComponent
    assert 'M06' in app.activeDocument.name
    base=next(o.component for o in r.occurrences if o.component.name=='01_BASE_flat_integral')
    pi=base.constructionPlanes.createInput();pi.setByOffset(base.yZConstructionPlane,c.ValueInput.createByString('163.45 mm'));pl=base.constructionPlanes.add(pi);pl.isLightBulbOn=False
    sk=base.sketches.add(pl);sk.name='Right caster pin head local clearance'
    pt=sk.modelToSketchSpace(c.Point3D.create(16.345,26.1,.6));sk.sketchCurves.sketchCircles.addByCenterRadius(pt,.17)
    ii=base.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation);ii.setSymmetricExtent(c.ValueInput.createByString('1.1 mm'),True);ii.participantBodies=list(base.bRepBodies)
    base.features.extrudeFeatures.add(ii).name='Caster head clearance without changing converter seat';sk.isVisible=False
    assert base.bRepBodies.count==1
    app.activeViewport.refresh();adsk.doEvents()
    op=d.exportManager.createSTLExportOptions(base,str(P/'stl_review_only/01_BASE_flat_integral.stl'));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;d.exportManager.execute(op)
    pcb=next(o for o in r.occurrences if o.component.name.startswith('REF_PCB_ACTUAL'));assert abs(pcb.transform2.translation.z-5.2)<1e-6
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(P/'ECE445_M06_integral_tag_shell_filament_pins.f3d')))
    d.exportManager.execute(d.exportManager.createSTEPExportOptions(str(P/'ECE445_M06_integral_tag_shell_filament_pins.step'),r))
    (P/'caster_head_clearance.json').write_text(json.dumps({'recess_diameter_mm':3.4,'recess_axis_length_mm':1.1,'center_review_mm':[36.45,116,6],'converter_nominal_face_X_mm':38},indent=2))
    print('Right caster head recess completed; final M06 exports updated.')
except:
    (P/'caster_head_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
