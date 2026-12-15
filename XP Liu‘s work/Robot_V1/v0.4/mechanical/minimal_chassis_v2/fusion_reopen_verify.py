"""Verify persistence by importing the final native archive into a new document."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v2')
try:
    app=c.Application.get()
    doc=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(OUT/'ECE445_M02_complete_chassis.f3d')))
    d=f.Design.cast(app.activeProduct);r=d.rootComponent
    report={'document':doc.name,'timeline':d.timeline.count,'parameters':d.userParameters.count,'occurrences':[],'feature_errors':[]}
    for o in r.occurrences:
        report['occurrences'].append({'name':o.component.name,'bodies':o.component.bRepBodies.count,'transform':o.transform2.asArray(),'visible':o.isLightBulbOn})
    for i in range(d.timeline.count):
        en=d.timeline.item(i).entity
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:report['feature_errors'].append({'name':en.name,'message':en.errorOrWarningMessage})
    assert len([o for o in report['occurrences'] if not o['name'].startswith('REF_')])==9
    assert not report['feature_errors']
    (OUT/'fusion_reopen_check.json').write_text(json.dumps(report,indent=2))
    cam=app.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh();adsk.doEvents()
    print('Verified persisted final archive:',d.timeline.count,'timeline items;',d.userParameters.count,'user parameters; 9 printed components.')
except:
    (OUT/'fusion_reopen_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
