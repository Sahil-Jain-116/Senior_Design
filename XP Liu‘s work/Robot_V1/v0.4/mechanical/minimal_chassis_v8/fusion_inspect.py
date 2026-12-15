"""Load a separate M08 working document and inspect existing interfaces."""
from pathlib import Path
import adsk.core as c, adsk.fusion as f, adsk, json, traceback
P=Path(__file__).parent if '__file__' in globals() else Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v8')
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v8')
try:
    app=c.Application.get()
    source=P.parent/'minimal_chassis_v7/approved_layout_b/ECE445_M07B_central_battery.f3d'
    doc=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(source)))
    doc.name='ECE445 M08 - fit revisions - working copy'
    d=f.Design.cast(app.activeProduct)
    rows=[]
    for o in d.rootComponent.occurrences:
        co=o.component
        if co.name.startswith(('01_','02_','03_','07_')):
            rows.append({'component':co.name,'features':[{'name':e.name,'type':e.objectType,'suppressed':getattr(e,'isSuppressed',False)} for e in co.features],'parameters':[{'name':p.name,'expression':p.expression,'role':p.role,'created_by':p.createdBy.name if p.createdBy else None} for p in co.modelParameters]})
    (P/'source_features.json').write_text(json.dumps(rows,indent=2))
    (P/'source_parameters.json').write_text(json.dumps([{ 'name':p.name,'expression':p.expression,'comment':p.comment} for p in d.userParameters],indent=2))
    cam=app.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh()
    (P/'inspection_finished.txt').write_text('M07B imported into separate M08 working document.')
except:
    (P/'inspection_error.txt').write_text(traceback.format_exc())
    print(traceback.format_exc())
