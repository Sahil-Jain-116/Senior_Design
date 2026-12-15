"""Reopen native archive and check nominal mounting faces."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/power_fit_v2')
try:
    app=c.Application.get()
    doc=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(P/'ECE445_POWER_FIT_V2.f3d')))
    doc.name='ECE445 POWER FIT V2 - verified native trial mounts'
    d=f.Design.cast(app.activeProduct);r=d.rootComponent
    app.activeViewport.refresh();adsk.doEvents();d.computeAll()
    issues=[]
    for i in range(d.timeline.count):
        en=d.timeline.item(i).entity
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:issues.append({'name':en.name,'message':en.errorOrWarningMessage})
    hits=[]
    for part,ref in [('PF01','REF_BATTERY'),('PF02','REF_CONVERTER')]:
        a=next(o for o in r.occurrences if o.component.name.startswith(part));b=next(o for o in r.occurrences if o.component.name.startswith(ref))
        ents=c.ObjectCollection.create();ents.add(a);ents.add(b);inp=d.createInterferenceInput(ents);inp.areCoincidentFacesIncluded=False
        result=d.analyzeInterference(inp)
        if result:
            for j in range(result.count):
                v=result.item(j).interferenceBody.volume*1000
                if v>.001:hits.append({'part':part,'volume_mm3':v})
    (P/'reopen_verification.json').write_text(json.dumps({'native_reopened':True,'feature_errors':issues,'nominal_hardware_interferences':hits,'scope':'Footprint and metal plate only. Actual battery assembly and converter electronics, clip spring behavior and printed fit require physical test.'},indent=2))
    cam=app.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh()
    print('POWER FIT reopened: feature issues',len(issues),'nominal plate overlaps',len(hits))
except:
    (P/'verify_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
