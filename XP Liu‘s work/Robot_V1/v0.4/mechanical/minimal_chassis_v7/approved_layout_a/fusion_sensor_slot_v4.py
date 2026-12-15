"""Applied native revision: tighten PCB-thickness slots after user fit feedback.

Executed successfully2026-11-03. Do not rerun on the revised document.
Existing V3 sensor/full-base G-code remains obsolete.
"""
from pathlib import Path
import json, traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_a')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get(); D=f.Design.cast(APP.activeProduct); ROOT=D.rootComponent; PARTS=[]
    assert 'M07' in APP.activeDocument.name
    base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_BASE'))
    assert not any(e.name.startswith('V4 sensor slot') for e in base.features.extrudeFeatures), 'V4 already applied or partially applied; inspect before retry'
    for name,value in [('sensor_pcb_thickness',1.5),('sensor_slot_clearance',.1)]:
        par=D.userParameters.itemByName(name)
        if par:par.expression=str(value)+' mm'
        else:D.userParameters.add(name,val(value),'mm','User ruler measurement / initial total fit clearance; validate by trial')
    par=D.userParameters.itemByName('sensor_slot_gap')
    if par:par.expression='sensor_pcb_thickness + sensor_slot_clearance'
    else:D.userParameters.add('sensor_slot_gap',val('sensor_pcb_thickness + sensor_slot_clearance'),'mm','Clear slot in PCB thickness direction, not board width')
    gap=ev('sensor_slot_gap');delta=(2.8-gap)/2
    assert 0<delta<1
    slot_rows=[]
    for x,y,w,bottom,grip,lip,label in [
        (-32.8,-137,25.4,20,12,.5,'ToF right'),
        (32.8,-137,25.4,20,12,.5,'ToF left'),
        (0,-137,27,12,8,4,'Front ESP'),
        (5.8,141,27,12,8,4,'Rear ESP')]:
        for side in [-1,1]:
            xx=x+w/2-lip if side>0 else x-w/2-2.3
            for yy in [y+1.6,y+4.4-delta]:
                rect(base,'V4 sensor slot '+label+' inner bearing face',xx,yy,lip+2.3,delta,bottom,grip)
        slot_rows.append({'mount':label,'board_width_mm':w,'pcb_thickness_mm':1.5,'slot_gap_mm':gap,'old_slot_gap_mm':2.8,'grip_height_mm':grip,'inward_edge_overlap_mm':lip})
    # Correct the old 2 mm reference sheets symmetrically to the measured
    # nominal 1.5 mm, without moving the board center or optical layout.
    refs=[('REF_TOF_5396_-32.8',-32.8,-135,25.4,20,17.78),
          ('REF_TOF_5396_32.8',32.8,-135,25.4,20,17.78),
          ('REF_CAMERA_front_outline',0,-135,27,12,40.5),
          ('REF_CAMERA_rear_outline',5.8,143,27,12,40.5)]
    for name,x,y,w,z,h in refs:
        co=next(o.component for o in ROOT.occurrences if o.component.name==name)
        for yy in [y,y+1.75]:rect(co,'V4 measured PCB thickness reference',x-w/2-1,yy,w+2,.25,z-1,h+2,'cut')
    D.computeAll();assert base.bRepBodies.count==1
    exec(compile((P/'fusion_check.py').read_text(),'V4_sensor_check.py','exec'))
    check=json.loads((P/'native_checks.json').read_text())
    assert not check['interferences'] and not check['feature_errors'], 'Inspect report before export'
    exec(compile((P/'fusion_export_final.py').read_text(),'V4_sensor_export.py','exec'))
    report=json.loads((P/'reopened_native_checks.json').read_text())
    assert not report['interferences'] and not report['feature_errors']
    (P/'sensor_slot_v4_applied.json').write_text(json.dumps({'native_applied':True,'mounts':slot_rows,'physical_fit_validated':False},indent=2))
    # Preserve the already printed V3 coupon and job. New coupons are V4.
    source=(P/'fusion_prepare_fit_tests.py').read_text().replace("'power_sensor_fit_v3'","'sensor_fit_v4'").replace('SENSOR_FIT_V3','SENSOR_FIT_V4')
    exec(compile(source,'V4_exact_sensor_coupons.py','exec'))
    print('V4 sensor slots applied: net1.6 mm for nominal1.5 mm PCB. No printer commands. Normalize STL poses and reslice before use.')
except:
    (P/'sensor_slot_v4_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())

