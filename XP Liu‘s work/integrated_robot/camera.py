"""Camera clock, live configuration and pose processing on the PC."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import json
import queue
import threading
import time
from urllib.parse import urlencode

import cv2
import numpy as np

from transport import LINK_ERRORS, request
from navigation import Observation
from vision import LatestStream


RESOLUTIONS = {"vga": (640, 480), "xga": (1024, 768), "uxga": (1600, 1200)}


class CameraSettings(threading.Thread):
    def __init__(self, host):
        super().__init__(name="camera-settings", daemon=True)
        self.host = host
        self.closed = threading.Event()
        self.jobs = queue.Queue(maxsize=1)
        self.data = {}
        self.message = "Connecting to camera"
        self.busy = False
        self.changing_resolution = False
        self.clock_samples = ()

    def capture_time(self, frame):
        # The clock exchange brackets the camera's uptime sample. Using the
        # earlier bound makes image age conservative even on asymmetric Wi-Fi.
        now = time.monotonic()
        samples = [s for s in self.clock_samples if s[0] == frame.boot_id and now - s[3] < 6]
        if not samples:
            return None
        _, uptime, start, end = min(samples, key=lambda s: s[3] - s[2])
        delta = ((frame.capture_ms - uptime + 2**31) % 2**32 - 2**31) / 1000
        capture = start + delta - .003
        return min(frame.received, capture)

    def submit(self, name, value):
        if self.busy or not self.data:
            return False
        self.busy = True
        self.changing_resolution = name == "resolution"
        self.jobs.put_nowait((name, str(value)))
        return True

    def _settings(self, job=None):
        path = "/settings"
        if job:
            path += "?" + urlencode({"name": job[0], "value": job[1]})
        result = json.loads(request(self.host, path, fields={} if job else None, timeout=.8))
        if not isinstance(result, dict) or result.get("fw") != "integrated-camera-1":
            raise ValueError("Camera needs the integrated esp32cam sketch")
        self.data = result
        return result

    def run(self):
        samples = deque(maxlen=5)
        while not self.closed.is_set():
            try:
                start = time.monotonic()
                info = json.loads(request(self.host, "/status", timeout=.5))
                samples.append((info["boot_id"], int(info["uptime_ms"]), start, time.monotonic()))
                self.clock_samples = tuple(samples)
                settings = self._settings()
                if settings.get("camera_ok") is False:
                    self.message = "Camera sensor unavailable. Check the OV2640 ribbon and PSRAM setting, then reset the camera."
                elif self.message.startswith(("Connecting", "Camera offline", "Camera sensor unavailable")):
                    self.message = "Camera connected"
            except LINK_ERRORS as exc:
                self.message = f"Camera offline: {exc}"
            try:
                job = self.jobs.get(timeout=.75)
            except queue.Empty:
                continue
            try:
                result = self._settings(job)
                end = time.monotonic() + 8
                while result.get("video_pending"):
                    if self.closed.wait(.08) or time.monotonic() >= end:
                        raise ValueError("Camera setting confirmation timed out")
                    result = self._settings()
                name, value = job
                if result.get("video_error") or not result.get("camera_ok"):
                    raise ValueError("Camera reported a sensor configuration error")
                if name in ("gain", "exposure"):
                    automatic = result["agc" if name == "gain" else "aec"]
                    confirmed = automatic if value == "auto" else not automatic and result[name] == int(value)
                else:
                    confirmed = str(result[name]) == value
                if not confirmed:
                    raise ValueError(f"{name} was not confirmed")
                self.message = f"Confirmed {name} = {value}"
            except LINK_ERRORS as exc:
                self.message = f"Setting failed: {exc}"
            finally:
                self.busy = self.changing_resolution = False


@dataclass(frozen=True)
class Picture:
    key: tuple
    observation: Observation | None
    pose: object
    preview: object
    raw: object
    reason: str
    received: float
    fps: float
    processing_ms: float
    decoded_ids: tuple = ()


class Camera(threading.Thread):
    def __init__(self, host, stream_port, estimator, rotate=False, *, flip_vertical=True):
        super().__init__(name="tag-detection", daemon=True)
        self.settings = CameraSettings(host)
        self.stream = LatestStream(f"http://{host.split(':')[0]}:{stream_port}/stream")
        self.estimator = estimator
        self.rotate = rotate
        self.flip_vertical = flip_vertical
        self.picture = None
        self.error = "Waiting for camera"
        self.closed = threading.Event()

    def run(self):
        self.settings.start()
        self.stream.start()
        last = None
        while not self.closed.is_set():
            frame, error, fps = self.stream.snapshot()
            self.error = error
            if frame is None:
                self.picture = None
            key = (frame.boot_id, frame.session, frame.seq) if frame else None
            if key is None or key == last:
                self.closed.wait(.008)
                continue
            last = key
            try:
                started = time.monotonic()
                raw = cv2.imdecode(np.frombuffer(frame.jpeg, np.uint8), cv2.IMREAD_COLOR)
                if raw is None:
                    raise ValueError("JPEG decode failed")
                if self.rotate:
                    raw = cv2.rotate(raw, cv2.ROTATE_180)
                display_flip_y = self.flip_vertical and not self.rotate
                pose, reason, k, d = self.estimator.process(raw, display_flip_y=display_flip_y)
                if display_flip_y:
                    raw = cv2.flip(raw, 0)
                preview = raw.copy()
                decoded = getattr(self.estimator, 'detected', {})
                if pose is None:
                    for tag, points in decoded.items():
                        points = points.astype(np.int32)
                        cv2.polylines(preview, [points], True, (50, 185, 255), 2)
                        cv2.putText(preview, str(tag), tuple(points[0]), 0, .65, (50,185,255), 2)
                if pose:
                    if hasattr(pose, "outlines"):
                        for tag, points in pose.outlines.items():
                            corners = points.astype(np.int32)
                            cv2.polylines(preview, [corners], True, (70, 240, 140), 2)
                            cv2.putText(preview, str(tag), tuple(corners[0]), cv2.FONT_HERSHEY_SIMPLEX,
                                        .65, (70, 240, 140), 2)
                    else:
                        cv2.polylines(preview, [pose.corners.astype(np.int32)], True, (70, 240, 140), 3)
                    cv2.drawFrameAxes(preview, k, d, pose.rvec, pose.tvec, self.estimator.size / 2)
                preview = cv2.cvtColor(cv2.resize(preview, (640, 480), interpolation=cv2.INTER_AREA),
                                       cv2.COLOR_BGR2RGB)
                captured = self.settings.capture_time(frame)
                obs = None
                if captured is not None:
                    obs = (Observation(captured_at=captured, depth_m=pose.depth_m, bearing_deg=pose.bearing_deg,
                                       range_m=pose.range_m) if pose else Observation(captured_at=captured))
                self.picture = Picture((*key, raw.shape[1], raw.shape[0]), obs, pose, preview, raw, reason, frame.received, fps,
                                       (time.monotonic() - started) * 1000, tuple(sorted(decoded)))
            except (cv2.error, ValueError, KeyError) as exc:
                self.picture = None
                self.error = f"Frame rejected: {exc}"

    def close(self):
        self.closed.set()
        self.stream.stopping.set()
        self.settings.closed.set()
