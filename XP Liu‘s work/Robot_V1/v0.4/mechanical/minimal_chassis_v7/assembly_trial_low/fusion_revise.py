"""Native assembly trial revision; never contact a printer."""
from pathlib import Path
import json,traceback,math
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/assembly_trial_low')
A=P.parent/'approved_layout_a'
try:
    exec((P.parent.parent/'minimal_chassis_v4/fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get()
    doc=APP.importManager.importToNewDocument(APP.importManager.createFusionArchiveImportOptions(str(A/'ECE445_M07_compact_chassis.f3d')))
    doc.name='ECE445 M07 LOW assembly trial - power V4'
    D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent;PARTS=[];OUT=P
    def progress(s):
        (P/'revision_progress.txt').write_text(s);adsk.doEvents()
    def capture():
        if D.snapshots.hasPendingSnapshot:D.snapshots.add()
    def shift(o,dz):
        mat=o.transform2;t=mat.translation;t.z+=dz/10;mat.translation=t;o.transform2=mat;capture()
    src=(A/'fusion_build.py').read_text();h=src[src.index('    def hz('):src.index('    def move_last(')]
    exec('\n'.join(line[4:] if line.startswith('    ') else line for line in h.splitlines()))
    base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_'))
    D.userParameters.itemByName('pcb_bottom').expression='52 mm'
    # The latest user decision preserves PCB height for USB-C access.
    D.userParameters.itemByName('pin_bore').expression='2 mm'
    pin_changes=[]
    for co in D.allComponents:
        if co.name.startswith('REF_'):continue
        for sk in co.sketches:
            for circle in sk.sketchCurves.sketchCircles:
                if abs(circle.radius*20-2.1)<.0001 and any(k in sk.name.lower() for k in ['pin','filament','retention','retaining','cross bore','width index']):
                    circle.radius=.1
                    pin_changes.append(co.name+'/'+sk.name)
    progress('PCB underside52 preserved; filament bores2p0')
    for o in list(ROOT.occurrences):
        n=o.component.name
        if n.startswith('05_UWB_'):
            co=o.component;x=92 if 'left' in n else -92
            rect(co,'Remove obsolete high UWB head',x-22,49,44,12,30,100,'cut')
            rect(co,'Low sideways UWB carrier bearing head',x-3,37,6,36,30,15)
            for yy in [42.5,67.5]:hx(co,'Sideways UWB carrier retention hole',x,yy,33.5,3.2,10)
        elif n.startswith('REF_UWB_'):
            x=-92 if '_-1_' in n else 92
            mat=c.Matrix3D.create();mat.setToRotation(math.pi/2,c.Vector3D.create(0,0,1),p(x+127,200,0))
            t=mat.translation;t.z-=6;mat.translation=t;o.transform2=mat;capture()
    progress('UWB antenna top80p5')
    removed=[]
    for ex in list(base.features.extrudeFeatures):
        if any(s in ex.name for s in ['front vertical tie path','rear tie return','Rear camera band return']):
            ex.isSuppressed=True;removed.append(ex.name)
    sensor_rows=[]
    for x,y,w,bottom,grip,lip,label,target,reduction in [(-32.8,-137,25.4,20,12,.5,'ToF right',1.5,.1),(32.8,-137,25.4,20,12,.5,'ToF left',1.5,.1),(0,-137,27,12,8,4,'Front ESP',1,.3),(5.8,141,27,12,8,4,'Rear ESP',1,.3)]:
        for xx in [x-(w+.6)/2,x+(w+.6)/2-reduction/2]:rect(base,label+' V6 lateral fit',xx,y,reduction/2,6,bottom,grip)
        delta=(1.6-target)/2
        for xx in [x-w/2-2.3,x+w/2-lip]:
            for yy in [y+2.2,y+3.8-delta]:rect(base,label+' V6 thickness fit',xx,yy,lip+2.3,delta,bottom,grip)
        sensor_rows.append(dict(label=label,width=w+.6-reduction,thickness_gap=target))
    progress('V6 sensor slots and tie-hole removal integrated')
    bo=next(o for o in ROOT.occurrences if o.component.name.startswith('08_'))
    oldpose=bo.transform2;bo.transform2=c.Matrix3D.create();capture()
    co=bo.component
    rect(co,'Tested battery long fit minus0p2 left',-41.7,-21.8,.1,43.6,2.4,5.6)
    for yy in [-21.8,8]:rect(co,'Tested battery long fit minus0p2 cable end',42.2,yy,.1,13.8,2.4,5.6)
    for yy in [-21.8,21.75]:rect(co,'Tested battery width minus0p1',-41.6,yy,83.8,.05,2.4,5.6)
    co.name='08_BATTERY_V4_tested83p8x43p5_frame';bo.transform2=oldpose;capture()
    for o in list(ROOT.occurrences):
        if o.component.name.startswith(('09_','10_','REF_PIN_converter_lock_')):o.deleteMe()
    exec(compile((P/'converter_v4_geometry.py').read_text(),'converter_v4_geometry','exec'))
    progress('Battery and integral converter clips built')
    D.computeAll()
    (P/'revision_parameters.json').write_text(json.dumps(dict(pcb_underside_mm=52,uwb_yaw_deg=90,uwb_antenna_top_mm=80.5,tag_top_mm=70.25,battery_cavity_mm=[83.8,43.5],battery_exit_mm=16,filament_pin_bore_mm=2,pin_literal_sketches_changed=pin_changes,converter_plate_mm=[70,39,1],converter_gap_mm=1.2,converter_clip_overlap_mm=.5,converter_arm_thickness_mm=2,converter_arm_free_length_mm=15,converter_mount='Two original chassis pins; no separate lock',sensor_slots=sensor_rows,removed_sensor_tie_cuts=removed,prior_power_V3_fit='User confirmed tested',new_V4_clip_fit='Requires physical trial',sensor_camera_reference_thickness_mm=1.5,sensor_camera_gap_warning='User requested1.0 mm trial against nominal1.5 mm reference; intentional interference is reported, not hidden'),indent=2))
    cam=APP.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;APP.activeViewport.camera=cam;APP.activeViewport.fit();APP.activeViewport.refresh()
    progress('Geometry complete; native checks running')
    exec(compile((P/'fusion_check.py').read_text(),'check_low','exec'))
    progress('Native checks complete; exports running')
    exec(compile((P/'fusion_export_final.py').read_text(),'export_low','exec'))
    progress('Export and reopen complete')
except:
    (P/'revision_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
