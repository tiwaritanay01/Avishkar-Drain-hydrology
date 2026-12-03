import math
import os
import tempfile
import unittest
from swmm_api import read_inp_file
from scripts.tidal_boundary import (
    DatumTransform,
    DatumUnresolvedError,
    TideValidationError,
    generate_synthetic_tide,
    inject_tidal_outfall,
    load_observed_tide,
    validate_series,
)


class TestTidalBoundary(unittest.TestCase):
    def test_datum_round_trip_when_configured(self):
        dt = DatumTransform(msl_minus_cd_m=2.50, swmm_minus_msl_m=0.80, provenance="test_config")
        self.assertAlmostEqual(dt.msl_to_cd(dt.cd_to_msl(4.42)), 4.42)
        self.assertAlmostEqual(dt.swmm_to_msl(dt.msl_to_swmm(1.50)), 1.50)
        self.assertAlmostEqual(dt.swmm_to_cd(dt.cd_to_swmm(3.10)), 3.10)

    def test_unresolved_datum_raises(self):
        dt = DatumTransform()
        with self.assertRaises(DatumUnresolvedError):
            dt.cd_to_msl(4.0)
        with self.assertRaises(DatumUnresolvedError):
            dt.msl_to_swmm(1.0)
        with self.assertRaises(DatumUnresolvedError):
            load_observed_tide([0, 60], [1.0, 1.5], datum_transform=dt, input_datum="MSL")

    def test_validation_rejects_invalid_series(self):
        with self.assertRaises(TideValidationError):
            validate_series([], [])
        with self.assertRaises(TideValidationError):
            validate_series([0, 10, 10], [2.0, 2.1, 2.2])  # duplicate timestamp
        with self.assertRaises(TideValidationError):
            validate_series([0, 10], [2.0, float("nan")])
        with self.assertRaises(TideValidationError):
            validate_series([0, 10], [2.0, 25.0])  # unphysical stage

    def test_tide_phases_and_amplitude(self):
        t_low, h_low, _ = generate_synthetic_tide("low", base_stage_m=2.55, amplitude_m=0.60)
        t_high, h_high, _ = generate_synthetic_tide("high", base_stage_m=2.55, amplitude_m=0.60)
        idx_75 = t_low.index(75)
        self.assertAlmostEqual(h_low[idx_75], 1.95, places=3)
        self.assertAlmostEqual(h_high[idx_75], 3.15, places=3)
        self.assertEqual(len(t_low), len(t_high))

    def test_inject_tidal_outfall_non_destructive(self):
        t, h, _ = generate_synthetic_tide("rising", base_stage_m=2.55, amplitude_m=0.60)
        with tempfile.TemporaryDirectory() as tmpdir:
            dst = os.path.join(tmpdir, "tidal_test.inp")
            inject_tidal_outfall("models/sion_chunabhatti_original.inp", dst, t, h)
            inp = read_inp_file(dst)
            self.assertEqual(inp.OUTFALLS["OUT_MahimCreek"].kind, "TIMESERIES")
            self.assertEqual(inp.OUTFALLS["OUT_MahimCreek"].data, "TS_Tide")
            self.assertIn("TS_Tide", inp.TIMESERIES)
            self.assertEqual(str(inp.OPTIONS["END_TIME"]), "12:00:00")
            # Original untouched
            orig = read_inp_file("models/sion_chunabhatti_original.inp")
            self.assertEqual(orig.OUTFALLS["OUT_MahimCreek"].kind, "FIXED")


if __name__ == "__main__":
    unittest.main()
