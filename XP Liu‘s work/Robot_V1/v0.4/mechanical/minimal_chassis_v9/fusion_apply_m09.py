"""Recreate M09 as named native features in a separate imported M08 document.

Prepared for execution in Fusion's Python console. Not run by the offline builder.
"""
from pathlib import Path
import traceback,json
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v9')
try:
    exec((P.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get()
    doc=APP.importManager.importToNewDocument(APP.importManager.createFusionArchiveImportOptions(str(P.parent/'minimal_chassis_v8/ECE445_M08_fit_revision.f3d')))
    doc.name='ECE445 M09 - tie saddles and shell registration'
    D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[]
    base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_'))
    def block(name,x0,x1,y0,y1,z0,z1,mode='join'):
        rect(base,name,x0-127,y0-145,x1-x0,y1-y0,z0,z1-z0,mode)
    for side in [-1,1]:
        cx=127+side*60;seat=7.3 if side>0 else 7.5
        for cy in [117,142]:
            for a,b in [(-12.6,-8.4),(8.4,12.6)]:
                block('M09 remove tall motor hook',cx+a,cx+b,cy-3.1,cy+3.1,seat,35,'cut')
        for a,b in [(-9,-5),(5,9)]:
            block('M09 remove old front stop',cx+a-.01,cx+b+.01,110.79,112.61,3,seat+6.01,'cut')
            block('M09 front stop face Y112.75',cx+a,cx+b,110.8,112.75,3,seat+6)
        for a,b in [(-11.5,-8.7),(8.7,11.5)]:
            block('M09 remove old rear stop',cx+a-.01,cx+b+.01,149.99,152.51,3,seat+6.01,'cut')
            block('M09 rear stop face Y149.85',cx+a,cx+b,149.85,152.5,3,seat+6)
        for a,b in [(-12.5,-9.5),(9.5,12.5)]:
            for y0,y1 in [(121,137.5),(145,149.5)]:
                block('M09 rigid low lateral datum',cx+a,cx+b,y0,y1,seat,seat+4)
        for cy in [117,142]:
            block('M09 transverse tie tunnel 4.2x2',cx-13,cx+13,cy-2.1,cy+2.1,3.4,5.4,'cut')
        adsk.doEvents()
    for x0,x1 in [(14.65,15.5),(238.5,239.35)]:
        for y0,y1 in [(72,86),(168,195)]:
            block('M09 shell side registration 0.25 clearance',x0,x1,y0,y1,0,3)
    block('M09 shell front registration 0.25 clearance',80,174,7.65,8.5,0,3)
    base.name='01_BASE_M09_tie_saddles_shell_registers'
    assert base.bRepBodies.count==1 and base.bRepBodies.item(0).isSolid
    D.activateRootComponent();D.computeAll()
    errors=[]
    for i in range(D.timeline.count):
        en=D.timeline.item(i).entity
        if en and getattr(en,'isSuppressed',False):continue
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:
            errors.append({'name':en.name,'message':en.errorOrWarningMessage})
    assert not errors,errors
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(P/'ECE445_M09_tie_revision.f3d')))
    D.exportManager.execute(D.exportManager.createSTEPExportOptions(str(P/'ECE445_M09_tie_revision_assembly.step'),ROOT))
    cam=APP.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True
    APP.activeViewport.camera=cam;APP.activeViewport.fit();APP.activeViewport.refresh()
    (P/'fusion_execution_verified.json').write_text(json.dumps({'feature_errors':errors,'printed_base_solid_count':1,'native_archive_exported':True},indent=2))
    print('M09 native features and archive completed')
except:
    (P/'fusion_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
