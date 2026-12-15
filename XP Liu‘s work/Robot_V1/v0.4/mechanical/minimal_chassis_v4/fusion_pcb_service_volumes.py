"""Import actual KiCad assembly and model connector access as hidden references."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v4')
try:
    exec((OUT/'fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    o=ROOT.occurrences.addNewComponent(c.Matrix3D.create());o.component.name='REF_PCB_ACTUAL_v04_KiCad_models_incomplete'
    APP.importManager.importToTarget(APP.importManager.createSTEPImportOptions(str(OUT/'PCB_v04_actual_populated.step')),o.component)
    bodies=list(o.component.bRepBodies)
    for child in o.component.allOccurrences:bodies.extend(list(child.bRepBodies))
    candidates=[]
    for b in bodies:
        bb=b.boundingBox;lo=[v*10 for v in bb.minPoint.asArray()];hi=[v*10 for v in bb.maxPoint.asArray()];ex=[hi[i]-lo[i]for i in range(3)]
        if abs(ex[0]-140)<.2 and abs(ex[1]-120)<.2 and abs(ex[2]-1.6)<.2:candidates.append((b,lo,hi))
    assert candidates,'Cannot identify PCB substrate for source datum'
    b,lo,hi=candidates[0];m=c.Matrix3D.create();m.setWithArray([-1,0,0,12.7,0,-1,0,9.4,0,0,1,(52-lo[2])/10,0,0,0,1]);o.transform2=m
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    (OUT/'pcb_import_audit.json').write_text(json.dumps({'source_substrate_body':b.name,'source_substrate_min_mm':lo,'source_substrate_max_mm':hi,'transform':m.asArray(),'source_body_count':len(bodies),'missing_models':['PS1','PS2','D1 VRML omitted by STEP exporter'],'board_bottom_target_mm':52,'note':'Native PCB source only; no claim of measured population or cable geometry'},indent=2))
    # Save a local-coordinate mesh; the preview applies the documented transform.
    opt=D.exportManager.createSTLExportOptions(o.component,str(OUT/'PCB_actual_local_reference.stl'));opt.meshRefinement=f.MeshRefinementSettings.MeshRefinementMedium;D.exportManager.execute(opt)
    co=o.component;co.description='Read-only v0.4 KiCad STEP. PS1/PS2 have no models; D1 VRML excluded. Headers and board are nominal library models.'
    for other in ROOT.occurrences:
        if other.component.name.startswith('REF_PCB_140x120'):other.isLightBulbOn=False
    access=json.loads((OUT/'pcb_connector_service.json').read_text())
    for row in access['service_volumes']:
        co=comp('REF_'+row['name']);a=row['min_mm'];b=row['max_mm']
        rect(co,row['purpose'],a[0],a[1],b[0]-a[0],b[1]-a[1],a[2],b[2]-a[2])
        for body in co.bRepBodies:body.name=co.name
        PARTS[-1].isLightBulbOn=False;co.description=row['status']+'; '+row['purpose']
    D.computeAll();issues=[]
    for i in range(D.timeline.count):
        en=D.timeline.item(i).entity
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:issues.append({'name':en.name,'message':en.errorOrWarningMessage})
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M04_straight_posts_secure_mounts.f3d')))
    D.exportManager.execute(D.exportManager.createSTEPExportOptions(str(OUT/'ECE445_M04_straight_posts_secure_mounts.step'),ROOT))
    (OUT/'final_native_health.json').write_text(json.dumps({'timeline':D.timeline.count,'parameters':D.userParameters.count,'feature_errors':issues},indent=2))
    print('Actual PCB and connector service volumes saved.')
except:
    (OUT/'pcb_service_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
