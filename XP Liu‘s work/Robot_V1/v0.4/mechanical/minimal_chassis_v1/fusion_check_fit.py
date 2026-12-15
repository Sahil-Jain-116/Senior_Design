"""Read-only native interference and body-connectivity check."""
import adsk.core as c, adsk.fusion as f, json, traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v1')
try:
    app=c.Application.get();design=f.Design.cast(app.activeProduct);root=design.rootComponent
    groups=list(root.occurrences);checks=[];bounds=[]
    for o in groups:
        box=o.boundingBox
        bounds.append({'name':o.component.name,'min_mm':[v*10 for v in box.minPoint.asArray()],'max_mm':[v*10 for v in box.maxPoint.asArray()]})
    for i,a in enumerate(groups):
        if a.component.name.startswith('REF_'):continue
        for b in groups[i+1:]:
            entities=c.ObjectCollection.create();entities.add(a);entities.add(b)
            inp=design.createInterferenceInput(entities);inp.areCoincidentFacesIncluded=False
            result=design.analyzeInterference(inp)
            if result:
                for k in range(result.count):
                    r=result.item(k);volume=r.interferenceBody.volume*1000
                    if a.component.name not in [r.entityOne.name,r.entityTwo.name]:continue
                    if volume>0.005:
                        box=r.interferenceBody.boundingBox
                        checks.append({'a':a.component.name,'b':b.component.name,'actual_names':[r.entityOne.name,r.entityTwo.name],'volume_mm3':volume,'min_mm':[v*10 for v in box.minPoint.asArray()],'max_mm':[v*10 for v in box.maxPoint.asArray()]})
    report={'interferences':checks,'bounds':bounds,'scope':'Printed components and official motor references only; other hardware absent, no full-assembly clearance claim.'}
    (OUT/'native_fit_check.json').write_text(json.dumps(report,indent=2));print('Fit check:',len(checks),'positive-volume intersections')
except:
    (OUT/'native_fit_check_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
