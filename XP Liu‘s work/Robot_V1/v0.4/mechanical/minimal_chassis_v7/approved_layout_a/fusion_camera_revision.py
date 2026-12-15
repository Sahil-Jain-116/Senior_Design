"""User-confirmed ESP32-CAM:27 wide, bottom8 grip zone,4 per side."""
from pathlib import Path
import traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_a')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_'))
    for x,y,label in [(0,-137,'Front'),(5.8,141,'Rear')]:
        rect(base,label+' camera grip limited to bottom8',x-16,y,32,6,20,4,'cut')
        for side in [-1,1]:
            xx=x+9.5 if side>0 else x-15.8
            for yy in [y,y+4.4]:rect(base,label+' camera4 mm edge capture',xx,yy,6.3,1.6,12,8)
    for name,x,y in [('REF_CLEAR_CAM_front_headers',0,-132.5),('REF_CLEAR_CAM_rear_headers',5.8,121)]:
        co=next(o.component for o in ROOT.occurrences if o.component.name==name)
        for xx in [x-12.8,x+9.2]:rect(co,'Confirmed lower edge grip zone excluded from cable envelope',xx,y,3.6,20,14.5,5.8,'cut')
    D.computeAll();APP.activeViewport.refresh();adsk.doEvents()
    (P/'camera_revision_done.txt').write_text('Native guides:27 mm board, bottom8 mm grip,4 mm per edge; central19 mm open, provisional20 mm rear cable depth.\n')
    exec(compile((P/'fusion_check.py').read_text(),'M07_check.py','exec'))
except:
    (P/'camera_revision_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
