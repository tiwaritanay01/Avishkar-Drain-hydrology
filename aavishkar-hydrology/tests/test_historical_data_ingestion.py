import csv
import json
import os
import tempfile
import unittest
from scripts.historical_data_ingestion import (
    IngestionError,
    convert_rainfall_to_mm_hr,
    cumulative_to_interval,
    generate_synthetic_disaggregation_15min,
    ingest_csv_rainfall,
    parse_ist_datetime,
    validate_and_process_records,
)


class TestHistoricalDataIngestion(unittest.TestCase):
    def test_utc_to_ist_and_rejects_daily(self):
        dt = parse_ist_datetime("2024-07-07T19:30:00Z")
        self.assertEqual(dt.hour, 1)
        self.assertEqual(dt.day, 8)
        with self.assertRaises(IngestionError):
            convert_rainfall_to_mm_hr(120.0, "mm", 1440)

    def test_cumulative_to_interval_and_negative_rejection(self):
        recs = [("2024-07-08T01:00:00+05:30", 10.0), ("2024-07-08T01:15:00+05:30", 25.0)]
        iv = cumulative_to_interval(recs)
        self.assertEqual(iv[0][1], 0.0)
        self.assertEqual(iv[1][1], 15.0)
        with self.assertRaises(IngestionError):
            cumulative_to_interval([("2024-07-08T01:00:00+05:30", 20.0), ("2024-07-08T01:15:00+05:30", 10.0)])

    def test_synthetic_disaggregation_never_labeled_observed(self):
        recs, meta = generate_synthetic_disaggregation_15min(198.25, duration_hr=6, shape="center_peak")
        self.assertEqual(meta["classification"], "SYNTHETIC_DISAGGREGATION")
        self.assertFalse(meta["is_observed"])
        self.assertAlmostEqual(sum(r["intensity_mm_hr"] * 0.25 for r in recs), 198.25, places=1)


if __name__ == "__main__":
    unittest.main()
