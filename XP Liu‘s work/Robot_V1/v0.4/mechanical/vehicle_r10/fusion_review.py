"""Apply occurrence colors, reopen the archive, and capture review views."""
import adsk.core as c, adsk.fusion as f, adsk, json, traceback
from pathlib import Path
OUT=Path(__file__).parent

def run(context):
    try:
        app=c.Application.get();design=f.Design.cast(app.activeProduct)
        assert any(comp.name=='01_chassis' for comp in design.allComponents)
        palette={ap.name[4:]:ap for ap in design.appearances if ap.name.startswith('R10 ')}
        for occ in design.rootComponent.occurrences:
            comp=occ.component;group=comp.attributes.itemByName('ECE445','group').value
            key='white' if group=='tag_white' else 'black' if group=='tag_black' else group if group in palette else 'structure'
            occ.appearance=palette[key]
            occ.isLightBulbOn=True
        design.computeAll()
        vp=app.activeViewport;cam=vp.camera
        cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;vp.camera=cam;vp.fit();vp.refresh();adsk.doEvents()
        em=design.exportManager
        em.execute(em.createFusionArchiveExportOptions(str(OUT/'ECE445_R10_Fusion.f3d')))
        em.execute(em.createSTEPExportOptions(str(OUT/'ECE445_R10.step')))
        # Reopen the actual deliverable, rather than checking only the generating session.
        im=app.importManager;im.importToNewDocument(im.createFusionArchiveImportOptions(str(OUT/'ECE445_R10_Fusion.f3d')))
        design=f.Design.cast(app.activeProduct);design.computeAll();vp=app.activeViewport
        report=[];errors=[]
        for occ in design.rootComponent.occurrences:
            comp=occ.component
            report.append({'name':comp.name,'bodies':comp.bRepBodies.count,'solid':all(b.isSolid for b in comp.bRepBodies),'volume_mm3':sum(b.volume for b in comp.bRepBodies)*1000,'color':occ.appearance.name if occ.appearance else None})
        for i in range(design.timeline.count):
            e=design.timeline.item(i).entity
            if e and hasattr(e,'healthState') and e.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:errors.append({'name':e.name,'message':e.errorOrWarningMessage})
        def capture(name):
            cam=vp.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;vp.camera=cam;vp.fit();vp.refresh();adsk.doEvents()
            vp.saveAsImageFile(str(OUT/name),1600,1100)
        capture('fusion_exterior.png')
        for occ in design.rootComponent.occurrences:
            name=occ.component.name
            if name.startswith(('20_','21_','22_','23_','24_','26_','27_','tag_','STOCK_corner','STOCK_pod')):occ.isLightBulbOn=False
        capture('fusion_interior.png')
        for occ in design.rootComponent.occurrences:
            name=occ.component.name
            occ.isLightBulbOn=name.startswith(('01_','06_','17_','STOCK_phone','STOCK_uwb_socket'))
        capture('fusion_supports.png')
        for occ in design.rootComponent.occurrences:
            occ.isLightBulbOn=occ.component.name=='01_chassis'
        capture('fusion_chassis.png')
        cam=vp.camera;cam.eye=c.Point3D.create(-40,50,32);cam.target=c.Point3D.create(0,-2,4);cam.upVector=c.Vector3D.create(0,0,1);cam.isFitView=True;vp.camera=cam;vp.fit();vp.refresh();adsk.doEvents()
        vp.saveAsImageFile(str(OUT/'fusion_chassis_rear.png'),1600,1100)

        # Leave an open chassis in Fusion for inspection; the archive opens assembled.
        for occ in design.rootComponent.occurrences:
            name=occ.component.name
            occ.isLightBulbOn=not name.startswith(('20_','21_','22_','23_','24_','26_','27_','tag_','STOCK_corner','STOCK_pod'))
        cam=vp.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;vp.camera=cam;vp.fit();vp.refresh()
        (OUT/'fusion_reopen_check.json').write_text(json.dumps({'parts':report,'timeline_items':design.timeline.count,'feature_errors':errors,'reopened_archive':True},indent=2))
    except:
        (OUT/'fusion_review_error.txt').write_text(traceback.format_exc())
