"""Log a targeted no-restart Wi-Fi soak after initial protocol tests."""
import argparse
import json
from pathlib import Path
import time
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument('ip')
parser.add_argument('--seconds', type=float, default=180)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
result = {'target': args.ip, 'samples': [], 'errors': [], 'passed': False}
start = time.monotonic()
previous = None
next_report = 0
while time.monotonic() - start < args.seconds:
    try:
        with opener.open(f'http://{args.ip}/status', timeout=3) as response:
            state = json.loads(response.read())
        state['host_elapsed_s'] = time.monotonic() - start
        if previous and state['uptime_ms'] < previous['uptime_ms']:
            result['errors'].append({'kind': 'unexpected_restart', 'state': state})
        if previous and state['joins'] != previous['joins']:
            result['errors'].append({'kind': 'join_count_changed', 'state': state})
        if state['run_request_pin'] or state['pwm_l_pin'] or state['pwm_r_pin']:
            result['errors'].append({'kind': 'motor_gpio_not_low', 'state': state})
        result['samples'].append(state)
        previous = state
        if time.monotonic() - start >= next_report:
            print(json.dumps({key: state[key] for key in
                              ('host_elapsed_s', 'uptime_ms', 'reset', 'joins',
                               'vbus_present_n', 'ble_active', 'free_heap', 'adc_pin_mv')}), flush=True)
            next_report += 30
    except Exception as exc:
        result['errors'].append({'kind': 'http_error', 'message': repr(exc),
                                  'host_elapsed_s': time.monotonic() - start})
    time.sleep(0.5)
result['duration_seconds'] = time.monotonic() - start
result['passed'] = bool(result['samples']) and not result['errors']
args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps({'passed': result['passed'], 'samples': len(result['samples']),
                  'errors': result['errors'], 'seconds': result['duration_seconds']}), flush=True)
raise SystemExit(0 if result['passed'] else 1)
