"""Approved central battery layout. Rebuild the deck from interface sketches.

PCB stays on the centerline and at Z52. Two 29-degree front struts clear
the motor tails; two rear posts remain vertical. No printer operations.
"""
from pathlib import Path
import json, traceback, math
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_b')
L=P.parent/'assembly_trial_low'
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get()
    doc=APP.importManager.importToNewDocument(APP.importManager.createFusionArchiveImportOptions(str(L/'ECE445_M07_compact_chassis.f3d')))
    doc.name='ECE445 M07B - central battery - rear PCB'
    D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[];OUT=P
    def progress(s):
        with (P/'build_progress.txt').open('a') as q:q.write(s+'\n')
        print(s);adsk.doEvents()
    def capture():
        if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    def shift(o,dx=0,dy=0,dz=0):
        mat=o.transform2;t=mat.translation;t.x+=dx/10;t.y+=dy/10;t.z+=dz/10;mat.translation=t;o.transform2=mat;capture()
    def battery_map(x,y):return 118-(y-264),108+(x-70.3)
    def battery_transform(o):
        # World-space rotation about the prior frame center, then relocation.
        tr=c.Matrix3D.create();tr.setToRotation(math.pi/2,c.Vector3D.create(0,0,1),p(70.3,264,0))
        t=tr.translation;t.x+=(118-70.3)/10;t.y+=(108-264)/10;tr.translation=t
        old=o.transform2;old.transformBy(tr);o.transform2=old;capture()
    src=(P.parent/'approved_layout_a/fusion_build.py').read_text();h=src[src.index('    def hz('):src.index('    def move_last(')]
    exec('\n'.join(line[4:] if line.startswith('    ') else line for line in h.splitlines()))
    progress('Imported preserved LOW baseline into a separate M07B document')
    # Keep the complete editable printed modules. Rebuild only their deck interfaces.
    next(o for o in ROOT.occurrences if o.component.name.startswith('01_')).deleteMe()
    pcb_services={r['name'] for r in json.loads((P.parent.parent/'minimal_chassis_v4/pcb_connector_service.json').read_text())['service_volumes'] if not r['name'].startswith('CLEAR_MOTOR_PLUG')}
    reroute={'REF_CLEAR_J1','REF_CLEAR_J2','REF_CLEAR_J3','REF_CLEAR_J9','REF_CLEAR_J10'}
    for o in list(ROOT.occurrences):
        n=o.component.name
        if n in reroute:o.deleteMe();continue
        if n.startswith(('08_','REF_BATTERY_')) or n in ['REF_PIN_power_0','REF_PIN_power_1']:battery_transform(o)
        elif n.startswith(('09_','REF_CONVERTER_')) or n in ['REF_PIN_power_2','REF_PIN_power_3']:shift(o,-62,-54)
        elif n.startswith(('03_','REF_PIN_caster_')):shift(o,dy=51)
        elif n.startswith(('05_UWB_','REF_UWB_','REF_PIN_UWB_','REF_PCB_ACTUAL')) or n.removeprefix('REF_') in pcb_services:shift(o,dy=60)
        elif n in ['REF_CAMERA_rear_outline','REF_CLEAR_CAM_rear_headers']:shift(o,dy=10)
    progress('Relocated battery, converter, main PCB, UWB, caster and rear camera references')
    base=comp('01_BASE_B_centered_PCB_sloped_front_supports')
    rect(base,'Flat deck B',-112,-137,'deck_width','deck_length',0,'floor_t')
    for s in [-1,1]:rect(base,'Open D65 wheel relief',72 if s>0 else -112,-56.5,40,71,0,3,'cut')
    exec(compile((P/'base_retained_interfaces.py').read_text(),'retained_interfaces','exec'))
    # Front PCB posts loft from outboard feet behind the wheel envelopes.
    # Rectangle sections stay horizontal: maximal lateral advance/rise <1.
    for s in [-1,1]:
        profiles=[]
        for x,y,z in [(s*84,30,3),(s*66,13,48)]:
            sk=base.sketches.add(plane(base,z));sk.name='PCB front sloped strut section'
            ls=sk.sketchCurves.sketchLines.addTwoPointRectangle(p(x+123,y+141),p(x+131,y+149))
            for ln in ls:ln.isFixed=True
            profiles.append(sk.profiles.item(0));sk.isVisible=False
        inp=base.features.loftFeatures.createInput(f.FeatureOperations.JoinFeatureOperation)
        for prof in profiles:inp.loftSections.add(prof)
        inp.isSolid=True;base.features.loftFeatures.add(inp).name='PCB front direct-load sloped strut'
        x=s*66
        rect(base,'PCB front vertical seating head',x-4,9,8,8,48,4)
        hz(base,'PCB front open-bottom tie bore',x,13,3.6,11,42)
        hole_y(base,'PCB front accessible tie exit B',x,13,44,3.6,14)
        # Rear posts bear directly on the flat deck.
        y=125
        rect(base,'PCB rear straight column',x-4,y-4,8,8,3,'pcb_bottom-floor_t')
        hz(base,'PCB rear retention bore',x,y,3.6,52)
        rect(base,'PCB rear tie return',x-10 if x>0 else x+7,y-2.5,3,5,0,3,'cut')
        pi=base.constructionPlanes.createInput();pi.setByOffset(base.yZConstructionPlane,val(x-4+127));pl=base.constructionPlanes.add(pi);pl.isLightBulbOn=False
        sk=base.sketches.add(pl);sk.name='PCB rear triangular floor gusset'
        pts=[sk.modelToSketchSpace(p(x-4+127,274,3)),sk.modelToSketchSpace(p(x-4+127,286,3)),sk.modelToSketchSpace(p(x-4+127,274,29))]
        for i in range(3):sk.sketchCurves.sketchLines.addByTwoPoints(pts[i],pts[(i+1)%3]).isFixed=True
        inp=base.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.JoinFeatureOperation);inp.setDistanceExtent(False,val(8));base.features.extrudeFeatures.add(inp);sk.isVisible=False
    progress('Centered PCB: two sloped front struts and two rear straight posts built')
    # Caster moves 51 mm aft. The actual purchased flange is still unmeasured.
    dy=-20
    rect(base,'Caster ball opening B',-19,116+dy,38,38,0,3,'cut')
    for x in [-27,23]:rect(base,'Caster flange access B',x,118+dy,4,30,0,3,'cut')
    for x in [-29,29]:rect(base,'Caster tongue mortise B',x-2.3,112.7+dy,4.6,6.6,0,3,'cut')
    for x in [-23,19]:rect(base,'Caster tie access B',x,121+dy,4,28,0,3,'cut')
    for s in [-1,1]:
        for a,b in [(22,25.7),(32.3,36)]:
            lo,hi=(a,b) if s>0 else (-b,-a);rect(base,'Caster pin bearing cheek B',lo,112+dy,hi-lo,8,3,6)
        hx(base,'Caster saddle pin B',s*29,116+dy,6,'pin_bore',18)
    for s in [-1,1]:
        x=s*92
        rect(base,'UWB socket shoulder B',x-10,107,20,16,3,17)
        rect(base,'UWB mortise B',x-6.3,111.7,12.6,6.6,3,18,'cut')
        hole_y(base,'UWB transverse pin B',x,115,12,'pin_bore',20)
    # Generate the final sensor interfaces directly, without old tie-hole cuts.
    for x,y,w,gap,bottom,grip,capture_width,label in [(-32.8,-137,25.8,1.4,20,12,1.7,'ToF right'),(32.8,-137,25.8,1.4,20,12,1.7,'ToF left'),(0,-137,27.3,1,12,8,4.15,'Front ESP'),(5.8,151,27.3,1,12,8,4.15,'Rear ESP')]:
        ow=30.4 if 'ToF' in label else 32
        rect(base,label+' bottom support B',x-ow/2,y,ow,6,3,bottom-3)
        wall=(ow-w)/2
        for sign in [-1,1]:
            xx=x+w/2 if sign>0 else x-ow/2
            rect(base,label+' lateral guide B',xx,y,wall,6,bottom,grip)
            lx=x+w/2-capture_width if sign>0 else x-ow/2
            ww=wall+capture_width
            front_depth=(6-gap)/2
            # ToF rear extension is inward only; front capture stays0.7 wide.
            fw=wall+.7 if 'ToF' in label else ww
            fx=x+w/2-.7 if sign>0 and 'ToF' in label else lx
            rect(base,label+' front capture B',fx,y,fw,front_depth,bottom,grip)
            rect(base,label+' rear capture B',lx,y+front_depth+gap,ww,front_depth,bottom,grip)
        if 'ToF' in label:
            for xx in [x-11.7,x+11.2]:rect(base,'ToF header corner relief B',xx,y+4.4,.5,1.7,22.4,9.7,'cut')
    progress('Final tested sensor widths retained; rear camera moved10 mm aft')
    # Locate modules by broad outer stops; retain them with the existing holes/ties.
    # Battery long axis runs fore/aft. Frame center is9 mm left of vehicle center.
    bx0,bx1,by0,by1=89.2,146.8,61.7,154.3
    # The old battery reference is offset0.3 along its long axis inside the frame.
    for label,x0,x1,y0,y1 in [('Battery',bx0,bx1,by0,by1),('Converter',88.8,168,186,234)]:
        for xx in [x0-2.3,x1+.3]:
            for yy in [y0+5,y1-11]:rect(base,label+' outer side locator B',xx-127,yy-145,2,6,3,2)
        for yy in [y0-2.3,y1+.3]:rect(base,label+' outer end locator B',(x0+x1)/2-9-127,yy-145,18,2,3,2)
    for xx in [-79.7,-33.7]:
        for yy in [91.2,141.8]:
            # Rotate the original3.6 x5 opening with its confirmed frame.
            coords=[battery_map(x,y) for x in [xx-1.8+127,xx+1.8+127] for y in [yy+145,yy+150]]
            x0=min(q[0] for q in coords);y0=min(q[1] for q in coords)
            rect(base,'Battery through-deck tie route B',x0-127,y0-145,5,3.6,0,3,'cut')
    power_holes=[battery_map(28,238),battery_map(112.6,290),(93,188.2),(160,231.8)]
    for x,y in power_holes:
        hz(base,'Power frame filament retention B',x-127,y-145,'pin_bore',3)
        hz(base,'Power lower formed head recess B',x-127,y-145,3.4,.7)
    for yy in [35,85]:
        for xx in [-51,-43]:rect(base,'Open wiring tie pair B',xx,yy,2.5,6,0,3,'cut')
    for s in [-1,1]:
        rect(base,'Side Tag rail deck relief B',106.5 if s>0 else -112,58.9,5.5,82.2,0,3,'cut')
        rect(base,'Rear Tag rail deck relief B',19 if s>0 else -101,150.1,82,6.9,0,3,'cut')
    # Retain screw access; redirect only the provisional terminal wire corridors.
    # Eight-mm local bend reserve is provisional, not a measured cable radius.
    service_rows=[]
    old={r['name']:r for r in json.loads((L/'exported_occurrence_poses.json').read_text())}
    for name in sorted(reroute):
        lo,hi=[a[:] for a in old[name]['native_world_bounds_mm']];lo[1]+=60;hi[1]+=60
        if name in ['REF_CLEAR_J1','REF_CLEAR_J2','REF_CLEAR_J3']:
            start=lo[1];lo[1]=start-16;hi[1]=start+8
        elif name=='REF_CLEAR_J9':
            edge=lo[0];lo[0]=edge-16;hi[0]=edge+8
        else:
            edge=hi[0];lo[0]=edge-8;hi[0]=edge+16
        co=comp(name);rect(co,'Inward-dressed terminal wire reserve',lo[0]-127,lo[1]-145,hi[0]-lo[0],hi[1]-lo[1],lo[2],hi[2]-lo[2]);PARTS[-1].isLightBulbOn=False
        service_rows.append(dict(name=name,min_mm=lo,max_mm=hi,outside_bend_allowance_mm=8,inboard_allowance_mm=16,status='Provisional; user routes wires toward PCB; actual terminals unchanged'))
    (P/'terminal_routing.json').write_text(json.dumps(service_rows,indent=2))
    for o in ROOT.occurrences:
        if not o.component.name.startswith('REF_'):
            assert o.component.bRepBodies.count==1,(o.component.name,o.component.bRepBodies.count)
            o.component.bRepBodies.item(0).name=o.component.name
    capture();D.computeAll()
    (P/'layout_parameters.json').write_text(json.dumps(dict(pcb_center_x_mm=127,pcb_aft_translation_mm=60,pcb_underside_mm=52,battery_frame_center_mm=[118,108],battery_yaw_deg=90,converter_center_mm=[127,210],caster_contact_nominal_mm=[127,260],uwb_aft_translation_mm=60,rear_camera_aft_translation_mm=10,front_strut_foot_mm=[[43,175,3],[211,175,3]],front_strut_head_mm=[[61,158,48],[193,158,48]],front_strut_angle_from_vertical_deg=math.degrees(math.atan(math.hypot(18,17)/45)),pin_bore_mm=2,overall_mm=[232,300],limits=['Actual total center of mass not measured','Converter full height32 is provisional','Caster flange and wheel hub offset remain provisional','Cable bending and battery removal require physical trial']),indent=2))
    progress('Fresh base and assembly built; native interference check running')
    exec(compile((P/'fusion_check.py').read_text(),'check_layout_b','exec'))
    progress('Check complete; exporting archive and reopening for persistence verification')
    exec(compile((P/'fusion_export_final.py').read_text(),'export_layout_b','exec'))
    (P/'build_finished.txt').write_text('M07B native geometry exported and reopened. See native check report before delivery.')
    progress('M07B export and reopened check complete')
except:
    (P/'build_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
