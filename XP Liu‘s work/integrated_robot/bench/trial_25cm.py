import json, time, urllib.request
from pathlib import Path
from collections import Counter
from datetime import datetime
from transport import request
base='http://127.0.0.1:8770'
import argparse
from ipaddress import IPv4Address
parser=argparse.ArgumentParser(description="Run one powered, supervised trial from a measured 25 cm bumper gap.")
parser.add_argument("--bot",type=IPv4Address,required=True,help="Follower motor board IPv4 address on the router")
parser.add_argument("--output",type=Path,default=Path("runs"))
args=parser.parse_args()
host=str(args.bot)
out=args.output/datetime.now().strftime('%Y%m%d-%H%M%S')
out.mkdir(parents=True)
def read():
    return json.load(urllib.request.urlopen(base+'/data',timeout=.5))
def post(name,token=''):
    req=urllib.request.Request(base+'/'+name,data=b'',headers={'Origin':base,'X-Convoy':'1','X-Session':token})
    return json.load(urllib.request.urlopen(req,timeout=.45))
def board():return json.loads(request(host,'/status',timeout=.8))
def fresh(d):
    return (d['tags'] and d['frame_age_ms'] is not None and d['frame_age_ms']<350 and d['b'].get('drivers') and d['b'].get('battery_mv',0)>6500)
print(out,flush=True)
until=time.monotonic()+30
while time.monotonic()<until:
    d=read()
    if d.get("follower")!=host:
        raise SystemExit("Dashboard follower differs from --bot")
    if fresh(d) and not d['active'] and d['b']['pwm']==[0,0] and d['state']=='Stopped':break
    time.sleep(.15)
else:raise SystemExit('Stopped before enabling: no fresh baseline.')
start=time.monotonic()
last_good=start
last_state=''
previous=[]
log=[]
reason='time limit'
s=board()
(out/'before.json').write_text(json.dumps(s,indent=2))
if s['armed'] or any(s['pwm']) or not s['driver_ok']:raise SystemExit('Board busy')
initial=list(s['encoders'])
seen_motion=False
last_progress=start
try:
    token=post('start')['session']
    while time.monotonic()-start<30:
        post('keep',token);d=read();now=time.monotonic()
        state=d['state'];b=d['b'];route=d['route'];counts=b.get('encoders')
        handoff = (state in ('TOF_DOCK','TOF_ALIGN','SETTLING','PARKED') and route.get('tof_matched')
                   and b.get('drivers') and route.get('reference_age_s',8)<=7)
        waiting_with_permission = (state=='WAIT_DUAL_TOF' and 0<=route.get('reference_age_s',8)<=7
                                   and b.get('drivers') and b.get('pwm')==[0,0] and counts is not None)
        if fresh(d) or handoff or waiting_with_permission:last_good=now
        if counts and counts!=previous:
            if counts!=initial:seen_motion=True
            last_progress=now;previous=counts
        row={'t':round(now-start,3),'state':state,'enc':counts,'pwm':b.get('pwm'),'frame_ms':d['frame_age_ms'],'tags':d['tags'],'rear_m':d['rear_m'],'route':route,'tof':b.get('tof'),'samples':b.get('tof_samples'),'evidence':d.get('evidence'),'odom':d['odom']}
        log.append(row)
        if state!=last_state:print(row['t'],state,counts,d['tags'],route.get('gap_m'),route.get('lateral_m'),flush=True);last_state=state
        if state=='PARKED':reason='controller reports parked';break
        if not waiting_with_permission and state in ('WAIT_DUAL_TOF','CHECK_REAR_SURFACE','FRONT_BLOCKED') and len(log)>8 and all(r['state']==state for r in log[-8:]):reason=state;break
        if now-last_good>(1.2 if seen_motion else 8):reason='lost fresh camera or board feedback';break
        if not waiting_with_permission and now-last_progress>4 and (seen_motion or now-start>12):reason='no further wheel motion';break
        if counts and (counts[0]-initial[0]+initial[1]-counts[1])/2>3043:
            reason='16.4 cm forward travel limit';break
        if any(isinstance(v,dict) and v.get('status')==0 and isinstance(v.get('mm'),int) and v['mm']<110 and v.get('age_ms',999)<200 for v in (b.get('tof_samples') or [])):
            reason='close front return';break
        if counts and max(abs(a-z) for a,z in zip(counts,initial))>15000:reason='bounded wheel travel';break
        time.sleep(.045)
finally:
    try:post('stop')
    except OSError:pass
    (out/'trial.json').write_text(json.dumps(log,indent=1))
time.sleep(.65)
for i in range(10):
    try:
        s=board();(out/'after.json').write_text(json.dumps(s,indent=2))
        print('final',reason,seen_motion,{k:s.get(k) for k in ('run','pwm','armed','encoders','last_stop','driver_ok')},s['tof'],flush=True)
        if not s['armed'] and s['pwm']==[0,0]:break
    except OSError:pass
    time.sleep(.2)
d=read()
print('vision',d['rear_m'],d['tags'],'state counts',Counter(r['state'] for r in log))
if d['camera']:(out/'end.jpg').write_bytes(urllib.request.urlopen(base+'/frame.jpg?t=end').read())

