"""One 350 ms maximum left-motor jog, after physical readiness is confirmed."""
import json,re,time
from pathlib import Path
import serial

p=serial.Serial(port=None,baudrate=115200,timeout=.05,write_timeout=1)
p.dtr=False;p.rts=False;p.port='COM3'
lines=[];result={'side':'left','duty':51,'requested_max_ms':350}
def read_until(match,seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        b=p.readline()
        if not b:continue
        s=b.decode('utf-8','replace').strip();lines.append(s)
        if match(s):return s
    raise TimeoutError('Expected reply not received')
try:
    with p:
        p.reset_input_buffer();p.write(b'i')
        s=json.loads(read_until(lambda s:s.startswith('{"firmware"'),3))
        assert s['mac']=='70:04:1D:AF:76:C0' and s['firmware']=='ECE445-BENCH-v1-UART'
        assert s['run_request_pin']==s['pwm_l_pin']==s['pwm_r_pin']==0
        assert s['fault_l_n']==s['fault_r_n']==1 and s['bat_sw_est_mv']>=6300
        result['before']=s
        p.write(b'q');line=read_until(lambda s:s.startswith('JOG_TOKEN '),2)
        m=re.fullmatch(r'JOG_TOKEN (J[0-9A-F]{8}) ready=1 healthy=1',line)
        assert m,line
        p.write(('!'+m[1]+',0,0,51\n').encode());p.flush()
        line=read_until(lambda s:s.startswith(('JOG_STOP ','JOG_REJECT')),3)
        result['jog_reply']=line
        assert line.startswith('JOG_STOP '),line
        fields=dict(re.findall(r'(\w+)=([^ ]+)',line))
        assert fields['run']==fields['pwm_l']==fields['pwm_r']=='0'
        result['stopped']=True
        result['encoder_delta']=int(fields['encoder_delta'])
        result['normal_timeout']=fields['reason']=='timeout'
        p.write(b'i');result['after']=json.loads(read_until(lambda s:s.startswith('{"firmware"'),3))
except Exception as e:
    result['error']=repr(e);raise
finally:
    if p.is_open:
        try:p.write(b's')
        finally:p.close()
    Path('left-jog-once-results.json').write_text(json.dumps(result,indent=2))
    Path('left-jog-once-uart.txt').write_text('\n'.join(lines))
    print(json.dumps(result,indent=2))
