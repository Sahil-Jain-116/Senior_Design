"""Export M08 geometry without altering previous released archives."""
import adsk.core as c,adsk.fusion as f,adsk,json
from pathlib import Path
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v8')
app=c.Application.get();d=f.Design.cast(app.activeProduct);r=d.rootComponent
assert app.activeDocument.name.startswith('ECE445 M08')
base=next(o.component for o in r.occurrences if o.component.name.startswith('01_'))
if not any(e.name.startswith('M08 motor') for e in base.features.extrudeFeatures):
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(P/'M08_phone_PCB_checkpoint.f3d')))
    print('Intermediate phone/PCB checkpoint saved; final mount revision follows')
else:
    d.activateRootComponent()
    for o in r.occurrences:
        if not o.component.name.startswith('REF_'):o.opacity=1.0
    current_names={o.component.name for o in r.occurrences}
    for folder in ['stl_assembly','reference_stl']:
        for path in (P/folder).glob('*.stl'):
            if path.stem not in current_names:
                history=P/'history_intermediate_exports'/folder
                history.mkdir(parents=True,exist_ok=True)
                path.replace(history/path.name)
    exec(compile((P/'fusion_export_pose_manifest.py').read_text(),'M08_poses','exec'))
    for o in r.occurrences:
        name=o.component.name
        if not name.startswith('REF_'):
            assert o.component.bRepBodies.count==1 and o.component.bRepBodies.item(0).isSolid,name
        folder='reference_stl' if name.startswith('REF_') else 'stl_assembly'
        op=d.exportManager.createSTLExportOptions(o,str(P/folder/(name+'.stl')))
        op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh if folder=='stl_assembly' else f.MeshRefinementSettings.MeshRefinementMedium
        d.exportManager.execute(op)
    if d.snapshots.hasPendingSnapshot:d.snapshots.add()
    d.computeAll()
    d.exportManager.execute(d.exportManager.createSTEPExportOptions(str(P/'ECE445_M08_fit_revision.step'),r))
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(P/'ECE445_M08_fit_revision.f3d')))
    cam=app.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh()
    exec(compile((P/'fusion_check.py').read_text(),'M08_check','exec'))
    print('M08 exported and checked')
