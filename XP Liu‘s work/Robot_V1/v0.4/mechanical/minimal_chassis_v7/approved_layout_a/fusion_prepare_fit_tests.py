"""Extract exact ToF/CAM interface coupons from the validated chassis body."""
from pathlib import Path
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_a')
Q=P.parent/'power_sensor_fit_v3';Q.mkdir(exist_ok=True);(Q/'stl').mkdir(exist_ok=True)
try:
    exec(compile((P/'fusion_export_pose_manifest.py').read_text(),'poses.py','exec'))
    app=c.Application.get();source_doc=app.activeDocument;source=f.Design.cast(app.activeProduct)
    assert 'M07' in source_doc.name
    base=next(o for o in source.rootComponent.occurrences if o.component.name.startswith('01_')).bRepBodies.item(0)
    temp=f.TemporaryBRepManager.get();derived=[]
    for name,x,w in [('11_TOF_5396_exact_chassis_coupon',32.8,32.8),('12_ESP32CAM_exact_chassis_coupon',0,32.4)]:
        body=temp.copy(base)
        cutter=temp.createBox(c.OrientedBoundingBox3D.create(c.Point3D.create((127+x)/10,1.5,1.9),c.Vector3D.create(1,0,0),c.Vector3D.create(0,1,0),w/10,1.4,4))
        assert temp.booleanOperation(body,cutter,f.BooleanTypes.IntersectionBooleanType)
        derived.append((name,body))
    doc=app.documents.add(c.DocumentTypes.FusionDesignDocumentType);doc.name='ECE445 M07 exact ToF and ESP32-CAM fit coupons'
    d=f.Design.cast(app.activeProduct);d.designType=f.DesignTypes.DirectDesignType;rows=[]
    for i,(name,body) in enumerate(derived):
        bb=body.boundingBox;lo=bb.minPoint.asArray();m=c.Matrix3D.create();m.translation=c.Vector3D.create(-lo[0]+i*5,-lo[1],-lo[2]);assert temp.transform(body,m)
        o=d.rootComponent.occurrences.addNewComponent(c.Matrix3D.create());o.component.name=name;native=o.component.bRepBodies.add(body);native.name=name
        assert native.isSolid and o.component.bRepBodies.count==1
        op=d.exportManager.createSTLExportOptions(o,str(Q/'stl'/(name+'.stl')));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;d.exportManager.execute(op)
        rows.append(dict(part=name,volume_mm3=native.volume*1000,derived_from='Exact Boolean intersection of validated M07 base, no redrawn grip geometry'))
    d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(Q/'ECE445_SENSOR_FIT_V3.f3d')))
    d.exportManager.execute(d.exportManager.createSTEPExportOptions(str(Q/'ECE445_SENSOR_FIT_V3.step'),d.rootComponent))
    (Q/'native_coupon_report.json').write_text(json.dumps(rows,indent=2))
    source_doc.activate();app.activeViewport.fit();app.activeViewport.refresh()
    print('Exact ToF and ESP32-CAM chassis coupons exported. Source chassis unchanged.')
except:
    (Q/'build_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
