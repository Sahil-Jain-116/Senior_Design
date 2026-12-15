"""Rebuild phone-free chassis with deeper PCB hooks in the M08 work copy."""
from pathlib import Path
import traceback,json
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v8')
try:
    exec((P.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    assert APP.activeDocument.name.startswith('ECE445 M08')
    def progress(s):
        with (P/'build_progress.txt').open('a') as q:q.write(s+'\n')
        print(s);adsk.doEvents()
    src=(P.parent/'minimal_chassis_v7/approved_layout_a/fusion_build.py').read_text()
    h=src[src.index('    def hz('):src.index('    def move_last(')]
    exec('\n'.join(line[4:] if line.startswith('    ') else line for line in h.splitlines()))
    for o in list(ROOT.occurrences):
        if o.component.name.startswith(('01_','04_PHONE','REF_PHONE','REF_PIN_phone','REF_STRAP_phone')):
            o.deleteMe()
    progress('Removed phone supports and old base in independent M08 copy')
    exec(compile((P/'final_base_geometry.py').read_text(),'M08_base','exec'))
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    D.computeAll()
    progress('Phone-free base and four 1.5 mm PCB hooks built')
    exec(compile((P/'fusion_export.py').read_text(),'M08_export','exec'))
    (P/'build_finished.txt').write_text('Phone removal and deeper PCB hooks complete. Motor and caster revision pending user details.')
except:
    (P/'build_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
