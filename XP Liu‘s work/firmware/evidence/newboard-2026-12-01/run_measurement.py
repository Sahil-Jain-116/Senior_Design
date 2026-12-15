"""Run one token-gated measurement window with host and firmware time limits."""
import argparse, hashlib, json, re, time
from datetime import datetime
from pathlib import Path
import serial

ap=argparse.ArgumentParser()
ap.add_argument('--mode',type=int,choices=(0,1),required=True)
ap.add_argument('--check-host-timeout',action='store_true')
args=ap.parse_args()
assert not args.check_host_timeout or args.mode==0
prefix=Path('measurement-'+datetime.now().strftime('%Y%m%d-%H%M%S'))
raw=prefix.with_suffix('.txt').open('x',encoding='utf-8')
result={'mode':args.mode,'host_timeout_check':args.check_host_timeout,'stopped':False}
p=serial.Serial(port=None,baudrate=115200,timeout=.03,write_timeout=1)
p.dtr=False;p.rts=False;p.port='COM3'
def read_line():
    b=p.readline()
    if not b:return ''
    s=b.decode('utf-8','replace').strip();raw.write(s+'\n');raw.flush()
    return s
def until(prefix,seconds=3):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        s=read_line()
        if s.startswith(prefix):return s
    raise TimeoutError('Missing '+prefix)
try:
    p.open();p.reset_input_buffer();p.write(b'i')
    state=json.loads(until('{"firmware"'))
    expected=hashlib.md5(Path(r'Q:\newboard-measure-build\newboard_measure.ino.bin').read_bytes()).hexdigest()
    assert state['mac']=='70:04:1D:AF:76:C0' and state['firmware']=='ECE445-BENCH-v2-UART'
    assert state['sketch_md5']==expected
    assert state['run_request_pin']==state['pwm_l_pin']==state['pwm_r_pin']==0
    assert state['fault_l_n']==state['fault_r_n']==1 and state['bat_sw_est_mv']>=6300
    result['initial']=state
    p.write(b'q');token=until('JOG_TOKEN ')
    m=re.fullmatch(r'JOG_TOKEN (J[0-9A-F]{8}) ready=1 healthy=1',token);assert m,token
    p.write(f'v{m[1]},{args.mode}\n'.encode());p.flush()
    start=time.monotonic();lastBeat=0;reply='';active=[]
    while time.monotonic()-start<20:
        now=time.monotonic()
        if now-lastBeat>=.2 and (not args.check_host_timeout or now-start<1):
            p.write(b'.');lastBeat=now
        s=read_line()
        if s.startswith('MEASURE_'):
            print(s,flush=True)
            if s.startswith('MEASURE_ACTIVE'):active.append(s)
            if s.startswith(('MEASURE_STOP','MEASURE_REJECT')):reply=s;break
        if Path('measurement-stop.request').exists():p.write(b's')
    result['active']=active;result['reply']=reply
    assert reply.startswith('MEASURE_STOP '),reply
    fields=dict(re.findall(r'(\w+)=([^ ]+)',reply))
    assert fields['run']==fields['pwm_l']==fields['pwm_r']=='0'
    result['stopped']=True
    assert fields['reason']==('host_timeout' if args.check_host_timeout else 'timeout'),reply
    p.write(b'i');result['final']=json.loads(until('{"firmware"'))
    assert result['final']['run_request_pin']==result['final']['pwm_l_pin']==result['final']['pwm_r_pin']==0
except Exception as e:
    result['error']=repr(e);raise
finally:
    if p.is_open:
        try:p.write(b's');p.flush()
        finally:p.close()
    raw.close();prefix.with_suffix('.json').write_text(json.dumps(result,indent=2))
    print('RESULT_FILE',prefix.with_suffix('.json'),'STOPPED',result['stopped'],flush=True)
