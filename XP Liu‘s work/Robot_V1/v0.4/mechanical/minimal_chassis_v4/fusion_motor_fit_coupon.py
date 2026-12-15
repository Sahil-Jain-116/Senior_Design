"""Small exact-interface station for checking one motor cap before a full base."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v4')
try:
    exec((OUT/'fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();doc=APP.documents.add(c.DocumentTypes.FusionDesignDocumentType);doc.name='M04 FIT TEST - left motor station - not print submission'
    D=f.Design.cast(APP.activeProduct);D.designType=f.DesignTypes.ParametricDesignType;ROOT=D.rootComponent;PARTS=[]
    co=comp('M04_left_motor_chassis_fit_coupon')
    rect(co,'Flat coupon floor',58,-91,41,47,0,3)
    for yy in [-75,-55.7]:rect(co,'Original motor socket cheek',60,yy,13.7,2.7,3,9)
    rect(co,'Original tongue stop',58,-75,2,22,3,9)
    hole_y(co,'Optional filament pin access',68,-64,6,2.1,26)
    for xx in [73.4,95.6]:rect(co,'Same integral base latch post',xx,-67,3,12,3,10.3)
    for xx in [73,96.8]:rect(co,'Same arm insertion pocket',xx,-65.3,2.2,8.6,8.5,8,'cut')
    for xx in [75.1,95.5]:rect(co,'Same positive hook window',xx,-65.3,1.4,8.6,8.5,2.7,'cut')
    assert co.bRepBodies.count==1
    out=OUT/'fit_test';out.mkdir(exist_ok=True)
    op=D.exportManager.createSTLExportOptions(co,str(out/'chassis_coupon_assembly_coords.stl'));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(op)
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(out/'M04_motor_fit_coupon.f3d')))
    (out/'README.txt').write_text('M04 LEFT MOTOR FIT TEST\nThree small pieces: chassis coupon, current left tray, current left snap cover.\nThe41 x47 floor repeats the actual chassis tongue dock and two base latch posts.\nFit the purchased motor, engage both cover hooks, and inspect forward/rearward\nand lifting restraint. Confirm side-boss clearance and that the cover releases\nwithout cracking. Adjust clearance or material strategy if PLA flex fails.\nThis is a test artifact only; no slicing or print command was issued.\n')
    print('41 x47 mm motor chassis coupon saved.')
except:
    (OUT/'coupon_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
