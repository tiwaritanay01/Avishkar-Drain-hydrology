import csv
import json
import os
import tempfile
import unittest
from scripts.historical_data_ingestion import (
    IngestionError,
    convert_rainfall_to_mm_hr,
    ingest_csv_rainfall,
    validate_and_process_records,
)


class TestHistoricalIngestion(unittest.TestCase):
    def test_rejects_daily_disaggregation(self):
        with self.assertRaises(IngestionError):
            convert_rainfall_to_mm_hr(120.0, "mm", 1440)

    def test_rejects_negative_and_impossible_values(self):
        with self.assertRaises(IngestionError):
            validate_and_process_records([("2024-07-08T01:00:00+05:30", -1.0)], "mm/h", 60, "measured", {})
        with self.assertRaises(IngestionError):
            validate_and_process_records([("2024-07-08T01:00:00+05:30", 500.0)], "mm/h", 60, "measured", {})

    def test_detects_missing_intervals_and_duplicates_without_interpolation(self):
        recs = [
            ("2024-07-08T01:00:00", 10.0),
            ("2024-07-08T01:00:00+05:30", 10.0),  # duplicate in IST
            ("2024-07-08T03:00:00+05:30", None),  # missing 02:00 interval + null value
        ]
        clean, q = validate_and_process_records(recs, "mm/h", 60, "measured_station", {})
        self.assertEqual(q["duplicate_count"], 1)
        self.assertEqual(q["missing_value_count"], 1)
        self.assertEqual(q["missing_interval_count"], 1)
        self.assertFalse(q["interpolated"])
        self.assertIsNone(clean[-1]["intensity_mm_hr"])

    def test_csv_ingestion_unit_conversion(self):
        with tempfile.TemporaryDirectory() as td:
            csv_p = os.path.join(td, "aws.csv")
            with open(csv_p, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["timestamp", "rain_mm"])
                w.writerow(["2024-07-08T01:00:00+05:30", "15.0"])
                w.writerow(["2024-07-08T01:15:00+05:30", "20.0"])
            proc_p, meta_p = ingest_csv_rainfall(csv_p, "TEST_CSV_TMP", unit="mm", interval_min=15)
            with open(proc_p) as f:
                rows = json.load(f)
            self.assertAlmostEqual(rows[0]["intensity_mm_hr"], 60.0)
            self.assertAlmostEqual(rows[1]["intensity_mm_hr"], 80.0)
            os.remove(proc_p)
            os.remove(meta_p)


if __name__ == "__main__":
    unittest.main()
