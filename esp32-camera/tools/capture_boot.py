from pathlib import Path
import time
import sys
import serial
import argparse

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
parser = argparse.ArgumentParser()
parser.add_argument('--port', required=True)
parser.add_argument('--output', type=Path, default=Path('output/boot'))
parser.add_argument('--timeout', type=float, default=120)
args = parser.parse_args()
if args.timeout <= 0:
    parser.error('Timeout must be positive')
args.output.parent.mkdir(parents=True, exist_ok=True)
deadline = time.monotonic() + args.timeout
got_image = False
ready_time = None
with serial.Serial(args.port, 115200, timeout=0.25) as port, Path(str(args.output) + '.log').open('w', encoding='utf-8') as log:
    print('LISTENING: waiting for camera power cycle', flush=True)
    while time.monotonic() < deadline:
        line = port.readline()
        if not line:
            if ready_time is not None and time.monotonic() > ready_time + 3:
                break
            continue
        text = line.decode('utf-8', errors='replace').rstrip()
        print(text, flush=True)
        log.write(text + '\n')
        log.flush()
        if line.startswith(b'UART_JPEG_BEGIN '):
            size = int(line.split()[1])
            if not 0 < size < 1000000:
                raise ValueError(f'Invalid JPEG length {size}')
            data = bytearray()
            image_deadline = time.monotonic() + max(10, size / 8000)
            while len(data) < size and time.monotonic() < image_deadline:
                data.extend(port.read(size - len(data)))
            if len(data) != size or not data.startswith(b'\xff\xd8') or not data.endswith(b'\xff\xd9'):
                raise ValueError(f'Incomplete/invalid JPEG: {len(data)}/{size} bytes')
            Path(str(args.output) + '.jpg').write_bytes(data)
            got_image = True
            print(f'JPEG_SAVED: {size} bytes', flush=True)
            log.write(f'JPEG_SAVED: {size} bytes\n')
        if 'Camera Ready!' in text:
            ready_time = time.monotonic()
    print(f'CAPTURE_COMPLETE image={got_image} server_ready={ready_time is not None}', flush=True)

if ready_time is None:
    raise SystemExit('No camera-ready message received before timeout')
