"""One-piece Tag shell on integral chassis seats, with raw-filament retaining pins."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v6')
PREV=P.parent/'minimal_chassis_v4'
try:
    exec((PREV/'fusion_build_complete.py').read_text().split('\ndef run():')[0])
    OUT=P;APP=c.Application.get()
    doc=APP.importManager.importToNewDocument(APP.importManager.createFusionArchiveImportOptions(str(P.parent/'minimal_chassis_v5/ECE445_M05_internal_clips_tall_phone.f3d')))
    doc.name='ECE445 M06 FINAL - integral Tag shell - filament pins'
    D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    def progress(s):(P/'build_progress.txt').write_text(s)
    def get(prefix):return next(o.component for o in ROOT.occurrences if o.component.name.startswith(prefix))
    base=get('01_');frame=get('06_');pin_specs=[]
    def hole_x(co,name,x,y,z,diam,length):
        pi=co.constructionPlanes.createInput();pi.setByOffset(co.yZConstructionPlane,val(x+127));pl=co.constructionPlanes.add(pi);pl.isLightBulbOn=False
        sk=co.sketches.add(pl);sk.name=name+' circle';pt=sk.modelToSketchSpace(p(x+127,y+145,z))
        ci=sk.sketchCurves.sketchCircles.addByCenterRadius(pt,ev(diam)/20);ci.centerSketchPoint.isFixed=True
        sk.sketchDimensions.addDiameterDimension(ci,c.Point3D.create(pt.x+.4,pt.y+.4,0)).parameter.expression=str(diam) if isinstance(diam,str) else str(diam)+' mm'
        ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation);ii.setSymmetricExtent(val(length),True);ii.participantBodies=list(co.bRepBodies)
        co.features.extrudeFeatures.add(ii).name=name;sk.isVisible=False
    def pin(name,axis,center,length):
        pin_specs.append({'joint':name,'axis':axis,'center_mm':center,'raw_stock_diameter_mm':1.75,'nominal_cut_length_mm':length,'nominal_bore_mm':2.1})
        co=comp('REF_PIN_'+name)
        x,y,z=center
        pi=co.constructionPlanes.createInput()
        pi.setByOffset(co.yZConstructionPlane if axis=='X' else co.xZConstructionPlane,val(x+127 if axis=='X' else -(y+145)))
        pl=co.constructionPlanes.add(pi);pl.isLightBulbOn=False;sk=co.sketches.add(pl)
        pt=sk.modelToSketchSpace(p(x+127,y+145,z));sk.sketchCurves.sketchCircles.addByCenterRadius(pt,.0875)
        ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.NewBodyFeatureOperation);ii.setSymmetricExtent(val(length),True)
        co.features.extrudeFeatures.add(ii).name='Raw filament stock envelope - end stops not modeled';sk.isVisible=False
    progress('Frame pin interfaces')
    for side in [-1,1]:
        def span(a,b):return (a,b) if side>0 else (-b,-a)
        for yy in [-125,145]:
            a,b=span(123.6,125);rect(frame,'Remove frame snap hook for pin assembly',a,yy-4.1,b-a,8.2,20,2.1,'cut')
            a,b=span(126.5,127.5);rect(frame,'Rigid shell pin tongue reinforcement',a,yy-4,b-a,8,5.3,20.7)
            for co in [base,frame]:hole_x(co,'Shell filament cross pin through both members',side*124.25,yy,15,'pin_bore',10)
            pin('shell_'+str(side)+'_'+str(yy),'X',[side*124.25,yy,15],10)
    progress('Motor cap pin interfaces')
    for side in [-1,1]:
        cx=side*86;co=get('07_MOTOR_'+('left' if side>0 else 'right'))
        for a,b in [(cx-11,cx-9.9),(cx+9.9,cx+11)]:rect(co,'Remove motor snap hook for rigid pinned assembly',a,-65.1,b-a,8.2,8.7,2.4,'cut')
        px=side*74.25
        rect(co,'Motor cap pin bearing boss',px-1.9,-65,3.8,8,9.1,5.2)
        rect(base,'Clear rigid cap pin boss between chassis cheeks',px-2.2,-65.3,4.4,8.6,9.0,7,'cut')
        for member in [base,co]:hole_y(member,'Motor cap filament pin through chassis cheeks',px,-61,11.5,'pin_bore',15)
        co.name=co.name.replace('snap_cover','pinned_cover')
        pin('motor_cap_'+str(side),'Y',[px,-61,11.5],18)
    progress('Caster saddle pin interfaces')
    caster=get('03_')
    for side in [-1,1]:
        for a,b in [(22,25.7),(32.3,36)]:
            lo,hi=(a,b) if side>0 else (-b,-a)
            rect(base,'Integral caster saddle pin cheek',lo,112,hi-lo,8,3,6)
        for co in [base,caster]:hole_x(co,'Caster saddle filament cross pin',side*29,116,6,'pin_bore',18)
        pin('caster_saddle_'+str(side),'X',[side*29,116,6],18)
    progress('Adjustable phone pin interfaces')
    for side in [-1,1]:
        lo,hi=(56,88) if side>0 else (-88,-56)
        for yy,depth in [(-125,5.7),(-89.7,3.7)]:rect(base,'Integral indexed phone pin bearing rail',lo,yy,hi-lo,depth,3,4)
        for offset in [-10,-5,0,5,10]:hole_y(base,'Phone width index cross bore',side*72+offset,-105.5,5,'pin_bore',42)
        co=get('04_PHONE_'+('left' if side>0 else 'right'))
        hole_y(co,'Phone jaw cross pin for indexed width',side*72,-104.5,5,'pin_bore',32)
        pin('phone_jaw_'+str(side),'Y',[side*72,-105.5,5],43)
    # Existing UWB mortises and cross-bores already implement this joint pattern.
    for side in [-1,1]:pin('UWB_'+str(side),'Y',[side*99,77,12],22)
    progress('Exporting native model and meshes')
    D.computeAll();APP.activeViewport.refresh();adsk.doEvents();ROOT=D.rootComponent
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
        co.bRepBodies.item(0).name=co.name
        parts.append({'part':co.name,'bodies':1,'solid':co.bRepBodies.item(0).isSolid})
        op=D.exportManager.createSTLExportOptions(co,str(P/'stl_review_only'/(co.name+'.stl')));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(op)
    assert len(parts)==11
    (P/'pin_schedule.json').write_text(json.dumps(pin_specs,indent=2))
    (P/'final_parts.json').write_text(json.dumps(parts,indent=2))
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(P/'ECE445_M06_integral_tag_shell_filament_pins.f3d')))
    D.exportManager.execute(D.exportManager.createSTEPExportOptions(str(P/'ECE445_M06_integral_tag_shell_filament_pins.step'),ROOT))
    progress('Export complete');APP.activeViewport.fit();APP.activeViewport.refresh()
    print('M06 exported: one integral Tag shell; integral chassis seats;12 filament pins;11 printed parts.')
except:
    (P/'build_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
