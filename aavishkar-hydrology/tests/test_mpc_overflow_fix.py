import json
import os
import unittest
from scripts.mpc_controller import MPCController


class TestMPCOverflowFix(unittest.TestCase):
    def test_storage_below_at_and_exceeding_capacity(self):
        mpc_base = MPCController("gravity", enable_overflow_fix=False)
        mpc_corr = MPCController("gravity", enable_overflow_fix=True)
        inflow = {"J2": 0.4, "J3": 0.4, "J6": 0.1}

        # Below capacity (0.5 m / 2.2 m): diversion allowed
        st_low = {"J2": 1.8, "J3": 1.7, "J6": 0.8, "J7": 0.7, "DET_Basin": 0.5, "C8_flow": 1.2}
        cmd_low = mpc_corr.step(st_low, inflow_est=inflow)
        self.assertGreater(cmd_low["ORIF_Divert_2"], 0.0)

        # At / near capacity (2.05 m / 2.2 m >= 90%): diversion into full basin blocked
        st_full = {"J2": 1.8, "J3": 1.7, "J6": 0.8, "J7": 0.7, "DET_Basin": 2.05, "C8_flow": 1.2}
        cmd_full_corr = mpc_corr.step(st_full, inflow_est=inflow)
        self.assertEqual(cmd_full_corr["ORIF_Divert_2"], 0.0)

        # Overflow penalty in rollout: diverting into full basin costs strictly more in corrected MPC
        cost_divert = mpc_corr._rollout_cost(st_full, inflow, (0.0, 1.0, 0.15))
        cost_close = mpc_corr._rollout_cost(st_full, inflow, (0.0, 0.0, 0.15))
        self.assertGreater(cost_divert, cost_close)
        # Baseline MPC lacked overflow penalty
        cost_divert_base = mpc_base._rollout_cost(st_full, inflow, (0.0, 1.0, 0.15))
        self.assertLess(cost_divert_base, cost_divert)

    def test_pump_unavailable_and_sensor_dropout(self):
        mpc = MPCController("pumped", enable_overflow_fix=True)
        st = {"J2": 1.8, "J3": 1.7, "J6": 0.8, "J7": 0.7, "DET_Basin": 1.5, "C8_flow": 1.2}
        cmd_nopump = mpc.step(st, pump_available=False)
        self.assertEqual(cmd_nopump["outlet"], 0.0)

        cmd_nan = mpc.step({"J2": float("nan"), "J3": 1.2, "J6": 0.8, "J7": 0.5, "DET_Basin": 0.6, "C8_flow": 1.0})
        self.assertEqual(cmd_nan["mode"], "fallback")


if __name__ == "__main__":
    unittest.main()
