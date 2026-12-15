"""Complete motor pin passages and model nominal formed filament end stops."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v6')
try:
    exec((P.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    OUT=P;app=c.Application.get();d=f.Design.cast(app.activeProduct);r=d.rootComponent
    APP=app;D=d;ROOT=r
    assert 'M06' in app.activeDocument.name
    base=next(o.component for o in r.occurrences if o.component.name=='01_BASE_flat_integral')
    for side in [-1,1]:
        tray=next(o.component for o in r.occurrences if o.component.name=='02_MOTOR_'+('left' if side>0 else 'right')+'_vendor_seat')
        for co in [base,tray]:
            hole_y(co,'Completed motor cap pin path through adjacent cheeks',side*74.25,-61,11.5,'pin_bore',20)
            for yy in [-67.45,-54.55]:hole_y(co,'Motor filament formed head recess',side*74.25,yy,11.5,3.4,1.1)
    pinlist=json.loads((P/'pin_schedule.json').read_text())
    for item in pinlist:
        name=item['joint'];axis=item['axis'];center=item['center_mm'];span=6.5 if name.startswith('shell_') else 12 if name.startswith('motor_') else 14 if name.startswith('caster_') else 39 if name.startswith('phone_') else 16
        co=next(o.component for o in r.occurrences if o.component.name=='REF_PIN_'+name)
        if name.startswith('shell_'):item['nominal_cut_length_mm']=10
        ex=co.features.extrudeFeatures.item(0);sy=ex.symmetricExtent
        sy.distance.expression=str(span+.4 if sy.isFullLength else (span+.4)/2)+' mm'
        for sign in [-1,1]:
            x,y,z=center;offset=sign*(span/2+.45)
            if axis=='X':x+=offset
            else:y+=offset
            pi=co.constructionPlanes.createInput();pi.setByOffset(co.yZConstructionPlane if axis=='X' else co.xZConstructionPlane,val(x+127 if axis=='X' else -(y+145)))
            pl=co.constructionPlanes.add(pi);pl.isLightBulbOn=False;sk=co.sketches.add(pl)
            sk.sketchCurves.sketchCircles.addByCenterRadius(sk.modelToSketchSpace(p(x+127,y+145,z)),.15)
            ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.JoinFeatureOperation);ii.setSymmetricExtent(val(.5),True)
            co.features.extrudeFeatures.add(ii).name='Nominal formed filament stop D3 x0.5';sk.isVisible=False
        assert co.bRepBodies.count==1
        item.update({'bearing_span_mm':span,'finished_nominal_shaft_mm':span+.4,'nominal_head_diameter_mm':3,'nominal_head_thickness_mm':.5,'nominal_finished_overall_mm':span+1.4,'end_forming':'Trial geometry, not manufacturing validation. Keep0.2 axial play per side.'})
    (P/'pin_schedule.json').write_text(json.dumps(pinlist,indent=2))
    for o in r.occurrences:
        if not o.component.name.startswith('REF_') or o.component.name.startswith('REF_PIN_'):
            for body in o.component.bRepBodies:body.name=o.component.name
        if o.component.name.startswith(('01_','02_')):
            assert o.component.bRepBodies.count==1
            op=d.exportManager.createSTLExportOptions(o.component,str(P/'stl_review_only'/(o.component.name+'.stl')));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;d.exportManager.execute(op)
    pcb=next(o for o in r.occurrences if o.component.name.startswith('REF_PCB_ACTUAL'))
    m=pcb.transform2;t=m.translation;t.z=5.2;m.translation=t;pcb.transform2=m
    if d.snapshots.hasPendingSnapshot:d.snapshots.add()
    app.activeViewport.refresh();adsk.doEvents()
    assert abs(pcb.transform2.translation.z-5.2)<1e-6
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(P/'ECE445_M06_integral_tag_shell_filament_pins.f3d')))
    d.exportManager.execute(d.exportManager.createSTEPExportOptions(str(P/'ECE445_M06_integral_tag_shell_filament_pins.step'),r))
    (P/'pose_verified.json').write_text(json.dumps({'PCB_bottom_mm':52,'phone_back_above_seat_mm':d.userParameters.itemByName('phone_back_h').value*10,'frame_stock_length_mm':10,'pins':len(pinlist)},indent=2))
    app.activeViewport.fit();app.activeViewport.refresh();print('M06 final pose and nominal formed filament heads saved.')
except:
    (P/'finish_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
