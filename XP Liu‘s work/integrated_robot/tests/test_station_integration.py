"""Exercise the real PC station loop with a scripted LAN, controller and camera."""
import contextlib
import io
import json
import math
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from control import DriveStation, Intent
from navigation import Geometry, Observation, Tuning


def tof_sample(mm, **changes):
    return {"state": "valid", "status": 0, "mm": mm, "age_ms": 20, "signal_kcps": 4000,
            "ambient_kcps": 30, "sigma_mm": 5, **changes}


class Mainboard:
    def __init__(self, clock):
        self.clock = clock
        self.boot_id = "boot1"
        self.boot_at = clock.now
        self.token = None
        self.deadline = 0
        self.safety_seq = self.operator_seq = 0
        self.healthy = self.online = True
        self.reason = self.last_stop = "startup"
        self.requests = []
        self.applied = []
        self.counter = 0
        self.tof = [tof_sample(450), tof_sample(450)]

    def halt(self, reason):
        self.token = None
        self.last_stop = reason

    def fault(self):
        self.healthy = False
        self.safety_seq += 1
        self.reason = "driver fault"
        self.halt(self.reason)

    def operator_stop(self):
        self.operator_seq += 1
        self.safety_seq += 1
        self.reason = "operator stop"
        self.halt(self.reason)

    def reboot(self):
        self.boot_id = "boot2"
        self.boot_at = self.clock.now
        self.safety_seq = 0
        self.reason = "none"
        self.halt("startup")
        # The firmware persists operator_seq across a power cycle.

    def request(self, host, path, *, fields=None, timeout=0.3):
        now = self.clock.now
        if self.token is not None and now >= self.deadline:
            self.halt("command timeout")
        if not self.online:
            raise OSError("test Wi-Fi outage")
        self.requests.append((now, path, dict(fields or {})))
        self.clock.now += 0.004
        if path == "/arm":
            assert self.token is None and self.healthy
            assert fields == {"boot_id": self.boot_id, "safety_seq": self.safety_seq}
            self.counter += 1
            self.token = f"{self.counter:08x}"
            self.deadline = now + 0.45
            return self.token
        if path == "/stop":
            if fields.get("token") == self.token:
                self.halt("stop command")
            return "Stopped"
        if path == "/drive":
            if not self.healthy or self.token is None or fields["token"] != self.token:
                raise RuntimeError("HTTP 409 drive unavailable")
            assert fields.get("feedback") == 1
            self.deadline = now + 0.45
            self.applied.append((now - 100, fields["left"], fields["right"]))
        else:
            assert path in ("/odom", "/status")
        return json.dumps({
            "api": 2, "boot_id": self.boot_id, "uptime_ms": int((now - self.boot_at) * 1000),
            "encoders": [12, -12], "safety_seq": self.safety_seq,
            "operator_stop_seq": self.operator_seq, "driver_ok": self.healthy,
            "armed": self.token is not None, "battery_mv": 7350, "last_stop": self.last_stop,
            "safety_reason": self.reason, "drive_available": True, "last_fault_mask": 1,
            "tof": self.tof,
        })


class StationRun:
    """Monotonic clock + the Event interface used by the production worker."""
    def __init__(self, scenario, duration=5):
        self.now = 100.0
        self.scenario = scenario
        self.duration = duration
        self.board = Mainboard(self)
        self.camera = SimpleNamespace(picture=None, settings=SimpleNamespace(changing_resolution=False, data={}))
        self.station = DriveStation("board", self.camera, Geometry(), Tuning())
        self.station.closed = self
        self.transitions = []

    @property
    def elapsed(self):
        return self.now - 100.0

    def is_set(self):
        return self.elapsed >= self.duration

    def wait(self, seconds):
        self.now += seconds
        self.scenario(self)
        self.transitions.append((self.now, self.station.report))
        return self.is_set()

    def set_intent(self, y=40, mode="Manual", epoch=1, resume_seq=0, *, x=0):
        self.station.intent = Intent(epoch, mode, self.now, x, y, resume_seq)

    def set_fresh_tag(self):
        self.camera.picture = SimpleNamespace(
            key=("camera1", 1, round(1000 * self.elapsed)),
            observation=Observation(self.now - .025, .70, 0., .70),
        )

    def run(self):
        self.scenario(self)
        with (patch("control.time.monotonic", side_effect=lambda: self.now),
              patch("control.request", side_effect=self.board.request),
              contextlib.redirect_stdout(io.StringIO())):
            self.station.run()
        return [(t - 100, path, fields) for t, path, fields in self.board.requests]


