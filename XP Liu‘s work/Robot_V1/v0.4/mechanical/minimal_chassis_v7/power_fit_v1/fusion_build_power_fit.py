"""Two standalone native fit-test mounts; no printer commands."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/power_fit_v1')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    OUT=P;APP=c.Application.get();doc=APP.documents.add(c.DocumentTypes.FusionDesignDocumentType)
    doc.name='ECE445 POWER FIT V1 - battery tie frame + converter end latch'
    D=f.Design.cast(APP.activeProduct);D.designType=f.DesignTypes.ParametricDesignType;ROOT=D.rootComponent;PARTS=[]
    for n,v,note in [('battery_length',84,'User confirmed flat plate'),('battery_width',43,'User confirmed flat plate'),('battery_clearance',.3,'Trial clearance per side'),('converter_length',70,'User measured'),('converter_width',39,'User measured'),('metal_thickness',1,'User approximate'),('metal_gap',1.5,'Trial1 mm metal plus0.5 vertical assembly clearance'),('floor_t',2.4,'Flat bearing frame'),('pin_bore',2.1,'Trial raw1.75 filament pin interface')]:D.userParameters.add(n,val(v),'mm',note)
    def hz(co,name,x,y,d,h=10):
        sk=co.sketches.add(co.xYConstructionPlane);sk.name=name
        ci=sk.sketchCurves.sketchCircles.addByCenterRadius(p(x+127,y+145),d/20);ci.centerSketchPoint.isFixed=True
        ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation);ii.setDistanceExtent(False,val(h));ii.participantBodies=list(co.bRepBodies)
        co.features.extrudeFeatures.add(ii).name=name;sk.isVisible=False
    battery=comp('PF01_BATTERY_84x43_tie_frame')
    rect(battery,'Flat battery bearing frame',-46.3,-28.8,'battery_length+8.6 mm','battery_width+14.6 mm',0,'floor_t')
    rect(battery,'Open center - flat underside access',-37,-17.8,74,35.6,0,2.4,'cut')
    for yy in [-23.8,21.8]:rect(battery,'Battery long-side locator',-44.3,yy,88.6,2,2.4,5.6)
    rect(battery,'Battery closed short-end datum',-44.3,-21.8,2,43.6,2.4,5.6)
    for yy in [-21.8,8]:rect(battery,'Battery cable-end corner stop',42.3,yy,2,13.8,2.4,5.6)
    for xx in [-23,23]:
        for yy in [-27.8,22.8]:rect(battery,'Battery tie path to matching chassis slots',xx-1.8,yy,3.6,5,0,9,'cut')
    for x,y in [(-42.3,-26),(42.3,26)]:hz(battery,'Optional frame locating filament pin',x,y,2.1)
    # Chassis keys can later enter these through openings without raising the part.
    for yy in [-20.6,18]:rect(battery,'Generic transverse locating-key opening',-12,yy,24,2.6,0,2.4,'cut')
    converter=comp('PF02_CONVERTER_70x39_short_end_latch')
    # Display beside battery; manufacturing export is normalized separately.
    cx=115
    rect(converter,'Flat open converter frame',cx-38,-24,76,48,0,'floor_t')
    rect(converter,'Center relief keeps metal underside exposed',cx-31.5,-16.5,63,33,0,2.4,'cut')
    rect(converter,'Free long spring arm relief',cx+35.4,-18,4,42,0,2.4,'cut')
    for xx in [cx-39,cx+33]:rect(converter,'Clear photographed short-end PCB notch',xx,2,6,7,0,7,'cut')
    for yy in [-21.3,19.7]:rect(converter,'Metal plate long-edge locator',cx-31,yy,62,1.6,2.4,1.6)
    for yy in [-16,10]:
        rect(converter,'Fixed short-end bearing wall',cx-37.4,yy,2.2,6,2.4,2.7)
        rect(converter,'Fixed short-end capture lip',cx-37.4,yy,3.2,6,'floor_t+metal_gap',1.2)
    rect(converter,'Opposite short-end lateral stop',cx+35.2,-16,1.1,6,2.4,1.6)
    rect(converter,'Long in-plane flexure root and arm',cx+36.6,-21,1.2,37,0,5.4)
    profile_xz(converter,'Ramped short-end releasable catch',[(cx+34.2,3.9),(cx+37.8,3.9),(cx+37.8,6),(cx+35.4,6),(cx+34.2,4.6)],13,6)
    rect(converter,'Finger release tab',cx+37.8,10,3.2,6,3.9,2.1)
    for x,y in [(cx-34,-21.8),(cx+33,21.8)]:hz(converter,'Optional converter-to-chassis filament pin',x,y,2.1)
    for yy in [-22.8,20.2]:rect(converter,'Generic transverse locating-key opening',cx-12,yy,24,2.6,0,2.4,'cut')
    # References are separate components, never mixed into printed exports.
    ref=comp('REF_BATTERY_84x43_flat_footprint_only')
    rect(ref,'Plate footprint; outer height intentionally not inferred',-42,-21.5,84,43,2.4,1)
    PARTS[-1].opacity=.25;PARTS[-1].isLightBulbOn=False
    ref=comp('REF_CONVERTER_70x39x1_metal_edge_only')
    rect(ref,'Approximate flat metal plate for clamp check',cx-35,-19.5,70,39,2.4,1)
    PARTS[-1].opacity=.3;PARTS[-1].isLightBulbOn=False
    D.computeAll();APP.activeViewport.refresh();adsk.doEvents()
    report=[];issues=[];(P/'stl').mkdir(exist_ok=True)
    for co in [battery,converter]:
        assert co.bRepBodies.count==1,(co.name,co.bRepBodies.count)
        assert co.bRepBodies.item(0).isSolid,co.name
        co.bRepBodies.item(0).name=co.name
        bb=co.bRepBodies.item(0).boundingBox
        report.append({'part':co.name,'volume_mm3':co.bRepBodies.item(0).volume*1000,'bbox_mm':[[v*10 for v in bb.minPoint.asArray()],[v*10 for v in bb.maxPoint.asArray()]],'solid':True})
        op=D.exportManager.createSTLExportOptions(co,str(P/'stl'/(co.name+'.stl')));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(op)
    for i in range(D.timeline.count):
        en=D.timeline.item(i).entity
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:issues.append({'name':en.name,'message':en.errorOrWarningMessage})
    (P/'native_report.json').write_text(json.dumps({'parts':report,'feature_errors':issues,'timeline':D.timeline.count,'parameters':D.userParameters.count,'status':'Fit test only; no print submitted'},indent=2))
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(P/'ECE445_POWER_FIT_V1.f3d')))
    D.exportManager.execute(D.exportManager.createSTEPExportOptions(str(P/'ECE445_POWER_FIT_V1.step'),ROOT))
    cam=APP.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;APP.activeViewport.camera=cam;APP.activeViewport.fit();APP.activeViewport.refresh()
    print('POWER FIT V1 exported: two independent native parts, battery cable exit16 mm, converter short-end release latch.')
except:
    (P/'build_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
