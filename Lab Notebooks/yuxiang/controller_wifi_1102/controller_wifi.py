"""Two-motor Wi-Fi control: RT/LT throttle plus additive left-stick steering.

Install: py -m pip install pygame
Connect to the configured test network (password YOUR_WIFI_PASSWORD).
Run: py controller_wifi.py
Optional: --steer-axis 0 --invert-steer --log tof_log.csv
Requires the matching additive-steering robot_wifi_control.ino (protocol 3).
Release both triggers AND center the left stick during startup.
"""

import argparse
import csv
import http.client
import json
import math
import os
import time

REVERSE_AXIS = 4
FORWARD_AXIS = 5
TRIGGER_DEADZONE = 0.03
STEER_DEADZONE = 0.05
SEND_HZ = 20
HTTP_TIMEOUT_SECONDS = 0.20
DIFF_AT_ZERO_THROTTLE_PERCENT = 200.0
DIFF_AT_FULL_THROTTLE_PERCENT = 50.0


def trigger_value(raw):
    """Convert -1 released / +1 pressed into 0..1 with a small dead zone."""
    if not math.isfinite(raw):
        raise ValueError("Non-finite controller reading")
    value = max(0.0, min(1.0, (raw + 1.0) / 2.0))
    return max(0.0, (value - TRIGGER_DEADZONE) / (1.0 - TRIGGER_DEADZONE))


def throttle_percent(reverse_raw, forward_raw):
    """Signed desired throttle: RT minus LT; no speed accumulation."""
    return 100.0 * (trigger_value(forward_raw) - trigger_value(reverse_raw))


def steering_percent(raw, invert=False):
    if not math.isfinite(raw):
        raise ValueError("Non-finite steering reading")
    value = max(-1.0, min(1.0, -raw if invert else raw))
    # Center-only dead band; do not rescale the rest of the axis.
    # Thus a raw half-deflection of +/-0.5 means exactly +/-50% steering.
    return 0.0 if abs(value) < STEER_DEADZONE else value * 100.0


def mix_wheels(throttle, steering):
    """For display/tests; the ESP32 performs the authoritative mix and ToF cap."""
    if not all(math.isfinite(v) for v in (throttle, steering)):
        raise ValueError("Non-finite mixer input")
    t = max(-100.0, min(100.0, throttle))
    s = max(-1.0, min(1.0, steering / 100.0))
    allowance = DIFF_AT_ZERO_THROTTLE_PERCENT + (
        DIFF_AT_FULL_THROTTLE_PERCENT - DIFF_AT_ZERO_THROTTLE_PERCENT
    ) * abs(t) / 100.0
    half_difference = 0.5 * s * allowance
    mean_limit = 100.0 - abs(half_difference)
    mean = max(-mean_limit, min(mean_limit, t))
    return mean + half_difference, mean - half_difference


def neutral_for_startup(reverse_raw, forward_raw, steering_raw, invert=False):
    return (trigger_value(reverse_raw) == 0 and
            trigger_value(forward_raw) == 0 and
            steering_percent(steering_raw, invert) == 0)


def encode_command(percent, steering=0.0):
    if not all(math.isfinite(v) and -100 <= v <= 100 for v in (percent, steering)):
        raise ValueError("Throttle and steering must be finite and between -100 and 100")
    return f"T:{percent:.2f},S:{steering:.2f}\n".encode("ascii")


def decode_telemetry(payload):
    if not payload.startswith(b"OK\n"):
        raise RuntimeError("ESP32 did not acknowledge the command.")
    try:
        data = json.loads(payload[3:])
    except (ValueError, UnicodeError) as exc:
        raise RuntimeError("Expected JSON telemetry. Upload the matching new Arduino sketch.") from exc
    if not isinstance(data, dict) or data.get("protocol") != 3:
        raise RuntimeError("Wrong firmware protocol. Update BOTH the Arduino and Python files.")
    return data


class RobotWiFi:
    """One request at a time, with no retries of a moving command."""

    def __init__(self, host, port=80, timeout=HTTP_TIMEOUT_SECONDS):
        self.host, self.port, self.timeout = host, port, timeout

    def send(self, percent, steering=0.0):
        connection = http.client.HTTPConnection(self.host, self.port, timeout=self.timeout)
        try:
            connection.request("POST", "/command", body=encode_command(percent, steering),
                               headers={"Content-Type": "text/plain", "Connection": "close"})
            response = connection.getresponse()
            payload = response.read(8193)
            if len(payload) > 8192:
                raise RuntimeError("Unexpected oversized response from ESP32.")
            if response.status != 200:
                raise RuntimeError(f"ESP32 HTTP {response.status}: "
                                   f"{payload.decode('utf-8', errors='replace').strip()}")
            return decode_telemetry(payload)
        finally:
            connection.close()

    def stop(self):
        for _ in range(3):
            try:
                self.send(0.0, 0.0)
                return
            except (OSError, http.client.HTTPException, RuntimeError):
                time.sleep(0.02)


