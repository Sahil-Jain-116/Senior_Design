"""Manual control tests use explicit input samples, not the physical controller."""
import ctypes
import unittest
from gamepad import XInputState, deadzone, normalize_axis
from model import Config
from simulation import Simulation


def pad(x=0.,y=0.,rb=False,b=False,connected=True,rt=0.,lt=0.):
    return {'connected':connected,'axes':[x,y,0.,0.],'buttons':{'rb':rb,'b':b,'start':False},'triggers':[lt,rt],'packet':1}


class GamepadTests(unittest.TestCase):
    def test_native_layout_and_deadzone(self):
        self.assertEqual(ctypes.sizeof(XInputState),16)
        self.assertEqual(normalize_axis(-32768),-1)
        self.assertEqual(normalize_axis(32767),1)
        self.assertEqual(deadzone(.1,.15),0)
        self.assertAlmostEqual(deadzone(-1,.15),-1)

    def test_center_required_and_button_free_wheel_mapping(self):
        s=Simulation(Config(scenario='gamepad'))
        s.set_gamepad(pad(rt=1))
        self.assertEqual(s.leader_request(),[0,0])
        s.set_gamepad(pad())
        s.set_gamepad(pad(rt=1))
        self.assertEqual(s.leader_request(),[.06,.06])
        s.set_gamepad(pad(x=1))
        left,right=s.leader_request()
        self.assertGreater(left,0)
        self.assertLess(right,0)
        s.set_gamepad(pad(lt=1))
        self.assertEqual(s.leader_request(),[-.03,-.03])
        s.set_gamepad(pad(rt=1,rb=True))
        self.assertEqual(s.leader_request(),[.06,.06])
        s.set_gamepad(pad(y=.1))
        self.assertEqual(s.leader_request(),[0,0])

    def test_input_expiry_and_pause_disarm(self):
        s=Simulation(Config(scenario='gamepad'))
        s.set_gamepad(pad())
        s.set_gamepad(pad(rt=1))
        s.step(8)
        self.assertEqual(s.leader_request(),[0,0])
        s.disarm_gamepad()
        s.set_gamepad(pad(rt=1))
        self.assertEqual(s.leader_request(),[0,0])
        s.set_gamepad(pad())
        s.set_gamepad(pad(rt=1))
        self.assertGreater(s.leader_request()[0],0)

    def test_b_and_disconnect_latch_both_robots(self):
        for packet in (pad(b=True),pad(connected=False)):
            with self.subTest(packet=packet):
                s=Simulation(Config(scenario='gamepad'))
                s.set_gamepad(pad())
                s.set_gamepad(packet)
                self.assertTrue(s.control.latched)
                self.assertEqual(s.leader_request(),[0,0])
                s.set_gamepad(pad(rt=1))
                self.assertEqual(s.leader_request(),[0,0])

    def test_no_scripted_motion_in_gamepad_mode(self):
        s=Simulation(Config(scenario='gamepad'))
        initial=[r.pose() for r in s.robots]
        for _ in range(3125):
            s.set_gamepad(pad())
            s.step(2)
        for robot,pose in zip(s.robots,initial):
            for actual,expected in zip(robot.pose(),pose):
                self.assertAlmostEqual(actual,expected,places=12)
        self.assertEqual(s.control.state,'IDLE')
        self.assertIsNone(s.stop_start)
        self.assertFalse(s.park_pass)
        self.assertFalse(s.control.latched)
        self.assertAlmostEqual(s.t,125)
        # Departure alone must not start B; explicit A permission is required.
        s.set_following(True)
        for _ in range(50):
            s.set_gamepad(pad(rt=1))
            s.step(2)
        self.assertTrue(s.control.leader_started)
        self.assertEqual(s.control.state,'FOLLOW')
        self.assertNotEqual(s.robots[1].pose(),initial[1])

    def test_manual_drive_then_automatic_parking(self):
        s=Simulation(Config(scenario='gamepad'))
        s.set_gamepad(pad())
        s.set_following(True)
        for _ in range(400):
            s.set_gamepad(pad(rt=1))
            s.step(2)
        moved=s.robots[0].x
        self.assertGreater(moved,.8)
        for _ in range(800):
            s.set_gamepad(pad())
            s.step(2)
        self.assertTrue(s.park_pass,s.metrics)
        self.assertFalse(s.collision)
        self.assertEqual(s.control.state,'COMPLETE')

    def test_analog_throttle_brake_and_stationary_pivot(self):
        s=Simulation(Config(scenario='gamepad',leader_speed=.30,max_wheel_speed=.50,gamepad_turn_rate=1.2))
        s.set_gamepad(pad())
        s.set_gamepad(pad(rt=.3,y=1))
        partial=s.manual['v']
        self.assertGreater(partial,0)
        self.assertLess(partial,.1)
        s.set_gamepad(pad(y=1))
        self.assertEqual(s.leader_request(),[0,0])
        for direction in (-1,1):
            s.set_gamepad(pad(x=direction))
            left,right=s.leader_request()
            self.assertAlmostEqual(left+right,0)
            self.assertGreater(direction*(left-right),0)
        s.telemetry[0]['v']=.2
        s.set_gamepad(pad(lt=1))
        self.assertEqual(s.manual['v'],0)
        s.telemetry[0]['v']=0
        s.set_gamepad(pad(lt=1))
        self.assertLess(s.manual['v'],0)
        s.set_gamepad(pad(lt=1,rt=1))
        self.assertEqual(s.manual['v'],0)

    def test_follow_toggle_stops_only_b_and_clears_queued_commands(self):
        s=Simulation(Config(scenario='gamepad'))
        s.set_gamepad(pad())
        for _ in range(100):
            s.set_gamepad(pad(rt=1));s.step(2)
        self.assertEqual(s.robots[1].left,0)
        s.set_following(True)
        for _ in range(100):
            s.set_gamepad(pad(rt=1));s.step(2)
        self.assertGreater(s.robots[1].left,0)
        s.set_following(False)
        self.assertFalse(any(q[2]['kind']=='wifi' and q[2]['robot']==1 for q in s.queue))
        for _ in range(50):
            s.set_gamepad(pad(rt=1));s.step(2)
        self.assertLess(abs(s.robots[1].left)+abs(s.robots[1].right),1e-6)
        self.assertGreater(s.robots[0].left,.05)
        self.assertFalse(s.control.latched)
        self.assertIsNone(s.stop_start)

    def test_fivefold_speed_drive_and_park(self):
        s=Simulation(Config(scenario='gamepad',leader_speed=.30,max_wheel_speed=.50,gamepad_turn_rate=1.2))
        s.set_gamepad(pad());s.set_following(True)
        for _ in range(150):
            s.set_gamepad(pad(rt=.6));s.step(2)
        self.assertGreater(s.robots[0].x,.8)
        for _ in range(800):
            s.set_gamepad(pad());s.step(2)
        self.assertFalse(s.collision)
        self.assertTrue(s.park_pass,s.metrics)

    def test_fast_profile_side_and_front_parking(self):
        import math
        for side in (-1,0,1):
            with self.subTest(side=side):
                s=Simulation(Config(scenario='gamepad',leader_speed=.3,max_wheel_speed=.5,gamepad_turn_rate=1.2,camera_drop=0))
                if side==0:
                    s.robots[0].yaw=math.pi
                s.set_gamepad(pad());s.set_following(True)
                phases=((2,pad(rt=.6)),(1.6,pad(x=side)),(40,pad())) if side else ((44,pad()),)
                for seconds,packet in phases:
                    for _ in range(round(seconds/.04)):
                        s.set_gamepad(packet);s.step(2)
                self.assertFalse(s.collision)
                self.assertTrue(s.park_pass,s.metrics)
                self.assertFalse(s.control.latched,s.control.reason)

    def test_recorded_parking_timeout_regression(self):
        import json
        from pathlib import Path
        trace=json.loads((Path(__file__).parent/'fixtures'/'parking_timeout_input.json').read_text())
        s=Simulation(Config(**trace['config']))
        changes=dict(trace['changes']);actions={}
        for tick,enabled in trace['following_changes']:
            actions.setdefault(tick,[]).append(enabled)
        packet=None
        while s.tick<trace['end_tick']:
            for enabled in actions.get(s.tick,[]):
                s.set_following(enabled)
            packet=changes.get(s.tick,packet)
            if s.tick%trace['input_period_ticks']==0:
                s.set_gamepad(packet)
            s.step()
        self.assertFalse(s.collision)
        self.assertFalse(s.control.latched,s.control.reason)
        self.assertEqual(s.control.state,'COMPLETE')
        self.assertTrue(s.park_pass)
        self.assertLess(s.park_time,30)
        self.assertLess(s.metrics['position_error'],.05)
        self.assertLess(s.metrics['heading_error'],5)
        self.assertGreater(s.metrics['stopped_hold'],5)

    def test_invalid_gamepad_config(self):
        for values in ({'gamepad_slot':4},{'gamepad_slot':.5},{'gamepad_deadzone':1},{'gamepad_turn_rate':0}):
            with self.subTest(values=values),self.assertRaises(ValueError):
                Config(**values).validate()

    def test_four_face_parking_after_leader_quarter_turn(self):
        for direction in (-1,1):
            with self.subTest(direction=direction):
                s=Simulation(Config(scenario='gamepad',camera_drop=0))
                s.set_gamepad(pad())
                s.set_following(True)
                spin_seconds=0.
                for seconds,packet in ((2,pad(rt=1)),(3.2,pad(x=direction)),(45,pad())):
                    for _ in range(round(seconds/.04)):
                        s.set_gamepad(packet)
                        s.step(2)
                        b=s.robots[1]
                        if (s.t>5.2 and not s.park_pass and abs((b.left+b.right)/2)<.003
                                and abs((b.right-b.left)/s.cfg.track)>.1):
                            spin_seconds+=.04
                self.assertLess(s.t-s.filter.last_vision,.2)
                self.assertFalse(s.control.latched,s.control.reason)
                self.assertFalse(s.collision)
                self.assertTrue(s.park_pass,s.metrics)
                self.assertLess(spin_seconds,5.)


if __name__=='__main__':
    unittest.main()
