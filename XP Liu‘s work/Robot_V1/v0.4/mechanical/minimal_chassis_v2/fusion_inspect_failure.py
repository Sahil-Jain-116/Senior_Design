import adsk.core as c,adsk.fusion as f,json
from pathlib import Path
d=f.Design.cast(c.Application.get().activeProduct)
q=[]
for o in d.rootComponent.occurrences:
    co=o.component
    q.append({'name':co.name,'bodies':[{'lo':[v*10 for v in b.boundingBox.minPoint.asArray()],'hi':[v*10 for v in b.boundingBox.maxPoint.asArray()]}for b in co.bRepBodies],'last_sketches':[{'name':s.name,'profiles':s.profiles.count,'min':[v*10 for v in s.boundingBox.minPoint.asArray()],'max':[v*10 for v in s.boundingBox.maxPoint.asArray()]}for s in list(co.sketches)[-5:]]})
Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v2/failure_inspection.json').write_text(json.dumps(q,indent=2))
print('Inspection saved.')
