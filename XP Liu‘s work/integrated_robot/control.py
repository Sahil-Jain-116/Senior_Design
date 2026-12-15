"""One board request at a time. Each drive packet uses current input and feedback."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import re
import threading
import time

from motor_output import MotorOutput
from front_tof import BACKUP_PERCENT, FrontClearance
from navigation import FRAME_MAX_AGE, Navigator, ODOM_MAX_AGE
from boards import CAMERA_KINDS, motor_feedback, probe_status
from transport import BoardHTTPError, LINK_ERRORS, request


AUTO_STOP_STATES = {"WAIT_VIDEO", "WAIT_ENCODERS", "SCAN_STALLED", "RECOVERY_HALTED"}


@dataclass(frozen=True)
class Intent:
    epoch: int
    mode: str
    sampled: float
    x: int = 0
    y: int = 0
    resume_seq: int = 0


@dataclass(frozen=True)
class Report:
    message: str
    data: dict
    sampled: float
    wheels: tuple
    nav_state: str
    pose: tuple
    target: tuple | None
    step: int


class DriveStation(threading.Thread):
    def __init__(self, host, camera, geometry, tuning, *, route=None):
        super().__init__(name="mainboard-control", daemon=True)
        self.host = host
        self.camera = camera
        self.route = route
        self.nav = route if route is not None else Navigator(geometry, tuning)
        self.tuning = tuning
        self.intent = Intent(0, "Stopped", 0.)
        self.closed = threading.Event()
        self.token = None
        self.retire = False
        self.data = {}
        self.full_sample = (0., {})
        self.sampled = 0.
        self.epoch = None
        self.vision_since = 0.
        self.stream_key = None
        self.boot = None
        self.odom_clock = deque(maxlen=96)
        self.operator_seq = None
        self.operator_hold = False
        self.resume_seq = 0
        self.safety_seq = None
        self.fault_delay = .6
        self.healthy_since = None
        self.last_fault_at = 0.
        self.message = "Connecting to mainboard"
        self.output = MotorOutput()
        self.front = FrontClearance()
        self.drive_mode = None
        self.report = Report(self.message, {}, 0., self.output.wheels, "Idle", (0., 0., 0.), None, 0)

    def _stop_wheels(self):
        if self.token is not None:
            reply = request(self.host, "/stop", fields={"token": self.token})
            if reply != "Stopped":
                raise ValueError(f"Stop unconfirmed ({reply[:80]})")
            self.token = None
        self.retire = False
        self.output.reset()
        self.drive_mode = None

    def _send_wheels(self, target):
        before = time.monotonic()
        left, right = self.output.next(target, before)
        reply = request(self.host, "/drive", fields={"token": self.token, "left": left, "right": right, "feedback": 1})
        self._feedback(reply, before)
        self.output.acknowledge(time.monotonic())

    def _slow_for_mode_change(self, intent):
        now = time.monotonic()
        if (self.token is None or not any(self.output.wheels) or self.retire or self.operator_hold or
                self.closed.is_set() or self.healthy_since is None or now-self.sampled >= ODOM_MAX_AGE or
                now-intent.sampled > .25 or self.epoch is None or intent.epoch != self.epoch + 1 or
                intent.mode not in ("Manual", "Auto") or self.drive_mode == intent.mode):
            return False
        if self.drive_mode == "Auto" and (self._automatic(now) is None or self.nav.state in AUTO_STOP_STATES):
            return False
        if intent.mode == "Auto" and self.front.update(self.data.get("tof"), now - self.sampled) == "TOF_BACKUP":
            return False  # Stop the outgoing Manual session immediately on a known obstacle.
        self._send_wheels((0, 0))
        self.message = f"Slowing for {intent.mode}"
        return True

    def _feedback(self, raw, before):
        data = motor_feedback(raw)
        counts = data["encoders"]
        now = time.monotonic()
        boot = data["boot_id"]
        if boot != self.boot:
            self.nav.reset()
            self.vision_since = now
            self.retire = self.token is not None
            if self.boot is None:
                self.operator_seq = data["operator_stop_seq"]
            self.boot = boot
            self.odom_clock.clear()
            self.safety_seq = data["safety_seq"]
            self.healthy_since = None
        # Anchor the board's encoder-sample clock to a recent fast exchange.
        # Its request start is the conservative bound on when that sample was taken.
        uptime = data["uptime_ms"]
        self.odom_clock.append((uptime, before, now))
        while now-self.odom_clock[0][2] > 6.:
            self.odom_clock.popleft()
        anchor_ms, sent, _ = min(self.odom_clock, key=lambda s: s[2]-s[1])
        stamp = min(now, sent+(uptime-anchor_ms)/1000.-.001)
        if data["operator_stop_seq"] != self.operator_seq:
            self.operator_hold = True
            self.operator_seq = data["operator_stop_seq"]
            self.resume_seq = self.intent.resume_seq
        if data["safety_seq"] != self.safety_seq:
            self.safety_seq = data["safety_seq"]
            self.healthy_since = None
            self.fault_delay = min(5., 2*self.fault_delay) if now-self.last_fault_at < 10 else .6
            self.last_fault_at = now
            self.nav.reset()
            self.vision_since = now
            self.retire = self.token is not None
            print(f"Board stop: {data['safety_reason']} | driver fault mask {data.get('last_fault_mask', 0)}"
                  f" | battery {data['battery_mv']} mV", flush=True)
        if not data["driver_ok"] or data["battery_mv"] < 6300 or data.get("drive_available") is False:
            self.healthy_since = None
        elif self.healthy_since is None or now-self.sampled > .5:
            self.healthy_since = now
        self.data, self.sampled = data, stamp
        if all(type(v) is int for v in counts):
            self.nav.update_odometry(boot, counts[0], counts[1], stamp)

    def _automatic(self, now):
        clearance = None if self.route else self.front.update(self.data.get("tof"), now - self.sampled)
        if clearance == "TOF_CLEAR":
            # Reacquire from the new pose after the retreat.
            self.nav.reset(now)
            self.vision_since = now
            self.nav.state = clearance
            self.message = "Front clear · acquiring a fresh image"
            return None
        picture = self.camera.picture
        settings = self.camera.settings
        dock_confirmed = self.route is not None and self.route.dock_reference is not None
        if ((picture is None and not dock_confirmed) or settings.changing_resolution or settings.data.get("video_pending") or
                settings.data.get("camera_ok") is False):
            self.nav.pause(now)
            self.vision_since = now
            self.message = "Waiting for camera"
            return None
        stream_key = (picture.key[0], picture.key[1], picture.key[3:]) if picture else self.stream_key
        if self.stream_key != stream_key:
            if self.stream_key and (self.stream_key[0], self.stream_key[2]) == (stream_key[0], stream_key[2]):
                self.nav.pause(now)
            else:
                self.nav.reset(now)
            self.stream_key = stream_key
            self.vision_since = now
        obs = picture.observation if picture else None
        if obs is None and not (self.route is not None and self.route.dock_reference is not None):
            self.nav.pause(now)
            self.message = "Waiting for a clock-synchronized frame"
            return None
        if obs is not None and obs.captured_at < self.vision_since:
            self.message = "Waiting for a fresh, clock-synchronized frame"
            return None
        if (any(type(v) is not int for v in self.data["encoders"]) or self.nav.odom_time is None or
                not 0 <= now - self.nav.odom_time < ODOM_MAX_AGE):
            self.nav.pause(now)
            self.vision_since = now
            self.nav.state = "WAIT_ENCODERS"
            self.message = "Waiting for fresh readings from both encoders"
            return None
        if self.route is not None:
            result = self.route.command(now, picture, self.data.get('tof'), now-self.sampled)
            self.message = self.nav.state
            return result
        if clearance:
            # Encoder integration continues, but tag recovery and scan goals must wait while backing.
            self.nav.pause(now)
            if not 0 <= now - obs.captured_at < FRAME_MAX_AGE:
                self.message = "Waiting for a fresh camera frame"
                return None
            self.nav.state = clearance
            if clearance == "TOF_WAIT_CLEAR":
                self.message = "Stopped · waiting for a valid front clearance reading"
                return None
            self.message = "Front obstacle · backing up"
            # Drop forward/pivot power as soon as a close return arrives. The next session
            # confirms both wheels at zero before ramping straight back.
            return None if max(self.output.wheels) > 0 else (-BACKUP_PERCENT, -BACKUP_PERCENT)
        output = self.nav.step(now, obs)
        if self.nav.state == "SCAN_STALLED":
            if self.message != self.nav.scan_stall_detail:
                print(self.nav.scan_stall_detail, flush=True)
            self.message = self.nav.scan_stall_detail
        else:
            self.message = self.nav.state
        return output

    def cycle(self):
        intent = self.intent
        if intent.resume_seq != self.resume_seq:
            self.resume_seq = intent.resume_seq
            self.operator_hold = False
        if intent.epoch != self.epoch:
            if self._slow_for_mode_change(intent):
                return
            self._stop_wheels()
            self.nav.configure(self.tuning)
            self.nav.reset()
            if intent.mode != "Auto":
                self.front = FrontClearance()
            self.vision_since = time.monotonic()
            self.epoch = intent.epoch
            self.sampled = 0.
        if self.retire:
            self._stop_wheels()
        now = time.monotonic()
        due_full = self.route is not None and now-self.full_sample[0] >= .7
        if due_full or self.token is None or now-self.sampled >= .20:
            self._feedback(request(self.host, "/status" if due_full else "/odom"), now)
            if due_full:
                self.full_sample = (self.sampled, self.data)
        # Both odometry and a reconnect/arm operation can take a round trip.
        # Re-read the operator's latest sample before every nonzero packet.
        now, intent = time.monotonic(), self.intent
        if self.retire or self.operator_hold:
            self._stop_wheels()
            self.message = ("Web Stop active. Choose Resume manual or press A." if self.operator_hold
                            else f"Board stopped: {self.data['last_stop']}")
            return
        if self.closed.is_set() or self.epoch != intent.epoch or intent.mode == "Stopped" or now-intent.sampled > .25:
            self._stop_wheels()
            self.message = "Stopped" if intent.mode == "Stopped" else "Waiting for fresh gamepad input"
            return
        if self.healthy_since is None or now-self.healthy_since < self.fault_delay:
            self._stop_wheels()
            self.message = f"Waiting for healthy board | last stop: {self.data['last_stop']}"
            return
        if intent.mode == "Auto":
            output = self._automatic(now)
            if output is None or self.nav.state in AUTO_STOP_STATES:
                self._stop_wheels()
                return
            left, right = output
        else:
            left, right = intent.y + intent.x, intent.y - intent.x
            self.message = "Manual drive" if left or right else ("Slowing to a stop" if any(self.output.wheels) else "Ready")
        # An ordinary zero travels through the limiter until both wheels have
        # acknowledged zero. Auto can retain that session during a planned look.
        auto_hold = intent.mode == "Auto" and self.nav.state != "SCAN_DONE"
        if not (left or right or auto_hold or any(self.output.wheels)):
            self._stop_wheels()
            return
        if self.token is None:
            if self.data["armed"]:
                self.message = "Waiting for previous drive session to end"
                return
            token = request(self.host, "/arm", fields={"boot_id": self.boot, "safety_seq": self.safety_seq})
            if not re.fullmatch("[0-9a-fA-F]{8}", token):
                raise ValueError("Invalid arm acknowledgement")
            self.token = token
            return  # Always sample again after arming.
        self.drive_mode = intent.mode
        self._send_wheels((left, right))

    def run(self):
        retry = .10
        try:
            while not self.closed.is_set():
                start = time.monotonic()
                try:
                    self.cycle()
                    retry = .10
                    interval = (.035 if self.intent.mode == "Auto" else .05) if self.token else .085
                except LINK_ERRORS as exc:
                    self.retire = self.token is not None
                    self.output.reset()
                    self.vision_since = time.monotonic()
                    self.nav.pause(self.vision_since)
                    self.sampled = 0.
                    self.healthy_since = None
                    detail = f"Retrying motor PCB at {self.host}: {exc}"
                    if isinstance(exc, BoardHTTPError) and exc.status == 404:
                        probe = probe_status(self.host)
                        detail = f"{self.host}{exc.path} returned 404. {probe.detail}"
                        if probe.kind in CAMERA_KINDS:
                            detail += ". Use the group55-bot address for --bot."
                        elif probe.kind == "motor":
                            detail += ". Upload esp32bot/esp32bot.ino to restore the missing endpoint."
                        elif probe.kind != "legacy_motor":
                            detail += ". Check the group55-bot address on Group55."
                    if self.message != detail:
                        print(detail, flush=True)
                    self.message = detail
                    interval, retry = retry, min(.8, 2*retry)
                p = self.nav.pose
                self.report = Report(self.message, self.data, self.sampled, self.output.wheels, self.nav.state,
                                     (p.x_m, p.y_m, p.heading_deg), self.nav.target_xy, self.nav.scan_step)
                self.closed.wait(max(.002, interval-(time.monotonic()-start)))
        finally:
            try:
                self._stop_wheels()
            except LINK_ERRORS as exc:
                print(f"Final stop unconfirmed ({exc}); board watchdog expires at 450 ms.", flush=True)
