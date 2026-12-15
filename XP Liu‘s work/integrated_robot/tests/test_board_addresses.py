"""Run address checks against HTTP replies from the board firmwares."""
import io
import json
import sys
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import boards
from control import DriveStation, Intent
from navigation import Geometry, Tuning


MOTOR_IP = "192.0.2.35"
CAMERA_IP = "192.0.2.107"
MOTOR = {"api": 2, "boot_id": "0011223344556677", "uptime_ms": 1600,
         "encoders": [46, -52], "motion": "stopped", "run": 0, "pwm": [0, 0],
         "armed": False, "drive_available": True, "battery_mv": 7350,
         "driver_ok": True, "last_stop": "startup", "safety_reason": "none",
         "safety_seq": 0, "operator_stop_seq": 0, "last_fault_mask": 0, "tof": []}
CAMERA = {"fw": "integrated-camera-1", "boot_id": "8899aabbccddeeff",
          "uptime_ms": 1200, "resolution": "vga", "camera_ok": True, "target_fps": 12}
LEGACY_MOTOR = {k: MOTOR[k] for k in ("motion", "run", "pwm", "encoders", "battery_mv",
                                       "driver_ok", "last_stop", "tof")}
LEGACY_MOTOR["mac"] = "00:11:22:33:44:55"


class BoardAddressTests(unittest.TestCase):
    def setUp(self):
        self.routes = {(MOTOR_IP, 80, "/status"): MOTOR, (MOTOR_IP, 80, "/odom"): MOTOR,
                       (CAMERA_IP, 80, "/status"): CAMERA}
        def connect(host, *, timeout):
            ip, separator, port = host.partition(":")
            conn = Mock()
            def request(method, path, body=None, headers=None):
                self.assertEqual(method, "GET")
                self.assertIsNone(body)
                result = self.routes.get((ip, int(port) if separator else 80, path))
                if isinstance(result, Exception):
                    raise result
                reply = Mock(status=404 if result is None else 200, reason="Not Found" if result is None else "OK")
                reply.read.return_value = b"Not Found" if result is None else json.dumps(result).encode()
                conn.getresponse.return_value = reply
            conn.request.side_effect = request
            return conn
        patcher = patch("transport.http.client.HTTPConnection", side_effect=connect)
        patcher.start()
        self.addCleanup(patcher.stop)

    def check(self, result):
        with redirect_stdout(io.StringIO()):
            return boards.check_boards(result)

    def assert_roles(self, result, swapped):
        self.assertEqual((result.bot, result.camera, result.swapped), (MOTOR_IP, CAMERA_IP, swapped))
        self.assertEqual((result.motor_probe.kind, result.camera_probe.kind), ("motor", "camera"))
        self.assertTrue(self.check(result))

    def test_correct_and_reversed_addresses(self):
        self.assert_roles(boards.resolve_boards(MOTOR_IP, CAMERA_IP), False)
        self.assert_roles(boards.resolve_boards(CAMERA_IP, MOTOR_IP), True)

    def test_check_distinguishes_distance_only_firmware_from_unavailable_sensor(self):
        for record, message in (({"state": "valid", "mm": 130, "status": 0, "age_ms": 10},
                                 "Front ToF backup unavailable"),
                                ({"state": "waiting", "mm": None, "signal_kcps": None,
                                  "ambient_kcps": None, "sigma_mm": None}, "provides front ToF quality data")):
            with self.subTest(message=message):
                self.routes[(MOTOR_IP, 80, "/odom")] = MOTOR | {"tof": [record, record]}
                pair = boards.resolve_boards(MOTOR_IP, CAMERA_IP)
                output = io.StringIO()
                with redirect_stdout(output):
                    self.assertTrue(boards.check_boards(pair))
                self.assertIn(message, output.getvalue())

    def test_reversed_addresses_keep_nondefault_port_with_camera(self):
        self.routes[(CAMERA_IP, 8080, "/status")] = self.routes.pop((CAMERA_IP, 80, "/status"))
        self.assert_roles(boards.resolve_boards(CAMERA_IP, MOTOR_IP, camera_port=8080), True)

    def test_legacy_motor_is_identified_and_fails_drive_check(self):
        self.routes[(MOTOR_IP, 80, "/status")] = LEGACY_MOTOR
        del self.routes[(MOTOR_IP, 80, "/odom")]
        result = boards.resolve_boards(MOTOR_IP, CAMERA_IP)
        self.assertEqual(result.motor_probe.kind, "legacy_motor")
        self.assertFalse(self.check(result))

    def test_unrelated_http_404_is_distinct_from_unreachable(self):
        del self.routes[(MOTOR_IP, 80, "/status")]
        probe = boards.probe_status(MOTOR_IP)
        self.assertEqual(probe.kind, "unknown")
        self.assertIn("404", probe.detail)
        self.routes[(MOTOR_IP, 80, "/status")] = TimeoutError("timed out")
        probe = boards.probe_status(MOTOR_IP)
        self.assertEqual(probe.kind, "unreachable")
        self.assertIn("timed out", probe.detail)

    def test_integrated_status_still_requires_real_odometry_endpoint(self):
        del self.routes[(MOTOR_IP, 80, "/odom")]
        result = boards.resolve_boards(MOTOR_IP, CAMERA_IP)
        self.assertEqual(result.motor_probe.kind, "motor")
        self.assertFalse(self.check(result))

    def test_driver_shows_endpoint_and_identifies_device_after_404(self):
        self.routes[(MOTOR_IP, 80, "/status")] = LEGACY_MOTOR
        del self.routes[(MOTOR_IP, 80, "/odom")]
        for host, guidance in ((MOTOR_IP, "esp32bot/esp32bot.ino"), (CAMERA_IP, "group55-bot")):
            with self.subTest(host=host):
                station = DriveStation(host, None, Geometry(), Tuning())
                station.intent = Intent(1, "Manual", time.monotonic(), y=70)
                with (patch.object(station.closed, "wait", side_effect=lambda _: station.closed.set()),
                      redirect_stdout(io.StringIO())):
                    station.run()
                self.assertIn(f"{host}/odom", station.report.message)
                self.assertIn("404", station.report.message)
                self.assertIn(guidance, station.report.message)
                self.assertEqual(station.report.wheels, (0, 0))


if __name__ == "__main__":
    unittest.main()
