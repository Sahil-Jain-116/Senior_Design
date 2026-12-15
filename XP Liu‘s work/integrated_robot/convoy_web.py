"""Local two-car demo station. Start with python convoy_web.py --help."""
import argparse
import ipaddress
import json
import math
import re
import secrets
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl

import cv2

from boards import check_boards, resolve_boards
from camera import Camera
from control import DriveStation, Intent
from convoy_navigation import ConvoyNavigator
from convoy_vision import LeaderEstimator
from front_tof import qualified_range, sensor_pair
from navigation import Geometry, Tuning
from transport import BoardHTTPError, LINK_ERRORS, request
from vision import Intrinsics

HERE = Path(__file__).resolve().parent


def parse_uwb(port):
    line = port.get("line") or ""
    pattern = (r"tid:(\d+),mask:([0-9a-fA-F]+),seq:(\d+),range:\(([^)]*)\),ancid:\(([^)]*)\)")
    match = re.search(pattern, line.replace(" ", ""))
    links = []
    if match:
        try:
            mask = int(match[2],16)
            for i,(distance,anchor) in enumerate(zip(match[4].split(","),match[5].split(","))):
                if mask & (1 << i) and int(anchor)>=0 and int(distance)>0:
                    links.append({"tag":int(match[1]),"anchor":int(anchor),"cm":int(distance)})
        except ValueError:
            links.clear()
    return {"line":line, "age_ms":port.get("age_ms"), "links":links}


class StatusPoll(threading.Thread):
    def __init__(self,host):
        super().__init__(daemon=True)
        self.host = host
        self.sample = (0, {})
        self.closed = threading.Event()

    def run(self):
        while not self.closed.is_set():
            then = time.monotonic()
            try:
                data = json.loads(request(self.host,"/status"))
                self.sample = (then,data if isinstance(data,dict) else {})
            except LINK_ERRORS:
                self.sample = (0,{})
            self.closed.wait(.35)

    def moving(self, now):
        stamp, data = self.sample
        pwm = data.get("pwm")
        if now-stamp > .9 or not isinstance(pwm,list) or len(pwm)!=2:
            return None
        return any(pwm)

    def snapshot(self,now):
        return telemetry_snapshot(*self.sample, now)


def telemetry_snapshot(stamp, data, now):
    age = now-stamp
    if age>.9 or not data:
        return {}
    ports = [parse_uwb(p) for p in data.get("uwb",[]) if isinstance(p,dict)]
    for port in ports:
        if isinstance(port["age_ms"],int):
            port["age_ms"] += round(1000*age)
    ranges = [qualified_range(record,age)[1] for record in sensor_pair(data.get("tof"))]
    return {"encoders":data.get("encoders"),"pwm":data.get("pwm"),"battery_mv":data.get("battery_mv"),
            "drivers":data.get("driver_ok"),"last_stop":data.get("last_stop"),"tof":ranges,
            "tof_samples":sensor_pair(data.get("tof")), "uwb":ports}


def follower_snapshot(board, now):
    report = board.report
    data = telemetry_snapshot(report.sampled, report.data, now)
    if data:
        stamp, full = board.full_sample
        if full.get("boot_id") == report.data.get("boot_id"):
            data["uwb"] = telemetry_snapshot(stamp, full, now).get("uwb", [])
    return data


