"""Retain full contact lip extension, relieve its rear surface around headers."""
from pathlib import Path
import traceback,json
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/assembly_trial_low')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    assert 'M07 LOW' in APP.activeDocument.name
    base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_'))
    assert not any('ToF header corner relief' in ex.name for ex in base.features.extrudeFeatures)
    for x in [-32.8,32.8]:
        for xx in [x-11.7,x+11.2]:rect(base,'ToF header corner relief',xx,-132.6,.5,1.7,22.4,9.7,'cut')
    meta=json.loads((P/'revision_parameters.json').read_text());meta['tof_header_relief']='Rear corners relieved0.5 wide, from localY4.4 andZ22.4; full1 mm lip extension retained at PCB-contact face.'
    (P/'revision_parameters.json').write_text(json.dumps(meta,indent=2))
    exec(compile((P/'fusion_export_final.py').read_text(),'export_after_header_relief','exec'))
    (P/'header_relief_finished.txt').write_text('Export and reopened check complete')
except:
    (P/'header_relief_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
