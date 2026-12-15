"""M04 clean native Fusion construction. Vendor STEP is reference-only.

Interface widths/heights and offsets have native sketch/extrusion dimensions.
Layout anchors are fixed in individual sketches; no claim that every placement
is driven by one global parameter table. No legacy chassis solids are loaded.
"""
import adsk.core as c, adsk.fusion as f, adsk, json, traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v4')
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
    i=co.features.extrudeFeatures.createInput(sk.profiles.item(0),operation);i.setDistanceExtent(False,val(depth))
    if op=='cut':i.participantBodies=list(co.bRepBodies)
    ex=co.features.extrudeFeatures.add(i);ex.name=name;sk.isVisible=False
    return ex
def hole_y(co,name,x,y,z,diam,length):
    plin=co.constructionPlanes.createInput();plin.setByOffset(co.xZConstructionPlane,val(-(y+145)));pl=co.constructionPlanes.add(plin);pl.isLightBulbOn=False
    sk=co.sketches.add(pl);sk.name=name+' circle'
    pt=sk.modelToSketchSpace(p(x+127,y+145,z));ci=sk.sketchCurves.sketchCircles.addByCenterRadius(pt,ev(diam)/20)
    ci.centerSketchPoint.isFixed=True;sk.sketchDimensions.addDiameterDimension(ci,p(pt.x*10+4,pt.y*10+4)).parameter.expression=str(diam) if isinstance(diam,str) else str(diam)+' mm'
    inp=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation);inp.setSymmetricExtent(val(length),True);inp.participantBodies=list(co.bRepBodies)
    ex=co.features.extrudeFeatures.add(inp);ex.name=name;sk.isVisible=False
def peg(co,name,x,y,z,diam,height):
    sk=co.sketches.add(plane(co,z));sk.name=name+' circle';ci=sk.sketchCurves.sketchCircles.addByCenterRadius(p(x+127,y+145),ev(diam)/20);ci.centerSketchPoint.isFixed=True
    sk.sketchDimensions.addDiameterDimension(ci,p(x+132,y+150)).parameter.expression=str(diam) if isinstance(diam,str) else str(diam)+' mm'
    i=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.JoinFeatureOperation);i.setDistanceExtent(False,val(height));co.features.extrudeFeatures.add(i).name=name;sk.isVisible=False
def poly_z(co,name,points,z,depth,op='join'):
    sk=co.sketches.add(plane(co,z));sk.name=name+' locked interface profile'
    pts=[p(x+127,y+145) for x,y in points]
    for j in range(len(pts)):
        ln=sk.sketchCurves.sketchLines.addByTwoPoints(pts[j],pts[(j+1)%len(pts)]);ln.isFixed=True
    operation=f.FeatureOperations.CutFeatureOperation if op=='cut' else (f.FeatureOperations.JoinFeatureOperation if co.bRepBodies.count else f.FeatureOperations.NewBodyFeatureOperation)
    inp=co.features.extrudeFeatures.createInput(sk.profiles.item(0),operation);inp.setDistanceExtent(False,val(depth))
    if op=='cut':inp.participantBodies=list(co.bRepBodies)
    ex=co.features.extrudeFeatures.add(inp);ex.name=name;sk.isVisible=False
    return ex
def rail_rect(co,name,origin,angle,u0,u1,q0,q1,z,depth,op='join'):
    import math
    ca=round(math.cos(math.radians(angle)),8);sa=round(math.sin(math.radians(angle)),8)
    points=[(origin[0]+ca*u-sa*q,origin[1]+sa*u+ca*q) for u,q in [(u0,q0),(u1,q0),(u1,q1),(u0,q1)]]
    return poly_z(co,name,points,z,depth,op)
