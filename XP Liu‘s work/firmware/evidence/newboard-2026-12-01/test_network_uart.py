"""Bench-only HTTP/UDP integrity and stability tests for the matching firmware."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import statistics
import time
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument('ip')
parser.add_argument('--local-ip', default='0.0.0.0', help='Local UDP interface; default follows routing')
parser.add_argument('--expected-mac', help='Optional board Wi-Fi MAC identity check')
parser.add_argument('--soak', type=float, default=90)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
base = f'http://{args.ip}'
result = {'target': args.ip, 'errors': [], 'http_echo_count': 0,
          'udp_sent': 0, 'udp_received': 0, 'udp_mismatches': 0,
          'bulk_transfers': [], 'soak_samples': []}
udp_rtt = []
http_rtt = []


def request(path, body=None):
    req = urllib.request.Request(base + path, data=body,
                                 headers={'Content-Type': 'text/plain', 'Connection': 'close'})
    with opener.open(req, timeout=5) as response:
        return response.read()


def status():
    return json.loads(request('/status'))


try:
    initial = status()
    result['initial'] = initial
    print('INITIAL ' + json.dumps(initial), flush=True)
    assert initial['firmware'] == 'ECE445-NET-TEST-v4-UART'
    if args.expected_mac:
        assert initial['mac'].lower() == args.expected_mac.lower(), 'Unexpected board MAC'
    assert initial['run_request_pin'] == initial['pwm_l_pin'] == initial['pwm_r_pin'] == 0
    for i in range(100):
        length = [1, 64, 256, 1024, 4096][i % 5]
        payload = os.urandom((length + 1) // 2).hex().encode()[:length]
        start = time.perf_counter()
        reply = request('/echo', payload)
        http_rtt.append((time.perf_counter() - start) * 1000)
        if reply != payload:
            raise RuntimeError(f'HTTP echo mismatch at message {i}')
        result['http_echo_count'] += 1
    print('HTTP: 100/100 exact payload matches', flush=True)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind((args.local_ip, 0))
        sock.settimeout(1)
        for i in range(250):
            length = [8, 64, 256, 1024, 1400][i % 5]
            payload = i.to_bytes(4, 'big') + os.urandom(length - 4)
            start = time.perf_counter()
            sock.sendto(payload, (args.ip, 4455))
            result['udp_sent'] += 1
            try:
                reply, peer = sock.recvfrom(2048)
                if reply == payload and peer == (args.ip, 4455):
                    result['udp_received'] += 1
                    udp_rtt.append((time.perf_counter() - start) * 1000)
                else:
                    result['udp_mismatches'] += 1
            except socket.timeout:
                pass
    print(f"UDP: {result['udp_received']}/{result['udp_sent']} exact payload matches", flush=True)
    for i in range(5):
        start = time.perf_counter()
        data = request('/blob?bytes=1048576')
        elapsed = time.perf_counter() - start
        expected = bytes(range(256)) * 4096
        assert data == expected, f'Bulk transfer {i} mismatch'
        result['bulk_transfers'].append({'bytes': len(data), 'seconds': elapsed,
                                          'mbit_per_second': len(data) * 8 / elapsed / 1e6,
                                          'sha256': hashlib.sha256(data).hexdigest()})
    print('BULK: 5 x 1 MiB verified byte-for-byte', flush=True)
    previous = status()
    soak_start = time.monotonic()
    while time.monotonic() - soak_start < args.soak:
        state = status()
        assert state['uptime_ms'] >= previous['uptime_ms'], 'Unexpected restart'
        assert state['joins'] == previous['joins'], 'Unexpected network reconnection'
        assert state['run_request_pin'] == state['pwm_l_pin'] == state['pwm_r_pin'] == 0
        result['soak_samples'].append(state)
        body = os.urandom(512).hex().encode()
        assert request('/echo', body) == body
        previous = state
        time.sleep(1)
    result['final'] = status()
    result['soak_seconds'] = time.monotonic() - soak_start
    result['http_rtt_ms_median'] = statistics.median(http_rtt)
    result['udp_rtt_ms_median'] = statistics.median(udp_rtt) if udp_rtt else None
    result['udp_rtt_ms_max'] = max(udp_rtt) if udp_rtt else None
    result['passed'] = result['udp_received'] == result['udp_sent'] and result['udp_mismatches'] == 0
except Exception as exc:
    result['errors'].append(repr(exc))
    result['passed'] = False
finally:
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('RESULT ' + json.dumps({k: v for k, v in result.items()
                                 if k not in ('soak_samples', 'initial', 'final')}), flush=True)
raise SystemExit(0 if result['passed'] else 1)
