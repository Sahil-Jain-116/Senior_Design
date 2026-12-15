import serial,time,json,hashlib
from pathlib import Path
p=serial.Serial(port=None,baudrate=115200,timeout=.1,write_timeout=1)
p.dtr=False;p.rts=False;p.port='COM3'
with p, Path('measurement-startup.bin').open('wb') as log:
    print('READY_FOR_RESET',flush=True)
    deadline=time.monotonic()+180;banner=False;requested=False
    while time.monotonic()<deadline:
        b=p.readline()
        if not b:continue
        log.write(b);log.flush();s=b.decode('utf-8','replace').strip()
        if 'ECE445-BENCH-v2-UART:' in s:banner=True;print(s,flush=True)
        if banner and not requested:p.write(b'i');requested=True
        if s.startswith('{"firmware"'):
            state=json.loads(s)
            assert state['firmware']=='ECE445-BENCH-v2-UART' and state['mac']=='70:04:1D:AF:76:C0'
            assert state['sketch_md5']==hashlib.md5(Path(r'Q:\newboard-measure-build\newboard_measure.ino.bin').read_bytes()).hexdigest()
            assert state['run_request_pin']==state['pwm_l_pin']==state['pwm_r_pin']==0
            Path('measurement-startup-status.json').write_text(json.dumps(state,indent=2))
            print('STARTUP_VERIFIED motors_off=True',flush=True);break
    else:raise TimeoutError('No verified measurement firmware startup')
