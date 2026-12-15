"""Reopen the delivered native archive and leave the final assembly visible."""
from pathlib import Path
import adsk.core as c, adsk.fusion as f, adsk, json, traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v8')
try:
    app=c.Application.get()
    doc=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(P/'ECE445_M08_fit_revision.f3d')))
    doc.name='ECE445 M08 - final fit revision'
    d=f.Design.cast(app.activeProduct)
    d.activateRootComponent()
    d.computeAll()
    parts={o.component.name:o.component.bRepBodies.count for o in d.rootComponent.occurrences if not o.component.name.startswith('REF_')}
    assert len(parts)==7 and all(v==1 for v in parts.values()),parts
    errors=[]
    for i in range(d.timeline.count):
        en=d.timeline.item(i).entity
        if en and getattr(en,'isSuppressed',False):continue
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:
            errors.append({'name':en.name,'message':en.errorOrWarningMessage})
    assert not errors,errors
    cam=app.activeViewport.camera
    cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation
    cam.isFitView=True
    app.activeViewport.camera=cam
    app.activeViewport.fit();app.activeViewport.refresh()
    (P/'reopened_archive_verification.json').write_text(json.dumps({'archive':'ECE445_M08_fit_revision.f3d','parts':parts,'feature_errors':errors,'root_active':d.isRootComponentActive},indent=2))
    print('M08 archive reopened successfully: seven solid components, no feature errors')
except:
    (P/'reopen_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
