"""Export and reopen only the integral chassis for the base design review."""
import adsk.core as c, adsk.fusion as f, adsk, json, traceback
from pathlib import Path
OUT=Path(__file__).parent

def run(context):
    try:
        app=c.Application.get();design=f.Design.cast(app.activeProduct)
        comp=next(x for x in design.allComponents if x.name=='01_chassis')
        assert comp.bRepBodies.count==1 and comp.bRepBodies.item(0).isSolid
        volume=comp.bRepBodies.item(0).volume
        dest=OUT/'ECE445_R10_Chassis.f3d'
        assert design.exportManager.execute(design.exportManager.createFusionArchiveExportOptions(str(dest),comp))
        im=app.importManager;im.importToNewDocument(im.createFusionArchiveImportOptions(str(dest)))
        design=f.Design.cast(app.activeProduct);design.computeAll()
        bodies=[b for co in design.allComponents for b in co.bRepBodies]
        assert len(bodies)==1 and bodies[0].isSolid
        assert abs(bodies[0].volume-volume)<1e-5
        vp=app.activeViewport;cam=vp.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;vp.camera=cam;vp.fit();vp.refresh();adsk.doEvents()
        (OUT/'fusion_base_reopen_check.json').write_text(json.dumps({'single_solid':True,'volume_mm3':volume*1000,'reopened_archive':True},indent=2))
    except:
        (OUT/'fusion_base_export_error.txt').write_text(traceback.format_exc())
