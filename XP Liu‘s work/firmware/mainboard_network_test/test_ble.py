"""Verify BLE echo and simultaneous Wi-Fi status on the bare mainboard."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import time
import urllib.request

from bleak import BleakClient, BleakScanner

SERVICE = '44500001-1111-2222-3333-444455556666'
ECHO = '44500002-1111-2222-3333-444455556666'
parser = argparse.ArgumentParser()
parser.add_argument('ip')
parser.add_argument('--address', help='Optional BLE address when multiple test boards advertise')
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
result = {'passed': False, 'echo_matches': 0, 'wifi_checks': 0, 'errors': []}


def wifi_status():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(f'http://{args.ip}/status', timeout=5) as response:
        return json.loads(response.read())


async def main():
    devices = await BleakScanner.discover(timeout=10, return_adv=True, service_uuids=[SERVICE])
    targets = [(device, adv) for device, adv in devices.values()
               if SERVICE in adv.service_uuids and
               (not args.address or device.address.lower() == args.address.lower())]
    if len(targets) != 1:
        raise RuntimeError(f'Expected one matching test device, found {len(targets)}')
    device, adv = targets[0]
    result['address'] = device.address
    result['name'] = adv.local_name
    result['rssi_dbm'] = adv.rssi
    print('BLE target: ' + str(result), flush=True)
    async with BleakClient(device, timeout=20) as client:
        result['initial_value'] = bytes(await client.read_gatt_char(ECHO)).decode(errors='replace')
        durations = []
        for index in range(40):
            payload = os.urandom([8, 20, 64, 128][index % 4])
            start = time.perf_counter()
            await client.write_gatt_char(ECHO, payload, response=True)
            received = bytes(await client.read_gatt_char(ECHO, use_cached=False))
            if received != payload:
                raise RuntimeError(f'BLE mismatch at message {index}')
            durations.append((time.perf_counter() - start) * 1000)
            result['echo_matches'] += 1
            if index % 4 == 0:
                state = await asyncio.to_thread(wifi_status)
                assert state['wifi_connected'] and state['ble_active']
                assert state['run_request_pin'] == state['pwm_l_pin'] == state['pwm_r_pin'] == 0
                result['wifi_checks'] += 1
        result['roundtrip_ms_mean'] = sum(durations) / len(durations)
        result['last_status'] = await asyncio.to_thread(wifi_status)
    result['passed'] = True


try:
    asyncio.run(main())
except Exception as exc:
    result['errors'].append(repr(exc))
finally:
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result), flush=True)
raise SystemExit(0 if result['passed'] else 1)
