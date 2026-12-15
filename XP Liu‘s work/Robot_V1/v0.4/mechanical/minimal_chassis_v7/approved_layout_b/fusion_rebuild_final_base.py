"""Rebuild the complete final base from fresh features after user layout changes."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_b')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    assert 'M07B' in APP.activeDocument.name
    def progress(s):
        with (P/'rebuild_progress.txt').open('a') as q:q.write(s+'\n')
        print(s);adsk.doEvents()
    src=(P.parent/'approved_layout_a/fusion_build.py').read_text();h=src[src.index('    def hz('):src.index('    def move_last(')]
    exec('\n'.join(line[4:] if line.startswith('    ') else line for line in h.splitlines()))
    next(o for o in ROOT.occurrences if o.component.name.startswith('01_')).deleteMe()
    progress('Removed intermediate base; rebuilding final geometry with no suppressed base dependency chain')
    exec(compile((P/'final_base_geometry.py').read_text(),'final_base_geometry','exec'))
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    D.computeAll()
    params=json.loads((P/'layout_parameters.json').read_text())
    params['pcb_retention']=dict(type='Four integral side snap clips on existing tall posts; compact hooks only',seat_z_mm=52,slot_height_mm=1.7,nominal_pcb_thickness_mm=1.6,imported_substrate_thickness_mm=1.51,tip_overlap_per_side_mm=.6,side_clearance_per_side_mm=.3,hook_width_mm=6,hook_top_z_mm=55.9,hook_extension_outside_post_mm=1.8,post_section_mm=[8,8],lead_in_deg=45,flexure='Existing tall support posts bend laterally; no separate arms or release ears',release='Gently spread the post tops outward and lift one PCB edge at a time',trial_status='Whole-post flex and PLA retention require physical fit trial; not strength-validated')
    params['pcb_retention']['underside_support']='Four joined slopes Z44..48 plus full-width solid collars Z48..50; maximum edge growth2 mm over4 mm rise'
    params['pcb_retention']['end_datum_underside']='Four joined slopes Z44..48.5, maximum3 mm horizontal shift over4.5 mm rise'
    (P/'layout_parameters.json').write_text(json.dumps(params,indent=2))
    APP.activeDocument.name='ECE445 M07B - centered PCB snap clips - horizontal phone straps'
    progress('Final clean base built; export and reopened native check running')
    exec(compile((P/'fusion_export_final.py').read_text(),'final_clean_export','exec'))
    (P/'rebuild_finished.txt').write_text('Consolidated final base exported and reopened. Inspect native checks before delivery.')
    progress('Final clean base exported and reopened')
except:
    (P/'rebuild_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
