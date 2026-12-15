"""Raise parameterized PCB supports and all PCB references by four millimeters."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v3')
try:
    app=c.Application.get();d=f.Design.cast(app.activeProduct);root=d.rootComponent
    assert 'M03 FINAL' in app.activeDocument.name
    assert abs(d.userParameters.itemByName('pcb_bottom').value-4.8)<1e-6
    d.userParameters.itemByName('pcb_bottom').expression='52 mm'
    for o in root.occurrences:
        name=o.component.name
        if name.startswith('REF_PCB_ACTUAL'):
            m=o.transform2;t=m.translation;t.z+=.4;m.translation=t;o.transform2=m
            audit=json.loads((OUT/'pcb_import_audit.json').read_text());audit['transform']=m.asArray();audit['board_bottom_target_mm']=52
            (OUT/'pcb_import_audit.json').write_text(json.dumps(audit,indent=2))
        elif name.startswith('REF_PCB_140x120') or (name.startswith('REF_CLEAR_') and not name.startswith('REF_CLEAR_MOTOR_PLUG_')):
            for pl in o.component.constructionPlanes:
                definition=f.ConstructionPlaneOffsetDefinition.cast(pl.definition)
                assert definition,name
                definition.offset.value+=.4
    if d.snapshots.hasPendingSnapshot:d.snapshots.add()
    d.computeAll()
    parts=[]
    for o in root.occurrences:
        co=o.component
        if co.name.startswith('REF_'):continue
        assert co.bRepBodies.count==1 and co.bRepBodies.item(0).isSolid,co.name
        opts=d.exportManager.createSTLExportOptions(co,str(OUT/'stl_review_only'/(co.name+'.stl')));opts.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;d.exportManager.execute(opts)
        parts.append({'name':co.name,'bodies':co.bRepBodies.count,'volume_mm3':co.bRepBodies.item(0).volume*1000})
    assert len(parts)==9
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M03_front_PCB_rear_power.f3d')))
    d.exportManager.execute(d.exportManager.createSTEPExportOptions(str(OUT/'ECE445_M03_front_PCB_rear_power.step'),root))
    (OUT/'final_parts.json').write_text(json.dumps(parts,indent=2))
    cam=app.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;app.activeViewport.camera=cam;app.activeViewport.fit();app.activeViewport.refresh();adsk.doEvents()
    print('M03 PCB bottom52: updated supports, references and exports.')
except:
    (OUT/'raise_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
