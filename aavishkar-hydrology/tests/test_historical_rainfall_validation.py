import json
import unittest


class TestHistoricalRainfallValidation(unittest.TestCase):
    def test_era5_quality_report_has_zero_missing_and_no_interpolation(self):
        with open("data/historical/metadata/MUM_2024_07_08_quality.json") as f:
            q = json.load(f)
        self.assertEqual(q["observation_type"], "OBSERVED_SECONDARY")
        self.assertEqual(q["missing_value_count"], 0)
        self.assertEqual(q["duplicate_count"], 0)
        self.assertFalse(q["interpolated"])
        self.assertAlmostEqual(q["total_depth_mm"], 118.1, places=1)


if __name__ == "__main__":
    unittest.main()
