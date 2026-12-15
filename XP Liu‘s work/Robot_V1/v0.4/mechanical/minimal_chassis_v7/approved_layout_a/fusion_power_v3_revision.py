"""Incorporate physical V2 trial feedback without changing chassis attachment holes."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_a')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    assert 'M07' in APP.activeDocument.name
    # Reuse the checked bore helpers without constructing any old chassis geometry.
    src=(P/'fusion_build.py').read_text()
    h=src[src.index('    def hz('):src.index('    def move_last(')]
    exec('\n'.join(line[4:] if line.startswith('    ') else line for line in h.splitlines()))
    bo=next(o for o in ROOT.occurrences if o.component.name.startswith('08_'))
    # Components are authored in local coordinates. Temporarily identity keeps
    # new sketches on their original local datum; capture poses immediately.
    oldpose=bo.transform2;bo.transform2=c.Matrix3D.create()
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    rect(bo.component,'Trial-fit long clearance reduced0p6',-42.3,-21.8,.6,43.6,2.4,5.6)
    bo.component.name='08_BATTERY_V3_tighter_removable_frame'
    bo.transform2=oldpose
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    old=next(o for o in ROOT.occurrences if o.component.name.startswith('09_'));old.deleteMe()
    exec(compile((P/'converter_v3_geometry.py').read_text(),'converter_v3_geometry.py','exec'))
    for o in PARTS:
        m=c.Matrix3D.create();m.translation=c.Vector3D.create(-5.3,11.9,.3);o.transform2=m
        if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    # The fit report implies an effective long dimension83.6 from84.6 cavity
    # minus measured~1 mm play. This is an inference, not a new caliper measurement.
    old=next(o for o in ROOT.occurrences if o.component.name.startswith('REF_BATTERY_'));old.deleteMe()
    co=comp('REF_BATTERY_fit_inferred83p6x43_height71')
    rect(co,'Effective footprint inferred from trial clearance',-98.2,97.5,83.6,43,5.4,71);PARTS[-1].opacity=.45
    # Native pin reference recipe is shared with the initial assembly.
    src=(P/'fusion_references.py').read_text()
    h=src[src.index('    def cyl('):src.index('    for s in [-1,1]:\n        for yy in [-85,151]:pin')]
    exec('\n'.join(line[4:] if line.startswith('    ') else line for line in h.splitlines()))
    pins=[]
    for yy in [-14,14]:pin('converter_lock_'+str(yy),'X',[100.65,119+yy,11.4],5.7,10)
    allpins=json.loads((P/'pin_schedule.json').read_text());allpins.extend(pins);(P/'pin_schedule.json').write_text(json.dumps(allpins,indent=2))
    D.computeAll();APP.activeViewport.refresh();adsk.doEvents()
    (P/'power_v3_revision.json').write_text(json.dumps({'battery_trial_long_play_mm':1,'cavity_reduction_mm':.6,'new_inner_length_mm':84,'target_remaining_trial_play_mm':.4,'effective_hardware_length_inferred_mm':83.6,'converter_capture_gap_mm':1.2,'converter_nominal_plate_mm':1,'converter_cap_pins':2,'printed_parts':14,'physical_V3_fit':'not yet tested'},indent=2))
    exec(compile((P/'fusion_check.py').read_text(),'M07_V3_check.py','exec'))
except:
    (P/'power_v3_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
