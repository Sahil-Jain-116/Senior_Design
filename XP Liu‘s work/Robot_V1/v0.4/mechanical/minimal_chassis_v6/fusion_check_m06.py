"""Check revised native solids and service corridors against nearby hardware."""
import adsk.core as c,adsk.fusion as f,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v6')
def box(o):
    b=o.boundingBox;return [[v*10 for v in b.minPoint.asArray()],[v*10 for v in b.maxPoint.asArray()]]
def overlap(a,b):return all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>.001 for i in range(3))
try:
    app=c.Application.get();d=f.Design.cast(app.activeProduct);groups=list(d.rootComponent.occurrences)
    assert 'M06' in app.activeDocument.name
    bounds={o.component.name:box(o) for o in groups};found=[];tested=[]
    assert bounds['01_BASE_flat_integral'][1][0]-bounds['01_BASE_flat_integral'][0][0]>250,'Geometry cache is not ready; retry after Fusion refresh'
    def check(a,b,scope):
        if not overlap(bounds[a.component.name],bounds[b.component.name]):return
        ents=c.ObjectCollection.create();ents.add(a);ents.add(b)
        inp=d.createInterferenceInput(ents);inp.areCoincidentFacesIncluded=False
        result=d.analyzeInterference(inp);tested.append([a.component.name,b.component.name,scope])
        if result:
            for i in range(result.count):
                rr=result.item(i)
                if a.component.name not in [rr.entityOne.name,rr.entityTwo.name]:continue
                volume=rr.interferenceBody.volume*1000
                if volume>.005:found.append({'a':a.component.name,'b':b.component.name,'volume_mm3':volume,'scope':scope})
    for i,a in enumerate(groups):
        if a.component.name.startswith('REF_'):continue
        for b in groups[i+1:]:
            if not b.component.name.startswith('REF_STRAP_'):check(a,b,'printed part vs assembly/service allowance')
        (OUT/'check_progress.json').write_text(json.dumps({'last':a.component.name,'pairs':len(tested),'interferences':found},indent=2))
    for a in groups:
        if not a.component.name.startswith('REF_CLEAR_'):continue
        for b in groups:
            if b.component.name.startswith(('REF_BATTERY','REF_CONVERTER','REF_PHONE','REF_WHEEL','REF_UWB','REF_FIT0450','REF_CAMERA','REF_TOF')) or (a.component.name.startswith('REF_CLEAR_MOTOR_PLUG_') and b.component.name.startswith('REF_PCB_ACTUAL')):
                check(a,b,'service allowance vs nearby hardware')
    for a in groups:
        if not a.component.name.startswith('REF_PIN_'):continue
        for b in groups:
            if b.component.name.startswith(('REF_BATTERY','REF_CONVERTER','REF_PHONE','REF_WHEEL','REF_UWB','REF_FIT0450','REF_CAMERA','REF_TOF','REF_PCB_ACTUAL','REF_TAG')):check(a,b,'filament stock envelope vs hardware')
    health=[]
    for i in range(d.timeline.count):
        en=d.timeline.item(i).entity
        if en and hasattr(en,'healthState') and not getattr(en,'isSuppressed',False) and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:health.append({'name':en.name,'message':en.errorOrWarningMessage})
    report={'candidate_pairs_checked':len(tested),'interferences':found,'feature_errors':health,'suppressed_features':[d.timeline.item(j).entity.name for j in range(d.timeline.count) if d.timeline.item(j).entity and getattr(d.timeline.item(j).entity,'isSuppressed',False)],'bounds_mm':bounds,'tested_pairs':tested,'limits':'Vendor geometry and provisional connector allowances; no physical cable, bend radius or loaded stability validation. REF_STRAP visual routing guides excluded from rigid-body overlap tests.'}
    assert len(tested)>50,'Insufficient candidate pairs'
    (OUT/'native_final_checks.json').write_text(json.dumps(report,indent=2))
    print('M06 checked:',len(tested),'candidate pairs;',len(found),'overlaps;',len(health),'feature issues')
except:
    (OUT/'check_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())

