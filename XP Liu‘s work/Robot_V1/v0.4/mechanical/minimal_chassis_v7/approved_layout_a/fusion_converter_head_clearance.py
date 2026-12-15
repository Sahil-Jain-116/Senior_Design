"""Move short lock-pin heads fully outside the purchased converter envelope."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_a')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    src=(P/'fusion_build.py').read_text();h=src[src.index('    def hz('):src.index('    def move_last(')]
    exec('\n'.join(line[4:] if line.startswith('    ') else line for line in h.splitlines()))
    for o in list(ROOT.occurrences):
        if o.component.name.startswith(('09_CONVERTER','10_CONVERTER','REF_PIN_converter_lock_')):o.deleteMe()
    exec(compile((P/'converter_v3_geometry.py').read_text(),'converter_v3_geometry.py','exec'))
    for o in PARTS:
        m=c.Matrix3D.create();m.translation=c.Vector3D.create(-5.3,11.9,.3);o.transform2=m
        if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    src=(P/'fusion_references.py').read_text();h=src[src.index('    def cyl('):src.index('    for s in [-1,1]:\n        for yy in [-85,151]:pin')]
    exec('\n'.join(line[4:] if line.startswith('    ') else line for line in h.splitlines()))
    pins=[]
    for yy in [-14,14]:pin('converter_lock_'+str(yy),'X',[100.65,119+yy,11.4],5.7,10)
    prior=[x for x in json.loads((P/'pin_schedule.json').read_text()) if not x['joint'].startswith('converter_lock_')]
    (P/'pin_schedule.json').write_text(json.dumps(prior+pins,indent=2))
    D.computeAll();APP.activeViewport.refresh();adsk.doEvents()
    exec(compile((P/'fusion_check.py').read_text(),'M07_V3_final_check.py','exec'))
    result=json.loads((P/'native_checks.json').read_text())
    if not result['interferences'] and not result['feature_errors']:
        exec(compile((P/'fusion_export_final.py').read_text(),'M07_final_export.py','exec'))
except:
    (P/'converter_head_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
