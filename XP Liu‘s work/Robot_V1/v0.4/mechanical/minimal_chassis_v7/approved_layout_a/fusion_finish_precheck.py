from pathlib import Path
P=Path(r"C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_a")
base=next(o.component for o in ROOT.occurrences if o.component.name.startswith('01_'))
for s in [-1,1]:
    rect(base,'Front Tag rail deck relief',34 if s>0 else -112,-110.7,78,8.6,0,3,'cut')
    rect(base,'Side Tag rail deck relief',106.5 if s>0 else -112,58.9,5.5,82.2,0,3,'cut')
    rect(base,'Rear Tag rail deck relief',19 if s>0 else -101,150.1,82,6.9,0,3,'cut')
for prefix,dx,dy in [('08_',-56.7,119),('09_',-53,119)]:
    o=next(o for o in ROOT.occurrences if o.component.name.startswith(prefix))
    m=c.Matrix3D.create();m.translation=c.Vector3D.create(dx/10,dy/10,.3);o.transform2=m
    if D.snapshots.hasPendingSnapshot:D.snapshots.add()
exec(compile((P/'fusion_references.py').read_text(),'M07_references.py','exec'))
