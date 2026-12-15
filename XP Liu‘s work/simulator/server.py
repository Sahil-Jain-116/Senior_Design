"""Loopback-only UI server for one shared, serialized simulation session."""
import argparse
import csv
from dataclasses import asdict
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import io
import json
from pathlib import Path
import threading
from urllib.parse import urlparse
from model import Config
from simulation import Simulation
from gamepad import XInput

LOCK=threading.Lock()
SIM=Simulation(Config(scenario="keyboard",leader_speed=.30,max_wheel_speed=.50,gamepad_turn_rate=1.2))
GAMEPAD=XInput()
STATIC=Path(__file__).parent/'static'


class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(STATIC),**kwargs)

    def log_message(self,*args):
        pass

    def send(self,data,status=200,mime='application/json'):
        body=(json.dumps(data,allow_nan=False) if mime=='application/json' else data).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path=urlparse(self.path).path
        with LOCK:
            if path=='/api/capabilities':
                return self.send({'input_source':'native','isolated_sessions':False})
            if path=='/api/state':
                return self.send(SIM.snapshot())
            if path=='/api/gamepad':
                return self.send(GAMEPAD.read(SIM.cfg.gamepad_slot))
            if path=='/api/export':
                return self.send({'config':asdict(SIM.cfg),'events':SIM.events,'samples':SIM.logs,'measurements':SIM.measurements,'manual_inputs':SIM.manual_samples,'metrics':SIM.metrics,'schema':2})
            if path=='/api/csv':
                output=io.StringIO()
                if SIM.logs:
                    writer=csv.DictWriter(output,fieldnames=SIM.logs[0].keys())
                    writer.writeheader()
                    writer.writerows(SIM.logs)
                return self.send(output.getvalue(),mime='text/csv')
        if path.startswith('/api/'):
            return self.send({'error':'Not found'},404)
        return super().do_GET()

    def do_POST(self):
        global SIM
        origin=self.headers.get('Origin')
        if origin and origin!=f'http://{self.headers.get("Host")}':
            return self.send({'error':'Cross-origin writes are disabled'},403)
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<65536:
                raise ValueError('Invalid request size')
            data=json.loads(self.rfile.read(size))
            with LOCK:
                if self.path=='/api/reset':
                    cfg=Config(**data)
                    cfg.validate()
                    SIM=Simulation(cfg)
                elif self.path=='/api/step':
                    n=data.get('steps',1)
                    if not isinstance(n,int) or not 1<=n<=100:
                        raise ValueError('steps must be an integer from 1 to 100')
                    if SIM.cfg.scenario in ('gamepad','keyboard'):
                        n=min(n,5)
                        if data.get('resume'):
                            SIM.disarm_gamepad()
                        if SIM.cfg.scenario=='keyboard':
                            from web_server import input_packet
                            SIM.set_gamepad(input_packet(data.get('gamepad')))
                        else:
                            SIM.set_gamepad(GAMEPAD.read(SIM.cfg.gamepad_slot))
                    SIM.step(n)
                elif self.path=='/api/disarm':
                    SIM.disarm_gamepad()
                elif self.path=='/api/following':
                    if not isinstance(data.get('enabled'),bool):
                        raise ValueError('enabled must be boolean')
                    SIM.set_following(data['enabled'])
                elif self.path=='/api/stop':
                    SIM.emergency_stop()
                elif self.path=='/api/fault':
                    key=data.get('name')
                    if key not in SIM.faults or not isinstance(data.get('enabled'),bool):
                        raise ValueError('Invalid fault')
                    SIM.faults[key]=data['enabled']
                    SIM.event('INJECT',f'{key}: {data["enabled"]}')
                else:
                    return self.send({'error':'Not found'},404)
                return self.send(SIM.snapshot())
        except (ValueError,TypeError,KeyError) as exc:
            return self.send({'error':str(exc)},400)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8765)
    args=parser.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    print(f'Convoy Lab: http://127.0.0.1:{args.port}',flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