def make_rail(co,label,size,origin,angle,zparam):
    import math
    half=(1.25*size+6)/2;inside=half+.25;outside=inside+6.25;ledge=half-2
    bottom=-half-1.5;top=42 if size==50 else 58
    z=zparam+' - '+str(-bottom)+' mm';h=top-bottom
    # Local q=-n points into the vehicle; exact legacy interface only.
    rail_rect(co,label+' bottom stop',origin,angle,-outside,outside,-2.4,5.6,z,1.25)
    for sign in [-1,1]:
        def span(a,b):return (a,b) if sign>0 else (-b,-a)
        a,b=span(inside,outside);rail_rect(co,label+' rail wall '+str(sign),origin,angle,a,b,-2.4,3.4,z,h)
        a,b=span(ledge,outside);rail_rect(co,label+' back lip '+str(sign),origin,angle,a,b,3.4,5.6,z,h)
        # Parent panel material is necessary to retain the carrier front edge.
        rail_rect(co,label+' front seating face '+str(sign),origin,angle,a,b,-2.4,0,z,h)
        ca=round(math.cos(math.radians(angle)),8);sa=round(math.sin(math.radians(angle)),8)
        pts=[(origin[0]+ca*(sign*u)-sa*q,origin[1]+sa*(sign*u)+ca*q) for u,q in [(ledge,3.39),(inside,3.39),(ledge,5.65)]]
        poly_z(co,label+' exact R07 lip chamfer '+str(sign),pts,z,h,'cut')


def profile_xz(co,name,points,y,length):
    pi=co.constructionPlanes.createInput();pi.setByOffset(co.xZConstructionPlane,val(-(y+145)));pl=co.constructionPlanes.add(pi);pl.isLightBulbOn=False
    sk=co.sketches.add(pl);sk.name=name+' profile'
    pts=[sk.modelToSketchSpace(p(x+127,y+145,z)) for x,z in points]
    for i in range(len(pts)):sk.sketchCurves.sketchLines.addByTwoPoints(pts[i],pts[(i+1)%len(pts)]).isFixed=True
    ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.JoinFeatureOperation);ii.setSymmetricExtent(val(length),True);ex=co.features.extrudeFeatures.add(ii);ex.name=name;sk.isVisible=False

