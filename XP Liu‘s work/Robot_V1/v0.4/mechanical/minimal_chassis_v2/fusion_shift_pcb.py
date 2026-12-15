"""Shift native PCB locating sketches8 mm left for rear harness clearance."""
import adsk.core as c,adsk.fusion as f,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v2')
try:
    app=c.Application.get();d=f.Design.cast(app.activeProduct)
    base=next(o.component for o in d.rootComponent.occurrences if o.component.name=='01_BASE_flat_integral')
    sketches=sorted([s for s in base.sketches if s.name.startswith(('PCB corner seat','PCB locator','PCB edge tie slot'))],key=lambda s:s.timelineObject.index)
    changes=[]
    for sk in sketches:
        sk.timelineObject.rollTo(False)
        anchor=sk.sketchCurves.sketchCircles.item(0).centerSketchPoint if sk.sketchCurves.sketchCircles.count else sk.sketchCurves.sketchLines.item(0).startSketchPoint
        before=anchor.geometry.asArray();anchor.isFixed=False
        assert anchor.move(c.Vector3D.create(.8,0,0))
        anchor.isFixed=True;after=anchor.geometry.asArray()
        assert abs(after[0]-before[0]-.8)<1e-6
        changes.append({'sketch':sk.name,'before_cm':before,'after_cm':after})
    d.timeline.moveToEnd();d.computeAll()
    for o in d.rootComponent.occurrences:
        if o.component.name.startswith('REF_'):continue
        opt=d.exportManager.createSTLExportOptions(o.component,str(OUT/'stl_review_only'/(o.component.name+'.stl')));opt.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;d.exportManager.execute(opt)
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M02_complete_chassis.f3d')))
    (OUT/'pcb_shift_check.json').write_text(json.dumps(changes,indent=2));print('PCB locating geometry shifted8 mm vehicle-left.')
except:
    (OUT/'pcb_shift_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
