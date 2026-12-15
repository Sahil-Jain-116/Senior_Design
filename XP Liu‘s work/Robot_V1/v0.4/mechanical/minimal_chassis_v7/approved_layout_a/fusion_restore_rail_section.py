from pathlib import Path
import traceback,json
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_a')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    shell=next(o.component for o in ROOT.occurrences if o.component.name.startswith('06_'))
    for feat in reversed(list(shell.features.extrudeFeatures)):
        if feat.name.startswith('Side Tag lower carrier beam clearance'):feat.isSuppressed=True
    for xx in [109.6,-113]:rect(shell,'Side beam relief preserving locked seating face',xx,65.5,3.4,69,1.5,69,'cut')
    D.computeAll();APP.activeViewport.refresh();adsk.doEvents()
    exec(compile((P/'fusion_check.py').read_text(),'M07_rail_check.py','exec'))
    check=json.loads((P/'native_checks.json').read_text())
    if not check['interferences'] and not check['feature_errors']:exec(compile((P/'fusion_export_final.py').read_text(),'M07_rail_export.py','exec'))
except:
    (P/'rail_fix_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