def run():
    global APP,D,ROOT
    (OUT/'fusion_build.log').write_text('M04 new native design\n')
    try:
        APP=c.Application.get();doc=APP.documents.add(c.DocumentTypes.FusionDesignDocumentType);doc.name='ECE445 M04 FINAL - straight posts - secure mounts'
        D=f.Design.cast(APP.activeProduct);D.designType=f.DesignTypes.ParametricDesignType;ROOT=D.rootComponent
        D.unitsManager.distanceDisplayUnits=f.DistanceUnits.MillimeterDistanceUnits
        params=[('deck_width',254,'Revised to clear nominal motor and internal wheels'),('deck_length',305,'Packaging proposal'),('floor_t',3,'Flat print-facing floor'),('pcb_bottom',52,'Raised main PCB; motor and harness clearance underneath'),('battery_w',43,'Confirmed plate rotated'),('battery_l',84,'Confirmed plate rotated'),('converter_w',39,'Unmeasured prior nominal'),('converter_l',70,'Unmeasured prior nominal'),('motor_right_seat',7.5,'Vendor bearing X13.833, axle offset11.15'),('motor_left_seat',7.3,'Vendor opposite bearing X36.333, axle offset11.35'),('motor_slot',19.2,'Vendor gearbox width18.6 plus0.3 per side'),('pin_bore',2.1,'Trial value for raw1.75 filament, not validated'),('joint_side_clearance',0.3,'Trial each-side fit'),('caster_bearing_z',10.15,'24 nominal caster height minus13.85 proposed clearance'),('phone_gap',17,'8..16 phone thickness with pads, untested'),('phone_seat_z',18,'Provisional camera elevation; small replaceable jaw'),('tag_front_z',36,'Front rail bottom0.25, carrier bottom1.75'),('tag_large_z',58,'Large rail bottom3.5'),('phone_back_h',35,'Short supports only'),('uwb_pcb_w',32,'Confirmed'),('uwb_hole_pitch',25,'Confirmed')]
        for n,v,note in params:D.userParameters.add(n,val(v),'mm',note)
        base=comp('01_BASE_flat_integral');rect(base,'Flat floor - new sketch',-127,-145,'deck_width','deck_length',0,'floor_t')
        log('Base floor')
        for s in [-1,1]:
            rect(base,'Open wheel relief '+str(s),99 if s>0 else -127,-109,28,72,0,'floor_t','cut')
            rect(base,'Continuous shallow rib '+str(s),s*61-1.5,-40,3,94,'floor_t',5)
        # Straight through-bored columns: ties pass through PCB mounting holes.
        for x in [-66,66]:
            for y in [-47,65]:
                rect(base,'Straight PCB corner column',x-4,y-4,8,8,'floor_t','pcb_bottom-floor_t')
                sk=base.sketches.add(base.xYConstructionPlane);sk.name='PCB through-column retention bore'
                sk.sketchCurves.sketchCircles.addByCenterRadius(p(x+127,y+145),.18)
                ii=base.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation);ii.setDistanceExtent(False,val('pcb_bottom'));ii.participantBodies=list(base.bRepBodies);base.features.extrudeFeatures.add(ii);sk.isVisible=False
                rect(base,'PCB corner tie return outside board',(-76.5 if x<0 else 73.5),y+(3 if y<0 else -7),3,5,0,'floor_t','cut')
        for label,x,y,w,h in [('Battery',-84,74,43,84),('Converter',38,74,39,70)]:
            rect(base,label+' side stop A',x-2,y,2,h,'floor_t',4)
            rect(base,label+' side stop B',x+w,y,2,h,'floor_t',4)
            rect(base,label+' end datum',x-2,y+h,w+4,2,'floor_t',4)
            for yy in [y+12,y+h-15]:
                for xx in [x+4,x+w-7]:rect(base,label+' independent strap slot',xx,yy,3,10,0,'floor_t','cut')
        # Motor docks: broad floor and lateral bearing faces carry loads.
        for s in [-1,1]:
            x0=60 if s>0 else -73.7
            for yy in [-75,-55.7]:rect(base,'Motor socket bearing cheek',x0,yy,13.7,2.7,3,9)
            rect(base,'Motor socket inner stop',58 if s>0 else -60,-75,2,22,3,9)
            hole_y(base,'Filament pin through both socket cheeks',s*68,-64,6,'pin_bore',26)

        # Adjustable phone shoes slide in two open transverse keyways.
        for x in [-101,46]:
            for y in [-117,-94]:rect(base,'Phone lateral adjustment keyway',x,y,55,3.6,0,'floor_t','cut')
        # Caster aperture and independent tie access, accessible before PCB.
        rect(base,'Caster body clearance - preserve rear camera footing',-19,116,38,38,0,'floor_t','cut')
        for x in [-27,23]:rect(base,'Caster retention access',x,118,4,30,0,'floor_t','cut')
        # Open-backed edge guides; no PCB/header is used as a structural post.
        for x,w,label in [(-32.8,25.4,'ToF right'),(0,27,'Front ESP'),(32.8,25.4,'ToF left')]:
            bottom=20 if 'ToF' in label else 12
            rect(base,label+' bottom seat',x-w/2-2.5,-142,w+5,6,3,bottom-3)
            for sign in [-1,1]:
                xx=x+sign*(w/2+.3)
                rect(base,label+' outside locating wall',xx if sign>0 else xx-2,-142,2,6,bottom,12)
                # Narrow lips touch only the board edge; rear is open for headers.
                lx=x+w/2-.5 if sign>0 else x-w/2-2.3
                rect(base,label+' front edge capture',lx,-142,2.8,1.6,bottom,12)
                rect(base,label+' rear edge capture',lx,-137.6,2.8,1.6,bottom,12)
            # Two independent retention paths. ToF: narrow ties through corner
            # mounting holes. ESP: soft bands over the top, away from lens.
            pitch=10.16 if 'ToF' in label else 8
            for xx in [x-pitch,x+pitch]:
                for yy in [-145,-133]:rect(base,label+' retention floor slot',xx-1.25,yy,2.5,3,0,'floor_t','cut')
        # Rear camera holds the purchased ESP32-CAM itself, without an invented MB.
        rect(base,'Rear camera bottom seat',-16,152,32,6,3,9)
        for sign in [-1,1]:
            xx=sign*13.8
            rect(base,'Rear camera outside wall',xx if sign>0 else xx-2,152,2,6,12,12)
            lx=13 if sign>0 else -15.8
            for yy in [152,156.4]:rect(base,'Rear camera edge capture',lx,yy,2.8,1.6,12,12)
        for x in [-8,8]:
            for yy in [151,157]:rect(base,'Rear camera band anchor',x-1.25,yy,2.5,3,0,12,'cut')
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
            for xx in [s*86-12,s*86+9.6]:rect(co,'Gearbox rear shoulder bearing wing',xx,-48,2.4,3.5,3,seat+'+3 mm')
            for xx in [s*86-9.6,s*86+9]:rect(co,'Gearbox rearward positive stop',xx,-47.2,.6,2.7,3,seat+'+3 mm')
            # Clearance extends from19.2 nominal width, not a copied negative shell.
            # Two pockets receive the printed cover's spring legs. A short roof
            # above each hook window provides the positive vertical lock.
            for xx in [s*86-13,s*86+10.8]:rect(co,'Printed cap leg pocket',xx,-65.3,2.2,8.6,3,14,'cut')
            for xx in [s*86-10.9,s*86+9.5]:rect(co,'Printed cap latch window',xx,-65.3,1.4,8.6,8.5,2.7,'cut')
            cover=comp('07_MOTOR_'+('left'if s>0 else 'right')+'_snap_cover')
            top=ev(seat)+22.8;cx=s*86
            rect(cover,'Flat printable gearbox roof',cx-12.5,-91,25,36,top,3)
            for xx in [cx-12.5,cx+11]:rect(cover,'Long printed latch arm',xx,-65,1.5,8,8.8,top-8.8)
            profile_xz(cover,'Inboard positive hook',[(cx-11,8.8),(cx-10,9.8),(cx-10,11),(cx-11,11)],-61,8)
            profile_xz(cover,'Outboard positive hook',[(cx+11,8.8),(cx+10,9.8),(cx+10,11),(cx+11,11)],-61,8)
            rect(cover,'Front gearbox axial stop',cx-10,-91,20,1.5,20,top-20)

        co=comp('03_CASTER_replaceable_height_saddle')
        rect(co,'Broad caster flange bearing roof',-32,112,64,39,'caster_bearing_z',3)
        for x in [-32,26]:rect(co,'Direct caster side bearing leg',x,112,6,46,3,'caster_bearing_z-3 mm')
        for x in [-23,19]:rect(co,'Caster tie and flange hole access',x,121,4,28,'caster_bearing_z',3,'cut')
        for x in [-29,29]:
            rect(co,'Caster underside locating tongue',x-2,113,4,6,0.3,2.7)
        log('Motor and caster parts')
        for s in [-1,1]:
            co=comp('04_PHONE_'+('left'if s>0 else 'right')+'_sliding_jaw');x=s*72-14
            rect(co,'Padded phone saddle',x,-119,28,29,3,'phone_seat_z-3 mm')
            rect(co,'Short rear phone support',x,-96,28,4,'phone_seat_z','phone_back_h')
            rect(co,'Low front retaining lip',x,-116,28,3,'phone_seat_z',6)
            rect(co,'Outer phone stop',x+(25 if s>0 else 0),-113,3,'phone_gap','phone_seat_z',10)
            for yy in [-116.7,-93.7]:rect(co,'Sliding key - prevents jaw yaw',x+7,yy,14,3,0.4,2.6)
            for xx in [x+3,x+22]:
                for yy in [-118,-94]:rect(co,'Phone vertical band guide',xx,yy,3,3,0,55,'cut')
        for s in [-1,1]:
            co=comp('05_UWB_'+('left'if s>0 else 'right')+'_straight_post');x=s*99
            rect(co,'Rectangular tenon',x-6,74,12,6,3,17)
            rect(co,'Bearing shoulder',x-10,72,20,10,20,4)
            rect(co,'Straight flat-print web',x-6,74,12,6,24,66)
            rect(co,'Carrier lower edge support',x-18,74,36,6,90,15)
            hole_y(co,'Secondary retention pin',x,77,12,'pin_bore',10)
            for xx in [x-12.5,x+12.5]:hole_y(co,'Carrier D3.2 hole tie access',xx,77,93.5,3.2,10)
        # Tie paths are explicit through both the shoe and deck at any slide position.
        for x in [-101,46]:rect(base,'Phone band front return aligned with open keyway',x,-118,55,3,0,'floor_t','cut')
        for x in [-29,29]:rect(base,'Caster locating mortise',x-2.3,112.7,4.6,6.6,0,'floor_t','cut')
        for x in [-23,19]:rect(base,'Caster aligned through-tie access',x,121,4,28,0,'floor_t','cut')
        for y in [-32,4,24]:
            for x in [-4,6]:rect(base,'Open central wiring tie pair',x,y,2.5,6,0,'floor_t','cut')
        # Flat base has no buried channels or permanently enclosed wire loops.
        frame=comp('06_TAG_FRAME_one_piece_lift_off')
        # Outside the full D65 wheel sweep; low ring leaves camera paths open.
        rect(frame,'Right low perimeter beam',-135.4,-153.4,7.4,321.8,.25,4)
        rect(frame,'Front low perimeter beam',-135.4,-153.4,270.8,2.4,.25,4)
        rect(frame,'Left low perimeter beam',128,-153.4,7.4,321.8,.25,4)
        rect(frame,'Rear low perimeter beam',-135.4,166,270.8,2.4,.25,4)
        for side in [-1,1]:
            for yy in [-125,145]:
                # Integral chassis ears print flat; frame pockets bridge18.6 mm.
                rect(base,'Flat outboard frame bearing ear',121 if side>0 else -135.4,yy-9,14.4,18,0,3)
                rect(frame,'Frame underside socket for chassis ear',127.8 if side>0 else -135.7,yy-9.3,7.9,18.6,.25,2.75,'cut')
                xx=side*131
                rect(base,'Frame locating tenon',xx-1.5,yy,3,4,3,1.4)
                rect(frame,'Frame locating through clearance',xx-1.8,yy-.3,3.6,4.6,.25,6,'cut')
                rect(base,'Frame retention tie floor slot',side*134-.7,yy-7,1.4,4,0,3,'cut')
                rect(frame,'Frame retention tie upper slot',side*134-.7,yy-7,1.4,4,.25,6,'cut')
        layouts=[('front_left',50,[89,-151],0,'tag_front_z'),('front_right',50,[-89,-151],0,'tag_front_z'),('right',80,[-133,108],270,'tag_large_z'),('rear_right',80,[-60,166],180,'tag_large_z'),('rear_left',80,[60,166],180,'tag_large_z'),('left',80,[133,108],90,'tag_large_z')]
        for label,size,origin,angle,zp in layouts:make_rail(frame,label,size,origin,angle,zp)
        # End stops retain lateral alignment. A removable elastic loop over each
        # tag prevents upward bounce, without adding six printed caps.
        for label,size,origin,angle,zp in layouts:
            half=(1.25*size+6)/2;outside=half+6.5;top=42 if size==50 else 58
            for sign in [-1,1]:
                lo,hi=(outside-3.8,outside-1.2) if sign>0 else (-outside+1.2,-outside+3.8)
                rail_rect(frame,label+' upper elastic anchor',origin,angle,lo,hi,-2.5,5.7,zp+' + '+str(top-7)+' mm',3,'cut')
        log('Complete frame, preserved rails and retention access built')

        # Keep the complete purchased reference assembly as its own component.
        references=[]
        for s in [-1,1]:
            occ=ROOT.occurrences.addNewComponent(c.Matrix3D.create());occ.component.name='REF_FIT0450_OFFICIAL_'+str(s)
            APP.importManager.importToTarget(APP.importManager.createSTEPImportOptions(str(OUT.parent/'minimal_chassis_v1/sources/FIT0450_official/FIT0450.STEP')),occ.component)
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
            co.description='M04 interface review only. See README.txt and design status; not released for printing.'
        for i in range(D.timeline.count):
            en=D.timeline.item(i).entity
            if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:errors.append({'name':en.name,'message':en.errorOrWarningMessage})
        D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M04_straight_posts_secure_mounts.f3d')))
        cam=APP.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;APP.activeViewport.camera=cam;APP.activeViewport.fit();APP.activeViewport.refresh()
        for o in references:o.isLightBulbOn=False
        for o in references:o.isLightBulbOn=True
        (OUT/'fusion_build_report.json').write_text(json.dumps({'parts':report,'timeline_items':D.timeline.count,'feature_errors':errors,'legacy_chassis_imports':0,'official_motor_references':2,'status':'CAD COMPLETE - physical fit and printer review required'},indent=2))
        D.exportManager.execute(D.exportManager.createSTEPExportOptions(str(OUT/'ECE445_M04_straight_posts_secure_mounts.step'),ROOT))
        motoropt=D.exportManager.createSTLExportOptions(references[0].component,str(OUT/'FIT0450_local_reference.stl'));motoropt.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(motoropt)
        (OUT/'motor_poses.json').write_text(json.dumps([{'name':o.component.name,'transform':o.transform2.asArray()} for o in references],indent=2))
        log('SUCCESS');print('M04 native design built; see fusion_build_report.json')
    except:
        log(traceback.format_exc());(OUT/'fusion_build_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
run()
