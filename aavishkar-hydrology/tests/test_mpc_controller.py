import json
import unittest
from scripts.mpc_controller import MPCController


class TestMPCController(unittest.TestCase):
    def test_actuator_bounds_and_downstream_cap(self):
        mpc = MPCController("pumped")
        cmd = mpc.step({"J2": 1.8, "J3": 1.7, "J6": 1.0, "J7": 1.0, "DET_Basin": 1.2, "C8_flow": 2.28})
        self.assertEqual(cmd["mode"], "mpc")
        for k in ("ORIF_Divert_1", "ORIF_Divert_2", "outlet"):
            self.assertGreaterEqual(cmd[k], 0.0)
            self.assertLessEqual(cmd[k], 1.0)
        # Should throttle pump when C8 exceeds cap
        self.assertEqual(cmd["outlet"], 0.0)

    def test_fallback_on_sensor_fault(self):
        mpc = MPCController("gravity")
        cmd = mpc.step({"J2": float("nan"), "J3": 1.2, "J6": 0.8, "J7": 0.5, "DET_Basin": 0.6, "C8_flow": 1.0}, sensor_fault=True)
        self.assertEqual(cmd["mode"], "fallback")
        self.assertEqual(mpc.fallback_count, 1)


if __name__ == "__main__":
    unittest.main()
