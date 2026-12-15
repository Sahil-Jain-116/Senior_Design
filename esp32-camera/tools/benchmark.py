import argparse
import csv
import io
import json
import statistics
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from PIL import Image

parser = argparse.ArgumentParser(description='Measure delivered MJPEG throughput at all supported resolutions.')
parser.add_argument('--ip', required=True)
parser.add_argument('--output', type=Path, default=Path('output/performance'))
parser.add_argument('--seconds', type=float, default=15)
parser.add_argument('--stability-seconds', type=float, default=45)
args = parser.parse_args()
if args.seconds <= 0 or args.stability_seconds <= 0:
    parser.error('Durations must be positive')
ROOT = args.output
ROOT.mkdir(parents=True, exist_ok=True)
BASE = f'http://{args.ip}'
HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))
MODES = [(0,96,96),(1,160,120),(2,176,144),(3,240,176),(4,240,240),
         (5,320,240),(6,400,296),(7,480,320),(8,640,480),(9,800,600),
         (10,1024,768),(11,1280,720),(12,1280,1024),(13,1600,1200)]

def get(path):
    with HTTP.open(BASE + path, timeout=10) as response:
        return response.read()

def control(var, value):
    get(f'/control?var={var}&val={value}')

def read_exact(response, n):
    chunks = []
    while n:
        chunk = response.read(n)
        if not chunk:
            raise EOFError('Stream ended inside a JPEG')
        chunks.append(chunk)
        n -= len(chunk)
    return b''.join(chunks)

def frames(response):
    while True:
        line = response.readline()
        if not line:
            raise EOFError('Stream ended before a boundary')
        if not line.startswith(b'--'):
            continue
        headers = {}
        while True:
            line = response.readline()
            if line in (b'\r\n', b'\n'):
                break
            if not line:
                raise EOFError('Stream ended in headers')
            key, value = line.decode('ascii').split(':', 1)
            headers[key.lower()] = value.strip()
        data = read_exact(response, int(headers['content-length']))
        arrival = time.perf_counter()
        yield arrival, float(headers['x-timestamp']), data

def percentile(values, p):
    values = sorted(values)
    at = (len(values)-1)*p
    lo = int(at)
    hi = min(lo+1, len(values)-1)
    return values[lo] + (values[hi]-values[lo])*(at-lo)

def measure(mode, seconds, label):
    idx, width, height = mode
    control('framesize', idx)
    time.sleep(0.6)
    records = []
    errors = []
    sizes = set()
    with HTTP.open(BASE + ':81/stream', timeout=8) as response:
        start = time.perf_counter()
        measured_start = None
        for arrival, sensor, jpeg in frames(response):
            if arrival-start < 2:
                continue
            if measured_start is None:
                measured_start = arrival
            good = True
            try:
                with Image.open(io.BytesIO(jpeg)) as im:
                    im.load()
                    actual = im.size
                    sizes.add(actual)
                    if actual != (width, height):
                        raise ValueError(f'Expected {(width,height)}, received {actual}')
            except Exception as exc:
                good = False
                errors.append(str(exc))
            records.append({'arrival_s':arrival-measured_start,'sensor_s':sensor,
                            'jpeg_bytes':len(jpeg),'valid':good})
            if len(records) == 1:
                (ROOT / f'{label}.jpg').write_bytes(jpeg)
            if arrival-measured_start >= seconds:
                break
    elapsed = records[-1]['arrival_s']
    gaps = [1000*(b['arrival_s']-a['arrival_s']) for a,b in zip(records,records[1:])]
    sensor_elapsed = records[-1]['sensor_s']-records[0]['sensor_s']
    result = {'label':label,'framesize':idx,'expected_resolution':f'{width}x{height}',
              'actual_resolutions':[list(s) for s in sorted(sizes)],
              'frames':len(records),'duration_s':elapsed,'fps':(len(records)-1)/elapsed,
              'sensor_timestamp_fps':(len(records)-1)/sensor_elapsed if sensor_elapsed>0 else None,
              'mean_jpeg_bytes':statistics.mean(r['jpeg_bytes'] for r in records),
              'payload_mbps':sum(r['jpeg_bytes'] for r in records[1:])*8/elapsed/1e6,
              'gap_median_ms':statistics.median(gaps),'gap_p95_ms':percentile(gaps,.95),
              'gap_max_ms':max(gaps),'gaps_over_500ms':sum(g>500 for g in gaps),
              'invalid_frames':len(errors),'errors':errors[:5]}
    with (ROOT / f'{label}-frames.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    print(json.dumps(result), flush=True)
    return result

original = json.loads(get('/status'))
report = {'date':datetime.now().astimezone().isoformat(), 'original_status':original,
          'conditions':'User-supplied local camera IP, one MJPEG client, JPEG quality 10, existing lighting, 2 s warmup per mode; fully decoded every JPEG. Arrival FPS is throughput, not end-to-end latency.',
          'results':[]}
(ROOT / 'original-status.json').write_text(json.dumps(original,indent=2))
try:
    control('quality', 10)
    for mode in MODES:
        label = f'{mode[1]}x{mode[2]}'
        try:
            result = measure(mode, args.seconds, label)
        except Exception as exc:
            result = {'label':label,'error':repr(exc)}
            print(json.dumps(result),flush=True)
        report['results'].append(result)
        (ROOT / 'results.json').write_text(json.dumps(report,indent=2))
    report['results'].append(measure(MODES[5],args.stability_seconds,'320x240-stability'))
finally:
    control('framesize', original['framesize'])
    control('quality', original['quality'])
    report['restored_status'] = json.loads(get('/status'))
    (ROOT / 'results.json').write_text(json.dumps(report,indent=2))
    print('SETTINGS_RESTORED',flush=True)