def sensor_evidence(board, pose, frame_age, now, calibrated, snapshot):
    nav, report = board.nav, board.report
    age = now-report.sampled
    records = report.data.get("tof")
    results = [qualified_range(s,age) for s in sensor_pair(records)]
    quality = ["Strong return" if mm is not None else
               "Low signal/background ratio" if reason=="high ambient" else reason for mm,reason in results]
    counts = snapshot.get("encoders") or []
    uwb = snapshot.get("uwb") or []
    evidence = dict(configured_tags=sorted(int(k) for k in nav.layout["mounts"]),
        baseline_mm=(nav.layout.get("rear_camera_reference") or {}).get("bumper_gap_mm"),
        camera="Unavailable", tof=quality, agreement="Awaiting a fresh rear view and both ranges",
        encoders="Relative distance · one measured run" if 0<=age<.3 and len(counts)==2 and all(type(v) is int for v in counts) else "Unavailable",
        uwb="Uncalibrated link range" if any(p.get("links") and p.get("age_ms") is not None and 0<=p["age_ms"]<500 for p in uwb) else "No fresh range")
    if pose is None or frame_age is None or not 0<=frame_age<350:
        return evidence
    sign = nav.geometry.camera_bearing_sign
    yaw = math.radians(sign*pose.yaw_deg)
    c,s = math.cos(yaw),math.sin(yaw)
    rear_x = nav.geometry.camera_forward_m+pose.depth_m
    rear_y = nav.geometry.camera_right_m+sign*float(pose.tvec[0,0])
    raw_gap = (rear_x-nav.front_offset)*c+rear_y*s-nav.layout["rear_tag_to_rear_bumper_mm"]/1000
    offset = getattr(pose,"reference_forward_m",0.)
    gap = raw_gap+offset*c
    lateral = (rear_x+offset)*s-rear_y*c
    multi = len(pose.tag_ids)>=2
    evidence.update(raw_camera_gap_mm=round(raw_gap*1000,1),camera_gap_mm=round(gap*1000,1),
        camera=("Multi-tag" if multi else "Single-tag") + (" · measured intrinsics" if calibrated else
        " · local ruler reference" if offset>.001 else " · approximate intrinsics"),
        fit_error_px=round(pose.reprojection_px,2),yaw_reliable=pose.yaw_reliable)
    if "camera_height_mm" in nav.layout and "rear_tag_center_height_mm" in nav.layout:
        expected_up = nav.layout["rear_tag_center_height_mm"]-nav.layout["camera_height_mm"]
        evidence["height_residual_mm"]=round(-1000*float(pose.tvec[1,0])-expected_up,1)
    if abs(nav.instant_speed)>.015 or abs(nav.yaw_rate)>.05 or any(report.data.get("pwm",[])):
        evidence["agreement"]="Moving · see capture-time compensated route"
        return evidence
    readings,checked,matched=nav.rear_ranges(gap,yaw,lateral,bool(nav.rear_ids.intersection(pose.tag_ids)),records,age)
    if matched:
        angle = math.atan2(readings[0]-readings[1],nav.layout["tof_spacing_mm"])
        if abs(sign*angle-yaw)>math.radians(12):
            evidence["agreement"]="Rear-surface headings disagree"
            return evidence
        tof_gap = (sum(readings)/2-nav.layout["tof_behind_bumper_mm"])*math.cos(angle)-nav.layout["rear_tof_surface_inset_mm"]
        evidence.update(tof_gap_mm=round(tof_gap,1),difference_mm=round(1000*gap-tof_gap,1),
            agreement="Rear pose and two ranges agree within gate")
        if checked:
            evidence["tof"]=["Moderate · corroborated" if v is None else "Strong return" for v,_ in results]
    elif all(v is not None for v,_ in results):
        evidence["agreement"]="Rear-surface geometry unconfirmed"
    return evidence


class Session:
    def __init__(self,board):
        self.board=board
        self.lock=threading.Lock()
        self.token=None
        self.epoch=0
        self.last=0.

    def action(self,action,token,now):
        with self.lock:
            expired = now-self.last > .25
            if action=="stop":
                self.token=None
                self.epoch+=1
                self.board.intent=Intent(self.epoch,"Stopped",now,resume_seq=self.epoch)
            elif action=="start":
                if self.token and not expired:
                    raise ValueError("Another active control session")
                self.epoch+=1
                self.token=secrets.token_hex(16)
                self.last=now
                self.board.intent=Intent(self.epoch,"Auto",now,resume_seq=self.epoch)
            elif action=="keep" and self.token and token==self.token and not expired:
                self.last=now
                self.board.intent=Intent(self.epoch,"Auto",now,resume_seq=self.epoch)
            else:
                raise ValueError("Session expired; start again")
            return self.token


