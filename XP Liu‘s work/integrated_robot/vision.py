"""Latest-frame ESP32 MJPEG reader and full-resolution tag36h11 pose estimator."""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
import http.client
import json
import math
from pathlib import Path
import threading
import time
import urllib.request

import cv2
import numpy as np

MAX_JPEG_BYTES = 2_000_000


@dataclass(frozen=True)
class Frame:
    boot_id: str
    session: int
    seq: int
    capture_ms: int
    jpeg: bytes
    received: float


def read_exact(stream, count: int) -> bytes:
    data = bytearray()
    while len(data) < count:
        chunk = stream.read(count - len(data))
        if not chunk:
            raise EOFError("Video ended inside a JPEG")
        data.extend(chunk)
    return bytes(data)


def read_mjpeg_frame(stream) -> Frame:
    """HTTPResponse removes HTTP chunk encoding; parse MIME without losing metadata."""
    for _ in range(32):
        line = stream.readline(512)
        if not line:
            raise EOFError("Video connection closed")
        if line.strip() == b"--frame":
            break
    else:
        raise ValueError("Expected this firmware's MJPEG boundary")
    headers = {}
    for _ in range(20):
        line = stream.readline(512)
        if line in (b"\r\n", b"\n"):
            break
        if not line or b":" not in line:
            raise ValueError("Malformed MJPEG header")
        key, value = line.split(b":", 1)
        headers[key.strip().lower()] = value.strip()
    else:
        raise ValueError("Too many MJPEG headers")
    size = int(headers[b"content-length"])
    if not 0 < size <= MAX_JPEG_BYTES:
        raise ValueError(f"Unexpected JPEG length {size}")
    session, seq, capture = (int(headers[key]) for key in
                            (b"x-session", b"x-sequence", b"x-capture-ms"))
    if any(not 0 <= v <= 0xFFFFFFFF for v in (session, seq, capture)):
        raise ValueError("Invalid frame metadata")
    return Frame(headers[b"x-boot-id"].decode("ascii"), session, seq, capture, read_exact(stream, size), time.monotonic())


class LatestStream(threading.Thread):
    """Drain the stream continuously; store only ONE JPEG, overwriting old ones."""
    def __init__(self, url: str):
        super().__init__(name="mjpeg-receiver", daemon=True)
        self.url = url
        self.stopping = threading.Event()
        self.lock = threading.Lock()
        self.latest: Frame | None = None
        self.error = "Connecting..."
        self.arrivals = deque(maxlen=120)

    def snapshot(self):
        with self.lock:
            stamps = tuple(self.arrivals)
            if len(stamps) > 1 and time.monotonic() - stamps[-1] < 1.0:
                recent = [s for s in stamps if s >= stamps[-1] - 2.0]
                fps = (len(recent) - 1) / (recent[-1] - recent[0]) if len(recent) > 1 and recent[-1] > recent[0] else 0.0
            else:
                fps = 0.0
            return self.latest, self.error, fps

    def run(self):
        # Ignore corporate/OS HTTP proxy settings for the local robot connection.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        while not self.stopping.is_set():
            try:
                req = urllib.request.Request(self.url, headers={"Cache-Control": "no-cache"})
                with opener.open(req, timeout=1.5) as response:
                    if "multipart/x-mixed-replace" not in response.headers.get("Content-Type", ""):
                        raise ValueError("URL is not the ESP32 MJPEG stream")
                    while not self.stopping.is_set():
                        frame = read_mjpeg_frame(response)
                        with self.lock:
                            self.latest = frame
                            self.error = ""
                            self.arrivals.append(frame.received)
            except (OSError, EOFError, ValueError, KeyError, http.client.HTTPException) as exc:
                with self.lock:
                    self.latest = None
                    self.error = f"Reconnecting: {exc}"
                self.stopping.wait(0.5)


@dataclass
class Intrinsics:
    matrix: np.ndarray
    distortion: np.ndarray
    width: int
    height: int
    calibrated: bool = False

    def scaled(self, width: int, height: int):
        if abs(width / height - self.width / self.height) > 0.01:
            raise ValueError("Frame aspect ratio differs from calibration; recalibrate for this mode")
        k = self.matrix.copy()
        k[0, :] *= width / self.width
        k[1, :] *= height / self.height
        return k, self.distortion

    @classmethod
    def load(cls, path: Path | None):
        if path is None:
            # Only fx=616 at 640 pixels came from the supplied sketch.
            # fy=fx, centered principal point, zero distortion are ASSUMPTIONS.
            return cls(np.array([[616., 0, 320.], [0, 616., 240.], [0, 0, 1.]]),
                       np.zeros(5), 640, 480)
        data = json.loads(path.read_text(encoding="utf-8"))
        k = np.asarray(data["camera_matrix"], dtype=np.float64)
        d = np.asarray(data["dist_coeffs"], dtype=np.float64).reshape(-1)
        width, height = int(data["image_width"]), int(data["image_height"])
        if (k.shape != (3, 3) or d.size not in (4, 5, 8, 12, 14) or
                not np.isfinite(k).all() or not np.isfinite(d).all() or
                k[0, 0] <= 0 or k[1, 1] <= 0 or width <= 0 or height <= 0 or
                not np.allclose(k[2], [0, 0, 1])):
            raise ValueError("Invalid calibration JSON")
        return cls(k, d, width, height, True)


