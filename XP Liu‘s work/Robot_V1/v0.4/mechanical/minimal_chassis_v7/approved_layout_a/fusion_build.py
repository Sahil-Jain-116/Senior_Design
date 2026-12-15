"""Clean M07 native chassis from approved layout. No printer operations."""
from pathlib import Path
import json,traceback
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_a')
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    OUT=P;APP=c.Application.get();doc=APP.documents.add(c.DocumentTypes.FusionDesignDocumentType)
    doc.name='ECE445 M07 - approved compact layout - clean native chassis'
    D=f.Design.cast(APP.activeProduct);D.designType=f.DesignTypes.ParametricDesignType;ROOT=D.rootComponent;PARTS=[]
    D.unitsManager.distanceDisplayUnits=f.DistanceUnits.MillimeterDistanceUnits
    specs=[('deck_width',224),('deck_length',294),('floor_t',3),('pcb_bottom',52),('pin_bore',2.1),('motor_left_seat',7.3),('motor_right_seat',7.5),('motor_slot',19.2),('caster_bearing_z',10.15),('phone_gap',17),('phone_seat_z',18),('phone_back_h',65),('tag_front_z',36),('uwb_pcb_w',32),('uwb_hole_pitch',25),('battery_length',84),('battery_width',43),('battery_clearance',.3),('converter_length',70),('converter_width',39),('metal_thickness',1),('metal_gap',1.5),('power_floor_t',2.4),('sensor_pcb_thickness',1.5),('sensor_slot_clearance',.1)]
    for n,v in specs:D.userParameters.add(n,val(v),'mm','Interface value; layout anchors dimensioned in individual features')
    D.userParameters.add('sensor_slot_gap',val('sensor_pcb_thickness + sensor_slot_clearance'),'mm','Net PCB-thickness slot; board widths unchanged')
    sensor_lip_depth=(6-ev('sensor_slot_gap'))/2
    def progress(s):
        (P/'build_progress.txt').write_text(s);print(s);adsk.doEvents()
    def hz(co,name,x,y,d,h,z=0):
        sk=co.sketches.add(plane(co,z));sk.name=name
        ci=sk.sketchCurves.sketchCircles.addByCenterRadius(p(x+127,y+145),ev(d)/20);ci.centerSketchPoint.isFixed=True
        ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation);ii.setDistanceExtent(False,val(h));ii.participantBodies=list(co.bRepBodies)
        co.features.extrudeFeatures.add(ii).name=name;sk.isVisible=False
    def hx(co,name,x,y,z,d,length):
        pi=co.constructionPlanes.createInput();pi.setByOffset(co.yZConstructionPlane,val(x+127));pl=co.constructionPlanes.add(pi);pl.isLightBulbOn=False
        sk=co.sketches.add(pl);sk.name=name;pt=sk.modelToSketchSpace(p(x+127,y+145,z))
        sk.sketchCurves.sketchCircles.addByCenterRadius(pt,ev(d)/20).centerSketchPoint.isFixed=True
        ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.CutFeatureOperation);ii.setSymmetricExtent(val(length),True);ii.participantBodies=list(co.bRepBodies)
        co.features.extrudeFeatures.add(ii).name=name;sk.isVisible=False
    def move_last(dx,dy,dz=0):
        m=c.Matrix3D.create();m.translation=c.Vector3D.create(dx/10,dy/10,dz/10);PARTS[-1].transform2=m
    base=comp('01_BASE_compact_flat_integral')
    rect(base,'Approved flat deck',-112,-137,'deck_width','deck_length',0,'floor_t')
    for s in [-1,1]:rect(base,'Open D65 wheel relief',72 if s>0 else -112,-56.5,40,71,0,3,'cut')
    for x in [-66,66]:
        for y in [-47,65]:
            rect(base,'Straight PCB support',x-4,y-4,8,8,3,'pcb_bottom-floor_t')
            hz(base,'PCB retention bore through straight column',x,y,3.6,52)
            rect(base,'PCB tie return accessible inboard',x-10 if x>0 else x+7,y-2.5,3,5,0,3,'cut')
    progress('Flat deck and four straight PCB supports complete')
    # Gearbox support members use source dimensions, rebuilt as fresh features.
    for s in [-1,1]:
        cx=s*60;dx=-s*26;dy=52;seat=7.3 if s>0 else 7.5;px=s*48.25
        x0=(60 if s>0 else -73.7)+dx
        for yy in [-75,-55.7]:rect(base,'Motor dock bearing cheek',x0,yy+dy,13.7,2.7,3,9)
        rect(base,'Motor dock inside stop',(58 if s>0 else -60)+dx,-75+dy,2,22,3,9)
        hole_y(base,'Motor tray optional cross pin',s*42,-64+dy,6,'pin_bore',26)
        for xx in [cx-12.6,cx+9.6]:rect(base,'Motor cover direct bearing cheek',xx,-67+dy,3,12,3,seat+3)
        for xx in [cx-13,cx+10.8]:rect(base,'Motor cover leg pocket',xx,-65.3+dy,2.2,8.6,8.5,8,'cut')
        rect(base,'Inboard rigid cover boss pocket',px-2.2,-65.3+dy,4.4,8.6,9,7,'cut')
        hole_y(base,'Motor cap retaining cross bore',px,-61+dy,11.5,'pin_bore',20)
        for yy in [-67.45,-54.55]:hole_y(base,'Motor pin head clearance',px,yy+dy,11.5,3.4,1.1)
        co=comp('02_MOTOR_'+('left' if s>0 else 'right')+'_vendor_tray')
        rect(co,'Broad gearbox bearing',cx-12,-84+dy,24,36.5,3,seat-3)
        for xx in [cx-12,cx+9.6]:rect(co,'Gearbox side locating cheek',xx,-81+dy,2.4,33,seat,6)
        rect(co,'Floor-bearing docking tongue',(62 if s>0 else -74)+dx,-72+dy,12,16,3,6)
        hole_y(co,'Tray optional cross bore',s*42,-64+dy,6,'pin_bore',20)
        for xx in [cx-12,cx+9.6]:rect(co,'Rear shoulder bearing wing',xx,-48+dy,2.4,3.5,3,seat+3)
        for xx in [cx-9.6,cx+9]:rect(co,'Rear positive gearbox stop',xx,-47.2+dy,.6,2.7,3,seat+3)
        for xx in [cx-12.9,cx+9.3]:rect(co,'Clear integral chassis cover cheek',xx,-67.3+dy,3.6,12.6,3,15,'cut')
        hole_y(co,'Complete cap pin passage through adjacent tray',px,-61+dy,11.5,'pin_bore',20)
        for yy in [-67.45,-54.55]:hole_y(co,'Tray formed head recess',px,yy+dy,11.5,3.4,1.1)
        cap=comp('07_MOTOR_'+('left' if s>0 else 'right')+'_pinned_cover')
        top=seat+22.8
        rect(cap,'Flat roof for roof-down printing',cx-12.5,-91+dy,25,36,top,3)
        for xx in [cx-12.5,cx+11]:rect(cap,'Rigid sliding cover leg',xx,-65+dy,1.5,8,8.8,top-8.8)
        rect(cap,'Front axial gearbox stop',cx-10,-91+dy,20,1.5,20,top-20)
        rect(cap,'Cross-pin bearing boss',px-1.9,-65+dy,3.8,8,9.1,5.2)
        hole_y(cap,'Cover cross pin',px,-61+dy,11.5,'pin_bore',15)
        hx(cap,'Vendor side boss relief',s*71,-61.840448+dy,18.55,5.3,1.3)
    progress('Two motor docks, trays and pin-retained covers complete')
    # Replaceable caster, shifted from the former hardware interface.
    dy=-71
    rect(base,'Caster ball opening',-19,116+dy,38,38,0,3,'cut')
    for x in [-27,23]:rect(base,'Caster flange access',x,118+dy,4,30,0,3,'cut')
    for x in [-29,29]:rect(base,'Caster tongue mortise',x-2.3,112.7+dy,4.6,6.6,0,3,'cut')
    for x in [-23,19]:rect(base,'Caster tie access through deck',x,121+dy,4,28,0,3,'cut')
    for s in [-1,1]:
        for a,b in [(22,25.7),(32.3,36)]:
            lo,hi=(a,b) if s>0 else (-b,-a)
            rect(base,'Caster pin bearing cheek',lo,112+dy,hi-lo,8,3,6)
        hx(base,'Caster saddle pin',s*29,116+dy,6,'pin_bore',18)
    co=comp('03_CASTER_replaceable_saddle')
    rect(co,'Broad caster flange roof',-32,112+dy,64,39,'caster_bearing_z',3)
    for x in [-32,26]:rect(co,'Direct bearing leg',x,112+dy,6,46,3,'caster_bearing_z-3 mm')
    for x in [-23,19]:rect(co,'Purchased caster flange tie opening',x,121+dy,4,28,'caster_bearing_z',3,'cut')
    for x in [-29,29]:
        rect(co,'Caster locating tongue',x-2,113+dy,4,6,.3,2.7)
        hx(co,'Caster printed joint retaining pin',x,116+dy,6,'pin_bore',18)
    # Nested front pin rail avoids the recessed front Tag carriers.
    for s in [-1,1]:
        x=s*72-14;lo=56 if s>0 else -88
        rect(base,'Phone rear sliding keyway',46 if s>0 else -101,-77,55,3.6,0,3,'cut')
        for yy,depth in [(-101.7,5.7),(-72.7,3.7)]:rect(base,'Phone adjustable pin rail',lo,yy,32,depth,3,4)
        for off in [-10,-5,0,5,10]:hole_y(base,'Phone width index',s*72+off,-85.35,5,'pin_bore',36)
        co=comp('04_PHONE_'+('left' if s>0 else 'right')+'_adjustable_tall_shoe')
        rect(co,'Phone saddle',x,-102,28,29,3,'phone_seat_z-3 mm')
        rect(co,'Tall rear phone support',x,-79,28,4,'phone_seat_z','phone_back_h')
        rect(co,'Low front retaining lip',x,-99,28,3,'phone_seat_z',6)
        rect(co,'Outer padded phone stop',x+(25 if s>0 else 0),-96,3,'phone_gap','phone_seat_z',10)
        rect(co,'Rear sliding anti-yaw key',x+7,-76.7,14,3,.4,2.6)
        rect(co,'Pocket over front chassis pin rail',x-1,-102.3,30,6.6,0,7.3,'cut')
        hole_y(co,'Phone retaining cross bore',s*72,-87.5,5,'pin_bore',32)
        for xx in [x+3,x+22]:
            for yy in [-101,-77]:rect(co,'Phone band path',xx,yy,3,3,0,95,'cut')
    for x in [-101,46]:rect(base,'Phone elastic front return',x,-103,55,2.8,0,3,'cut')
    # Rear elastic returns coincide with the open rear sliding keyway.
    for s in [-1,1]:
        x=s*92
        rect(base,'UWB socket shoulder',x-10,47,20,16,3,17)
        rect(base,'UWB mortise',x-6.3,51.7,12.6,6.6,3,18,'cut')
        hole_y(base,'UWB transverse pin',x,55,12,'pin_bore',20)
        co=comp('05_UWB_'+('left' if s>0 else 'right')+'_straight_support')
        rect(co,'UWB tenon',x-6,52,12,6,3,17)
        rect(co,'Bearing shoulder',x-10,50,20,10,20,4)
        rect(co,'Flat-print straight web',x-6,52,12,6,24,66)
        rect(co,'Carrier lower edge support',x-18,52,36,6,90,15)
        hole_y(co,'UWB retaining pin',x,55,12,'pin_bore',10)
        for xx in [x-12.5,x+12.5]:hole_y(co,'UWB carrier retention hole',xx,55,93.5,3.2,10)
    progress('Caster, adjustable phone shoes and UWB interfaces complete')
    # Sensor board guides are integral with the flat deck.
    for x,w,label in [(-32.8,25.4,'ToF right'),(0,27,'Front ESP'),(32.8,25.4,'ToF left')]:
        bottom=20 if 'ToF' in label else 12
        grip=12 if 'ToF' in label else 8
        lip=.5 if 'ToF' in label else 4
        rect(base,label+' bottom support',x-w/2-2.5,-137,w+5,6,3,bottom-3)
        for s in [-1,1]:
            xx=x+s*(w/2+.3);rect(base,label+' side edge guide',xx if s>0 else xx-2,-137,2,6,bottom,grip)
            lx=x+w/2-lip if s>0 else x-w/2-2.3
            for yy in [-137,-131-sensor_lip_depth]:rect(base,label+' edge retention lip',lx,yy,lip+2.3,sensor_lip_depth,bottom,grip)
        pitch=10.16 if 'ToF' in label else 8
        for xx in [x-pitch,x+pitch]:
            rect(base,label+' front vertical tie path',xx-1.25,-136.5,2.5,1.4,0,bottom,'cut')
            rect(base,label+' rear tie return',xx-1.25,-128,2.5,3,0,3,'cut')
    rx=5.8
    rect(base,'Rear ESP32-CAM footing',rx-16,141,32,6,3,9)
    for s in [-1,1]:
        xx=rx+s*13.8;rect(base,'Rear camera side guide',xx if s>0 else xx-2,141,2,6,12,8)
        lx=rx+(9.5 if s>0 else -15.8)
        for yy in [141,147-sensor_lip_depth]:rect(base,'Rear camera edge capture',lx,yy,6.3,sensor_lip_depth,12,8)
    for xx in [rx-8,rx+8]:
        for yy in [140,146]:rect(base,'Rear camera band return',xx-1.25,yy,2.5,3,0,12,'cut')
    for yy in [-3,24,91]:
        for xx in [-3,5]:rect(base,'Open central cable tie pair',xx,yy,2.5,6,0,3,'cut')
    # Device-specific frames are the V2 trial geometry; offsets apply to occurrences.
    power_start=len(PARTS)
    power_source=(P.parent/'power_fit_v2/fusion_build_power_fit.py').read_text()
    power_block=power_source.split("    battery=comp(")[1].split('    # References are separate components')[0]
    power_block="    battery=comp("+power_block
    power_block=power_block.replace("'floor_t'","'power_floor_t'").replace("'floor_t+metal_gap'","'power_floor_t+metal_gap'")
    power_block=power_block.replace("hz(battery,'Optional frame locating filament pin',x,y,2.1)","hz(battery,'Existing V2 filament retention bore',x,y,2.1,10)")
    power_block=power_block.replace("hz(converter,'Optional converter-to-chassis filament pin',x,y,2.1)","hz(converter,'Existing V2 filament retention bore',x,y,2.1,10)")
    power_block=power_block.split("    converter=comp(")[0]
    exec('\n'.join(line[4:] if line.startswith('    ') else line for line in power_block.splitlines()))
    rect(battery,'Trial-fit long clearance reduced0p6',-42.3,-21.8,.6,43.6,2.4,5.6)
    exec(compile((P/'converter_v3_geometry.py').read_text(),'converter_v3_geometry.py','exec'))
    battery.name='08_BATTERY_V3_tighter_removable_frame'
    for o,dx,dy in [(PARTS[power_start],-56.7,119),(PARTS[power_start+1],-53,119),(PARTS[power_start+2],-53,119)]:
        m=c.Matrix3D.create();m.translation=c.Vector3D.create(dx/10,dy/10,.3);o.transform2=m
        if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    # Broad outer registration and existing V2 holes; headed pins carry no weight.
    for label,x0,x1,y0,y1 in [('Battery',-103,-10.4,90.2,147.8),('Converter',24,103,95,143)]:
        for xx in [x0-2.3,x1+.3]:
            for yy in [y0+5,y1-11]:rect(base,label+' external side locator',xx,yy,2,6,3,2)
        for yy in [y0-2.3,y1+.3]:rect(base,label+' external end locator',(x0+x1)/2-9,yy,18,2,3,2)
    # Tie openings align with the battery frame; they retain hardware and frame.
    for xx in [-79.7,-33.7]:
        for yy in [91.2,141.8]:rect(base,'Battery tie route through deck and frame',xx-1.8,yy,3.6,5,0,3,'cut')
    power_holes=[(-99,93),(-14.4,145),(28,97.2),(95,140.8)]
    for x,y in power_holes:
        hz(base,'V2 frame through-deck retaining pin',x,y,2.1,3)
        hz(base,'Recessed lower formed pin head',x,y,3.4,.7)
    progress('V2 removable power seats, direct battery tie routes and sensor mounts complete')
    # ONE shell with all small Tag rails integral, with no old shell solids.
    shell=comp('06_SHELL_one_piece_all_small_tags')
    rect(shell,'Left perimeter beam',112.6,-140,3.4,300,.25,8)
    rect(shell,'Front perimeter beam',-116,-140,232,2.4,.25,8)
    rect(shell,'Right perimeter beam',-116,-140,3.4,300,.25,8)
    rect(shell,'Rear perimeter beam',-116,157.6,232,2.4,.25,8)
    layouts=[('right',[-113,100],270),('rear_right',[-60,156],180),('rear_left',[60,156],180),('left',[113,100],90)]
    for label,origin,angle in layouts:
        make_rail(shell,label,50,origin,angle,'tag_front_z')
        for s in [-1,1]:
            a,b=(36.95,39.55) if s>0 else (-39.55,-36.95)
            rail_rect(shell,label+' Tag elastic keeper anchor',origin,angle,a,b,-2.5,5.7,71,3,'cut')
    for s in [-1,1]:
        def span(a,b):return (a,b) if s>0 else (-b,-a)
        for yy in [-85,151]:
            a,b=span(104,116);rect(base,'Broad integral shell bearing ear',a,yy-9,b-a,18,0,3)
            a,b=span(103.7,116.3);rect(shell,'Underside shell bearing pocket',a,yy-9.3,b-a,18.6,.25,2.75,'cut')
            a,b=span(104.3,108);rect(base,'Shell pin bearing cheek',a,yy-5,b-a,10,3,21)
            a,b=span(110.5,113);rect(shell,'Shell tongue horizontal root',a,yy-4,b-a,8,3.3,2)
            a,b=span(108.3,110.8);rect(shell,'Rigid shell locating tongue',a,yy-4,b-a,8,3.3,20)
            for co in [base,shell]:hx(co,'Shell transverse filament pin',s*107.55,yy,15,'pin_bore',10)
    for xx in [109.6,-113]:rect(shell,'Side Tag lower carrier beam clearance',xx,65.5,3.4,69,1.5,69,'cut')
    # Locked Tag bottom stops sit below the deck top; provide open deck reliefs.
    for s in [-1,1]:
        rect(base,'Side Tag rail deck relief',106.5 if s>0 else -112,58.9,5.5,82.2,0,3,'cut')
        rect(base,'Rear Tag rail deck relief',19 if s>0 else -101,150.1,82,6.9,0,3,'cut')
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    D.computeAll();APP.activeViewport.refresh();adsk.doEvents()
    progress('Fourteen new native printed parts built; exporting construction checkpoint')
    report=[];issues=[];(P/'stl_assembly').mkdir(exist_ok=True)
    for o in PARTS:
        co=o.component
        report.append({'part':co.name,'bodies':co.bRepBodies.count,'solid':all(b.isSolid for b in co.bRepBodies),'volume_mm3':sum(b.volume for b in co.bRepBodies)*1000})
        for b in co.bRepBodies:b.name=co.name
        op=D.exportManager.createSTLExportOptions(o,str(P/'stl_assembly'/(co.name+'.stl')));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(op)
    for i in range(D.timeline.count):
        en=D.timeline.item(i).entity
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:issues.append({'name':en.name,'message':en.errorOrWarningMessage})
    (P/'construction_report.json').write_text(json.dumps({'parts':report,'feature_errors':issues,'timeline':D.timeline.count,'parameters':D.userParameters.count,'legacy_chassis_imports':0},indent=2))
    (P/'tag_layout_interfaces.json').write_text(json.dumps(layouts))
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(P/'ECE445_M07_compact_chassis.f3d')))
    cam=APP.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;APP.activeViewport.camera=cam;APP.activeViewport.fit();APP.activeViewport.refresh()
    progress('Construction checkpoint exported; reference and interference validation next')
except:
    (P/'build_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
