"""Replace motor docks with integral seats and lower the measured caster saddle."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v8')
try:
    exec((P.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    assert APP.activeDocument.name.startswith('ECE445 M08')
    def progress(s):
        with (P/'mount_progress.txt').open('a') as q:q.write(s+'\n')
        print(s);adsk.doEvents()
    src=(P.parent/'minimal_chassis_v7/approved_layout_a/fusion_build.py').read_text()
    h=src[src.index('    def hz('):src.index('    def move_last(')]
    exec('\n'.join(line[4:] if line.startswith('    ') else line for line in h.splitlines()))
    base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_'))
    obsolete=('Motor dock','Motor tray optional','Motor cover direct','Motor cover leg',
              'Inboard rigid cover','Motor cap retaining','Motor pin head')
    for e in reversed(list(base.features.extrudeFeatures)):
        if e.name.startswith(obsolete) and not e.isSuppressed:e.isSuppressed=True
    for o in list(ROOT.occurrences):
        if o.component.name.startswith(('02_MOTOR','07_MOTOR','03_CASTER','REF_PIN_motor','REF_PIN_caster')):o.deleteMe()
    progress('Removed obsolete separate motor trays/caps and caster saddle')
    exec((P/'motor_geometry.py').read_text())
    motor_rows=[build_motor_mount(base,side) for side in [-1,1]]
    progress('Integral quick-install motor cradles built')
    for name,value,note in [('caster_height_measured',20,'User measured ground to caster mounting face'),('nominal_ground_clearance',13.85,'65 mm drive wheel radius minus nominal axle height 18.65 mm')]:
        par=D.userParameters.itemByName(name)
        if par:par.expression=str(value)+' mm'
        else:D.userParameters.add(name,val(value),'mm',note)
    D.userParameters.itemByName('caster_bearing_z').expression='caster_height_measured - nominal_ground_clearance'
    D.userParameters.itemByName('caster_bearing_z').comment='Measured caster total height 20 mm minus nominal wheel-ground clearance 13.85 mm'
    caster=comp('03_CASTER_20mm_low_saddle')
    rect(caster,'M08 caster flange bearing roof',-32,92,64,39,'caster_bearing_z',3)
    for x in [-32,26]:rect(caster,'M08 caster direct side leg',x,92,6,46,3,'caster_bearing_z - 3 mm')
    for x in [-23,19]:rect(caster,'M08 caster flange tie access',x,101,4,28,'caster_bearing_z',3,'cut')
    for side in [-1,1]:
        x=side*29
        rect(caster,'M08 caster locating tongue',x-2,93,4,6,.3,2.7)
        hx(caster,'M08 caster retained filament pin',x,96,6,'pin_bore',18)
        # The lowered roof must clear the original inner chassis pin cheeks.
        lo,hi=(21.7,26) if side>0 else (-26,-21.7)
        rect(caster,'M08 caster chassis cheek clearance',lo,91.7,hi-lo,8.6,6.1,3.2,'cut')
    assert caster.bRepBodies.count==1 and caster.bRepBodies.item(0).isSolid
    progress('Caster bearing plane set to Z6.15 for measured 20 mm hardware')
    base.name='01_BASE_M08_integral_motor_snaps_no_phone'
    APP.activeDocument.name='ECE445 M08 - quick motor mounts - 20mm caster - deeper PCB hooks'
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    D.computeAll()
    params={'revision':'M08 / 2026-11-20','phone':'Removed both shoes and dedicated deck features',
            'pcb_hooks':{'overlap_per_side_mm':1.5,'previous_overlap_mm':.6,'seat_z_mm':52,'gap_mm':1.7,'top_z_mm':57.1},
            'motors':motor_rows,'caster':{'measured_total_height_mm':20,'nominal_deck_clearance_mm':13.85,'bearing_plane_above_deck_underside_mm':6.15,'roof_thickness_mm':3,'old_bearing_plane_mm':10.15,'contact_xy_mm':[127,260],'flange':'Original universal tie access retained; flange outline unmeasured'},
            'print_authorization':'Design only; no printing requested for this revision'}
    (P/'revision_parameters.json').write_text(json.dumps(params,indent=2))
    exec(compile((P/'fusion_export.py').read_text(),'M08_final_export','exec'))
    (P/'mount_finished.txt').write_text('Motor, caster, phone removal, and PCB hook revisions exported. Review native checks.')
except:
    (P/'mount_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
