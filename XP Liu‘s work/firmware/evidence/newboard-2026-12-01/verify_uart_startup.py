import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
import serial

parser = argparse.ArgumentParser()
parser.add_argument('--port', default='COM3')
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
expected_mac = '70:04:1D:AF:76:C0'
expected_md5 = hashlib.md5(Path('firmware-build/mainboard_uart_test.ino.bin').read_bytes()).hexdigest()
result = {'utc': datetime.now(timezone.utc).isoformat(), 'port': args.port,
          'expected_mac': expected_mac, 'expected_md5': expected_md5, 'pass': False}
raw = args.output.with_suffix('.bin').open('xb')
port = serial.Serial(port=None, baudrate=115200, timeout=.2, write_timeout=2)
port.dtr = False
port.rts = False
port.port = args.port

def line():
    data = port.readline()
    if data:
        raw.write(data)
        raw.flush()
        text = data.decode('utf-8', errors='backslashreplace').strip()
        if text:
            print(text, flush=True)
        return text
    return ''

def wait_for(predicate, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        text = line()
        if predicate(text):
            return text
    raise TimeoutError('Expected serial response not received')

def status():
    port.write(b'i')
    port.flush()
    text = wait_for(lambda s: s.startswith('{') and '"firmware"' in s, 10)
    value = json.loads(text)
    assert value['mac'].upper() == expected_mac, value
    assert value['firmware'] == 'ECE445-NET-TEST-v4-UART', value
    assert value['sketch_md5'].lower() == expected_md5, value
    assert value['flash_bytes'] == 16 * 1024 * 1024, value
    assert all(value[k] for k in ('ram_ok', 'nvs_ok', 'heap_ok')), value
    assert all(value[k] == 0 for k in ('run_request_pin', 'pwm_l_pin', 'pwm_r_pin')), value
    assert value['bssid_locked'] is False, value
    return value

try:
    with port:
        print('READY_FOR_MAINBOARD_RESET: capturing UART0 at 115200', flush=True)
        wait_for(lambda s: 'ECE445-NET-TEST-v4-UART: motor' in s, 180)
        for _ in range(5):
            wait_for(lambda s: s.startswith('HB '), 5)
        result['initial_status'] = status()
        port.write(b'r')
        port.flush()
        wait_for(lambda s: 'RESET_REQUESTED' in s, 5)
        wait_for(lambda s: 'ECE445-NET-TEST-v4-UART: motor' in s, 15)
        wait_for(lambda s: s.startswith('HB '), 5)
        result['after_software_reset'] = status()
        assert result['after_software_reset']['reset'] == 'SOFTWARE'
        assert result['after_software_reset']['uptime_ms'] < result['initial_status']['uptime_ms']
        start = time.monotonic()
        previous_uptime = result['after_software_reset']['uptime_ms']
        count = 0
        while time.monotonic() - start < 30:
            text = line()
            assert 'ESP-ROM:' not in text and 'ECE445-NET-TEST-v4-UART:' not in text, text
            if text.startswith('HB '):
                uptime = int(re.search(r'uptime_ms=(\d+)', text)[1])
                assert uptime >= previous_uptime, text
                previous_uptime = uptime
                count += 1
        assert count >= 25, count
        result['stability_seconds'] = round(time.monotonic() - start, 3)
        result['stability_heartbeats'] = count
        result['final_status'] = status()
        result['pass'] = True
except Exception as exc:
    result['error'] = repr(exc)
    raise
finally:
    raw.close()
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('UART_TEST_RESULT: ' + json.dumps(result), flush=True)
