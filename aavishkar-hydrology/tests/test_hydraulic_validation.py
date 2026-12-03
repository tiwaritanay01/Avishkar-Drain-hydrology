import json
import os
import unittest


class TestHydraulicValidation(unittest.TestCase):
    def setUp(self):
        with open("outputs/comparison_metrics.json") as f:
            self.metrics = {m["scenario"]: m for m in json.load(f)}
        with open("outputs/comparison_series.json") as f:
            self.series = json.load(f)

    def test_all_four_scenarios_present(self):
        for k in ("original_passive", "original_controlled", "gravity_controlled", "pumped_controlled"):
            self.assertIn(k, self.metrics)
            self.assertIn(k, self.series)

    def test_continuity_errors_within_tolerance(self):
        for k, m in self.metrics.items():
            self.assertLess(abs(m["runoff_continuity_err_pct"]), 1.0, f"{k} runoff continuity")
            self.assertLess(abs(m["routing_continuity_err_pct"]), 1.0, f"{k} routing continuity")

    def test_nonnegative_storage_and_valid_depths(self):
        for k, s in self.series.items():
            self.assertTrue(all(v >= 0.0 for v in s["det_vol_m3"]), f"{k} negative storage")
            self.assertGreater(self.metrics[k]["max_flood_depth_m"], 0.0)

    def test_zero_reverse_flow_in_corrected_variants(self):
        self.assertEqual(self.metrics["gravity_controlled"]["reverse_flow_vol_m3"], 0.0)
        self.assertEqual(self.metrics["pumped_controlled"]["reverse_flow_vol_m3"], 0.0)
        # Original model had reverse flow
        self.assertGreater(self.metrics["original_passive"]["reverse_flow_vol_m3"], 100.0)

    def test_pump_operated_in_pumped_variant(self):
        pm = self.metrics["pumped_controlled"]
        self.assertGreater(pm["pump_on_minutes"], 0)
        self.assertGreater(pm["det_outflow_vol_m3"], 0.0)


if __name__ == "__main__":
    unittest.main()
