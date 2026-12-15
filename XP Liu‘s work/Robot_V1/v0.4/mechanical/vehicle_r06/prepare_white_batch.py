"""Create a single white-only batch without changing tag geometry or old plates."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
source=(ROOT/'package_models.py').read_text(encoding='utf-8').split('\nstructure=')[0]
exec(compile(source,str(ROOT/'package_models.py'),'exec'))
layout=[]
for tid,(x,y)in zip([2,3,4,5],[(20,15),(131,15),(20,126),(131,126)]):
    layout.append((f'tag_{tid:02d}_white',x,y))
for tid,(x,y)in zip([0,1,6,7,12,13],[(241,15),(241,88.5),(241,162),(241,235.5),(20,240),(93.5,240)]):
    layout.append((f'tag_{tid:02d}_white',x,y))
write_plate('WHITE_BATCH_10',layout,'#FFFFFFFF')
(ROOT/'WHITE_BATCH_10_checks.json').write_text(json.dumps(reports,indent=2))
print(json.dumps(reports))
