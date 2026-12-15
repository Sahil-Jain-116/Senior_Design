"""Capture the PCB pose after dependent geometry regeneration."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v4')
try:
    exec(compile((OUT/'fusion_detail_guides.py').read_text(),'guides.py','exec'))
    app=c.Application.get();d=f.Design.cast(app.activeProduct);root=d.rootComponent
    pcb=next(o for o in root.occurrences if o.component.name.startswith('REF_PCB_ACTUAL'))
    m=pcb.transform2;t=m.translation;t.z=5.2;m.translation=t;pcb.transform2=m
    if d.snapshots.hasPendingSnapshot:d.snapshots.add()
    app.activeViewport.refresh();adsk.doEvents()
    d=f.Design.cast(app.activeProduct);root=d.rootComponent
    pcb=next(o for o in root.occurrences if o.component.name.startswith('REF_PCB_ACTUAL'))
    assert abs(pcb.transform2.translation.z-5.2)<1e-6
    candidates=list(pcb.component.bRepBodies)
    for child in pcb.component.allOccurrences:candidates.extend(list(child.bRepBodies))
    substrate=next(b for b in candidates if abs((b.boundingBox.maxPoint.x-b.boundingBox.minPoint.x)-14)<.01 and abs((b.boundingBox.maxPoint.y-b.boundingBox.minPoint.y)-12)<.01)
    bottom=substrate.boundingBox.minPoint;bottom.transformBy(pcb.transform2)
    assert abs(bottom.z-5.2)<.001
    for o in root.occurrences:
        if o.component.name.startswith('REF_PCB_140x120'):
            opt=d.exportManager.createSTLExportOptions(o.component,str(OUT/'reference_stl'/(o.component.name+'.stl')));d.exportManager.execute(opt)
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M04_straight_posts_secure_mounts.f3d')))
    d.exportManager.execute(d.exportManager.createSTEPExportOptions(str(OUT/'ECE445_M04_straight_posts_secure_mounts.step'),root))
    (OUT/'pcb_pose_verified.json').write_text(json.dumps({'transform':pcb.transform2.asArray(),'substrate_bottom_mm':bottom.z*10,'timeline':d.timeline.count},indent=2))
    app.activeViewport.refresh();adsk.doEvents()
    print('PCB pose captured and substrate bottom verified at52 mm.')
except:
    (OUT/'pose_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
