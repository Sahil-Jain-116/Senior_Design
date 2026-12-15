"""Add four native, floor-supported PCB post ribs without moving interfaces."""
import adsk.core as c, adsk.fusion as f, adsk, json, traceback
from pathlib import Path
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_a')
try:
    app=c.Application.get(); d=f.Design.cast(app.activeProduct)
    assert 'M07' in app.activeDocument.name
    co=next(o.component for o in d.rootComponent.occurrences if o.component.name.startswith('01_BASE'))
    assert not any(s.name.startswith('PCB integral triangular rib') for s in co.sketches), 'Ribs already exist'
    def pt(x,y,z):return c.Point3D.create((x+127)/10,(y+145)/10,z/10)
    for x in [-66,66]:
        for y,direction in [(-47,-1),(65,1)]:
            # Eight-wide rib bears against the outside post face, leaving the
            # center bore, inboard tie return and motor service aisle untouched.
            near=y+direction*4; far=near+direction*12
            pi=co.constructionPlanes.createInput()
            pi.setByOffset(co.yZConstructionPlane,c.ValueInput.createByReal((x-4+127)/10))
            pl=co.constructionPlanes.add(pi);pl.isLightBulbOn=False
            sk=co.sketches.add(pl);sk.name='PCB integral triangular rib '+str((x,y))
            points=[sk.modelToSketchSpace(pt(x-4,near,3)),sk.modelToSketchSpace(pt(x-4,far,3)),sk.modelToSketchSpace(pt(x-4,near,29))]
            for i in range(3):
                line=sk.sketchCurves.sketchLines.addByTwoPoints(points[i],points[(i+1)%3]);line.isFixed=True
            ext=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.JoinFeatureOperation)
            ext.setDistanceExtent(False,c.ValueInput.createByString('8 mm'))
            co.features.extrudeFeatures.add(ext).name='PCB post floor gusset '+str((x,y));sk.isVisible=False
    d.computeAll();assert co.bRepBodies.count==1
    (P/'pcb_gusset_revision.json').write_text(json.dumps({'count':4,'width_mm':8,'floor_run_mm':12,'rise_mm':26,'post_top_unchanged_mm':52,'part_count_unchanged':14,'sensor_and_power_interfaces_unchanged':True},indent=2))
    exec(compile((P/'fusion_check.py').read_text(),'M07_rib_check.py','exec'))
    report=json.loads((P/'native_checks.json').read_text())
    assert not report['interferences'] and not report['feature_errors'],report
    exec(compile((P/'fusion_export_final.py').read_text(),'M07_rib_export.py','exec'))
except:
    (P/'pcb_gusset_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
