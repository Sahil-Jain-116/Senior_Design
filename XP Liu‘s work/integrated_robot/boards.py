"""Identify the two supplied LAN addresses using the boards' read-only HTTP endpoints."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json

from transport import BoardHTTPError, LINK_ERRORS, request
from front_tof import has_quality_fields, sensor_pair


MOTOR_KINDS = ("motor", "legacy_motor")
CAMERA_KINDS = ("camera", "legacy_camera")


@dataclass(frozen=True)
class Probe:
    host: str
    kind: str
    detail: str
    ready: bool = True


def probe_status(host):
    try:
        raw = request(host, "/status", timeout=.8)
    except BoardHTTPError as exc:
        return Probe(host, "unknown", f"HTTP server answered, GET /status returned HTTP {exc.status}")
    except LINK_ERRORS as exc:
        return Probe(host, "unreachable", f"GET /status failed ({exc})")
    try:
        data = json.loads(raw)
    except ValueError:
        data = None
    if isinstance(data, dict):
        if data.get("fw") == "integrated-camera-1":
            ready = data.get("camera_ok") is not False
            return Probe(host, "camera", "ESP32-CAM" if ready else "ESP32-CAM reports a sensor fault", ready)
        if data.get("fw") == "r6.2-camera2":
            return Probe(host, "legacy_camera", "AprilTag test camera firmware. Upload esp32cam/esp32cam.ino.")
        if data.get("api") == 2 and {"boot_id", "driver_ok", "encoders"} <= data.keys():
            detail = "Motor PCB (API 2)"
            if not all(map(has_quality_fields, sensor_pair(data.get("tof")))):
                detail += " · upload the updated esp32bot sketch for front ToF backup"
            return Probe(host, "motor", detail)
        if "api" not in data and {"motion", "pwm", "encoders", "driver_ok", "battery_mv"} <= data.keys():
            return Probe(host, "legacy_motor", "Motor PCB with older firmware. Upload esp32bot/esp32bot.ino to this PCB.")
    return Probe(host, "unknown", "HTTP server answered, but /status did not identify either robot board")


@dataclass(frozen=True)
class BoardPair:
    bot: str
    camera: str
    motor_probe: Probe
    camera_probe: Probe
    swapped: bool


def resolve_boards(bot, camera, camera_port=80):
    def probe_pair(motor_ip, camera_ip):
        camera_host = camera_ip if camera_port == 80 else f"{camera_ip}:{camera_port}"
        with ThreadPoolExecutor(max_workers=2) as pool:
            return tuple(pool.map(probe_status, (motor_ip, camera_host)))

    motor, cam = probe_pair(bot, camera)
    if motor.kind not in MOTOR_KINDS and cam.kind not in CAMERA_KINDS:
        # On port 80 the original two replies also describe the reversed pair.
        other_motor, other_cam = (cam, motor) if camera_port == 80 else probe_pair(camera, bot)
        if other_motor.kind in MOTOR_KINDS and other_cam.kind in CAMERA_KINDS:
            return BoardPair(camera, bot, other_motor, other_cam, True)
    return BoardPair(bot, camera, motor, cam, False)


def motor_feedback(raw):
    data = json.loads(raw)
    required = {"boot_id", "uptime_ms", "encoders", "safety_seq", "operator_stop_seq",
                "driver_ok", "battery_mv", "armed", "last_stop", "safety_reason"}
    if not isinstance(data, dict) or data.get("api") != 2 or not required <= data.keys():
        raise ValueError("Upload the integrated esp32bot sketch (/odom API 2 required)")
    counts = data["encoders"]
    if (not isinstance(data["boot_id"], str) or not data["boot_id"] or
            not isinstance(counts, list) or len(counts) != 2 or
            any(n is not None and type(n) is not int for n in counts) or
            any(type(data[k]) is not int for k in ("uptime_ms", "safety_seq", "operator_stop_seq", "battery_mv")) or
            any(type(data[k]) is not bool for k in ("armed", "driver_ok"))):
        raise ValueError("Invalid mainboard telemetry")
    return data


def check_boards(pair):
    """Check the same motor endpoint used for driving, without taking a drive session."""
    if pair.motor_probe.kind != "motor":
        print(f"Motor check failed. {pair.bot} — {pair.motor_probe.detail}", flush=True)
        return False
    try:
        data = motor_feedback(request(pair.bot, "/odom", timeout=.8))
    except LINK_ERRORS as exc:
        print(f"Motor check failed at {pair.bot}/odom ({exc}). Check the integrated esp32bot sketch.", flush=True)
        return False
    print(f"Motor telemetry OK at {pair.bot}/odom.", flush=True)
    if all(map(has_quality_fields, sensor_pair(data.get("tof")))):
        print("Motor firmware provides front ToF quality data.", flush=True)
    else:
        print("Front ToF backup unavailable. Upload the updated esp32bot/esp32bot.ino to the motor PCB.", flush=True)
    if pair.camera_probe.kind != "camera" or not pair.camera_probe.ready:
        print(f"Camera check failed. {pair.camera} — {pair.camera_probe.detail}", flush=True)
        return False
    print(f"Camera status OK at {pair.camera_probe.host}/status.", flush=True)
    return True
