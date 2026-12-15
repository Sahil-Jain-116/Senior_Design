"""Scope native interference checks to manufactured parts versus assembly refs."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v2')
def box(o):
    b=o.boundingBox;return ([x*10 for x in b.minPoint.asArray()],[x*10 for x in b.maxPoint.asArray()])
def overlap(a,b):return all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>.001 for i in range(3))
try:
    app=c.Application.get();d=f.Design.cast(app.activeProduct);root=d.rootComponent;groups=list(root.occurrences);report=[];tested=0;bounds={o.component.name:box(o)for o in groups}
    for i,a in enumerate(groups):
        if a.component.name.startswith('REF_'):continue
        for b in groups[i+1:]:
            if not overlap(bounds[a.component.name],bounds[b.component.name]):continue
            if b.component.name.startswith('REF_CLEAR_') and 'ESP32_ANTENNA' not in b.component.name:
                pass
            entities=c.ObjectCollection.create();entities.add(a);entities.add(b)
            inp=d.createInterferenceInput(entities);inp.areCoincidentFacesIncluded=False
            result=d.analyzeInterference(inp);tested+=1
            if result:
                for k in range(result.count):
                    rr=result.item(k)
                    if a.component.name not in [rr.entityOne.name,rr.entityTwo.name]:continue
                    volume=rr.interferenceBody.volume*1000
                    if volume>.005:report.append({'a':a.component.name,'b':b.component.name,'volume_mm3':volume,'actual_names':[rr.entityOne.name,rr.entityTwo.name]})
        (OUT/'fit_progress.json').write_text(json.dumps({'completed_part':a.component.name,'checks':tested,'interferences':report},indent=2))
    # Check keepout volumes against the two nearby tall power envelopes as well.
    extra=[]
    clear=next((o for o in groups if o.component.name=='REF_CLEAR_ESP32_ANTENNA'),None)
    if clear:
        for o in groups:
            if o.component.name.startswith(('REF_BATTERY','REF_CONVERTER','REF_PHONE')):
                extra.append({'reference':o.component.name,'antenna_keepout_AABB_overlap':overlap(bounds[o.component.name],bounds[clear.component.name])})
    issues=[]
    for i in range(d.timeline.count):
        en=d.timeline.item(i).entity
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:issues.append({'name':en.name,'message':en.errorOrWarningMessage})
    final={'native_pairs_checked':tested,'interferences':report,'feature_errors':issues,'bounds_mm':bounds,'antenna_power_checks':extra,'scope':'Printed parts versus printed parts, nominal hardware, actual KiCad available models, Tag carrier envelopes and provisional service volumes. Cable shape and actual populated height remain untested.'}
    (OUT/'native_final_checks.json').write_text(json.dumps(final,indent=2))
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M02_complete_chassis.f3d')))
    cam=app.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh();adsk.doEvents()
    app.activeViewport.saveAsImageFile(str(OUT/'fusion_final_assembly.png'),1800,1200)
    print('Final native checks:',tested,'pairs;',len(report),'interferences;',len(issues),'feature issues')
except:
    (OUT/'final_check_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
