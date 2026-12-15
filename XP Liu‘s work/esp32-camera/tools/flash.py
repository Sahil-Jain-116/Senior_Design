"""Back up and flash one 4 MB ESP32-CAM through an already programmed UART bridge."""
import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

import esptool


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', required=True, help='Urbana UART COM port, not the Arduino power board')
    parser.add_argument('--output', type=Path, required=True, help='New backup/record directory for this operation')
    parser.add_argument('--exclude-mac', help='Refuse to flash the previous camera again')
    parser.add_argument('--firmware-dir', type=Path, default=Path(__file__).resolve().parents[1] / 'prebuilt')
    args = parser.parse_args()
    files = [(0x1000, 'CameraWebServer.ino.bootloader.bin'),
             (0x8000, 'CameraWebServer.ino.partitions.bin'),
             (0xe000, 'boot_app0.bin'), (0x10000, 'CameraWebServer.ino.bin')]
    # Check all inputs before connecting. A custom build must have an updated manifest.
    manifest = json.loads((args.firmware_dir / 'manifest.json').read_text())
    for _, name in files:
        digest = hashlib.sha256((args.firmware_dir / name).read_bytes()).hexdigest()
        if manifest['sha256'][name] != digest:
            raise ValueError(f'Firmware hash mismatch: {name}')
    if args.output.exists() and any(args.output.iterdir()):
        parser.error('Output directory must be new or empty; original backups are never reused')
    args.output.mkdir(parents=True, exist_ok=True)
    esp = esptool.connect_esp(port=args.port, chip='esp32', initial_baud=115200,
                              before='no-reset', connect_attempts=3)
    try:
        mac = ':'.join(f'{b:02x}' for b in esp.read_mac())
        print(f'TARGET_MAC: {mac}', flush=True)
        if args.exclude_mac and mac.lower() == args.exclude_mac.lower():
            raise RuntimeError('This is the previous camera; swap to the next camera first')
        esp = esp.run_stub()
        esp.change_baud(460800)
        esptool.attach_flash(esp)
        size = esptool.detect_flash_size(esp)
        if size != '4MB':
            raise RuntimeError(f'Expected 4MB flash, got {size}; no flash writes performed')
        backup = args.output / f'original-{mac.replace(":", "")}.bin'
        esptool.read_flash(esp, 0, 4 * 1024 * 1024, output=str(backup), no_progress=True)
        if backup.stat().st_size != 4 * 1024 * 1024:
            raise RuntimeError('Incomplete backup; no flash writes performed')
        record = {'date': datetime.now().astimezone().isoformat(), 'mac': mac, 'flash_size': size,
                  'backup': backup.name, 'backup_sha256': hashlib.sha256(backup.read_bytes()).hexdigest(),
                  'firmware_sha256': manifest['sha256'], 'flash_verified': False}
        record_path = args.output / 'record.json'
        record_path.write_text(json.dumps(record, indent=2))
        esptool.write_flash(esp, [(address, str(args.firmware_dir / name)) for address, name in files],
                            flash_mode='dio', flash_freq='40m', flash_size='4MB')
        record['flash_verified'] = True
        record_path.write_text(json.dumps(record, indent=2))
        print('FLASH_COMPLETE: power off, remove IO0-to-GND jumper, then power on', flush=True)
    finally:
        esp._port.close()


if __name__ == '__main__':
    main()
