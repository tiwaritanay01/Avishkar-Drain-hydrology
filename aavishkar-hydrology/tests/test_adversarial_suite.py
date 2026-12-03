import json
import os
import tempfile
import unittest
from scripts.decision_support import load_all_live_swmm_artifacts
from scripts.fault_scenarios import FaultApplicabilityError, load_scenarios_from_json
from scripts.mpc_controller import MPCController
from scripts.tidal_boundary import DatumTransform, DatumUnresolvedError


class TestAdversarialFailures(unittest.TestCase):
    def test_corrupted_json_handled_gracefully(self):
        orig_cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "outputs"))
            with open(os.path.join(td, "outputs", "comparison_metrics_v2.json"), "w") as f:
                f.write("{corrupted_json")
            os.chdir(td)
            try:
                res = load_all_live_swmm_artifacts()
                self.assertEqual(len(res["errors"]), 1)
            finally:
                os.chdir(orig_cwd)

    def test_missing_scenario_config_raises(self):
        with self.assertRaises(FileNotFoundError):
            load_scenarios_from_json("configs/does_not_exist.json")

    def test_mpc_handles_missing_keys_and_nan(self):
        mpc = MPCController("gravity")
        cmd = mpc.step({"J2": float("nan"), "J3": 1.0, "J6": 0.5, "J7": 0.5, "DET_Basin": 0.5, "C8_flow": 1.0})
        self.assertEqual(cmd["mode"], "fallback")

    def test_unresolved_datum_fails_loudly(self):
        dt = DatumTransform()
        with self.assertRaises(DatumUnresolvedError):
            dt.cd_to_swmm(3.0)


if __name__ == "__main__":
    unittest.main()