STATUS_NAMES = {
    0: "Accepted by sensor", 1: "Sigma limit exceeded", 2: "Signal threshold not met",
    3: "Below detection threshold", 4: "Phase outside valid bounds", 5: "Hardware fault",
    6: "Wraparound check skipped", 7: "Wraparound / phase mismatch", 8: "Processing fault",
    9: "Crosstalk check failed", 10: "Interrupt fault", 11: "Targets merged",
    12: "Very weak signal", 255: "Other / boot error",
}


def fmt(data, key, digits=0, unit=""):
    value = data.get(key)
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        return "--"
    return f"{value:.{digits}f}{unit}"


def diagnostic_rows(data):
    """All public measurement fields, plus filter and communication diagnostics."""
    frame = data.get("frame", 0)
    have = frame > 0
    measured = lambda key, unit="": fmt(data, key, unit=unit) if have else "--"
    sigma = data.get("sigma_mm", 0)
    distance = data.get("range_mm", -1)
    signal, ambient = data.get("signal_kcps", 0), data.get("ambient_kcps", 0)
    ratio = f"{signal/ambient:.2f}" if ambient > 0 else "undefined (ambient = 0)"
    relative_sigma = f"{100*sigma/distance:.1f}%" if distance > 0 else "undefined"
    rs = data.get("range_status", -1)
    status_label = STATUS_NAMES.get(rs, "Unknown / undocumented status")
    state = data.get("tof", "WAIT")
    yesno = lambda key: "YES" if data.get(key) else "NO"
    check = lambda passed: "--" if not have else ("PASS" if passed else "FAIL")
    left = [
        ("Driver range status", f"{rs}: {status_label}" if have else "--"),
        ("Software filter state", state),
        ("Accepted by software filter", yesno("filtered_valid")),
        ("Motor allowed by sensor policy", yesno("sensor_usable")),
        ("Signal rate", measured("signal_kcps", " kcps")),
        ("Ambient rate", measured("ambient_kcps", " kcps")),
        ("Distance sigma (noise estimate)", measured("sigma_mm", " mm")),
        ("Active SPAD count", measured("spads")),
        ("Signal per SPAD", measured("signal_per_spad_kcps", " kcps")),
        ("Ambient per SPAD", measured("ambient_per_spad_kcps", " kcps")),
        ("Signal / ambient ratio", ratio if have else "--"),
        ("Sigma / reported distance", relative_sigma if have else "--"),
        ("Candidate step before this sample", measured("candidate_delta_mm", " mm")
         if data.get("candidate_delta_mm", -1) >= 0 else "-- (new candidate)"),
        ("Consistent readings", f"{data.get('good', 0)} / {data.get('required', '--')}"),
        ("Sample number / sample interval", f"{frame} / {fmt(data, 'sample_dt_ms')} ms"),
        ("Sample age at ESP32 snapshot", fmt(data, "age_ms", unit=" ms") if have else "--"),
        ("Accepted / rejected / HW faults", f"{data.get('accepted', 0)} / {data.get('rejected', 0)} / {data.get('hardware_errors', 0)}"),
        ("Timing budget / measurement period", f"{fmt(data, 'timing_budget_ms')} / {fmt(data, 'intermeasurement_ms')} ms"),
    ]
    right = [
        ("Status must be 0", check(rs == 0)),
        (f"Trusted distance {data.get('min_mm','--')}..{data.get('max_mm','--')} mm",
         check(data.get("min_mm", 0) <= distance <= data.get("max_mm", 0))),
        (f"Signal >= {data.get('min_signal','--')} kcps", check(signal >= data.get("min_signal", 0))),
        (f"Sigma <= {data.get('max_sigma','--')} mm", check(sigma <= data.get("max_sigma", 0))),
        (f"Signal >= {data.get('min_ratio','--')} x ambient", check(signal >= ambient*data.get("min_ratio", 0))),
        (f"Step <= {data.get('max_delta_mm','--')} mm",
         "-- (new candidate)" if data.get("candidate_delta_mm", -1) < 0
         else check(data["candidate_delta_mm"] <= data.get("max_delta_mm", 0))),
        ("Temporal confirmation", check(data.get("good", 0) >= data.get("required", 3))),
        ("Distance stop latched", yesno("proximity_stopped")),
        ("Uncertain readings treated as clear", yesno("bench_clear")),
        ("I2C last write status / failed polls", f"{data.get('i2c_status','--')} / {data.get('i2c_errors',0)}"),
        ("Last read timed out / timeout count", f"{yesno('read_timed_out')} / {data.get('timeouts',0)}"),
        ("Data ready on latest poll", yesno("data_ready")),
        ("Command fresh / age", f"{yesno('link')} / {fmt(data, 'command_age_ms')} ms"),
        ("Command / sensor expiry", f"{fmt(data, 'command_timeout_ms')} / {fmt(data, 'sensor_timeout_ms')} ms"),
        ("Stop / restart / full-duty distance", f"{fmt(data, 'stop_mm')} / {fmt(data, 'restart_mm')} / {fmt(data, 'full_mm')} mm"),
        ("Front cap / common wheel scale", f"{fmt(data, 'cap', 1)}% / {fmt(data, 'scale', 3)}"),
        ("Reverse also distance-limited", yesno("reverse_limited")),
        ("Reversal pause: left / right", f"{yesno('left_reversing')} / {yesno('right_reversing')}"),
    ]
    return left, right


