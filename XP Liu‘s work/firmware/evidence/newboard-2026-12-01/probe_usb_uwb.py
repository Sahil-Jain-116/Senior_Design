import serial,time,json,re,hashlib
from pathlib import Path
from datetime import datetime
prefix=Path('usb-uwb-'+datetime.now().strftime('%Y%m%d-%H%M%S'))
p=serial.Serial(port=None,baudrate=115200,timeout=.05,write_timeout=2)
p.dtr=True;p.rts=False;p.port='COM9'
lines=[];raw=prefix.with_suffix('.txt').open('x',encoding='utf-8')
def read(seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        b=p.readline()
        if not b:continue
        s=b.decode('utf-8','replace').strip();lines.append(s);raw.write(s+'\n');raw.flush()
def status():
    start=len(lines);p.write(b'i');read(1.5)
    states=[]
    for s in lines[start:]:
        if s.startswith('{"firmware"'):
            try:states.append(json.loads(s))
            except ValueError:pass
    assert states,'Missing native USB application response'
    s=states[-1]
    assert s['mac']=='70:04:1D:AF:76:C0' and s['firmware']=='ECE445-BENCH-v3-USB'
    assert s['sketch_md5']==hashlib.md5(Path(r'Q:\newboard-usb-build\newboard_usb.ino.bin').read_bytes()).hexdigest()
    assert s['run_request_pin']==s['pwm_l_pin']==s['pwm_r_pin']==0
    return s
result={}
try:
    with p:
        read(.5);result['initial']=status();print('USB_APPLICATION_VERIFIED motors_off=True',flush=True)
        p.write(b'up');read(15)
        p.write(b'p');read(1)
        result['final']=status()
    for port in (14,15):
        control=[s for s in lines if re.match(fr'J{port} RX (OK|AT\+GET)',s)]
        ranges=[s for s in lines if s.startswith(f'J{port} RX AT+RANGE=')]
        result[str(port)]={'control':control,'range_count':len(ranges),'first_ranges':ranges[:3],'last_ranges':ranges[-3:],
            'status':[s for s in lines if s.startswith(f'UWB_STATUS J{port}')]}
        print('PORT',port,json.dumps(result[str(port)]),flush=True)
except Exception as e:
    result['error']=repr(e);raise
finally:
    raw.close();prefix.with_suffix('.json').write_text(json.dumps(result,indent=2))
    print('RESULT',prefix.with_suffix('.json'),flush=True)
