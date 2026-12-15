"""Check station reconnect and software restart without enabling motor outputs."""
import argparse
import json
from pathlib import Path
import re
import time
import urllib.request

import serial

parser = argparse.ArgumentParser()
parser.add_argument('ip')
parser.add_argument('--port', default='COM8')
parser.add_argument('--require-same-ap', action='store_true', help='Fail if an unlocked board changes AP')
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
result = {'passed': False, 'events': [], 'errors': []}
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def status(ip=None):
    with opener.open(f'http://{ip or args.ip}/status', timeout=5) as response:
        return json.loads(response.read())


def reported_ip(lines, fallback):
    matches = [re.search(r'WIFI_CONNECTED ip=([0-9.]+)', item['line']) for item in lines]
    addresses = [match.group(1) for match in matches if match]
    return addresses[-1] if addresses else fallback


def command_capture(command, seconds):
    lines = []
    start = time.monotonic()
    port = serial.Serial(port=None, baudrate=115200, timeout=0.2, write_timeout=1)
    port.dtr = True
    port.rts = False
    port.port = args.port
    port.open()
    with port:
        port.write((command + '\n').encode())
        while time.monotonic() - start < seconds:
            line = port.readline().decode(errors='replace').strip()
            if line:
                entry = {'seconds': time.monotonic() - start, 'line': line}
                lines.append(entry)
                if 'HB ' not in line:
                    print(json.dumps(entry), flush=True)
    return lines


try:
    before = status()
    reconnect_log = command_capture('w', 12)
    after = status(reported_ip(reconnect_log, args.ip))
    assert after['joins'] > before['joins'] and after['uptime_ms'] > before['uptime_ms']
    assert after['mac'] == before['mac'] and after['wifi_connected']
    if args.require_same_ap:
        assert after['bssid'] == before['bssid']
    result['events'].append({'test': 'reconnect', 'before': before, 'after': after,
                              'serial': reconnect_log, 'passed': True})
    print('Wi-Fi reconnect passed', flush=True)
    reboot_log = command_capture('r', 15)
    rebooted = status(reported_ip(reboot_log, after['ip']))
    assert rebooted['reset'] == 'SOFTWARE'
    assert rebooted['uptime_ms'] < after['uptime_ms']
    assert rebooted['mac'] == before['mac'] and rebooted['wifi_connected']
    if args.require_same_ap:
        assert rebooted['bssid'] == before['bssid']
    assert rebooted['run_request_pin'] == rebooted['pwm_l_pin'] == rebooted['pwm_r_pin'] == 0
    result['events'].append({'test': 'software_restart', 'before': after, 'after': rebooted,
                              'serial': reboot_log, 'passed': True})
    result['passed'] = True
except Exception as exc:
    result['errors'].append(repr(exc))
finally:
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('Lifecycle passed: ' + str(result['passed']) + '; errors=' + str(result['errors']), flush=True)
raise SystemExit(0 if result['passed'] else 1)
