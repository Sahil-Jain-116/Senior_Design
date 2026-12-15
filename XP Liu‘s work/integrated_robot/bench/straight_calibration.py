"""One short forward run, with a ruler measurement taken by the operator."""
from datetime import datetime
from pathlib import Path
import json
import re
import time

from boards import motor_feedback
from transport import request, LINK_ERRORS
from motor_output import MotorOutput

import argparse
from ipaddress import IPv4Address
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--bot",type=IPv4Address,required=True)
parser.add_argument("--output",type=Path,default=Path("runs"))
args=parser.parse_args()
host=str(args.bot)
args.output.mkdir(parents=True,exist_ok=True)
def status():
    return motor_feedback(request(host, "/status", timeout=.8))

start = status()
baseline = start["encoders"]
if (start["armed"] or start["pwm"] != [0,0] or not start["driver_ok"]
        or start["battery_mv"] < 6500 or any(type(v) is not int for v in baseline)):
    raise SystemExit("Not ready at baseline")
def blocked(s):
    return any(isinstance(r.get("mm"), int) and r["mm"] <= 180 and r.get("age_ms",1000)<250
               for r in s.get("tof", []))
if blocked(start):
    raise SystemExit("Close front return at start")
out = args.output / ("straight-"+datetime.now().strftime("%Y%m%d-%H%M%S")+".json")
log = dict(before=start, samples=[])
out.write_text(json.dumps(log))
limiter = MotorOutput()
token = request(host, "/arm", fields={"boot_id":start["boot_id"], "safety_seq":start["safety_seq"]})
if not re.fullmatch("[0-9a-fA-F]{8}", token):
    raise SystemExit("Invalid arming response")
try:
    since = time.monotonic()
    left = right = 0
    while time.monotonic()-since < 4:
        trim = min(4, max(-4, round((left-right)*.025)))
        cmd = limiter.next((34-trim, 34+trim), time.monotonic())
        s = motor_feedback(request(host, "/drive", fields=dict(token=token,left=cmd[0],right=cmd[1],feedback=1),timeout=.25))
        limiter.acknowledge(time.monotonic())
        left, right = s["encoders"][0]-baseline[0], baseline[1]-s["encoders"][1]
        log["samples"].append([s["uptime_ms"],left,right,*cmd])
        if (s["boot_id"]!=start["boot_id"] or s["safety_seq"]!=start["safety_seq"] or
                s["operator_stop_seq"]!=start["operator_stop_seq"] or not s["driver_ok"]
                or not s["armed"] or blocked(s) or min(left,right)<-45 or abs(left-right)>460):
            log["reason"]="feedback guard"
            break
        if (left+right)/2 >= 3500:
            log["reason"]="target wheel counts"
            break
        time.sleep(.035)
    else:
        log["reason"]="time bound"
except LINK_ERRORS as error:
    log["reason"]=str(error)
finally:
    try:
        request(host, "/stop", fields={"token":token})
    except LINK_ERRORS:
        pass
    time.sleep(.7)
    for _ in range(8):
        try:
            s=status()
            time.sleep(.18)
            end=status()
            if (end["boot_id"]==start["boot_id"] and s["encoders"]==end["encoders"] and
                    not end["armed"] and end["pwm"] == [0,0] and not end["run"]):
                log["after"]=end
                break
        except LINK_ERRORS:
            pass
    out.write_text(json.dumps(log,indent=1))
    print(out,log.get("reason"),baseline,log.get("after",{}).get("encoders"),flush=True)
