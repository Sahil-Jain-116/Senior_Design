"""Import manufacturer's STEP into a new Fusion document and inspect native BRep."""
import adsk.core as c, adsk.fusion as f, json, traceback, hashlib
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v1')
def run():
    try:
        app=c.Application.get()
        doc=app.documents.add(c.DocumentTypes.FusionDesignDocumentType)
        doc.name='M01 FIT0450 official reference - nominal vendor geometry'
        design=f.Design.cast(app.activeProduct);root=design.rootComponent
        design.unitsManager.distanceDisplayUnits=f.DistanceUnits.MillimeterDistanceUnits
        path=OUT/'sources/FIT0450_official/FIT0450.STEP'
        app.importManager.importToTarget(app.importManager.createSTEPImportOptions(str(path)),root)
        def box(b):
            q=b.boundingBox
            return {'min':[v*10 for v in q.minPoint.asArray()],'max':[v*10 for v in q.maxPoint.asArray()],'size':[(b-a)*10 for a,b in zip(q.minPoint.asArray(),q.maxPoint.asArray())]}
        bodies=list(root.bRepBodies)
        for occ in root.allOccurrences:bodies.extend(list(occ.bRepBodies))
        report={'source':'https://wiki.dfrobot.com/fit0450','sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'root_bbox':box(root),'bodies':[],'cylinders':[],'planes':[]}
        for i,b in enumerate(bodies):
            report['bodies'].append({'id':i,'name':b.name,'solid':b.isSolid,'bbox':box(b),'volume_mm3':b.volume*1000})
            for face in b.faces:
                cy=c.Cylinder.cast(face.geometry)
                if cy:report['cylinders'].append({'body':i,'r':cy.radius*10,'origin':[v*10 for v in cy.origin.asArray()],'axis':cy.axis.asArray(),'bbox':box(face)})
                pl=c.Plane.cast(face.geometry)
                if pl and face.area*100>60:report['planes'].append({'body':i,'area_mm2':face.area*100,'origin':[v*10 for v in pl.origin.asArray()],'normal':pl.normal.asArray(),'bbox':box(face)})
        (OUT/'motor_model_audit.json').write_text(json.dumps(report,indent=2))
        em=design.exportManager;em.execute(em.createFusionArchiveExportOptions(str(OUT/'FIT0450_official_reference.f3d')))
        camera=app.activeViewport.camera;camera.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;camera.isFitView=True;app.activeViewport.camera=camera;app.activeViewport.fit()
        app.activeViewport.saveAsImageFile(str(OUT/'motor_official_fusion.png'),1400,1000)
        print('FIT0450 import complete:',len(bodies),'bodies')
    except:
        (OUT/'fusion_motor_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
run()
