"""Behavior tests: benchmark, failures, packet timing and estimator isolation."""
import inspect
import math
import unittest
import numpy as np
from algorithm import FollowController, RelativeEKF
from model import Config, plate_range, uwb_range, tag_visible
from simulation import Simulation


def run(seconds=48,**kwargs):
    sim=Simulation(Config(**kwargs))
    sim.step(round(seconds/sim.dt))
    return sim


class SimulatorTests(unittest.TestCase):
    def test_parking_benchmark_across_paths(self):
        for name in ('straight','arc','s_curve','stop_go'):
            with self.subTest(scenario=name):
                s=run(scenario=name)
                self.assertFalse(s.collision)
                self.assertTrue(s.park_pass,(name,s.metrics,s.events[-5:]))
                self.assertLessEqual(s.park_time,30)
                self.assertLessEqual(s.metrics['position_error'],.05)
                self.assertLessEqual(s.metrics['heading_error'],5)
                self.assertEqual(s.control.state,'COMPLETE')

    def test_short_occlusion_recovers_without_truth(self):
        s=run(scenario='occlusion')
        self.assertTrue(any(e['state']=='PREDICT' for e in s.events))
        self.assertTrue(s.park_pass)
        self.assertFalse(s.collision)

    def test_strict_mode_latches_and_requires_reset(self):
        s=run(12,scenario='occlusion',policy='strict',camera_drop=0)
        self.assertEqual(s.control.state,'SAFE_STOP')
        self.assertFalse(s.active('vision'))
        self.assertAlmostEqual(s.robots[1].left,0,places=5)

    def test_long_visual_loss_uses_uwb_without_parking_or_latching(self):
        s=run(40,scenario='occlusion',fault_duration=40)
        self.assertIn(s.control.state,('UWB_ALIGN','UWB_FOLLOW'))
        self.assertFalse(s.control.latched,s.control.reason)
        self.assertIsNone(s.control.park_started)
        self.assertGreater(s.metrics['shell_gap'],.25)
        self.assertFalse(s.collision)

    def test_visual_and_uwb_loss_expires_encoder_only_prediction(self):
        s=run(14,scenario='occlusion',fault_duration=8,uwb_drop=1)
        self.assertEqual(s.control.state,'SAFE_STOP')
        self.assertEqual(s.control.reason,'No reliable visual or UWB updates')
        self.assertFalse(s.collision)

    def test_far_target_uses_uwb_beyond_the_visual_timeout(self):
        c=Config()
        tracker=RelativeEKF(c)
        tracker.x=np.array([3.,.2,0.])
        tracker.P=np.diag([.0025,.0025,.01])
        tracker.last_vision=0.
        tracker.uwb_times=[10.]*4
        controller=FollowController(c)
        telemetry=[{'v':.06,'w':0.,'time':10.},{'v':0.,'w':0.,'time':10.}]
        wheels=controller.compute(10.,.02,tracker,telemetry,[(None,10.)]*2)
        self.assertEqual(controller.state,'UWB_FOLLOW')
        self.assertGreater(sum(wheels),0)
        self.assertFalse(controller.latched)

    def test_moving_pursuit_does_not_chase_a_rotating_rear_offset(self):
        for vision_time in (10.,0.):
            with self.subTest(vision_time=vision_time):
                c=Config()
                tracker=RelativeEKF(c)
                tracker.x=np.array([.5,.2,1.2])
                tracker.P=np.diag([.0025,.0025,.01])
                tracker.last_vision=vision_time
                tracker.uwb_times=[10.]*4
                controller=FollowController(c)
                telemetry=[{'v':.06,'w':.2,'time':10.},{'v':0.,'w':0.,'time':10.}]
                wheels=controller.compute(10.,.02,tracker,telemetry,[(None,10.)]*2)
                # The guide point lies toward A, regardless of A's rotating heading.
                gx,gy=controller.target
                self.assertGreater(gx,0)
                self.assertGreater(gy,0)
                self.assertAlmostEqual(.5*gy-.2*gx,0)
                self.assertGreaterEqual(sum(wheels),0)

    def test_close_following_does_not_reverse_to_restore_a_large_gap(self):
        c=Config()
        tracker=RelativeEKF(c)
        tracker.x=np.array([.32,0.,math.pi/2])
        tracker.P=np.diag([.0025,.0025,.01])
        tracker.last_vision=10.
        controller=FollowController(c)
        telemetry=[{'v':.03,'w':.2,'time':10.},{'v':0.,'w':0.,'time':10.}]
        wheels=controller.compute(10.,.02,tracker,telemetry,[(None,10.)]*2)
        self.assertEqual(wheels,[0.,0.])
        self.assertEqual(controller.target,[0.,0.])

    def test_side_targets_use_arcs_in_follow_recovery_and_parking(self):
        for phase in ('visual','uwb','parking'):
            for side in (-1,1):
                with self.subTest(phase=phase,side=side):
                    c=Config()
                    tracker=RelativeEKF(c)
                    tracker.x=np.array([.8,side*.65,0.])
                    tracker.P=np.diag([.0025,.0025,.01])
                    controller=FollowController(c)
                    if phase=='parking':
                        controller.still_for=1.
                        controller.distance=c.park_distance
                    for tick in range(50):
                        t=10+tick*.02
                        tracker.last_vision=0 if phase=='uwb' else t
                        tracker.uwb_times=[t]*4
                        telemetry=[{'v':0. if phase=='parking' else .06,'w':0.,'time':t},
                                   {'v':0.,'w':0.,'time':t}]
                        left,right=controller.compute(t,.02,tracker,telemetry,[(None,t)]*2)
                    self.assertGreater((left+right)/2,.005)
                    self.assertGreater(side*(right-left)/c.track,.05)
                    self.assertLessEqual(max(abs(left),abs(right)),c.max_wheel_speed)

    def test_recovery_waypoint_does_not_jump_at_old_rear_angle_boundary(self):
        c=Config()
        targets=[]
        for degrees in (54.9,55.1):
            tracker=RelativeEKF(c)
            tracker.x=np.array([.7,0.,math.radians(degrees)])
            tracker.uwb_times=[10.]*4
            controller=FollowController(c)
            controller.still_for=1.
            controller.recover(.02,tracker,[(None,10.)]*2,10.,0.)
            targets.append(np.array(controller.target))
        self.assertLess(np.linalg.norm(targets[1]-targets[0]),.005)

    def test_extended_prediction_recovers_after_three_seconds(self):
        s=run(12,scenario='occlusion',fault_duration=3,camera_drop=0)
        self.assertEqual(s.cfg.prediction_timeout,5)
        self.assertTrue(any(e['state']=='PREDICT' for e in s.events))
        self.assertFalse(s.control.latched,s.control.reason)
        self.assertLess(s.t-s.filter.last_vision,.2)
        self.assertFalse(s.collision)

    def test_wifi_loss_expires_wheel_commands(self):
        s=run(9,scenario='wifi',fault_duration=2)
        self.assertEqual(s.control.state,'SAFE_STOP')
        self.assertLess(abs(s.robots[0].left)+abs(s.robots[1].left),1e-5)
        self.assertFalse(s.collision)

    def test_nlos_outliers_do_not_pull_estimate(self):
        s=run(12,scenario='nlos',fault_duration=4,uwb_nlos_bias=.6)
        self.assertGreater(s.filter.rejected,50)
        self.assertLess(s.metrics['estimate_error'],.04)
        self.assertFalse(s.collision)

    def test_barrier_limits_approach_then_recovers_when_removed(self):
        s=run(10.5,scenario='obstacle',fault_duration=5)
        self.assertFalse(s.collision)
        self.assertLess(max(abs(s.robots[1].left),abs(s.robots[1].right)),.005)
        self.assertGreater(min(z for z,stamp in s.tof if z is not None),.045)
        # Do not interpret the intervening barrier as the leader rear plate.
        self.assertLess(s.metrics['estimate_error'],.08)
        s.step(75)
        self.assertEqual(s.control.state,'FOLLOW')
        self.assertFalse(s.collision)

    def test_delayed_observations_and_reproducibility(self):
        config=dict(camera_delay=.10,uwb_delay=.16,tof_delay=.06,seed=123)
        a,b=run(10,**config),run(10,**config)
        self.assertEqual(a.logs,b.logs)
        self.assertLess(a.metrics['estimate_error'],.04)
        for packet in a.measurements:
            self.assertGreaterEqual(packet['arrival_time']+1e-9,packet['sample_time'])
        self.assertGreater(a.filter.accepted,50)

    def test_geometry_uses_shell_gap(self):
        c=Config()
        self.assertAlmostEqual(c.park_distance,.26)
        self.assertAlmostEqual(plate_range([c.park_distance,0,0],1,c),.10)
        self.assertIsNone(plate_range([.3,2,0],1,c))
        self.assertAlmostEqual(uwb_range([1,0,0],1,1,.14),1)
        self.assertGreater(uwb_range([1,0,0],1,-1,.14),1)

    def test_sampling_rates_and_no_perfect_initialization(self):
        s=Simulation(Config(camera_drop=1))
        s.step(250)
        self.assertIsNone(s.filter.x)
        self.assertEqual(s.control.state,'ACQUIRE')
        # Two ToFs at 30 Hz over five seconds (one sample at the first tick).
        self.assertTrue(298<=s.packet_counts['tof']['generated']<=302)
        # No hidden state/robot arguments enter either algorithm API.
        self.assertEqual(list(inspect.signature(FollowController.compute).parameters),['self','t','dt','tracker','telemetry','tof'])
        self.assertEqual(list(inspect.signature(RelativeEKF.advance).parameters),['self','tick','velocities','observations','dt'])

    def test_filter_rejects_old_packets(self):
        f=RelativeEKF(Config())
        f.advance(100,[0,0,0,0],[{'kind':'camera','tick':1,'z':[1,0,0]}],.02)
        self.assertIsNone(f.x)
        self.assertEqual(f.rejected,1)

    def test_close_tag_clipping_depends_on_mount(self):
        centered=Config(camera_offset=0)
        front=Config(camera_offset=.08)
        self.assertTrue(tag_visible([.26,0,0],centered))
        self.assertFalse(tag_visible([.26,0,0],front))

    def test_four_face_tag_coverage(self):
        for angle in (0,math.pi/2,math.pi,-math.pi/2):
            self.assertTrue(tag_visible([.8,0,angle],Config()))
        self.assertFalse(tag_visible([-.8,0,0],Config()))

    def test_parking_route_only_detours_when_leader_blocks(self):
        from planning import parking_guide,clear_segment
        c=Config()
        target,routing=parking_guide([.8,.3,0],c,c.park_distance)
        self.assertFalse(routing)
        np.testing.assert_allclose(target,[.54,.3])
        target,routing=parking_guide([.8,0,math.pi],c,c.park_distance)
        self.assertTrue(routing)
        self.assertGreater(abs(target[1]),.2)

    def test_parking_alignment_ignores_brief_position_spikes(self):
        c=Config();controller=FollowController(c);tracker=RelativeEKF(c)
        controller.leader_started=True;controller.still_for=1.
        controller.distance=c.park_distance;controller.aligning=True
        tracker.P=np.diag([.001,.001,.001])
        for tick in range(60):
            t=10+tick*.02
            tracker.x=np.array([c.park_distance,.043 if tick%10==0 else .03,.1])
            tracker.last_vision=t
            telemetry=[{'v':0.,'w':0.,'time':t}]*2
            left,right=controller.compute(t,.02,tracker,telemetry,[(None,t)]*2)
            self.assertTrue(controller.aligning)
            self.assertAlmostEqual(left+right,0)
        # A sustained real displacement must still restart position correction.
        tracker.x=np.array([c.park_distance+.08,0.,.1])
        controller.compute(t,.02,tracker,telemetry,[(None,t)]*2)
        self.assertFalse(controller.aligning)

    def test_completed_hold_ends_when_leader_moves(self):
        c=Config();controller=FollowController(c);tracker=RelativeEKF(c)
        controller.completed=True;controller.still_for=1.;controller.park_started=8.
        tracker.P=np.diag([.001,.001,.001]);tracker.last_vision=10.
        tracker.x=np.array([c.park_distance,.045,.015])
        telemetry=[{'v':0.,'w':0.,'time':10.}]*2
        self.assertEqual(controller.compute(10.,.02,tracker,telemetry,[(None,10.)]*2),[0.,0.])
        self.assertEqual(controller.state,'COMPLETE')
        telemetry=[{'v':.06,'w':0.,'time':10.},{'v':0.,'w':0.,'time':10.}]
        controller.compute(10.,.02,tracker,telemetry,[(None,10.)]*2)
        self.assertFalse(controller.completed)
        self.assertEqual(controller.state,'FOLLOW')

    def test_configuration_rejects_nonphysical_inputs(self):
        for kw in ({'park_gap':-.1},{'camera_sigma':-1},{'wifi_drop':1.1},{'camera_hz':100},{'seed':1.5},{'shell_length':.5},{'uwb_links':16}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):
                Config(**kw).validate()


if __name__=='__main__':
    unittest.main()
