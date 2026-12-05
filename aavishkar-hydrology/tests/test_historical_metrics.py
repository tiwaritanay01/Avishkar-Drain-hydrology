import csv
import json
import os
import unittest


class TestHistoricalMetrics(unittest.TestCase):
    def test_all_31_runs_valid_and_reduction_formula_exact(self):
        with open("outputs/historical_validation_metrics.json") as f:
            rows = json.load(f)
        self.assertEqual(len(rows), 31)
        by_key = {(r["track_id"], r["configuration"]): r for r in rows}
        for r in rows:
            self.assertLess(abs(r["runoff_continuity_err_pct"]), 1.0)
            self.assertLess(abs(r["routing_continuity_err_pct"]), 1.0)
            base_cfg = "original_passive" if r["model_variant"] == "original" else f"{r['model_variant']}_passive"
            base_f = by_key[(r["track_id"], base_cfg)]["total_flood_vol_m3"]
            expected_red = round(((base_f - r["total_flood_vol_m3"]) / base_f) * 100.0, 2)
            self.assertAlmostEqual(r["reduction_percent"], expected_red, places=2)

        with open("outputs/historical_validation_metrics.csv") as f:
            self.assertEqual(len(list(csv.DictReader(f))), 31)
        for p in ("outputs/historical_data_quality.png", "outputs/historical_event_hydrographs.png", "outputs/historical_flood_comparison.png"):
            self.assertTrue(os.path.exists(p))


if __name__ == "__main__":
    unittest.main()
