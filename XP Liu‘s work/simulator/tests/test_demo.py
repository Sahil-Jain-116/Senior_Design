"""Seeded demo layouts, smooth routes and keyboard/manual semantics."""
import math
import unittest
import numpy as np
from model import Config, relative, visible_tag, rectangle, overlap
from simulation import Simulation


class DemoTests(unittest.TestCase):
    def test_random_starts_are_visible_separated_and_repeatable(self):
        positions=[]
        for seed in range(24):
            c=Config(random_start=True,start_seed=seed)
            a,b=Simulation(c),Simulation(c)
            self.assertEqual([r.pose() for r in a.robots],[r.pose() for r in b.robots])
            self.assertIsNotNone(visible_tag(relative(*a.robots),c))
            self.assertFalse(overlap(*[rectangle(r.pose(),c.footprint_length,c.footprint_width) for r in a.robots]))
            positions.append(a.robots[0].pose())
        self.assertEqual(len({tuple(p) for p in positions}),24)

    def test_route_seed_is_independent_of_start_and_sensor_seed(self):
        a=Simulation(Config(scenario='random_path',path_seed=1))
        b=Simulation(Config(scenario='random_path',path_seed=2))
        self.assertNotEqual(a.planned_path,b.planned_path)
        c=Simulation(Config(scenario='random_path',path_seed=1,random_start=True,start_seed=8,seed=9))
        np.testing.assert_array_equal(a.path_curvatures,c.path_curvatures)
        self.assertEqual(a.random_drive(16)[1],0.)
        self.assertEqual(a.leader_request(),[0.,0.])

    def test_demo_paths_finish_and_park(self):
        for seed in (1,7,23):
            sim=Simulation(Config(scenario='random_path',random_start=True,start_seed=seed,path_seed=seed,leader_speed=.3,max_wheel_speed=.5))
            sim.step(2400)
            self.assertFalse(sim.collision,(seed,sim.metrics))
            self.assertTrue(sim.park_pass,(seed,sim.metrics,sim.control.reason))
            self.assertEqual(sim.control.state,'COMPLETE')

    def test_demo_validation(self):
        for values in ({'random_start':1},{'start_seed':-1},{'path_seed':1.5}):
            with self.assertRaises(ValueError):Config(**values).validate()
