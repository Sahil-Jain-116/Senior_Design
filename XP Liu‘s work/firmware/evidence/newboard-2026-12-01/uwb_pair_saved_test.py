import serial,time,json,re,hashlib,statistics
from pathlib import Path
from datetime import datetime
prefix=Path('uwb-pair-'+datetime.now().strftime('%Y%m%d-%H%M%S'))
raw=prefix.with_suffix('.txt').open('x',encoding='utf-8');lines=[]
p=serial.Serial(port=None,baudrate=115200,timeout=.03,write_timeout=1);p.dtr=True;p.rts=False;p.port='COM9'
result={'reference_distance_cm':30,'persistent_write':False,'radio_verified':False}
def line():
    b=p.readline()
    if not b:return ''
    s=b.decode('utf-8','replace').strip();lines.append(s);raw.write(s+'\n');raw.flush();return s
def collect(seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:line()
def query(side,cmd,prefix,seconds=2):
    expected=f'J{14+side} RX '+prefix
    for attempt in (1,2):
        p.write(f'>{side},{cmd}\n'.encode());end=time.monotonic()+seconds
        while time.monotonic()<end:
            s=line()
            if s.startswith(expected):
                time.sleep(.05)
                return s
        result.setdefault('query_timeouts',[]).append({'port':14+side,'command':cmd,'attempt':attempt})
    raise TimeoutError(f'J{14+side} {cmd}')
def status():
    p.write(b'i');end=time.monotonic()+3
    while time.monotonic()<end:
        s=line()
        if s.startswith('{"firmware"'):
            x=json.loads(s)
            assert x['firmware']=='ECE445-BENCH-v4-USB' and x['mac']=='70:04:1D:AF:76:C0'
            assert x['sketch_md5']==hashlib.md5(Path(r'Q:\newboard-uwb4-build\newboard_uwb4.ino.bin').read_bytes()).hexdigest()
            assert x['run_request_pin']==x['pwm_l_pin']==x['pwm_r_pin']==0
            return x
    raise TimeoutError('No verified USB application state')
try:
    with p:
        collect(.3);result['initial']=status();result['before']={}
        for side in (0,1):
            result['before'][str(14+side)]={cmd:query(side,cmd,reply) for cmd,reply in
                [('AT?','OK'),('AT+GETCFG?','AT+GETCFG='),('AT+GETPAN?','AT+GETPAN='),('AT+GETRPT?','AT+GETRPT=')]}
        print('BEFORE',json.dumps(result['before']),flush=True)
        assert result['before']['14']['AT+GETCFG?'].endswith('7,1,1,1')
        assert result['before']['15']['AT+GETCFG?'].endswith('0,0,1,1')
        result['save']=query(1,'AT+SAVE','OK');result['persistent_write']=True
        result['restart']=query(1,'AT+RESTART','OK');collect(3)
        collect(.3);result['tag_readback']=query(1,'AT+GETCFG?','AT+GETCFG=')
        assert result['tag_readback'].endswith('0,0,1,1')
        print('TAG_READBACK',result['tag_readback'],flush=True)
        start_index=len(lines);collect(20)
        ranges={14:[],15:[]}
        for s in lines[start_index:]:
            m=re.fullmatch(r'J(14|15) RX AT\+RANGE=tid:0,mask:([0-9a-fA-F]+),seq:\d+,range:\(([^)]+)\),ancid:\(([^)]+)\)',s)
            if not m:continue
            values=list(map(int,m[3].split(',')));ids=list(map(int,m[4].split(',')))
            if int(m[2],16)&128 and len(values)==len(ids)==8 and ids[7]==7:ranges[int(m[1])].append(values[7])
        result['ranging']={str(port):{'count':len(vals),'min_cm':min(vals) if vals else None,'max_cm':max(vals) if vals else None,'median_cm':statistics.median(vals) if vals else None} for port,vals in ranges.items()}
        result['radio_verified']=all(len(v)>=20 for v in ranges.values())
        print('RANGING',json.dumps(result['ranging']),flush=True)
        result['uart_checks']={}
        for side in (0,1):
            n=0
            for _ in range(50):query(side,'AT?','OK');n+=1
            result['uart_checks'][str(14+side)]=n
        result['final']=status()
        print('UART_CHECKS',json.dumps(result['uart_checks']),flush=True)
except Exception as e:
    result['error']=repr(e);raise
finally:
    raw.close();prefix.with_suffix('.json').write_text(json.dumps(result,indent=2))
    print('RESULT',prefix.with_suffix('.json'),'RADIO_VERIFIED',result['radio_verified'],flush=True)