def draw_dashboard(pygame, canvas, fonts, data, controls):
    title_font, font, small, big = fonts
    canvas.fill((18, 23, 31))
    white, muted, cyan = (231, 237, 244), (159, 177, 193), (102, 201, 239)
    amber, red, green = (249, 195, 105), (255, 126, 126), (129, 218, 169)

    def text(value, pos, color=white, face=None):
        canvas.blit((face or font).render(str(value), True, color), pos)

    text("ROBOT CONTROL  /  ToF DIAGNOSTICS", (24, 18), cyan, title_font)
    text(controls["pad_name"][:60], (24, 53), muted, small)
    text("ENABLED" if controls["armed"] else "Release LT/RT; center stick; wait 2s",
         (720, 22), green if controls["armed"] else amber)
    text(f"Diff max {fmt(data, 'diff_allowance_pct')}% | "
         f"Requested {fmt(data, 'requested_diff_pct')}% | "
         f"Shift {fmt(data, 'mix_mean_shift_pct')}%", (650, 53), muted, small)
    text(f"LT {controls['lt']:+.3f}    RT {controls['rt']:+.3f}    Left X {controls['x']:+.3f}",
         (24, 87))
    text(f"Throttle {controls['throttle']:+.1f}%    Steering {controls['steering']:+.1f}%",
         (650, 87))
    text(f"Before ToF: L {fmt(data,'left_mixed',1)}% / R {fmt(data,'right_mixed',1)}% duty", (24, 120), muted, small)
    text(f"Targets: L {fmt(data,'left_target',1)}% / R {fmt(data,'right_target',1)}%", (500, 120), muted, small)
    text(f"PWM output: L {fmt(data,'left_out',1)}% / R {fmt(data,'right_out',1)}%", (875, 120), cyan, small)

    have = data.get("frame", 0) > 0
    stale = not have or data.get("age_ms", -1) >= data.get("sensor_timeout_ms", 200)
    age = controls["telemetry_age"]
    if age >= 1: stale = True
    distance = f"{data['range_mm']} mm" if have else "-- mm"
    text(distance, (24, 162), red if stale else cyan, big)
    text("Last sensor-reported distance" + ("  [STALE]" if stale else ""), (270, 180), muted, small)
    text("QUALITY CHECKS / LINK", (664, 175), cyan, title_font)

    left, right = diagnostic_rows(data)
    for column, rows in enumerate((left, right)):
        x = 24 + column*640
        for i, (label, value) in enumerate(rows):
            y = 230 + i*30
            if i % 2 == 0:
                pygame.draw.rect(canvas, (27, 34, 44), (x-5, y-4, 604, 29), border_radius=3)
            text(label, (x, y), muted, small)
            color = red if value == "FAIL" else green if value == "PASS" else white
            # Long values use two-line cells only for range status, which has a short label.
            rendered = small.render(str(value), True, color)
            canvas.blit(rendered, (x+599-rendered.get_width(), y))

    banner = "Bench policy ON: an uncertain reading can permit motion. Sensor status 0 is not independent proof of accuracy."
    if not data.get("bench_clear"):
        banner = "Sensor status and software acceptance are separate. Passing checks does not independently verify the real distance."
    text(banner, (24, 786), amber, small)
    text(f"HTTP {controls['latency_ms']:.0f} ms | telemetry received {age:.2f} s ago | "
         f"ESP uptime {fmt(data,'ms')} ms | Esc stops/exits", (24, 821), muted, small)
    text(controls["log_label"], (24, 853), cyan, small)


