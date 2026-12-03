import csv
import json
import os
import unittest


class TestTidalIntegration(unittest.TestCase):
    def setUp(self):
        with open("outputs/tidal_scenario_metrics.json") as f:
            self.rows = json.load(f)
        self.by_key = {(r["model"], r["tide_scenario"]): r for r in self.rows}

    def test_all_18_model_tide_combinations_present(self):
        self.assertEqual(len(self.rows), 18)
        for m in ("original", "gravity", "pumped"):
            for t in ("fixed_2.55m", "low", "rising", "high", "falling", "adverse_coincidence"):
                self.assertIn((m, t), self.by_key)

    def test_mass_balance_all_tidal_runs(self):
        for r in self.rows:
            self.assertLess(abs(r["runoff_continuity_err_pct"]), 1.0)
            self.assertLess(abs(r["routing_continuity_err_pct"]), 1.0)

    def test_zero_reverse_flow_in_corrected_variants_under_all_tides(self):
        for r in self.rows:
            if r["model"] in ("gravity", "pumped"):
                self.assertEqual(r["reverse_flow_vol_m3"], 0.0)

    def test_adverse_coincidence_increases_flooding_vs_fixed(self):
        for m in ("original", "gravity", "pumped"):
            adv = self.by_key[(m, "adverse_coincidence")]["total_flood_vol_m3"]
            fix = self.by_key[(m, "fixed_2.55m")]["total_flood_vol_m3"]
            self.assertGreater(adv, fix)

    def test_csv_matches_json(self):
        with open("outputs/tidal_scenario_metrics.csv") as f:
            csv_rows = list(csv.DictReader(f))
        self.assertEqual(len(csv_rows), len(self.rows))
        self.assertTrue(os.path.exists("outputs/stage6_tide_profiles.png"))
        self.assertTrue(os.path.exists("outputs/stage6_compound_hydrographs.png"))


if __name__ == "__main__":
    unittest.main()
