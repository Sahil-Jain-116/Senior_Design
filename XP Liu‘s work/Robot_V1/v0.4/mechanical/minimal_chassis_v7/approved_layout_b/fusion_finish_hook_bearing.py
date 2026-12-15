"""Complete full-width support before the hook's first layer at Z48."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_b')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_'))
    count=0
    for sk in base.sketches:
        if not sk.name.startswith('PCB joined hook underside section'):continue
        pl=f.ConstructionPlane.cast(sk.referencePlane)
        definition=f.ConstructionPlaneOffsetDefinition.cast(pl.definition)
        if abs(definition.offset.value*10-50)<.001:
            definition.offset.expression='48 mm';count+=1
    assert count==4,count
    for side in [-1,1]:
        for which,y0 in [('front',162),('rear',270)]:
            x0=55.2 if side<0 else 195.6
            rect(base,'PCB continuous hook bearing collar',x0-127,y0-145,3.2,6,48,2)
    D.computeAll()
    params=json.loads((P/'layout_parameters.json').read_text())
    params['pcb_retention']['underside_support']='Four joined slopes Z44..48 plus full-width solid collars Z48..50; maximum edge growth2 mm over4 mm rise'
    (P/'layout_parameters.json').write_text(json.dumps(params,indent=2))
    exec(compile((P/'fusion_export_final.py').read_text(),'bearing_export','exec'))
    (P/'hook_bearing_finished.txt').write_text('Joined slopes and full-width hook underside collars exported and reopened.')
except:
    (P/'hook_bearing_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
