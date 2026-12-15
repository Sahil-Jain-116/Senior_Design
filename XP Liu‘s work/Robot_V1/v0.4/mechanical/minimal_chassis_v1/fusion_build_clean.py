"""M01B clean native Fusion construction. Vendor STEP is reference-only.

Interface widths/heights and offsets have native sketch/extrusion dimensions.
Layout anchors are fixed in individual sketches; no claim that every placement
is driven by one global parameter table. No legacy chassis solids are loaded.
"""
import adsk.core as c, adsk.fusion as f, adsk, json, traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v1')
APP=None;D=None;ROOT=None;PARTS=[]
def p(x,y,z=0):return c.Point3D.create(x/10,y/10,z/10)
def val(s):return c.ValueInput.createByString(str(s) if isinstance(s,str) else str(s)+' mm')
def ev(s):return D.unitsManager.evaluateExpression(str(s) if isinstance(s,str) else str(s)+' mm','mm')*10
def log(s):
    with (OUT/'fusion_build.log').open('a') as q:q.write(str(s)+'\n')
def comp(name):
    o=ROOT.occurrences.addNewComponent(c.Matrix3D.create());o.component.name=name;PARTS.append(o);return o.component
def plane(co,z):
    if abs(ev(z))<1e-8:return co.xYConstructionPlane
    i=co.constructionPlanes.createInput();i.setByOffset(co.xYConstructionPlane,val(z));pl=co.constructionPlanes.add(i);pl.isLightBulbOn=False;return pl
def rect(co,name,x,y,w,h,z,depth,op='join'):
    # Review coordinates become positive sketch coordinates at the deck corner.
    x+=127;y+=145;ww=ev(w);hh=ev(h)
    sk=co.sketches.add(plane(co,z));sk.name=name+' profile'
    lines=sk.sketchCurves.sketchLines.addTwoPointRectangle(p(x,y),p(x+ww,y+hh))
    a=lines.item(0).startSketchPoint;b=lines.item(0).endSketchPoint
    a.isFixed=True
    dims=sk.sketchDimensions
    dims.addDistanceDimension(a,b,f.DimensionOrientations.HorizontalDimensionOrientation,p(x+ww/2,y-3)).parameter.expression=str(w) if isinstance(w,str) else str(w)+' mm'
    line=lines.item(1)
    dims.addDistanceDimension(line.startSketchPoint,line.endSketchPoint,f.DimensionOrientations.VerticalDimensionOrientation,p(x+ww+3,y+hh/2)).parameter.expression=str(h) if isinstance(h,str) else str(h)+' mm'
    ops={'new':f.FeatureOperations.NewBodyFeatureOperation,'join':f.FeatureOperations.JoinFeatureOperation,'cut':f.FeatureOperations.CutFeatureOperation}
    operation=ops['new'] if op=='join' and co.bRepBodies.count==0 else ops[op]
    i=co.features.extrudeFeatures.createInput(sk.profiles.item(0),operation);i.setDistanceExtent(False,val(depth));ex=co.features.extrudeFeatures.add(i);ex.name=name;sk.isVisible=False
    return ex
def hole_y(co,name,x,y,z,diam,length):
    plin=co.constructionPlanes.createInput();plin.setByOffset(co.xZConstructionPlane,val(-(y+145)));pl=co.constructionPlanes.add(plin);pl.isLightBulbOn=False
    sk=co.sketches.add(pl);sk.name=name+' circle'
    pt=sk.modelToSketchSpace(p(x+127,y+145,z));ci=sk.sketchCurves.sketchCircles.addByCenterRadius(pt,ev(diam)/20)
    ci.centerSketchPoint.isFixed=True;sk.sketchDimensions.addDiameterDimension(ci,p(pt.x*10+4,pt.y*10+4)).parameter.expression=str(diam) if isinstance(diam,str) else str(diam)+' mm'
    inp=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation);inp.setSymmetricExtent(val(length),True)
    ex=co.features.extrudeFeatures.add(inp);ex.name=name;sk.isVisible=False