class TelemetryLog:
    def __init__(self, path):
        self.file = open(path, "w", newline="", encoding="utf-8")
        self.writer = None
        self.last_ms = None

    def write(self, data):
        if not data.get("ready") or data.get("ms") == self.last_ms:
            return
        if self.writer is None:
            self.writer = csv.DictWriter(self.file, fieldnames=["pc_time_s"] + sorted(data))
            self.writer.writeheader()
        self.writer.writerow({"pc_time_s": time.time(), **data})
        self.file.flush()
        self.last_ms = data["ms"]

    def close(self):
        self.file.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="192.168.4.1")
    parser.add_argument("--http-port", type=int, default=80)
    parser.add_argument("--controller", type=int, default=0)
    parser.add_argument("--steer-axis", type=int, default=0, help="Left-stick X axis (default 0)")
    parser.add_argument("--invert-steer", action="store_true", help="Reverse the left/right stick mapping")
    parser.add_argument("--log", help="Optional CSV path; records received telemetry snapshots")
    args = parser.parse_args()
    if not 1 <= args.http_port <= 65535 or args.steer_axis < 0:
        parser.error("Invalid HTTP port or steering axis")
    os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"
    try:
        import pygame
    except ImportError as exc:
        raise SystemExit("Install: py -m pip install pygame") from exc

    link, log = None, None
    pygame.init()
    try:
        count = pygame.joystick.get_count()
        if not 0 <= args.controller < count:
            raise RuntimeError(f"Found {count} controller(s); connect one or check --controller.")
        pad = pygame.joystick.Joystick(args.controller)
        if pad.get_numaxes() <= max(REVERSE_AXIS, FORWARD_AXIS, args.steer_axis):
            raise RuntimeError("Controller lacks a selected trigger/steering axis.")
        print(f"Controller: {pad.get_name()}; left-stick X axis: {args.steer_axis}")
        screen = pygame.display.set_mode((1280, 900), pygame.RESIZABLE)
        canvas = pygame.Surface((1280, 900))
        pygame.display.set_caption("Wi-Fi differential drive and ToF diagnostics - Esc stops")
        fonts = tuple(pygame.font.Font(None, size) for size in (29, 26, 22, 54))
        clock = pygame.time.Clock()
        link = RobotWiFi(args.host, args.http_port)
        start = time.monotonic()
        data = link.send(0, 0)
        latency_ms = (time.monotonic()-start)*1000
        print(f"Connected to {args.host}. Release BOTH triggers and CENTER the left stick to enable.")
        if args.log:
            log = TelemetryLog(args.log)
            log.write(data)
        armed = False
        start_time = next_send = last_status_time = time.monotonic()
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    running = False
                elif event.type == pygame.JOYDEVICEREMOVED and event.instance_id == pad.get_instance_id():
                    raise RuntimeError("Controller disconnected; stopping both motors.")
            if not running: break
            lt, rt, x = pad.get_axis(REVERSE_AXIS), pad.get_axis(FORWARD_AXIS), pad.get_axis(args.steer_axis)
            now = time.monotonic()
            if not armed and now-start_time >= 2 and neutral_for_startup(lt, rt, x, args.invert_steer):
                armed = True
            throttle = throttle_percent(lt, rt) if armed else 0.0
            steering = steering_percent(x, args.invert_steer) if armed else 0.0
            if now >= next_send:
                data = link.send(throttle, steering)
                last_status_time = time.monotonic()
                latency_ms = (last_status_time-now)*1000
                next_send = max(now+1/SEND_HZ, last_status_time)
                if log: log.write(data)
            controls = dict(pad_name=pad.get_name(), armed=armed, lt=lt, rt=rt, x=x,
                            throttle=throttle, steering=steering, latency_ms=latency_ms,
                            telemetry_age=time.monotonic()-last_status_time,
                            log_label=f"Logging: {args.log}" if args.log else
                            "To save diagnostics: py controller_wifi.py --log tof_log.csv")
            draw_dashboard(pygame, canvas, fonts, data, controls)
            width, height = screen.get_size()
            scale = min(width/1280, height/900)
            size = (max(1, int(1280*scale)), max(1, int(900*scale)))
            screen.fill((10, 13, 18))
            screen.blit(pygame.transform.smoothscale(canvas, size), ((width-size[0])//2, (height-size[1])//2))
            pygame.display.flip()
            clock.tick(60)
    except KeyboardInterrupt:
        print("Stopping both motors.")
    except (RuntimeError, ValueError, pygame.error, http.client.HTTPException, OSError) as exc:
        print(f"Stopped: {exc}")
        print("Check Wi-Fi, matching firmware/Python versions, and controller axes. Restart with triggers released and stick centered.")
        return 1
    finally:
        if link: link.stop()
        if log: log.close()
        pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
