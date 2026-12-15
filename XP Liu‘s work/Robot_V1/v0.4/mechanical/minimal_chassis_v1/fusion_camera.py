import adsk.core as c,adsk.fusion as f,json
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v1')
app=c.Application.get();v=app.activeViewport;cam=v.camera
(OUT/'camera_before.json').write_text(json.dumps({'eye':cam.eye.asArray(),'target':cam.target.asArray(),'up':cam.upVector.asArray(),'extent':cam.viewExtents}))
cam.cameraType=c.CameraTypes.OrthographicCameraType
cam.eye=c.Point3D.create(55,-50,50);cam.target=c.Point3D.create(12.7,15.25,3.5);cam.upVector=c.Vector3D.create(0,0,1)
cam.isFitView=False;cam.viewExtents=45;cam.isSmoothTransition=False;v.camera=cam;v.refresh()
print('Explicit orthographic review camera applied')