@dataclass
class Pose:
    range_m: float
    depth_m: float
    bearing_deg: float
    yaw_deg: float
    reprojection_px: float
    yaw_reliable: bool
    rvec: np.ndarray
    tvec: np.ndarray
    corners: np.ndarray
    side_px: float


def object_corners(size: float) -> np.ndarray:
    h = size / 2
    # Required IPPE_SQUARE order; marker +Z points OUT of its printed face.
    return np.array([[-h, h, 0], [h, h, 0], [h, -h, 0], [-h, -h, 0]], np.float64)


def estimate_pose(corners: np.ndarray, size: float, k: np.ndarray,
                  distortion: np.ndarray, max_error: float = 5.0) -> Pose | None:
    """Camera X right, Y down, Z forward. Positive face yaw points camera-right."""
    image_points = np.asarray(corners, dtype=np.float64).reshape(4, 2)
    obj = object_corners(size)
    # Solve in an intermediate frame whose +Y points down and +Z into the tag.
    # This avoids IPPE's exact-180-degree Rodrigues singularity for an upright,
    # front-facing tag. Convert back to +Y up/+Z out before reporting the pose.
    result = cv2.solvePnPGeneric(obj, image_points[[3, 2, 1, 0]], k, distortion,
                                flags=cv2.SOLVEPNP_IPPE_SQUARE)
    if not result[0]:
        return None
    candidates = []
    for intermediate_rvec, tvec in zip(result[1], result[2]):
        rotation = cv2.Rodrigues(intermediate_rvec)[0] @ np.diag([1., -1., -1.])
        rvec = cv2.Rodrigues(rotation)[0]
        if not np.isfinite(rvec).all() or not np.isfinite(tvec).all():
            continue
        t = tvec.reshape(3)
        transformed = (rotation @ obj.T).T + t
        normal = rotation[:, 2]
        # Front of tag must point toward the camera; all its corners are in front.
        if transformed[:, 2].min() <= 0 or np.dot(normal, t) >= 0:
            continue
        projected = cv2.projectPoints(obj, rvec, tvec, k, distortion)[0].reshape(4, 2)
        error = float(np.sqrt(np.mean(np.sum((projected - image_points) ** 2, axis=1))))
        if not math.isfinite(error):
            continue
        yaw = math.degrees(math.atan2(float(normal[0]), float(-normal[2])))
        candidates.append((error, yaw, rvec, tvec, normal))
    fallback = False
    if not candidates or min(item[0] for item in candidates) > max_error:
        # A different in-plane tag rotation can still hit IPPE's singularity.
        # Iterative planar PnP is a fallback; flag yaw uncertain with only one fit.
        ok, rvec, tvec = cv2.solvePnP(obj, image_points, k, distortion, flags=cv2.SOLVEPNP_ITERATIVE)
        if ok and np.isfinite(rvec).all() and np.isfinite(tvec).all():
            rotation = cv2.Rodrigues(rvec)[0]
            normal, t = rotation[:, 2], tvec.reshape(3)
            projected = cv2.projectPoints(obj, rvec, tvec, k, distortion)[0].reshape(4, 2)
            error = float(np.sqrt(np.mean(np.sum((projected - image_points) ** 2, axis=1))))
            if ((rotation @ obj.T).T + t)[:, 2].min() > 0 and np.dot(normal, t) < 0 and error <= max_error:
                candidates = [(error, math.degrees(math.atan2(float(normal[0]), float(-normal[2]))), rvec, tvec, normal)]
                fallback = True
        if not candidates:
            return None
    candidates.sort(key=lambda item: item[0])
    error, yaw, rvec, tvec, normal = candidates[0]
    if error > max_error:
        return None
    t = tvec.reshape(3)
    side = float(np.mean(np.linalg.norm(image_points - np.roll(image_points, -1, axis=0), axis=1)))
    # Heuristic diagnostic, not a calibrated confidence interval. Small/far tags
    # and almost identical candidate fits cannot resolve face orientation well.
    view_obliquity = math.degrees(math.acos(float(np.clip(-np.dot(normal, t) / np.linalg.norm(t), -1, 1))))
    yaw_reliable = (not fallback and side >= 40.0 and view_obliquity >= 8.0 and
                    math.hypot(float(normal[0]), float(normal[2])) > 0.25)
    if len(candidates) > 1:
        error_gap = candidates[1][0] - error
        yaw_gap = abs((candidates[1][1] - yaw + 180.0) % 360.0 - 180.0)
        if error_gap < 0.35 and yaw_gap > 8.0:
            yaw_reliable = False
    return Pose(float(np.linalg.norm(t)), float(t[2]),
                math.degrees(math.atan2(float(t[0]), float(t[2]))), yaw, error,
                yaw_reliable, rvec, tvec, image_points, side)


