"""Temporarily stop the dedicated bench hotspot and verify autonomous recovery."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import time
import urllib.request

import serial

parser = argparse.ArgumentParser()
parser.add_argument('ip')
parser.add_argument('--port', default='COM8')
parser.add_argument('--stop-script', required=True)
parser.add_argument('--start-script', required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
result = {'passed': False, 'serial': [], 'errors': []}
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
start = time.monotonic()
stopped = False
port = None


def status(ip=None):
    with opener.open(f'http://{ip or args.ip}/status', timeout=5) as response:
        return json.loads(response.read())


def script(path):
    completed = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy',
                                'Bypass', '-File', path], capture_output=True,
                               text=True, timeout=45)
    result.setdefault('hotspot_operations', []).append({'script': str(Path(path).name),
                                                        'stdout': completed.stdout,
                                                        'stderr': completed.stderr,
                                                        'exit_code': completed.returncode})
    print(completed.stdout.strip(), flush=True)
    completed.check_returncode()


def capture(seconds):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        text = port.readline().decode(errors='replace').strip()
        if text:
            item = {'seconds': time.monotonic() - start, 'line': text}
            result['serial'].append(item)
            if 'WIFI_' in text:
                print(json.dumps(item), flush=True)


try:
    result['before'] = status()
    port = serial.Serial(port=None, baudrate=115200, timeout=0.2)
    port.dtr = True
    port.rts = False
    port.port = args.port
    port.open()
    script(args.stop_script)
    stopped = True
    result['off_started_s'] = time.monotonic() - start
    try:
        capture(20)
    finally:
        script(args.start_script)
        stopped = False
        result['on_restored_s'] = time.monotonic() - start
    capture(25)
    # Restarting Windows hotspot can give the same board a different DHCP lease.
    addresses = [re.search(r'WIFI_CONNECTED ip=([0-9.]+)', item['line'])
                 for item in result['serial']]
    addresses = [match.group(1) for match in addresses if match]
    result['recovered_ip'] = addresses[-1] if addresses else args.ip
    result['after'] = status(result['recovered_ip'])
    before, after = result['before'], result['after']
    assert after['uptime_ms'] > before['uptime_ms'], 'Board restarted'
    assert after['joins'] > before['joins'], 'No reassociation observed'
    assert after['bssid'] == before['bssid'], 'Connected to a different AP'
    assert after['run_request_pin'] == after['pwm_l_pin'] == after['pwm_r_pin'] == 0
    result['passed'] = True
except Exception as exc:
    result['errors'].append(repr(exc))
finally:
    if stopped:
        try:
            script(args.start_script)
        except Exception as exc:
            result['errors'].append('HOTSPOT RESTORE FAILED: ' + repr(exc))
    if port:
        port.close()
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('Hotspot recovery passed: ' + str(result['passed']) + '; errors=' + str(result['errors']), flush=True)
raise SystemExit(0 if result['passed'] else 1)
