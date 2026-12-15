"""Convert phone through-slots to exterior grooves and join PCB hook undersides."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_b')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    assert 'M07B' in APP.activeDocument.name
    def progress(s):
        with (P/'groove_progress.txt').open('a') as q:q.write(s+'\n')
        print(s);adsk.doEvents()
    base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_'))
    assert not any(e.name.startswith('PCB joined hook underside') for e in base.features.loftFeatures),'Already applied'
    exec((P/'post_hook_support_geometry.py').read_text())
    for side in [-1,1]:
        for which in ['front','rear']:add_post_hook_underfill(base,side,which)
    progress('Four PCB hook undersides joined to existing posts with gradual solid transitions')
    for o in ROOT.occurrences:
        if not o.component.name.startswith('04_PHONE_'):continue
        co=o.component;cx=72 if 'left' in co.name else -72
        for e in reversed(list(co.features.extrudeFeatures)):
            if e.name.startswith('FINAL horizontal phone strap slot14x3'):e.isSuppressed=True
        for z in [32,58]:
            rect(co,'PHONE exterior rear strap groove3x1p2',cx-14.1,-76.2,28.2,1.4,z,3,'cut')
            xx=cx+12.8 if cx>0 else cx-14.1
            rect(co,'PHONE exterior outer-edge strap groove3x1p2',xx,-79.1,1.3,4.3,z,3,'cut')
        assert co.bRepBodies.count==1
        progress('Exterior retaining grooves built on '+co.name)
    D.computeAll()
    params=json.loads((P/'layout_parameters.json').read_text())
    params.pop('phone_horizontal_slots_mm',None)
    params['phone_strap_grooves']=dict(type='Exterior horizontal recessed channels, rear face and outer side edge; no through hole',height_mm=3,depth_mm=1.2,minimum_rear_wall_mm=2.8,bottom_heights_mm=[32,58],function='Lower shoulder prevents strap sliding downward')
    params['pcb_retention']['underside_support']='Four solid loft transitions Z44..50; roots overlap original posts; maximum horizontal edge growth2 mm over6 mm rise'
    (P/'layout_parameters.json').write_text(json.dumps(params,indent=2))
    APP.activeDocument.name='ECE445 M07B - exterior strap grooves - supported hooks'
    progress('Export and reopened native check starting')
    exec(compile((P/'fusion_export_final.py').read_text(),'grooves_export','exec'))
    progress('Exterior grooves and supported hooks exported and reopened')
except:
    (P/'groove_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
