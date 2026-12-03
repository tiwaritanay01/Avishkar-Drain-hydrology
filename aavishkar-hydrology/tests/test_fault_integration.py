import csv
import json
import os
import unittest


class TestFaultIntegration(unittest.TestCase):
    def setUp(self):
        with open("outputs/fault_scenario_metrics.json") as f:
            self.rows = json.load(f)
        self.by_id = {r["scenario_id"]: r for r in self.rows}

    def test_all_15_scenarios_executed_and_valid(self):
        self.assertEqual(len(self.rows), 15)
        for r in self.rows:
            self.assertEqual(r["execution_status"], "OK")
            self.assertEqual(r["swmm_version"], "5.2.4")
            self.assertEqual(len(r["input_sha256"]), 64)
            self.assertLess(abs(r["runoff_continuity_err_pct"]), 1.0)
            self.assertLess(abs(r["routing_continuity_err_pct"]), 1.0)

    def test_c3_blockage_monotonic_flood_increase(self):
        f0 = self.by_id["grav_healthy_ref"]["total_flood_vol_m3"]
        f25 = self.by_id["grav_c3_block_25"]["total_flood_vol_m3"]
        f50 = self.by_id["grav_c3_block_50"]["total_flood_vol_m3"]
        f75 = self.by_id["grav_c3_block_75"]["total_flood_vol_m3"]
        self.assertLess(f0, f25)
        self.assertLess(f25, f50)
        self.assertLess(f50, f75)

    def test_dropout_triggers_fallback_and_cdet_retains_storage(self):
        self.assertGreater(self.by_id["grav_sensor_j6_dropout"]["fallback_steps"], 50)
        self.assertGreater(
            self.by_id["grav_cdet_restrict_75"]["det_final_vol_m3"],
            self.by_id["grav_healthy_ref"]["det_final_vol_m3"] * 5.0,
        )

    def test_csv_and_plot_exist(self):
        with open("outputs/fault_scenario_metrics.csv") as f:
            crows = list(csv.DictReader(f))
        self.assertEqual(len(crows), len(self.rows))
        self.assertTrue(os.path.exists("outputs/stage7_fault_impacts.png"))


if __name__ == "__main__":
    unittest.main()
