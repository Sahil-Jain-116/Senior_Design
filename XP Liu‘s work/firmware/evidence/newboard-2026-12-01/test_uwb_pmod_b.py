import json
import time
from datetime import datetime, timezone
from pathlib import Path
import serial

out = Path('uwb-pmod-b-results.json')
log = Path('uwb-pmod-b-transcript.jsonl').open('x', encoding='utf-8')
result = {'utc': datetime.now(timezone.utc).isoformat(), 'port': 'COM3',
          'baud': 115200, 'fpga_tx': 'PMODB H18', 'fpga_rx': 'PMODB G18',
          'pass': False, 'radio_ranging_tested': False}
queries = {'AT?': 'OK', 'AT+GETVER?': 'AT+GETVER=',
           'AT+GETCFG?': 'AT+GETCFG=', 'AT+GETPAN?': 'AT+GETPAN=',
           'AT+GETRPT?': 'AT+GETRPT='}
port = serial.Serial(port=None, baudrate=115200, timeout=.1, write_timeout=2)
port.dtr = False
port.rts = False
port.port = 'COM3'

def record(direction, text):
    log.write(json.dumps({'time': time.monotonic(), 'direction': direction,
                          'text': text}) + '\n')
    log.flush()

def query(command, prefix, seconds=2):
    port.reset_input_buffer()
    record('TX', command)
    start = time.monotonic()
    port.write(command.encode('ascii') + b'\r\n')
    port.flush()
    while time.monotonic() - start < seconds:
        data = port.readline()
        if data:
            line = data.decode('ascii', errors='backslashreplace').strip()
            record('RX', line)
            if (prefix == 'OK' and line == 'OK') or (prefix != 'OK' and line.startswith(prefix)):
                return {'reply': line, 'latency_ms': round((time.monotonic()-start)*1000, 2)}
    raise TimeoutError(command)

try:
    with port:
        result['before'] = {cmd: query(cmd, prefix) for cmd, prefix in queries.items()}
        print('INITIAL ' + json.dumps(result['before']), flush=True)
        checks = []
        start = time.monotonic()
        for i in range(100):
            checks.append(query('AT?', 'OK'))
            time.sleep(.2)
        result['continuous_queries'] = {'passed': len(checks), 'total': 100,
            'seconds': round(time.monotonic()-start, 3),
            'maximum_response_ms': max(r['latency_ms'] for r in checks)}
        print('CONTINUOUS ' + json.dumps(result['continuous_queries']), flush=True)
        result['restart_command'] = query('AT+RESTART', 'OK')
        time.sleep(3)
        result['after_restart'] = {cmd: query(cmd, prefix) for cmd, prefix in queries.items()}
        result['configuration_unchanged'] = all(result['before'][cmd]['reply'] ==
            result['after_restart'][cmd]['reply'] for cmd in queries)
        assert result['configuration_unchanged']
        result['pass'] = True
except Exception as exc:
    result['error'] = repr(exc)
    raise
finally:
    log.close()
    out.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('RESULT ' + json.dumps(result), flush=True)
