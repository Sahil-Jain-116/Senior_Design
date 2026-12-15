"""Export verified native assembly, then reopen archive and check persisted poses."""
import adsk.core as c, adsk.fusion as f,adsk,json,traceback
from pathlib import Path
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_b')
try:
    app=c.Application.get();d=f.Design.cast(app.activeProduct);r=d.rootComponent
    assert 'M07' in app.activeDocument.name
    exec(compile((P/'fusion_export_pose_manifest.py').read_text(),'M07_poses.py','exec'))
    printed=[o for o in r.occurrences if not o.component.name.startswith('REF_')]
    assert len(printed)==13
    for o in printed:
        assert o.component.bRepBodies.count==1 and o.component.bRepBodies.item(0).isSolid,o.component.name
        op=d.exportManager.createSTLExportOptions(o,str(P/'stl_assembly'/(o.component.name+'.stl')))
        op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;d.exportManager.execute(op)
    for o in r.occurrences:
        if o.component.name.startswith('REF_'):
            op=d.exportManager.createSTLExportOptions(o,str(P/'reference_stl'/(o.component.name+'.stl')))
            op.meshRefinement=f.MeshRefinementSettings.MeshRefinementMedium;d.exportManager.execute(op)
    if d.snapshots.hasPendingSnapshot:d.snapshots.add()
    d.computeAll()
    d.exportManager.execute(d.exportManager.createSTEPExportOptions(str(P/'ECE445_M07B_central_battery.step'),r))
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(P/'ECE445_M07B_central_battery.f3d')))
    reopened=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(P/'ECE445_M07B_central_battery.f3d')))
    reopened.name='ECE445 M07B - exterior strap grooves - supported hooks'
    cam=app.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh();adsk.doEvents()
    exec(compile((P/'fusion_check.py').read_text(),'M07_reopen_check.py','exec'))
    (P/'reopened_native_checks.json').write_text((P/'native_checks.json').read_text())
    print('M07 local Fusion archive reopened and rechecked. No printer actions.')
except:
    (P/'export_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
