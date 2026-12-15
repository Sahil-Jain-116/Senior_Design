"""Regression coverage for a car corner sweeping into the stopped leader."""
import json
import math
from pathlib import Path
import unittest
import numpy as np
from model import Config, rectangle, overlap
from planning import alignment_clearance, footprint_gap, parking_wheel_guard
from optimize import BASELINE, trial


class ParkingSweepTests(unittest.TestCase):
    def test_safe_endpoints_do_not_imply_safe_rotation(self):
        cfg=Config()
        leader=rectangle([0,0,0],.2,.2)
        self.assertFalse(overlap(leader,rectangle([-.24,0,0],.2,.2)))
        self.assertFalse(overlap(leader,rectangle([-.24,0,math.pi/2],.2,.2)))
        self.assertTrue(overlap(leader,rectangle([-.24,0,math.pi/4],.2,.2)))
        self.assertLess(alignment_clearance([0,-.24,-math.pi/2],cfg),0)
        self.assertGreater(alignment_clearance([0,-.32,-math.pi/2],cfg),.015)

    def test_fast_separation_matches_polygon_reference(self):
        rng=np.random.default_rng(917)
        for _ in range(200):
            x,y,a=rng.uniform(-.5,.5),rng.uniform(-.5,.5),rng.uniform(-math.pi,math.pi)
            self.assertEqual(footprint_gap(x,y,a,.2,.14)<=0,
                             overlap(rectangle([0,0,0],.2,.14),rectangle([x,y,a],.2,.14)))

    def test_guard_preserves_clear_arc_and_rejects_corner_sweep(self):
        cfg=Config(max_wheel_speed=.5)
        telemetry=[{'v':0.,'w':0.}]*2
        request=np.array([.04,.06])
        np.testing.assert_allclose(parking_wheel_guard([.5,.1,0],request,np.zeros(2),telemetry,cfg,.12),request)
        request=np.array([-.08,.08])
        guarded=parking_wheel_guard([.24,0,0],request,np.zeros(2),telemetry,cfg,.12)
        self.assertFalse(np.allclose(guarded,request))
        self.assertLessEqual(np.max(np.abs(guarded)),.12)

    def test_recorded_synthetic_collision_finishes_parking(self):
        case=json.loads((Path(__file__).parent/'fixtures'/'parking_turn_collision.json').read_text())
        result=trial(case,BASELINE)
        self.assertFalse(result['collision'])
        self.assertTrue(result['pass'],result)
        self.assertEqual(result['state'],'COMPLETE')
        self.assertLessEqual(result['parking_time'],30)

    def test_guard_cannot_restore_forward_motion_blocked_by_tof(self):
        cfg=Config(max_wheel_speed=.5)
        telemetry=[{'v':0.,'w':0.}]*2
        for angle in np.linspace(-math.pi,math.pi,9):
            guarded=parking_wheel_guard([.26,.04,angle],np.array([-.06,.06]),np.zeros(2),telemetry,cfg,.12)
            self.assertLessEqual(float(np.mean(guarded)),1e-12)
