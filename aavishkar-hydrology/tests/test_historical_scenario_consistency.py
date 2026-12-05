import json
import unittest


class TestHistoricalScenarioConsistency(unittest.TestCase):
    def test_identical_forcing_hashes_for_same_model_and_track(self):
        with open("outputs/historical_validation_metrics.json") as f:
            rows = json.load(f)
        by_key = {(r["track_id"], r["configuration"]): r for r in rows}
        for track in ("MUM_2024_07_08_ERA5", "SYNTH_198MM_center_peak"):
            self.assertEqual(
                by_key[(track, "gravity_passive")]["input_sha256"],
                by_key[(track, "gravity_rule_based")]["input_sha256"],
            )
            self.assertEqual(
                by_key[(track, "gravity_passive")]["input_sha256"],
                by_key[(track, "gravity_mpc_swmm")]["input_sha256"],
            )
            self.assertEqual(by_key[(track, "gravity_passive")]["classification"],
                             "OBSERVED_SECONDARY" if "ERA5" in track else "SYNTHETIC_DISAGGREGATION")


if __name__ == "__main__":
    unittest.main()