def leader_controls(api2):
    header = (HERE/"esp32bot"/"controls.h" if api2 else
              HERE.parent/"firmware"/"mainboard_wifi_drive"/"controls.h")
    source = header.read_text(encoding="utf-8").split('R"CAR(',1)[1].split(')CAR"',1)[0]
    source = source.replace('fetch(path,', 'fetch("/leader"+path,')
    for quote in ('"', "'"):
        source = source.replace(quote+'/status'+quote,quote+'/leader/status'+quote)
    return source.encode()


def handler(camera,board,polls,session,leader):
    class Handler(BaseHTTPRequestHandler):
        def reply(self,kind,body,status=200):
            self.send_response(status)
            self.send_header("Content-Type",kind)
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            now=time.monotonic()
            pic=camera.picture
            live = pic is not None and now-pic.received<.65
            if self.path=="/":
                self.reply("text/html; charset=utf-8",(HERE/"convoy.html").read_bytes())
            elif self.path in ("/leader/v2","/leader/legacy"):
                self.reply("text/html; charset=utf-8",leader_controls(self.path.endswith("v2")))
            elif self.path=="/leader/status":
                stamp, data = polls[0].sample if leader else (0,{})
                if now-stamp>.9 or not data:
                    self.reply("text/plain",b"Leader offline",503)
                else:
                    self.reply("application/json",json.dumps(data).encode())
            elif self.path.partition("?")[0]=="/frame.jpg" and live:
                ok,jpg=cv2.imencode(".jpg",cv2.cvtColor(pic.preview,cv2.COLOR_RGB2BGR))
                self.reply("image/jpeg",jpg.tobytes()) if ok else self.send_error(503)
            elif self.path=="/data":
                report=board.report
                pose=pic.pose if live else None
                active = board.intent.mode=="Auto" and now-board.intent.sampled<.25
                info={"follower":board.host,"leader":leader,"leader_ui":"v2" if leader and polls[0].sample[1].get("api")==2 else "legacy","a":polls[0].snapshot(now) if leader else {},"b":follower_snapshot(board,now),
                    "camera":live,"camera_error":camera.error,"calibrated":camera.estimator.intrinsics.calibrated,
                    "decoded_ids":list(pic.decoded_ids) if live else [],
                    "tags":list(pose.tag_ids) if pose else [],
                    "rear_m": [round(pose.depth_m,3),round(float(pose.tvec[0,0]),3),
                               round(pose.yaw_deg,1)] if pose else None,"fps":round(pic.fps,1) if live else None,
                    "frame_age_ms":round(1000*(now-pic.observation.captured_at)) if live and pic.observation else None,
                    "state":report.message,"active":active,"odom":report.pose if now-report.sampled<.75 else None,
                    "route":board.nav.diagnostics if active and now-report.sampled<.75 else {}}
                info["evidence"]=sensor_evidence(board,pose,info["frame_age_ms"],now,info["calibrated"],info["b"])
                self.reply("application/json",json.dumps(info,allow_nan=False).encode())
            else:
                self.send_error(404)

        def do_POST(self):
            # Only the local dashboard can issue commands, including on browsers
            # with other tabs open. Sessions require a continued page heartbeat.
            host=f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host")!=host or self.headers.get("Origin")!="http://"+host:
                self.send_error(403)
                return
            if self.path in ("/leader/arm","/leader/drive","/leader/stop"):
                if not leader:
                    self.send_error(503,"Leader not connected")
                    return
                if self.headers.get("X-Car-Control")!="1":
                    self.send_error(403)
                    return
                try:
                    length=int(self.headers.get("Content-Length","0"))
                    if not 0 <= length <= 512:
                        raise ValueError("Invalid command size")
                    fields=dict(parse_qsl(self.rfile.read(length).decode("ascii"),max_num_fields=5))
                    body=request(leader,self.path.removeprefix("/leader"),fields=fields)
                    self.reply("text/plain",body.encode())
                except BoardHTTPError as err:
                    self.reply("text/plain",str(err).encode(),err.status)
                except LINK_ERRORS as err:
                    self.reply("text/plain",str(err).encode(),503)
                return
            if self.headers.get("X-Convoy")!="1":
                self.send_error(403)
                return
            try:
                token=session.action(self.path[1:],self.headers.get("X-Session",""),time.monotonic())
                self.reply("application/json",json.dumps({"session":token}).encode())
            except ValueError as err:
                self.reply("text/plain",str(err).encode(),409)

        def log_message(self,*args):
            pass
    return Handler


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for role in ("leader","bot","camera"):
        parser.add_argument("--"+role,type=ipaddress.IPv4Address,required=(role!="leader"))
    parser.add_argument("--port",type=int,default=8770)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--open",action="store_true",help="open the local dashboard on startup")
    parser.add_argument("--calibration",type=Path)
    parser.add_argument("--layout",type=Path,default=HERE/"convoy_geometry.json")
    parser.add_argument("--gap-mm",type=float)
    parser.add_argument("--camera-bearing-sign",type=int,choices=(-1,1),default=1)
    parser.add_argument("--track-mm",type=float,default=140)
    parser.add_argument("--wheel-mm",type=float)
    parser.add_argument("--counts-per-rev",type=float,default=3840)
    orient=parser.add_mutually_exclusive_group()
    orient.add_argument("--native-video",action="store_true")
    orient.add_argument("--rotate180",action="store_true",help="upright B camera (default)")
    orient.add_argument("--flip-vertical",action="store_true",help="legacy reflected preview")
    args=parser.parse_args()
    if len({args.leader,args.bot,args.camera})!=3:
        parser.error("Use separate IP addresses for A, B and B's camera")
    layout=json.loads(args.layout.read_text())
    if args.gap_mm is not None:
        layout["target_gap_mm"]=args.gap_mm
    if not 65<=layout["target_gap_mm"]<=1000 or any(not math.isfinite(layout[k]) or layout[k]<=0
            for k in ("length_mm","width_mm","tof_spacing_mm","tag_edge_mm")):
        parser.error("Check the physical dimensions and gap (65–1000 mm)")
    pair=resolve_boards(str(args.bot),str(args.camera))
    if args.check:
        if not check_boards(pair):
            return 1
        if args.leader is None:
            return 0
        data=json.loads(request(str(args.leader),"/status"))
        print("Leader motor telemetry:",data.get("motion"),data.get("encoders"))
        return 0 if "encoders" in data else 1
    intrinsics=Intrinsics.load(args.calibration)
    camera=Camera(pair.camera,81,LeaderEstimator(intrinsics,layout),rotate=not (args.native_video or args.flip_vertical),
                  flip_vertical=args.flip_vertical)
    wheel_mm = args.wheel_mm if args.wheel_mm is not None else layout.get("effective_wheel_diameter_mm", 65)
    geom=Geometry(wheel_mm/1000,args.track_mm/1000,args.counts_per_rev,
        layout["camera_forward_of_axle_mm"]/1000,args.camera_bearing_sign*layout["camera_right_of_axle_mm"]/1000,
        args.camera_bearing_sign)
    tuning=Tuning()
    nav=ConvoyNavigator(geom,tuning,layout)
    board=DriveStation(pair.bot,camera,geom,tuning,route=nav)
    polls=[StatusPoll(str(args.leader)) if args.leader else None]
    if args.leader:
        nav.leader_moving = polls[0].moving
    session=Session(board)
    with ThreadingHTTPServer(("127.0.0.1",args.port),handler(camera,board,polls,session,str(args.leader) if args.leader else None)) as server:
        for worker in (camera,board,*polls):
            if worker is not None:
                worker.start()
        print(f"Open http://127.0.0.1:{server.server_port}  |  B starts stopped.",flush=True)
        if args.open:
            webbrowser.open(f"http://127.0.0.1:{server.server_port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            session.action("stop",None,time.monotonic())
            board.closed.set()
            camera.close()
            for poll in polls:
                if poll is not None:
                    poll.closed.set()
            board.join(2)
    return 0


if __name__=="__main__":
    raise SystemExit(main())

