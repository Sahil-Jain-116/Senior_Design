"""Add purchased sensor envelopes and visible assembly guides; never print these."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v4')
try:
    exec(compile((OUT/'fusion_anchor_clips_to_base.py').read_text(),'anchor.py','exec'))
    exec((OUT/'fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    for x in [-32.8,32.8]:
        co=comp('REF_TOF_Adafruit5396_'+str(x)+'_outline_only')
        rect(co,'Vendor outline only',x-12.7,-140,25.4,2,20,17.78)
        for xx in [x-10.16,x+10.16]:
            for z in [22.54,35.24]:hole_y(co,'Vendor mounting hole',xx,-139,z,2.5,4)
    for label,y in [('front',-140),('rear',154)]:
        co=comp('REF_CAMERA_'+label+'_MCW32CESP_outline_only')
        rect(co,'Camera PCB outline - lens population excluded',-13.5,y,27,2,12,40.5)
    reserves=[('TOF_right_rear_headers',[-44.3,-137.5,22.5],[-21.3,-117.5,39]),('TOF_left_rear_headers',[21.3,-137.5,22.5],[44.3,-117.5,39]),('CAM_front_rear_headers',[-12.8,-137.5,14.5],[12.8,-117.5,55]),('CAM_rear_rear_headers',[-12.8,132,14.5],[12.8,151.5,55])]
    for name,a,b in reserves:
        co=comp('REF_CLEAR_'+name);rect(co,'Open header and wire allowance',a[0],a[1],b[0]-a[0],b[1]-a[1],a[2],b[2]-a[2]);PARTS[-1].isLightBulbOn=False
    # Simple visual loops identify the phone's FRONT and REAR through paths.
    # Elastic tension/contact shape is not a rigid-body interference assertion.
    for x in [-63.5,63.5]:
        co=comp('REF_STRAP_phone_'+str(x)+'_routing_only')
        rect(co,'Front band leg',x-1,-116.9,2,.8,-.8,95.6)
        rect(co,'Rear band leg',x-1,-92.9,2,.8,-.8,95.6)
        rect(co,'Top band',x-1,-116.9,2,24.8,94,.8)
        rect(co,'Under-deck band return',x-1,-116.9,2,24.8,-.8,.8)
        PARTS[-1].opacity=.7
    for side in [-1,1]:
        for y in [-131,139]:
            co=comp('REF_STRAP_frame_'+str(side)+'_'+str(y)+'_routing_only')
            lo,hi=sorted([side*134,side*136.2])
            for x in [lo,hi]:rect(co,'Frame tie leg',x-.35,y-1.25,.7,2.5,-.8,5.9)
            for z in [-.8,4.4]:rect(co,'Frame tie return',lo-.35,y-1.25,hi-lo+.7,2.5,z,.7)
    for o in PARTS:
        for b in o.component.bRepBodies:b.name=o.component.name
    D.computeAll();APP.activeViewport.fit();APP.activeViewport.refresh();adsk.doEvents()
    (OUT/'sensor_mounts.json').write_text(json.dumps({'camera_SKU':'MCW32CESP','camera_nominal_PCB_mm':[27,40.5,2],'no_ESP32_CAM_MB_in_record':True,'ToF_bottom_mm':20,'camera_bottom_mm':12,'service_allowances':reserves,'limits':'Outline/nominal header reserves only; lens, ribbon latch and received header details not modeled.'},indent=2))
    print('Sensor references and visible retention routes added.')
except:
    (OUT/'retention_refs_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
