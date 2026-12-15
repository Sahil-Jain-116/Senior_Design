"""Reopen the exported archive and verify the persisted native model."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v1')
try:
    app=c.Application.get();opt=app.importManager.createFusionArchiveImportOptions(str(OUT/'ECE445_M01B_clean_chassis.f3d'))
    doc=app.importManager.importToNewDocument(opt);d=f.Design.cast(app.activeProduct);r=d.rootComponent
    report={'document':doc.name,'timeline':d.timeline.count,'parameters':d.userParameters.count,'occurrences':[]}
    for o in r.occurrences:
        report['occurrences'].append({'name':o.component.name,'bodies':o.component.bRepBodies.count,'transform':o.transform2.asArray(),'visible':o.isLightBulbOn})
    (OUT/'fusion_reopen_check.json').write_text(json.dumps(report,indent=2))
    cam=app.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh();adsk.doEvents()
    print('Reopened native archive:',d.timeline.count,'timeline items;',d.userParameters.count,'user parameters')
except:print(traceback.format_exc());(OUT/'fusion_reopen_error.txt').write_text(traceback.format_exc())
