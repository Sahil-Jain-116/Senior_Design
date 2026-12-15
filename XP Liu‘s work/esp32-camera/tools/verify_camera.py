import io
import argparse
import json
import time
import urllib.request
from pathlib import Path
from PIL import Image

parser = argparse.ArgumentParser(description='Validate one snapshot and 30 fully decoded MJPEG frames.')
parser.add_argument('--ip', required=True)
parser.add_argument('--output', type=Path, default=Path('output/verification'))
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
ip = args.ip
http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
with http.open(f'http://{ip}/status', timeout=8) as response:
    status = json.load(response)
with http.open(f'http://{ip}/capture', timeout=8) as response:
    jpeg = response.read()
with Image.open(io.BytesIO(jpeg)) as im:
    im.load()
    resolution = list(im.size)
(args.output / 'capture.jpg').write_bytes(jpeg)
times = []
with http.open(f'http://{ip}:81/stream', timeout=8) as response:
    while len(times) < 30:
        line = response.readline()
        if not line:
            raise EOFError('Stream ended unexpectedly')
        if not line.startswith(b'--'):
            continue
        headers = {}
        while True:
            line = response.readline()
            if line in (b'\r\n', b'\n'):
                break
            if not line:
                raise EOFError('Stream headers ended unexpectedly')
            key, val = line.decode('ascii').split(':', 1)
            headers[key.lower()] = val.strip()
        size = int(headers['content-length'])
        chunks = []
        while size:
            chunk = response.read(size)
            if not chunk:
                raise EOFError('Incomplete JPEG')
            chunks.append(chunk)
            size -= len(chunk)
        with Image.open(io.BytesIO(b''.join(chunks))) as im:
            im.load()
            if list(im.size) != resolution:
                raise ValueError('Stream resolution changed during validation')
        times.append(time.monotonic())
result = {'ip':ip,'capture_resolution':resolution,
          'capture_bytes':len(jpeg),'valid_stream_frames':len(times),
          'stream_check_elapsed_s':times[-1]-times[0],'status':status}
(args.output / 'verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
