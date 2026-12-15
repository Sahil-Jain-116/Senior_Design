"""Finish checked corner-capture converter geometry and report native pin bores."""
from pathlib import Path
import json,traceback,math
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/assembly_trial_low')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    assert 'M07 LOW' in APP.activeDocument.name
    def capture():
        if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    src=(P.parent/'approved_layout_a/fusion_build.py').read_text();h=src[src.index('    def hz('):src.index('    def move_last(')]
    exec('\n'.join(line[4:] if line.startswith('    ') else line for line in h.splitlines()))
    base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_'))
    assert not any('final lateral minus0p1' in ex.name for ex in base.features.extrudeFeatures),'Finish already applied; do not rerun'
    (P/'finish_progress.txt').write_text('Final ToF geometry')
    for x,label in [(-32.8,'ToF right'),(32.8,'ToF left')]:
        for xx in [x-12.95,x+12.9]:rect(base,label+' final lateral minus0p1',xx,-137,.05,6,20,12)
        for xx in [x-15,x+12.2]:
            for yy in [-134.75,-133.3]:rect(base,label+' final thickness minus0p1',xx,yy,2.8,.05,20,12)
        for xx in [x-12.2,x+11.2]:rect(base,label+' extended rear capture1mm',xx,-133.3,1,2.3,20,12)
    # Move the carrier heads2 mm aft to clear the actual J9 service envelope.
    (P/'finish_progress.txt').write_text('Rebuilding low UWB heads with J9 clearance')
    for o in list(ROOT.occurrences):
        n=o.component.name
        if n.startswith('05_UWB_'):o.deleteMe()
        elif n.startswith('REF_UWB_'):
            mat=o.transform2;t=mat.translation;t.y+=.2;mat.translation=t;o.transform2=mat;capture()
    for s in [-1,1]:
        x=s*92;co=comp('05_UWB_'+('left' if s>0 else 'right')+'_straight_support')
        rect(co,'Existing UWB tenon',x-6,52,12,6,3,17)
        rect(co,'Broad socket bearing shoulder',x-10,50,20,10,20,4)
        rect(co,'Short direct support web',x-6,52,12,6,24,6)
        rect(co,'Low side-facing head with J9 clearance',x-3,39,6,36,30,15)
        hole_y(co,'UWB retaining pin',x,55,12,'pin_bore',10)
        for yy in [44.5,69.5]:hx(co,'UWB carrier retention hole',x,yy,33.5,3.2,10)
    old=next(o for o in ROOT.occurrences if o.component.name.startswith('09_'));old.deleteMe()
    (P/'finish_progress.txt').write_text('Building corner capture converter clips')
    exec(compile((P/'converter_v4_geometry.py').read_text(),'converter_v4_geometry','exec'))
    rows=[]
    for co in D.allComponents:
        if co.name.startswith('REF_'):continue
        for sk in co.sketches:
            if any(k in sk.name.lower() for k in ['pin','filament','retention','retaining','cross bore','width index']):
                for ci in sk.sketchCurves.sketchCircles:rows.append(dict(component=co.name,sketch=sk.name,diameter_mm=ci.radius*20))
    (P/'native_pin_circle_audit.json').write_text(json.dumps(rows,indent=2))
    assert not any(abs(r['diameter_mm']-2.1)<.001 for r in rows),'A2p1 filament bore remains'
    meta=json.loads((P/'revision_parameters.json').read_text());meta['converter_arm_free_length_mm']=15;meta['converter_lip_y_spans_mm']=[[-18,-10],[10,18]]
    meta['tof_rear_lip_extension_mm']=1
    meta['uwb_head_aft_offset_mm']=2
    for r in meta['sensor_slots']:
        if r['label'].startswith('ToF'):r.update(width=25.8,thickness_gap=1.4)
    meta['sensor_tof_gap_warning']='User-requested1.4 mm trial against nominal1.5 mm reference; report intentional interference.'
    (P/'revision_parameters.json').write_text(json.dumps(meta,indent=2))
    (P/'finish_progress.txt').write_text('Export and reopened native checks')
    exec(compile((P/'fusion_export_final.py').read_text(),'export_final','exec'))
    (P/'finished.txt').write_text('Final native archive exported, reopened, and checked.')
except:
    (P/'finish_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