def peg(co,name,x,y,z,diam,height):
    sk=co.sketches.add(plane(co,z));sk.name=name+' circle';ci=sk.sketchCurves.sketchCircles.addByCenterRadius(p(x+127,y+145),ev(diam)/20);ci.centerSketchPoint.isFixed=True
    sk.sketchDimensions.addDiameterDimension(ci,p(x+132,y+150)).parameter.expression=str(diam) if isinstance(diam,str) else str(diam)+' mm'
    i=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.JoinFeatureOperation);i.setDistanceExtent(False,val(height));co.features.extrudeFeatures.add(i).name=name;sk.isVisible=False
def run():
    global APP,D,ROOT
    (OUT/'fusion_build.log').write_text('M01B new native design\n')
    try:
        APP=c.Application.get();doc=APP.documents.add(c.DocumentTypes.FusionDesignDocumentType);doc.name='ECE445 M01B - clean chassis with replaceable interfaces'
        D=f.Design.cast(APP.activeProduct);D.designType=f.DesignTypes.ParametricDesignType;ROOT=D.rootComponent
        D.unitsManager.distanceDisplayUnits=f.DistanceUnits.MillimeterDistanceUnits
        params=[('deck_width',254,'Revised to clear nominal motor and internal wheels'),('deck_length',305,'Packaging proposal'),('floor_t',3,'Flat print-facing floor'),('pcb_bottom',18,'Provisional populated underside clearance above caster bridge'),('battery_w',43,'Confirmed plate rotated'),('battery_l',84,'Confirmed plate rotated'),('converter_w',39,'Unmeasured prior nominal'),('converter_l',70,'Unmeasured prior nominal'),('motor_right_seat',7.5,'Vendor bearing X13.833, axle offset11.15'),('motor_left_seat',7.3,'Vendor opposite bearing X36.333, axle offset11.35'),('motor_slot',19.2,'Vendor gearbox width18.6 plus0.3 per side'),('pin_bore',2.1,'Trial value for raw1.75 filament, not validated'),('joint_side_clearance',0.3,'Trial each-side fit'),('caster_bearing_z',10.15,'24 nominal caster height minus13.85 proposed clearance'),('phone_gap',17,'8..16 phone thickness with pads, untested'),('phone_back_h',35,'Short supports only'),('uwb_pcb_w',32,'Confirmed'),('uwb_hole_pitch',25,'Confirmed')]
        for n,v,note in params:D.userParameters.add(n,val(v),'mm',note)
        base=comp('01_BASE_flat_integral');rect(base,'Flat floor - new sketch',-127,-145,'deck_width','deck_length',0,'floor_t')
        log('Base floor')
        for s in [-1,1]:
            rect(base,'Open wheel relief '+str(s),99 if s>0 else -127,-109,28,72,0,'floor_t','cut')
            rect(base,'Continuous shallow rib '+str(s),s*61-1.5,-40,3,190,'floor_t',5)
        # PCB seats are broad bearing surfaces; locator pins only locate.
        for x in [-66,66]:
            for y in [32,144]:
                rect(base,'PCB corner seat',x-4,y-4,8,8,'floor_t','pcb_bottom-floor_t')
                peg(base,'PCB locator - D3.2 board hole',x,y,'pcb_bottom',2.8,1.4)
                rect(base,'PCB edge tie slot',x-2,y-9,4,3,0,'floor_t','cut')
        for label,x,y,w,h in [('Battery',-53,-66,43,84),('Converter',16,-59,39,70)]:
            rect(base,label+' side stop A',x-2,y,2,h,'floor_t',4)
            rect(base,label+' side stop B',x+w,y,2,h,'floor_t',4)
            rect(base,label+' end datum',x,y+h,w,2,'floor_t',4)
            for yy in [y+12,y+h-15]:
                for xx in [x+4,x+w-7]:rect(base,label+' independent strap slot',xx,yy,3,10,0,'floor_t','cut')
        # Motor docks: broad floor and lateral bearing faces carry loads.
        for s in [-1,1]:
            x0=60 if s>0 else -73.7
            for yy in [-75,-55.7]:rect(base,'Motor socket bearing cheek',x0,yy,13.7,2.7,3,9)
            rect(base,'Motor socket inner stop',58 if s>0 else -60,-75,2,22,3,9)
            hole_y(base,'Filament pin through both socket cheeks',s*68,-64,6,'pin_bore',26)
            for yy in [-78,-51]:
                for xx in [s*86-11,s*86+8]:rect(base,'Motor tie access through floor',xx,yy,3,5,0,'floor_t','cut')
        # Adjustable phone shoes slide in two open transverse keyways.
        for x in [-101,46]:
            for y in [-117,-94]:rect(base,'Phone lateral adjustment keyway',x,y,55,3.6,0,'floor_t','cut')
        # Caster aperture and independent tie access, accessible before PCB.
        rect(base,'Caster body clearance - preserve rear camera footing',-19,116,38,38,0,'floor_t','cut')
        for x in [-27,23]:rect(base,'Caster retention access',x,118,4,30,0,'floor_t','cut')
        # Open edge supports leave rear-inserted plugs accessible.
        for x,w,label in [(-32.8,25.4,'ToF right'),(0,27,'Front ESP'),(32.8,25.4,'ToF left')]:
            rect(base,label+' bottom edge seat',x-w/2-2,-142,w+4,6,3,4)
            for xx in [x-w/2-2,x+w/2]:rect(base,label+' side cheek',xx,-142,2,4,7,17)
        rect(base,'Rear ESP bottom provision',-15.5,152,31,6,3,4)
        for x in [-15.5,13.5]:rect(base,'Rear ESP edge cheek',x,152,2,4,7,17)
        for s in [-1,1]:
            x=s*99
            rect(base,'UWB socket shoulder block',x-10,69,20,16,3,17)
            rect(base,'UWB rectangular mortise',x-6.3,73.7,12.6,6.6,3,18,'cut')
            hole_y(base,'UWB retention pin through both members',x,77,12,'pin_bore',20)
        log('Base mounting features complete')
        for s in [-1,1]:
            seat='motor_left_seat' if s>0 else 'motor_right_seat';co=comp('02_MOTOR_'+('left'if s>0 else 'right')+'_vendor_seat')
            rect(co,'Broad gearbox bearing',s*86-12,-84,24,36.5,3,seat+'-3 mm')
            for xx in [s*86-12,s*86+9.6]:rect(co,'Gearbox side locating cheek',xx,-81,2.4,33,seat,6)
            rect(co,'Mortise tongue - floor bearing',62 if s>0 else -74,-72,12,16,3,6)
            hole_y(co,'Cross pin through tray tongue',s*68,-64,6,'pin_bore',20)
            # Clearance extends from19.2 nominal width, not a copied negative shell.
            for yy in [-78,-51]:
                for xx in [s*86-11,s*86+8]:rect(co,'Accessible motor tie slot',xx,yy,3,5,3,6,'cut')
        co=comp('03_CASTER_replaceable_height_saddle')
        rect(co,'Broad caster flange bearing roof',-32,112,64,39,'caster_bearing_z',3)
        for x in [-32,26]:rect(co,'Direct caster side bearing leg',x,112,6,46,3,'caster_bearing_z-3 mm')
        for x in [-23,19]:rect(co,'Caster tie and flange hole access',x,121,4,28,'caster_bearing_z',3,'cut')
        log('Motor and caster parts')
        for s in [-1,1]:
            co=comp('04_PHONE_'+('left'if s>0 else 'right')+'_sliding_jaw');x=s*72-14
            rect(co,'Padded phone saddle',x,-119,28,30,3,3)
            rect(co,'Short rear phone support',x,-96,28,4,6,'phone_back_h')
            rect(co,'Low front retaining lip',x,-116,28,3,6,6)
            rect(co,'Outer phone stop',x+(25 if s>0 else 0),-113,3,'phone_gap',6,10)
            for yy in [-116.7,-93.7]:rect(co,'Sliding key - prevents jaw yaw',x+7,yy,14,3,0.4,2.6)
            for xx in [x+3,x+22]:rect(co,'Phone strap access',xx,-109,3,10,3,3,'cut')
        for s in [-1,1]:
            co=comp('05_UWB_'+('left'if s>0 else 'right')+'_straight_post');x=s*99
            rect(co,'Rectangular tenon',x-6,74,12,6,3,17)
            rect(co,'Bearing shoulder',x-10,72,20,10,20,4)
            rect(co,'Straight flat-print web',x-6,74,12,6,24,66)
            rect(co,'Carrier lower edge support',x-18,74,36,6,90,15)
            hole_y(co,'Secondary retention pin',x,77,12,'pin_bore',10)
            for xx in [x-12.5,x+12.5]:hole_y(co,'Carrier D3.2 hole tie access',xx,77,93.5,3.2,10)
        # Keep the complete purchased reference assembly as its own component.
        references=[]
        for s in [-1,1]:
            occ=ROOT.occurrences.addNewComponent(c.Matrix3D.create());occ.component.name='REF_FIT0450_OFFICIAL_'+str(s)
            APP.importManager.importToTarget(APP.importManager.createSTEPImportOptions(str(OUT/'sources/FIT0450_official/FIT0450.STEP')),occ.component)
            matrix=c.Matrix3D.create()
            if s<0:arr=[0,1,0,(127-86-36.920457797177)/10,0,0,1,(145-73-39.5997568611464)/10,1,0,0,(7.5-13.8330753525661)/10,0,0,0,1]
            else:arr=[0,-1,0,(127+86+36.920457797177)/10,0,0,1,(145-73-39.5997568611464)/10,-1,0,0,(7.3+36.3330753525661)/10,0,0,0,1]
            matrix.setWithArray(arr);occ.transform2=matrix
            if D.snapshots.hasPendingSnapshot:D.snapshots.add()
            references.append(occ)
        log('Official motor references imported')
        D.computeAll();report=[];errors=[]
        (OUT/'stl_review_only').mkdir(exist_ok=True)
        for o in PARTS:
            co=o.component
            report.append({'name':co.name,'bodies':co.bRepBodies.count,'all_solid':all(b.isSolid for b in co.bRepBodies),'volume_mm3':sum(b.volume for b in co.bRepBodies)*1000,'feature_count':co.features.count})
            for b in co.bRepBodies:b.name=co.name
            options=D.exportManager.createSTLExportOptions(co,str(OUT/'stl_review_only'/(co.name+'.stl')));options.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(options)
            co.description='M01B interface review only. See ADJUSTABLE_INTERFACES.txt and design status; not released for printing.'
        for i in range(D.timeline.count):
            en=D.timeline.item(i).entity
            if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:errors.append({'name':en.name,'message':en.errorOrWarningMessage})
        D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M01B_clean_chassis.f3d')))
        cam=APP.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;APP.activeViewport.camera=cam;APP.activeViewport.fit();APP.activeViewport.refresh()
        APP.activeViewport.saveAsImageFile(str(OUT/'fusion_chassis_with_motors.png'),1700,1100)
        for o in references:o.isLightBulbOn=False
        APP.activeViewport.refresh();APP.activeViewport.saveAsImageFile(str(OUT/'fusion_chassis_printed_parts.png'),1700,1100)
        for o in references:o.isLightBulbOn=True
        (OUT/'fusion_build_report.json').write_text(json.dumps({'parts':report,'timeline_items':D.timeline.count,'feature_errors':errors,'legacy_chassis_imports':0,'official_motor_references':2,'status':'INTERFACE REVIEW - not production release'},indent=2))
        log('SUCCESS');print('M01B native design built; see fusion_build_report.json')
    except:
        log(traceback.format_exc());(OUT/'fusion_build_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
run()
