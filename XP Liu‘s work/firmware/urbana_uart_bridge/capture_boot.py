"""Capture UART bytes without sending data or asserting modem control lines."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import time

import serial

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--port", required=True)
parser.add_argument("--seconds", type=float, default=60)
parser.add_argument("--output", type=Path, required=True)
parser.add_argument("--quiet", action="store_true", help="Save bytes without echoing them to the console")
args = parser.parse_args()
args.output.parent.mkdir(parents=True, exist_ok=True)
port = serial.Serial(port=None, baudrate=115200, timeout=0.2,
                     rtscts=False, dsrdtr=False, xonxoff=False)
port.dtr = False
port.rts = False
port.port = args.port
with port, args.output.open("xb") as log:
    print(f"CAPTURE_READY port={args.port} baud=115200 "
          f"utc={datetime.now(timezone.utc).isoformat()}", flush=True)
    deadline = time.monotonic() + args.seconds
    count = 0
    while time.monotonic() < deadline:
        data = port.read(port.in_waiting or 1)
        if data:
            log.write(data)
            log.flush()
            count += len(data)
            if not args.quiet:
                print(data.decode("utf-8", errors="backslashreplace"), end="", flush=True)
    print(f"\nCAPTURE_COMPLETE bytes={count} file={args.output}", flush=True)
