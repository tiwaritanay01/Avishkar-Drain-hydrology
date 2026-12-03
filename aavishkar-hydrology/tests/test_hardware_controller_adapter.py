import unittest
from scripts.hardware_controller_adapter import HardwareControllerAdapter
from scripts.hardware_protocol import TelemetryMsg


class TestHardwareControllerAdapter(unittest.TestCase):
    def test_mode_a_normal_warning_critical_and_fallback(self):
        ad = HardwareControllerAdapter("hardware_demo_controller")
        c_norm = ad.decide_from_telemetry(TelemetryMsg("sion-node-01", 1, 1000, 25.0, 10.0, "healthy", 0, "off"))
        self.assertEqual((c_norm.gate_position, c_norm.warning_level, c_norm.source), (0, "normal", "hardware_demo_controller"))

        c_warn = ad.decide_from_telemetry(TelemetryMsg("sion-node-01", 2, 2000, 95.0, 60.0, "healthy", 0, "off"))
        self.assertEqual(c_warn.warning_level, "warning")
        self.assertGreater(c_warn.gate_position, 0)

        c_crit = ad.decide_from_telemetry(TelemetryMsg("sion-node-01", 3, 3000, 165.0, 105.0, "healthy", 0, "off"))
        self.assertEqual((c_crit.gate_position, c_crit.pump_status, c_crit.warning_level), (85, "on", "critical"))

        c_fb = ad.decide_from_telemetry(TelemetryMsg("sion-node-01", 4, 4000, -1.0, 50.0, "disconnected", 85, "on"))
        self.assertEqual((c_fb.source, c_fb.gate_position, c_fb.pump_status), ("safe_fallback", 0, "off"))

    def test_mode_b_swmm_rule_and_mpc_replay(self):
        ad = HardwareControllerAdapter("mpc_swmm")
        st = {"J2": 1.85, "J3": 1.65, "J6": 0.9, "J7": 0.8, "DET_Basin": 0.7, "C8_flow": 1.5}
        c_rule = ad.replay_swmm_decision(st, "gravity_controlled", use_mpc=False)
        c_mpc = ad.replay_swmm_decision(st, "pumped_mpc", use_mpc=True)
        self.assertEqual(c_rule.source, "rule_based_swmm")
        self.assertEqual(c_mpc.source, "mpc_swmm")
        self.assertTrue(0 <= c_mpc.gate_position <= 90)


if __name__ == "__main__":
    unittest.main()
