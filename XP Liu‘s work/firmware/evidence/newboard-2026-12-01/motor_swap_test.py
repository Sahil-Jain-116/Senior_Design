"""Bounded unloaded motor steps; requires prior confirmation of raised wheels."""
import json,re,time,csv
from pathlib import Path
import serial

result={'tests':[], 'completed':False}
raw=Path('motor-swap-uart.txt').open('x',encoding='utf-8')
p=serial.Serial(port=None,baudrate=115200,timeout=.05,write_timeout=1)
p.dtr=False;p.rts=False;p.port='COM3'
def receive(match,seconds=3):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        data=p.readline()
        if not data:continue
        s=data.decode('utf-8','replace').strip();raw.write(s+'\n');raw.flush()
        if match(s):return s
    raise TimeoutError('Missing serial reply')
def status():
    p.write(b'i');s=json.loads(receive(lambda s:s.startswith('{"firmware"')))
    assert s['mac']=='70:04:1D:AF:76:C0'
    assert s['firmware']=='ECE445-BENCH-v1-UART' and s['sketch_md5']=='d4cc36553561d1686ec4c488250b1271'
    assert s['run_request_pin']==s['pwm_l_pin']==s['pwm_r_pin']==0
    assert s['fault_l_n']==s['fault_r_n']==1 and s['bat_sw_est_mv']>=6300
    return s
def encoders():
    p.write(b'e');s=receive(lambda s:s.startswith('ENC '))
    m=re.fullmatch(r'ENC left=(-?\d+) right=(-?\d+)',s);assert m,s
    return [int(m[1]),int(m[2])]
try:
    p.open();p.reset_input_buffer();result['initial']=status()
    initial=result['initial']
    for side in (0,1):
        for direction,duty in ((0,76),):
            before=encoders();p.write(b'q')
            tokenline=receive(lambda s:s.startswith('JOG_TOKEN '))
            m=re.fullmatch(r'JOG_TOKEN (J[0-9A-F]{8}) ready=1 healthy=1',tokenline);assert m,tokenline
            p.write(f'!{m[1]},{side},{direction},{duty}\n'.encode());p.flush()
            reply=receive(lambda s:s.startswith(('JOG_STOP ','JOG_REJECT')))
            assert reply.startswith('JOG_STOP '),reply
            fields=dict(re.findall(r'(\w+)=([^ ]+)',reply))
            assert fields['run']==fields['pwm_l']==fields['pwm_r']=='0',reply
            assert fields['reason']=='timeout' and fields['fault_l']==fields['fault_r']=='1',reply
            assert int(fields['side'])==side and int(fields['peak'])==duty
            # Let the wheel coast to rest before the next direction or duty change.
            end=time.monotonic()+1.5
            while time.monotonic()<end:
                b=p.readline()
                if b:raw.write(b.decode('utf-8','replace'))
            after=encoders();state=status()
            assert state['uptime_ms']>initial['uptime_ms']
            row={'side':side,'direction':direction,'duty':duty,'pwm_percent':round(duty/255*100,2),
                 'ms':int(fields['ms']),'firmware_selected_encoder_delta':int(fields['encoder_delta']),
                 'connector':'J9' if side==0 else 'J10','left_encoder_delta':after[0]-before[0],'right_encoder_delta':after[1]-before[1],'expected_motor_encoder_delta':after[1-side]-before[1-side],
                 'unexpected_encoder_delta':after[side]-before[side],
                 'battery_est_mv':state['bat_sw_est_mv'],'fault_l':state['fault_l_n'],'fault_r':state['fault_r_n']}
            result['tests'].append(row);print(json.dumps(row),flush=True)
            assert abs(row['unexpected_encoder_delta'])<=8,'Unexpected activity on the other encoder; check mapping'
    result['final']=status();result['completed']=True
except Exception as e:
    result['error']=repr(e);raise
finally:
    if p.is_open:
        try:p.write(b's');p.flush()
        finally:p.close()
    raw.close()
    Path('motor-swap-results.json').write_text(json.dumps(result,indent=2))
    if result['tests']:
        with Path('motor-swap-results.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(result['tests'][0]));w.writeheader();w.writerows(result['tests'])
    print('COMPLETED',result['completed'],flush=True)
