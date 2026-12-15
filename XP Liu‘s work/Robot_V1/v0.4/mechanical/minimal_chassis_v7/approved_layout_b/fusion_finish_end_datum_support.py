"""Join the PCB end-locator feet to the posts using gradual underside slopes."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_b')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_'))
    assert not any(e.name.startswith('PCB end-stop joined underside') for e in base.features.loftFeatures)
    exec((P/'post_hook_support_geometry.py').read_text())
    for side in [-1,1]:
        for which in ['front','rear']:add_pcb_end_datum_support(base,side,which)
    D.computeAll()
    params=json.loads((P/'layout_parameters.json').read_text())
    params['pcb_retention']['end_datum_underside']='Four joined slopes Z44..48.5, maximum3 mm horizontal shift over4.5 mm rise'
    (P/'layout_parameters.json').write_text(json.dumps(params,indent=2))
    exec(compile((P/'fusion_export_final.py').read_text(),'end_datum_export','exec'))
    (P/'end_datum_finished.txt').write_text('End-locator underside slopes exported and reopened.')
except:
    (P/'end_datum_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
