"""Inspect document visibility and refresh only the final assembly viewport."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v2')
app=c.Application.get();report=[];finaldoc=None
for i in range(app.documents.count):
    doc=app.documents.item(i);d=f.Design.cast(doc.products.itemByProductType('DesignProductType'))
    if not d:continue
    occs=[{'name':o.component.name,'visible':o.isVisible,'bulb':o.isLightBulbOn,'bodies':o.component.bRepBodies.count} for o in d.rootComponent.occurrences]
    report.append({'index':i,'document':doc.name,'modified':doc.isModified,'occurrences':occs})
    if any(o['name'].startswith('REF_PCB_ACTUAL') for o in occs) and 'clean chassis' in doc.name:finaldoc=doc
assert finaldoc
finaldoc.activate();d=f.Design.cast(app.activeProduct);d.timeline.moveToEnd()
for o in d.rootComponent.occurrences:
    o.isLightBulbOn=not o.component.name.startswith(('REF_CLEAR_','REF_PCB_140x120'))
cam=app.activeViewport.camera
report.append({'camera_before':{'eye':cam.eye.asArray(),'target':cam.target.asArray(),'extents':cam.viewExtents}})
cam.cameraType=c.CameraTypes.OrthographicCameraType;cam.isSmoothTransition=False
cam.eye=c.Point3D.create(55,-50,50);cam.target=c.Point3D.create(12.7,15.25,5);cam.upVector=c.Vector3D.create(0,0,1);cam.isFitView=False;cam.viewExtents=45
app.activeViewport.camera=cam
app.activeViewport.visualStyle=c.VisualStyles.ShadedWithVisibleEdgesOnlyVisualStyle
app.activeViewport.refresh();adsk.doEvents()
(OUT/'display_diagnosis.json').write_text(json.dumps(report,indent=2))
print('Final assembly selected; visibility and orthographic camera reset. Diagnostic saved.')

