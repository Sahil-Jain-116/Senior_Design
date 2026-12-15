"""Body-pair interference checks in root assembly context, with no self-pairs."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v8')
try:
    app=c.Application.get();d=f.Design.cast(app.activeProduct);r=d.rootComponent
    assert 'M08' in app.activeDocument.name
    def bodies(o):
        result=list(o.bRepBodies)
        for child in o.childOccurrences:result.extend(bodies(child))
        return result
    def bounds(body):
        bb=body.boundingBox;return [[v*10 for v in bb.minPoint.asArray()],[v*10 for v in bb.maxPoint.asArray()]]
    def overlaps(a,b):return all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>.002 for i in range(3))
    app.activeViewport.refresh();adsk.doEvents();d.computeAll()
    groups={o.component.name:[(b,bounds(b)) for b in bodies(o)] for o in r.occurrences}
    printed=[n for n in groups if not n.startswith('REF_')]
    service=[n for n in groups if n.startswith('REF_CLEAR_')]
    pins=[n for n in groups if n.startswith('REF_PIN_')]
    hardware=[n for n in groups if n.startswith('REF_') and n not in service+pins]
    hits=[];tested=0;pairs=0
    def check(a,b,scope):
        global tested,pairs
        pairs+=1
        for aa,ba in groups[a]:
            for bb,bbx in groups[b]:
                if not overlaps(ba,bbx):continue
                ents=c.ObjectCollection.create();ents.add(aa);ents.add(bb)
                inp=d.createInterferenceInput(ents);inp.areCoincidentFacesIncluded=False;res=d.analyzeInterference(inp);tested+=1
                if res:
                    for j in range(res.count):
                        body=res.item(j).interferenceBody;v=body.volume*1000
                        if v>.01:hits.append({'a':a,'b':b,'body_a':aa.name,'body_b':bb.name,'volume_mm3':v,'bbox_mm':bounds(body),'scope':scope})
    for i,a in enumerate(printed):
        for b in printed[i+1:]:check(a,b,'printed joints')
        for b in hardware+service+pins:
            if a.startswith(('09_CONVERTER','10_CONVERTER')) and b=='REF_CONVERTER_packaging_envelope_only':continue
            check(a,b,'printed part vs hardware/service/pin')
        (P/'check_progress.json').write_text(json.dumps({'last':a,'tested_body_pairs':tested,'hits':hits},indent=2));adsk.doEvents()
    for a in service:
        for b in hardware:
            # A PCB service reserve includes its own PCB connector by definition.
            if b.startswith('REF_PCB_ACTUAL') and not a.startswith('REF_CLEAR_MOTOR_PLUG'):continue
            check(a,b,'service vs other hardware')
    for a in pins:
        for b in hardware:check(a,b,'pin vs hardware')
    for i,a in enumerate(hardware):
        for b in hardware[i+1:]:
            if a.startswith('REF_CONVERTER') and b.startswith('REF_CONVERTER'):continue
            if a.startswith('REF_FIT0450') and b.startswith('REF_WHEEL'):continue
            if b.startswith('REF_FIT0450') and a.startswith('REF_WHEEL'):continue
            check(a,b,'hardware vs hardware')
    health=[];suppressed=[]
    for i in range(d.timeline.count):
        en=d.timeline.item(i).entity
        if en and hasattr(en,'isSuppressed') and en.isSuppressed:
            suppressed.append(en.name);continue
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:health.append({'name':en.name,'message':en.errorOrWarningMessage})
    pcb=[]
    for n,rows in groups.items():
        if n.startswith('REF_PCB_ACTUAL'):
            for b,bb in rows:
                ex=[bb[1][i]-bb[0][i] for i in range(3)]
                if abs(ex[0]-140)<.2 and abs(ex[1]-120)<.2 and 1.4<ex[2]<1.7:pcb.append(bb)
    report={'tested_body_pairs':tested,'component_pair_candidates':pairs,'interferences':hits,'feature_errors':health,'suppressed_obsolete_features':suppressed,'printed_parts':len(printed),'printed_body_counts':{n:len(groups[n]) for n in printed},'pcb_substrate_bounds_mm':pcb,'timeline':d.timeline.count,'parameters':d.userParameters.count,'exclusions':['Nominal converter full enclosure vs its own edge clamp and lock; metal plate checked separately','Motor shafts vs purchased wheel mating envelope','PCB service volumes vs own populated connectors'],'limits':['Physical cable bends, unmodeled PS1/PS2/D1 population','Caster flange not measured or represented','Ground contact, mass distribution and strength not validated','New snap retention and fatigue require a physical fit trial']}
    (P/'native_checks.json').write_text(json.dumps(report,indent=2))
    print('M08 check:',tested,'body pairs;',len(hits),'overlaps;',len(health),'feature errors; PCB',pcb)
except:
    (P/'check_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