class StationIntegrationTests(unittest.TestCase):
    def assert_slew_limited(self, applied):
        self.assertTrue(applied)
        for _, left, right in applied:
            for duty in (left, right):
                self.assertTrue(duty == 0 or 30 <= abs(duty) <= 90, duty)

        def ramped_duty(duty):
            # Only duty above the breakaway step consumes ramp time.
            return math.copysign(max(0, abs(duty) - 30), duty)

        for before, after in zip(applied, applied[1:]):
            # Integer wire commands can move a step across a rounding boundary.
            maximum_change = 250 * (after[0] - before[0]) + 1.00001
            for start, end in zip(before[1:], after[1:]):
                self.assertLessEqual(abs(ramped_duty(end) - ramped_duty(start)), maximum_change)

    def assert_stop_on_tof_change(self, records, changed_at):
        # The request carrying the new ranges may already have applied a wheel command.
        index = next(i for i, (t, path, _) in enumerate(records)
                     if t >= changed_at and path in ("/drive", "/odom"))
        t, path, fields = next(r for r in records[index+1:] if r[1] in ("/drive", "/stop"))
        self.assertLess(t - records[index][0], .15)
        if path == "/drive":
            self.assertEqual((fields["left"], fields["right"]), (0, 0))

    def test_delayed_reply_keeps_encoder_sample_near_its_board_timestamp(self):
        run = StationRun(lambda _: None)
        for before, uptime, arrival in ((100., 4002, 100.004), (100.050, 4052, 100.300)):
            raw = json.loads(run.board.request("board", "/odom"))
            raw["uptime_ms"] = uptime
            with patch("control.time.monotonic", return_value=arrival):
                run.station._feedback(json.dumps(raw), before)
        self.assertAlmostEqual(run.station.nav.odom_time, 100.049, places=3)

    def test_link_reconnect_uses_current_held_manual_input_without_camera(self):
        for resumed_throttle in (40, -60, 0):
            with self.subTest(resumed_throttle=resumed_throttle):
                def scenario(run):
                    run.board.online = not (1.2 <= run.elapsed < 2.0)
                    run.set_intent(40 if run.elapsed < 1.5 else resumed_throttle)

                records = StationRun(scenario).run()
                before = [f["left"] for t, path, f in records if path == "/drive" and t < 1.2]
                after = [(f["left"], f["right"]) for t, path, f in records if path == "/drive" and t >= 2]
                self.assertIn(40, before)
                if resumed_throttle:
                    self.assertTrue(after)
                    self.assertEqual(after[0], (0, 0))
                    self.assertEqual(abs(after[1][0]), 30)
                    self.assertTrue(all(l == r and 0 <= l/resumed_throttle <= 1 for l, r in after))
                    self.assertEqual(after[-1], (resumed_throttle, resumed_throttle))
                else:
                    self.assertEqual(after, [])

    def test_cleared_driver_trip_resumes_held_input_and_active_fault_blocks_motion(self):
        for clears in (True, False):
            with self.subTest(clears=clears):
                def scenario(run):
                    if run.elapsed >= 1.25 and not run.board.safety_seq:
                        run.board.fault()
                    if clears and run.elapsed >= 1.8:
                        run.board.healthy = True
                    run.set_intent()

                run = StationRun(scenario)
                run.run()
                drives = [t for t, left, right in run.board.applied]
                self.assertTrue(any(t < 1.25 for t in drives))
                self.assertFalse(any(1.25 <= t < 1.8 for t in drives))
                resumed = [t for t in drives if t >= 1.8]
                self.assertEqual(bool(resumed), clears)
                if clears:
                    self.assertGreater(resumed[0], 2.2)  # Healthy feedback dwell.

    def test_web_stop_stays_latched_across_epoch_until_operator_explicitly_resumes(self):
        def scenario(run):
            if run.elapsed >= 1.25 and not run.board.operator_seq:
                run.board.operator_stop()
            run.set_intent(epoch=2 if run.elapsed >= 2.0 else 1, resume_seq=int(run.elapsed >= 3.0))

        records = StationRun(scenario).run()
        drives = [t for t, path, f in records if path == "/drive"]
        self.assertTrue(any(t < 1.25 for t in drives))
        # A command already in flight can be rejected before the new seq is read.
        self.assertFalse(any(1.4 < t < 3 for t in drives))
        self.assertTrue(any(t >= 3 for t in drives))
        self.assertFalse(any(1.25 <= t < 3 for t, path, _ in records if path == "/arm"))

    def test_stop_while_odom_in_flight_requires_a_later_resume(self):
        raced = False
        def scenario(run):
            presses = int(raced) + int(run.elapsed >= 3.1)
            run.set_intent(40 if raced else 0, epoch=1+presses, resume_seq=presses)

        run = StationRun(scenario)
        serve = run.board.request
        def request(host, path, **kwargs):
            nonlocal raced
            if path == "/odom" and run.elapsed >= 1.2 and not raced:
                # A was pressed after this cycle read its intent. The web Stop
                # happened next, before the firmware sampled this response.
                raced = True
                scenario(run)
                run.board.operator_stop()
            return serve(host, path, **kwargs)

        with patch.object(run.board, "request", side_effect=request):
            records = run.run()
        self.assertTrue(raced)
        self.assertFalse(any(path == "/arm" and t < 3.1 for t, path, _ in records))
        self.assertTrue(any(t >= 3.1 for t, _, _ in run.board.applied))

    def test_reboot_during_outage_preserves_whether_operator_stopped(self):
        for stopped in (False, True):
            with self.subTest(stopped_during_outage=stopped):
                def scenario(run):
                    run.board.online = not (1.2 <= run.elapsed < 2.0)
                    if not run.board.online and run.board.boot_id == "boot1":
                        if stopped:
                            run.board.operator_stop()
                        run.board.reboot()
                    pressed = int(run.elapsed >= 4.1)
                    run.set_intent(40, epoch=1+pressed, resume_seq=pressed)

                run = StationRun(scenario, 5.4)
                records = run.run()
                self.assertEqual(run.board.boot_id, "boot2")
                self.assertTrue(any(t < 1.2 for t, _, _ in run.board.applied))
                auto_rearms = [f for t, p, f in records if 2 <= t < 4.1 and p == "/arm"]
                self.assertEqual(bool(auto_rearms), not stopped)
                self.assertTrue(all(f["boot_id"] == "boot2" for f in auto_rearms))
                pre_resume = [t for t, _, _ in run.board.applied if 2 <= t < 4.1]
                self.assertEqual(bool(pre_resume), not stopped)
                self.assertTrue(any(t >= 4.1 for t, _, _ in run.board.applied))

    def test_manual_neutral_ramps_both_wheels_to_zero_then_releases_the_board(self):
        def scenario(run):
            run.set_intent(100 if run.elapsed < 2 else 0)

        run = StationRun(scenario, 3.5)
        requests = run.run()
        moves = run.board.applied
        self.assert_slew_limited(moves)
        self.assertEqual(moves[0][1:], (0, 0))
        self.assertEqual(moves[1][1:], (30, 30))
        self.assertTrue(all(l == r for _, l, r in moves))
        rising = [(t, l) for t, l, _ in moves if t < 2]
        falling = [(t, l) for t, l, _ in moves if t >= 2]
        self.assertEqual(rising[-1][1], 90)
        self.assertEqual(falling[-1][1], 0)
        self.assertEqual(sorted(v for t, v in rising), [v for t, v in rising])
        self.assertEqual(sorted((v for t, v in falling), reverse=True), [v for t, v in falling])
        self.assertGreaterEqual(next(t for t, v in rising if v == 90) - rising[1][0], .24 - 1/250)
        self.assertGreaterEqual(falling[-1][0] - rising[-1][0], .24 - 1/250)
        stops = [t for t, path, _ in requests if path == "/stop"]
        self.assertEqual(len(stops), 1)
        self.assertLess(moves[-1][0], stops[0])

    def test_manual_low_inputs_start_each_requested_wheel_and_keep_zero_at_rest(self):
        def scenario(run):
            if run.elapsed < 1 or run.elapsed >= 3:
                run.set_intent(0)
            elif run.elapsed < 2:
                run.set_intent(y=5, x=5)   # Mixed targets +10/0.
            else:
                run.set_intent(y=-5, x=5)  # Mixed targets 0/-10.

        run = StationRun(scenario, 4)
        requests = run.run()
        powers = [pair[1:] for pair in run.board.applied]
        self.assertEqual(powers[0], (0, 0))
        self.assertEqual(powers[1], (30, 0))
        self.assertIn((0, -30), powers)
        self.assertEqual(powers[-1], (0, 0))
        self.assertTrue(set(powers) <= {(0, 0), (30, 0), (0, -30)})
        self.assertFalse(any(t < 1 and path == "/arm" for t, path, _ in requests))

    def test_reversing_one_manual_wheel_passes_through_joint_zero_with_cap(self):
        def scenario(run):
            if run.elapsed < 2:
                run.set_intent(y=80, x=20)  # Raw 100/60, capped proportionally to 90/54.
            else:
                run.set_intent(y=0, x=-100)  # Reverse the left wheel, keep the right forward.

        run = StationRun(scenario, 4.5)
        run.run()
        self.assert_slew_limited(run.board.applied)
        powers = [(l, r) for _, l, r in run.board.applied]
        self.assertIn((90, 54), powers)
        reversed_at = next(i for i, (l, r) in enumerate(powers) if l < 0)
        self.assertEqual(powers[reversed_at-1], (0, 0))
        self.assertEqual(powers[-1], (-90, 90))

    def test_explicit_stop_and_stale_gamepad_cut_power_without_a_deceleration_tail(self):
        for stop_button in (False, True):
            with self.subTest(stop_button=stop_button):
                def scenario(run):
                    if run.elapsed < 2:
                        run.set_intent(100)
                    elif stop_button:
                        run.set_intent(100, "Stopped", 2)
                    else:
                        # Simulate a gamepad input loop which has already stalled.
                        run.station.intent = Intent(1, "Manual", run.now-.5, 0, 100)

                run = StationRun(scenario, 3)
                requests = run.run()
                before = [(t, path, f) for t, path, f in requests if t < 2 and path == "/drive"]
                self.assertEqual((before[-1][2]["left"], before[-1][2]["right"]), (90, 90))
                after = [(t, path) for t, path, _ in requests if t >= 2 and path in ("/drive", "/stop", "/arm")]
                self.assertEqual([path for _, path in after], ["/stop"])
                self.assertLess(after[0][0] - 2, .1)

    def test_video_loss_during_auto_cuts_power_immediately(self):
        def scenario(run):
            run.set_intent(0, "Auto")
            if run.elapsed < 2:
                stamp = run.now - .025
                run.camera.picture = SimpleNamespace(
                    key=("camera1", 1, round(1000*run.elapsed)),
                    observation=Observation(stamp, .70, 0, .70),
                )
            else:
                run.camera.picture = None

        run = StationRun(scenario, 3)
        requests = run.run()
        self.assertTrue(any((l, r) == (90, 90) for t, l, r in run.board.applied if t < 2))
        after = [(t, path) for t, path, _ in requests if t >= 2 and path in ("/drive", "/stop", "/arm")]
        self.assertEqual([path for _, path in after], ["/stop"])
        self.assertLess(after[0][0] - 2, .1)

    def test_close_tof_on_either_side_backs_up_then_holds_if_that_sensor_goes_blind(self):
        for side, bad in ((0, {"age_ms": 2000}), (1, {"sigma_mm": 80})):
            with self.subTest(side=side):
                def scenario(run):
                    run.set_intent(0, "Auto")
                    run.set_fresh_tag()
                    # An unqualified short return on the other side cannot authorize reverse.
                    run.board.tof[1-side] = tof_sample(80, signal_kcps=10)
                    if run.elapsed < 2:
                        sample = tof_sample(450)
                    elif run.elapsed < 3.5:
                        sample = tof_sample(150)
                    elif run.elapsed < 5:
                        sample = tof_sample(151, **bad)
                    else:
                        sample = tof_sample(151)
                    run.board.tof[side] = sample

                run = StationRun(scenario, 6.8)
                records = run.run()
                self.assert_stop_on_tof_change(records, 2)
                self.assert_stop_on_tof_change(records, 3.5)
                moves = run.board.applied
                self.assertIn((90, 90), [(l, r) for t, l, r in moves if t < 2])
                self.assertTrue(all(l >= 0 and r >= 0 for t, l, r in moves if t < 2))
                backing = [(l, r) for t, l, r in moves if 2.2 <= t < 3.5]
                self.assertIn((-45, -45), backing)
                self.assertTrue(all(-45 <= l == r <= 0 for l, r in backing))
                self.assertFalse(any(l or r for t, l, r in moves if 3.7 <= t < 5))
                self.assertIn((90, 90), [(l, r) for t, l, r in moves if t >= 5])

    def test_each_sensor_that_triggered_must_give_fresh_clearance_before_tag_following(self):
        def scenario(run):
            run.set_intent(0, "Auto")
            run.set_fresh_tag()
            if run.elapsed < 2:
                run.board.tof = [tof_sample(130), tof_sample(450)]
            elif run.elapsed < 3:
                run.board.tof = [tof_sample(250, signal_kcps=50), tof_sample(120)]
            elif run.elapsed < 4:
                run.board.tof = [tof_sample(250, signal_kcps=50), tof_sample(180)]
            else:
                run.board.tof = [tof_sample(190), tof_sample(180)]

        run = StationRun(scenario, 5.8)
        records = run.run()
        self.assert_stop_on_tof_change(records, 3)
        moves = run.board.applied
        for start, end in ((.6, 2), (2.2, 3)):
            self.assertIn((-45, -45), [(l, r) for t, l, r in moves if start <= t < end])
        self.assertFalse(any(l > 0 or r > 0 for t, l, r in moves if t < 4))
        self.assertFalse(any(l or r for t, l, r in moves if 3.2 <= t < 4))
        self.assertIn((90, 90), [(l, r) for t, l, r in moves if t >= 4])

    def test_trusted_clearance_stops_reverse_before_reusing_pre_clearance_video(self):
        def scenario(run):
            run.set_intent(0, "Auto")
            if run.elapsed < 1.95 or run.elapsed >= 3.0:
                run.set_fresh_tag()
            run.board.tof[0] = tof_sample(150 if run.elapsed < 2 else 151)

        run = StationRun(scenario, 4.5)
        records = run.run()
        self.assert_stop_on_tof_change(records, 2)
        moves = run.board.applied
        self.assertIn((-45, -45), [(l, r) for t, l, r in moves if t < 2])
        self.assertFalse(any(l or r for t, l, r in moves if 2.15 <= t < 3))
        self.assertIn((90, 90), [(l, r) for t, l, r in moves if t >= 3])

    def test_manual_takes_control_with_front_tof_still_close(self):
        def scenario(run):
            run.set_fresh_tag()
            run.board.tof = [tof_sample(120), tof_sample(450)]
            if run.elapsed < 2:
                run.set_intent(0, "Auto")
            else:
                run.set_intent(50, "Manual", epoch=2)

        run = StationRun(scenario, 4)
        run.run()
        self.assertIn((-45, -45), [(l, r) for t, l, r in run.board.applied if t < 2])
        self.assertEqual(run.board.applied[-1][1:], (50, 50))

    def test_station_reports_encoder_stall_with_board_online_and_manual_available(self):
        def scenario(run):
            if run.elapsed >= 6:
                run.set_intent(45, "Manual", epoch=2)
            else:
                run.set_intent(0, "Auto")
                run.camera.picture = SimpleNamespace(key=("camera1", 1, round(1000 * run.elapsed)),
                                                     observation=Observation(run.now - .025))

        run = StationRun(scenario, 7.5)  # This board replies with fixed encoder counts.
        run.run()
        reports = [report for _, report in run.transitions if report.nav_state == "SCAN_STALLED"]
        self.assertTrue(reports)
        self.assertEqual(reports[-1].wheels, (0, 0))
        self.assertIn("2/7", reports[-1].message)
        self.assertIn("encoder", reports[-1].message)
        self.assertIn("60.0°", reports[-1].message)
        self.assertEqual(run.board.applied[-1][1:], (45, 45))

    def test_entering_auto_near_an_obstacle_stops_manual_motion_and_backs_up_without_a_tag(self):
        def scenario(run):
            run.board.tof[0] = tof_sample(125)
            if run.elapsed < 2:
                run.set_intent(90)
            else:
                run.set_intent(0, "Auto", epoch=2)
            if run.elapsed < 3:
                run.camera.picture = SimpleNamespace(key=("camera1", 1, round(1000 * run.elapsed)),
                                                     observation=Observation(run.now - .025))

        run = StationRun(scenario, 4.5)
        records = run.run()
        self.assertEqual(next(p for t, p, _ in records if t >= 2 and p in ("/drive", "/stop")), "/stop")
        self.assertIn((-45, -45), [(l, r) for t, l, r in run.board.applied if 2 <= t < 3])
        # Old video cannot authorize continued reverse even while the front range stays close.
        self.assertFalse(any(l or r for t, l, r in run.board.applied if t >= 3.4))

    def test_mode_transfers_ramp_down_and_release_old_session_before_new_commands(self):
        def scenario(run):
            if run.elapsed < 2:
                run.set_intent(100)
            elif run.elapsed < 4.5:
                run.set_intent(0, "Auto", 2)
            else:
                run.set_intent(-100, "Manual", 3)
            stamp = run.now - 0.025
            run.camera.picture = SimpleNamespace(
                key=("camera1", 1, round(1000 * run.elapsed)),
                observation=Observation(stamp, 0.70, 30.0, 0.70 / math.cos(math.radians(30))),
            )

        run = StationRun(scenario, 6.5)
        records = run.run()
        self.assertEqual(run.board.counter, 3)
        sessions = []
        for stamp, path, fields in records:
            if path == "/arm":
                sessions.append([])
            elif path in ("/drive", "/stop"):
                sessions[-1].append((stamp, path, fields))
        for index, (session, peak) in enumerate(zip(sessions, ((90, 90), (30, 90), (-90, -90)))):
            with self.subTest(session=index):
                self.assertEqual(session[-1][1], "/stop")
                self.assertTrue(all(p == "/drive" for _, p, _ in session[:-1]))
                self.assertTrue(all(f["token"] == f"{index+1:08x}" for _, _, f in session))
                moves = [(t, f["left"], f["right"]) for t, _, f in session[:-1]]
                self.assert_slew_limited(moves)
                powers = [(left, right) for _, left, right in moves]
                self.assertEqual(powers[0], (0, 0))
                self.assertEqual(powers[1], (-30, -30) if index == 2 else (30, 30))
                self.assertIn(peak, powers)
                if index < 2:
                    self.assertEqual(powers[-1], (0, 0))
                else:
                    self.assertEqual(powers[-1], peak)


if __name__ == "__main__":
    unittest.main()
