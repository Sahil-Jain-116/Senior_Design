import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from front_tof import FrontClearance, qualified_range


class FrontTofTests(unittest.TestCase):
    def setUp(self):
        self.sample = dict(state="valid", status=0, mm=150, age_ms=150,
                           signal_kcps=3000, ambient_kcps=120, sigma_mm=10.0)

    def test_thresholds_include_equality_and_account_for_network_age(self):
        self.assertEqual(qualified_range(self.sample, .100)[0], 150)
        for changes, age in (({"signal_kcps": 2999}, 0), ({"ambient_kcps": 121}, 0),
                             ({"sigma_mm": 10.25}, 0), ({}, .101), ({"status": 1}, 0),
                             ({"state": "bus_error"}, 0), ({"mm": 0}, 0), ({"mm": 65535}, 0),
                             ({"age_ms": -1}, 0), ({"sigma_mm": float('nan')}, 0),
                             ({"ambient_kcps": False}, 0), ({"sigma_mm": None}, 0)):
            with self.subTest(changes=changes, age=age):
                self.assertIsNone(qualified_range(self.sample | changes, age)[0])
        self.assertEqual(qualified_range(self.sample | {"ambient_kcps": 0}, 0)[0], 150)

    def test_old_firmware_can_display_distance_but_cannot_authorize_backup_or_clearance(self):
        legacy = {k: self.sample[k] for k in ("state", "status", "age_ms", "mm")}
        self.assertEqual(qualified_range(legacy, 0), (None, "150 mm (unverified)"))
        guard = FrontClearance()
        self.assertIsNone(guard.update([legacy, None], 0))
        self.assertEqual(guard.update([self.sample, None], 0), "TOF_BACKUP")
        self.assertEqual(guard.update([legacy | {"mm": 300}, None], 0), "TOF_WAIT_CLEAR")
        self.assertEqual(guard.update(None, 0), "TOF_WAIT_CLEAR")
        self.assertEqual(guard.update([self.sample | {"mm": 151}, None], 0), "TOF_CLEAR")
        self.assertIsNone(guard.update([self.sample | {"mm": 151}, None], 0))
