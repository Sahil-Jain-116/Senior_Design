"""Record exact native assembly poses; Fusion STL export may use local coordinates."""
import adsk.core as c,adsk.fusion as f,json
from pathlib import Path
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/assembly_trial_low')
app=c.Application.get();d=f.Design.cast(app.activeProduct)
def recursive_bodies(o):
    bb=list(o.bRepBodies)
    for ch in o.childOccurrences:bb.extend(recursive_bodies(ch))
    return bb
rows=[]
for o in d.rootComponent.occurrences:
    matrix=list(o.transform2.asArray())
    for i in [3,7,11]:matrix[i]*=10
    bodies=recursive_bodies(o)
    lo=[min(b.boundingBox.minPoint.asArray()[i]*10 for b in bodies) for i in range(3)]
    hi=[max(b.boundingBox.maxPoint.asArray()[i]*10 for b in bodies) for i in range(3)]
    rows.append(dict(name=o.component.name,matrix_mm=matrix,native_world_bounds_mm=[lo,hi]))
(P/'exported_occurrence_poses.json').write_text(json.dumps(rows,indent=2))
print('Recorded native root-context bounds and occurrence poses for',len(rows),'components.')
