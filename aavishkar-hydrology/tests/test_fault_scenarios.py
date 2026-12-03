import os
import tempfile
import unittest
from swmm_api import read_inp_file
from scripts.fault_scenarios import (
    ActuatorFaultInjector,
    FaultApplicabilityError,
    FaultConfigError,
    FaultSpec,
    SafeRuleController,
    SensorFaultInjector,
    apply_structural_faults,
    load_scenarios_from_json,
)


class TestFaultScenarios(unittest.TestCase):
    def test_load_deterministic_config(self):
        s1 = load_scenarios_from_json("configs/fault_scenarios.json")
        s2 = load_scenarios_from_json("configs/fault_scenarios.json")
        self.assertEqual(len(s1), len(s2))
        self.assertEqual(s1[0].scenario_id, "grav_healthy_ref")

    def test_applicability_and_bounds_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            dst = os.path.join(td, "bad.inp")
            with self.assertRaises(FaultApplicabilityError):
                apply_structural_faults("models/sion_chunabhatti_gravity.inp", dst, "gravity",
                                        [FaultSpec("pump_reduced", "P_Det_Out", severity=0.5)])
            with self.assertRaises(FaultApplicabilityError):
                apply_structural_faults("models/sion_chunabhatti_pumped.inp", dst, "pumped",
                                        [FaultSpec("culvert_restriction", "C_Det_Out", severity=0.5)])
            with self.assertRaises(FaultConfigError):
                apply_structural_faults("models/sion_chunabhatti_gravity.inp", dst, "gravity",
                                        [FaultSpec("conduit_blockage", "C3", severity=0.99)])

    def test_non_destructive_blockage_math(self):
        with tempfile.TemporaryDirectory() as td:
            dst = os.path.join(td, "block50.inp")
            apply_structural_faults("models/sion_chunabhatti_gravity.inp", dst, "gravity",
                                    [FaultSpec("conduit_blockage", "C3", severity=0.50)])
            orig = read_inp_file("models/sion_chunabhatti_gravity.inp")
            mod = read_inp_file(dst)
            self.assertAlmostEqual(mod.XSECTIONS["C3"].height, round(orig.XSECTIONS["C3"].height * (0.5 ** 0.5), 4))
            self.assertAlmostEqual(mod.CONDUITS["C3"].roughness, round(orig.CONDUITS["C3"].roughness * 1.25, 5))
            # Original untouched
            self.assertAlmostEqual(orig.XSECTIONS["C3"].height, 1.00)

    def test_sensor_faults_and_fallback_detection(self):
        inj = SensorFaultInjector([
            FaultSpec("sensor_frozen", "J2", start_min=30, end_min=90),
            FaultSpec("sensor_dropout", "J6", start_min=40, end_min=60),
        ], seed=42)
        ctrl = SafeRuleController("gravity", stale_timeout_min=5)
        for t in range(30, 50):
            m_j2 = inj.corrupt("J2", 0.5 + 0.02 * (t - 30), t)
            m_j6 = inj.corrupt("J6", 0.4, t)
            res = ctrl.step({"J2": m_j2, "J3": 0.8, "J6": m_j6, "J7": 0.4, "DET_Basin": 0.5, "C8_flow": 1.0}, t)
        self.assertTrue(res["in_fallback"])
        self.assertEqual(res["ORIF_Divert_1"], 0.0)
        self.assertIsNotNone(ctrl.fault_detected_step)

    def test_actuator_stuck_and_intermittent(self):
        act = ActuatorFaultInjector([
            FaultSpec("orifice_stuck_open", "ORIF_Divert_1", start_min=10, end_min=20),
            FaultSpec("pump_intermittent", "P_Det_Out", start_min=0, end_min=30),
        ])
        self.assertEqual(act.apply("ORIF_Divert_1", 0.2, 15), 1.0)
        self.assertEqual(act.apply("ORIF_Divert_1", 0.2, 25), 0.2)
        self.assertEqual(act.apply("P_Det_Out", 1.0, 5), 1.0)
        self.assertEqual(act.apply("P_Det_Out", 1.0, 15), 0.0)


if __name__ == "__main__":
    unittest.main()
