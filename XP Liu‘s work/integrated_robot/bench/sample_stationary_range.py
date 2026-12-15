"""Read both front ToFs at a marked bumper gap, keeping raw quality fields."""
from datetime import datetime
from pathlib import Path
from collections import Counter
import json
import statistics
import time

from transport import request, LINK_ERRORS
from front_tof import qualified_range

import argparse
from ipaddress import IPv4Address
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--bot",type=IPv4Address,required=True)
parser.add_argument("--output",type=Path,default=Path("runs"))
parser.add_argument("--gap-mm",type=float,required=True)
parser.add_argument("--label",default="original")
args=parser.parse_args()
gap_mm,label=args.gap_mm,args.label
args.output.mkdir(parents=True,exist_ok=True)
data = []
end = time.monotonic()+10
while time.monotonic()<end:
    try:
        before=time.monotonic()
        s=json.loads(request(str(args.bot),"/status",timeout=.7))
        if s["armed"] or s["pwm"] != [0,0]:
            raise SystemExit("Motors active")
        data.append({k:s[k] for k in ("encoders","boot_id","uptime_ms","tof")}|{"round_trip_s":time.monotonic()-before})
    except LINK_ERRORS:
        pass
    time.sleep(.16)
out=args.output / ("tof-"+datetime.now().strftime("%Y%m%d-%H%M%S")+".json")
out.write_text(json.dumps(dict(measured_bumper_gap_mm=gap_mm,target=label,rows=data),indent=1))
print(out,len(data))
for side in (0,1):
    outcomes=Counter()
    values={k:[] for k in ("mm","signal_kcps","ambient_kcps","sigma_mm","ratio")}
    for row in data:
        s=row["tof"][side]
        mm,why=qualified_range(s,row["round_trip_s"])
        outcomes["qualified" if mm is not None else why]+=1
        for k in values:
            if k=="ratio":
                if s.get("ambient_kcps"):values[k].append(s["signal_kcps"]/s["ambient_kcps"])
            elif s.get(k) is not None:values[k].append(s[k])
    print(side,outcomes,{k:tuple(round(f(v),2) for f in (min,statistics.median,max)) for k,v in values.items() if v})
print("stationary encoder range", [max(v)-min(v) for v in zip(*(r["encoders"] for r in data))])