def make_detector(decimate: float = 1.0, subpix: bool = False, max_bit_errors: int = 2):
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
    # OpenCV 4.10 ships this dictionary with maxCorrectionBits=0. Both the
    # dictionary allowance AND the detector rate must change to allow repairs.
    # ID 4, complete corners, positive depth and plausible geometry still apply.
    if not isinstance(max_bit_errors, int) or not 0 <= max_bit_errors <= 2:
        raise ValueError("max_bit_errors must be 0, 1 or 2")
    dictionary.maxCorrectionBits = max_bit_errors
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = (cv2.aruco.CORNER_REFINE_SUBPIX if subpix
                                     else cv2.aruco.CORNER_REFINE_APRILTAG)
    params.aprilTagQuadDecimate = decimate
    params.aprilTagQuadSigma = 0.0
    params.minDistanceToBorder = 1
    params.minMarkerPerimeterRate = 0.02
    params.aprilTagMaxLineFitMse = 25.0
    params.aprilTagMinWhiteBlackDiff = 2
    params.errorCorrectionRate = 1.0  # permit up to max_bit_errors repaired bits
    return cv2.aruco.ArucoDetector(dictionary, params)


class PoseEstimator:
    def __init__(self, intrinsics: Intrinsics, size=0.080, target=4,
                 decimate=1.0, subpix=False, min_side=10.0, max_reprojection=8.0, max_bit_errors=2):
        self.intrinsics, self.size, self.target = intrinsics, size, target
        self.min_side = min_side
        self.max_reprojection = max_reprojection
        self.detector = make_detector(decimate, subpix, max_bit_errors)

    def process(self, image, *, display_flip_y=False):
        """Decode in camera pixels and fit the pose in the calibrated display coordinates."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        corners, ids, rejected = self.detector.detectMarkers(gray)
        reflect_corners = display_flip_y
        if display_flip_y and ids is None and len(rejected):
            # Some sources supply already-reflected pixels. The previous
            # display-first decoder could read these. Keep its ID/pose checks.
            corners, ids, _ = self.detector.detectMarkers(cv2.flip(gray, 0))
            reflect_corners = False
        k, distortion = self.intrinsics.scaled(image.shape[1], image.shape[0])
        if ids is None:
            return None, "No tag", k, distortion
        matches = [i for i, tag in enumerate(ids.reshape(-1)) if int(tag) == self.target]
        if len(matches) != 1:
            reason = "Duplicate target IDs" if matches else f"Wrong ID(s): {ids.reshape(-1).tolist()}"
            return None, reason, k, distortion
        points = corners[matches[0]].reshape(4, 2)
        if reflect_corners:
            # Mirror the rows into the preview and reverse the tag's local Y
            # order (BL, BR, TR, TL) so PnP still sees a front-facing tag.
            points = points[[3, 2, 1, 0]]
            points[:, 1] = image.shape[0] - 1 - points[:, 1]
        if (points.min() < 1 or (points[:, 0] > image.shape[1] - 2).any() or
                (points[:, 1] > image.shape[0] - 2).any()):
            return None, "Tag clipped / too close to image edge", k, distortion
        edges = np.linalg.norm(points - np.roll(points, -1, axis=0), axis=1)
        if edges.min() < self.min_side:
            return None, "Tag too small / too oblique", k, distortion
        pose = estimate_pose(points, self.size, k, distortion, self.max_reprojection)
        if pose is None:
            return None, "Pose rejected (geometry / reprojection)", k, distortion
        if not (0.04 <= pose.range_m <= 20.0 and abs(pose.bearing_deg) < 85):
            return None, "Pose outside range", k, distortion
        return pose, "Position accepted" + ("; yaw uncertain (not used for driving)" if not pose.yaw_reliable else ""), k, distortion


