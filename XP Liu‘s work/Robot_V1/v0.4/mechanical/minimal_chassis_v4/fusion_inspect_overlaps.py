import adsk.core as c,adsk.fusion as f,json
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v4')
d=f.Design.cast(c.Application.get().activeProduct);r=d.rootComponent;groups={o.component.name:o for o in r.occurrences};rows=[]
for a,b in [('07_MOTOR_left_snap_cover','REF_FIT0450_OFFICIAL_1'),('01_BASE_flat_integral','06_TAG_FRAME_one_piece_lift_off')]:
    ents=c.ObjectCollection.create();ents.add(groups[a]);ents.add(groups[b]);inp=d.createInterferenceInput(ents);inp.areCoincidentFacesIncluded=False;res=d.analyzeInterference(inp)
    if res:
        for i in range(res.count):
            rr=res.item(i)
            if a not in [rr.entityOne.name,rr.entityTwo.name]:continue
            bb=rr.interferenceBody.boundingBox
            rows.append({'a':a,'b':b,'volume':rr.interferenceBody.volume*1000,'min':[v*10 for v in bb.minPoint.asArray()],'max':[v*10 for v in bb.maxPoint.asArray()]})
(OUT/'overlap_detail.json').write_text(json.dumps(rows,indent=2));print(rows)
