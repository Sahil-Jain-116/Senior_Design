import json,time,re,statistics
from pathlib import Path
import serial

p=serial.Serial(port=None,baudrate=115200,timeout=.1,write_timeout=2)
p.dtr=False;p.rts=False;p.port='COM3'
raw=Path('bench-peripherals-uart.bin').open('wb')
lines=[]
def receive(seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        b=p.readline()
        if not b: continue
        raw.write(b);raw.flush()
        s=b.decode('utf-8','replace').strip();lines.append(s)
        if not s.startswith(('TOF side=','HB ')):print(s,flush=True)
def status():
    start=len(lines);p.write(b'i');receive(1)
    states=[]
    for s in lines[start:]:
        try:
            obj=json.loads(s)
            if isinstance(obj,dict) and 'firmware' in obj:states.append(obj)
        except ValueError:pass
    assert states,'No status response'
    s=states[-1]
    assert s['mac']=='70:04:1D:AF:76:C0'
    assert s['firmware']=='ECE445-BENCH-v1-UART'
    assert s['run_request_pin']==s['pwm_l_pin']==s['pwm_r_pin']==0
    return s
result={}
try:
    with p:
        print('WAITING_FOR_MAINBOARD_RESET',flush=True)
        deadline=time.monotonic()+180
        while time.monotonic()<deadline:
            receive(1)
            if any('ECE445-BENCH-v1-UART:' in s for s in lines):break
        else:raise TimeoutError('No bench startup banner')
        receive(2)
        result['initial']=status()
        p.write(b'u');receive(5)
        p.write(b'e');receive(10)
        result['final']=status()
        result['tof_init']=[s for s in lines if s.startswith('TOF_INIT')]
        result['uwb_replies']=[s for s in lines if re.match(r'J1[45] RX',s)]
        result['encoder_reports']=[s for s in lines if s.startswith('ENC ')]
        result['tof']={}
        for side in (0,1):
            samples=[tuple(map(int,m.groups())) for s in lines if (m:=re.fullmatch(fr'TOF side={side} mm=(\d+) status=(\d+) err=(\d+)',s))]
            valid=[mm for mm,st,err in samples if st==0 and err==0]
            result['tof'][str(side)]={'samples':len(samples),'valid':len(valid),'median_mm':statistics.median(valid) if valid else None,'min_mm':min(valid) if valid else None,'max_mm':max(valid) if valid else None}
except Exception as e:
    result['error']=repr(e);raise
finally:
    raw.close();Path('bench-peripherals-results.json').write_text(json.dumps(result,indent=2));print('RESULT '+json.dumps(result),flush=True)
