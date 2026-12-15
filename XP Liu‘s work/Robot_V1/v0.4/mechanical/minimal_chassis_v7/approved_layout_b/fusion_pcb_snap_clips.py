"""Integral side snap clips; broad seats carry PCB weight, arms only retain it."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_b')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    assert 'M07B' in APP.activeDocument.name
    base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_'))
    assert not any(e.name.startswith('PCB SNAP flexible') for e in base.features.extrudeFeatures),'Snap clips already applied'
    def progress(s):
        with (P/'snap_progress.txt').open('a') as q:q.write(s+'\n')
        print(s);adsk.doEvents()
    for e in reversed(list(base.features.extrudeFeatures)):
        if not e.isSuppressed and e.name.startswith(('FINAL front PCB vertical tie bore','PCB front accessible tie exit','FINAL rear PCB retention bore','FINAL rear PCB tie return')):e.isSuppressed=True
    progress('Unused PCB retention bores and tie returns removed')
    for side in [-1,1]:
        # Build at native right-side coordinates, then mirror aboutX127.
        def xmap(x):return x-127 if side<0 else 127-x
        for which,cy,guide_y in [('front',165,160),('rear',273,278)]:
            if which=='front':root=[(54,24),(58,30),(58,34),(49.8,34),(49.8,30)]
            else:root=[(57,22.8),(59,22.8),(59,34),(49.8,34),(49.8,30)]
            profile_xz(base,'PCB SNAP '+which+' floor-supported arm root',[(xmap(x),z) for x,z in root],cy-145,6)
            arm=[(49.8,34),(51,34),(51,48),(56.7,53.7),(57.6,53.7),(57.6,54.7),(54.1,58.2),(49.8,58.2)]
            profile_xz(base,'PCB SNAP flexible side arm1p2 and45deg lead-in',[(xmap(x),z) for x,z in arm],cy-145,6)
            tab=[(49.8,53.2),(49.8,57.2),(47.8,57.2),(47.8,55.2)]
            profile_xz(base,'PCB SNAP outward release tab',[(xmap(x),z) for x,z in tab],cy-145,6)
            # Rigid side datums are at a differentY station from the spring.
            # This prevents the tapered snap head from fusing to its datum.
            guide=[(57,46.2),(58,46.2),(58,50),(56.7,50),(56.7,53.4),(55.2,53.4),(55.2,48)]
            profile_xz(base,'PCB SNAP separate rigid side datum',[(xmap(x),z) for x,z in guide],guide_y-145,2)
            # Front/back datum blocks leave0.3 mm nominal edge clearance.
            x=side*66
            yy=157.3 if which=='front' else 279.3
            anchor=157.3 if which=='front' else 278
            rect(base,'PCB SNAP end datum bearing foot',x-2,anchor-145,4,3.3,48.5,1.5)
            rect(base,'PCB SNAP front rear locating face',x-2,yy-145,4,1.4,50,3.4)
        progress('Built two side snap clips on '+('right' if side<0 else 'left'))
    D.computeAll();assert base.bRepBodies.count==1 and base.bRepBodies.item(0).isSolid
    params=json.loads((P/'layout_parameters.json').read_text())
    params['pcb_retention']=dict(type='Four integral side snap clips; no PCB screws/ties',seat_z_mm=52,slot_height_mm=1.7,nominal_pcb_thickness_mm=1.6,imported_substrate_thickness_mm=1.51,tip_overlap_per_side_mm=.6,rigid_side_clearance_per_side_mm=.3,spring_thickness_mm=1.2,spring_width_mm=6,straight_free_arm_mm=14,lead_in_deg=45,release='Four outward-flexing finger tabs',trial_status='New PLA snap interfaces require physical fit/retention trial')
    (P/'layout_parameters.json').write_text(json.dumps(params,indent=2))
    # Avoid reintroducing the intentionally removed bores during export.
    exec(compile((P/'fusion_export_final.py').read_text(),'export_pcb_snap','exec'))
    (P/'snap_finished.txt').write_text('Four integral side snap clips exported and reopened; see native checks.')
    progress('PCB snap-clip revision exported and reopened')
except:
    (P/'snap_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
