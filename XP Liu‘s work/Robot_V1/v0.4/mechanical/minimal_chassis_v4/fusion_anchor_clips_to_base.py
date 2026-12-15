"""Anchor the removable motor covers directly to integral chassis latch posts."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v4')
try:
    exec((OUT/'fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    base=next(o.component for o in ROOT.occurrences if o.component.name=='01_BASE_flat_integral')
    for side in [-1,1]:
        cx=side*86;seat=7.3 if side>0 else 7.5
        tray=next(o.component for o in ROOT.occurrences if o.component.name=='02_MOTOR_'+('left'if side>0 else 'right')+'_vendor_seat')
        for xx in [cx-12.9,cx+9.3]:rect(tray,'Clearance for integral chassis latch post',xx,-67.3,3.6,12.6,3,15,'cut')
        for xx in [cx-12.6,cx+9.6]:rect(base,'Integral motor latch post',xx,-67,3,12,3,seat+3)
        for xx in [cx-13,cx+10.8]:rect(base,'Printed arm insertion pocket',xx,-65.3,2.2,8.6,8.5,8,'cut')
        for xx in [cx-10.9,cx+9.5]:rect(base,'Chassis positive hook window',xx,-65.3,1.4,8.6,8.5,2.7,'cut')
    D.computeAll();APP.activeViewport.refresh();adsk.doEvents()
    D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    report=[]
    for o in ROOT.occurrences:
        co=o.component
        if co.name.startswith('REF_'):continue
        assert co.bRepBodies.count==1,co.name
        report.append({'part':co.name,'bodies':1,'solid':co.bRepBodies.item(0).isSolid,'volume_mm3':co.bRepBodies.item(0).volume*1000})
        opt=D.exportManager.createSTLExportOptions(co,str(OUT/'stl_review_only'/(co.name+'.stl')));opt.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(opt)
    assert len(report)==11
    (OUT/'final_parts.json').write_text(json.dumps(report,indent=2))
    print('Motor covers now lock directly to integral base posts. Eleven printed parts.')
except:
    (OUT/'anchor_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
