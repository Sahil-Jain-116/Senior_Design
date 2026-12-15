"""Revise the verified M04 archive: internal frame snaps and taller phone backs."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v5')
PREV=P.parent/'minimal_chassis_v4'
try:
    exec((PREV/'fusion_build_complete.py').read_text().split('\ndef run():')[0])
    OUT=P;APP=c.Application.get()
    doc=APP.importManager.importToNewDocument(APP.importManager.createFusionArchiveImportOptions(str(PREV/'ECE445_M04_straight_posts_secure_mounts.f3d')))
    doc.name='ECE445 M05 - internal frame clips - taller phone support'
    D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    D.userParameters.itemByName('phone_back_h').expression='65 mm'
    D.userParameters.itemByName('phone_back_h').comment='Taller split back support; top Z83 mm. Verify actual phone camera clearance.'
    base=next(o.component for o in ROOT.occurrences if o.component.name=='01_BASE_flat_integral')
    frame=next(o.component for o in ROOT.occurrences if o.component.name=='06_TAG_FRAME_one_piece_lift_off')
    for co in [base,frame]:
        for ex in co.features.extrudeFeatures:
            if ex.name.startswith(('Frame retention tie','External retention slot after rail construction')):ex.isSuppressed=True
    for o in ROOT.occurrences:
        if o.component.name.startswith(('REF_STRAP_frame_','REF_STRAP_phone_')):o.isLightBulbOn=False
    for side in [-1,1]:
        def span(a,b):return (a,b) if side>0 else (-b,-a)
        for yy in [-125,145]:
            a,b=span(121,124.7);rect(base,'Internal frame catch pillar',a,yy-5,b-a,10,3,21)
            a,b=span(123.4,125.1);rect(base,'Frame latch positive retaining window',a,yy-4.3,b-a,8.6,19.9,2.4,'cut')
            a,b=span(125,129);rect(frame,'Internal clip root attached to perimeter',a,yy-4,b-a,8,3.3,2)
            a,b=span(125,126.5);rect(frame,'Frame release flexure',a,yy-4,b-a,8,5.3,20.7)
            pts=[(side*x,z) for x,z in [(123.7,21.5),(125.05,20.15),(125.05,22),(123.7,22)]]
            profile_xz(frame,'Self guiding frame latch hook',pts,yy,8)
    # Schematic phone bands clear the new continuous upper back supports.
    for xx in [-62.5,62.5]:
        co=comp('REF_STRAP_phone_M05_'+str(xx)+'_routing_only')
        rect(co,'Phone band front',xx-1,-116.9,2,.8,-.8,95.6)
        rect(co,'Phone band rear clear of back support',xx-1,-91.9,2,.8,-.8,95.6)
        rect(co,'Phone top elastic return',xx-1,-116.9,2,25.8,94,.8)
        rect(co,'Phone bottom elastic return',xx-1,-116.9,2,25.8,-.8,.8)
        PARTS[-1].opacity=.7
    D.computeAll();APP.activeViewport.refresh();adsk.doEvents()
    ROOT=D.rootComponent
    pcb=next(o for o in ROOT.occurrences if o.component.name.startswith('REF_PCB_ACTUAL'))
    m=pcb.transform2;t=m.translation;t.z=5.2;m.translation=t;pcb.transform2=m
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    APP.activeViewport.refresh();adsk.doEvents()
    for folder in ['stl_review_only','stl_print_oriented']:(P/folder).mkdir(exist_ok=True)
    parts=[]
    for o in ROOT.occurrences:
        co=o.component
        if co.name.startswith('REF_'):continue
        assert co.bRepBodies.count==1,co.name
        parts.append({'name':co.name,'solid':co.bRepBodies.item(0).isSolid})
        op=D.exportManager.createSTLExportOptions(co,str(P/'stl_review_only'/(co.name+'.stl')));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(op)
    assert len(parts)==11
    (P/'design_changes.json').write_text(json.dumps({'phone_back_above_seat_mm':65,'phone_back_top_mm':83,'frame_snap_count':4,'frame_ties_required':False,'printed_parts':parts,'release':'Flex each internal tongue outward about 1 mm and lift that corner slightly. Do not lift the loaded robot by the frame.','limits':'Nominal fit only. Phone camera/controls and snap flex fatigue require physical verification.'},indent=2))
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(P/'ECE445_M05_internal_clips_tall_phone.f3d')))
    D.exportManager.execute(D.exportManager.createSTEPExportOptions(str(P/'ECE445_M05_internal_clips_tall_phone.step'),ROOT))
    APP.activeViewport.fit();APP.activeViewport.refresh()
    print('M05 exported: four internal frame snaps; phone supports65 mm above seat;11 parts.')
except:
    (P/'build_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
