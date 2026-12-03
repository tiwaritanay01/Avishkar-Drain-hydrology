import csv
import json
import unittest
from swmm_api import read_inp_file


class TestComparisonConsistency(unittest.TestCase):
    def test_identical_boundary_and_rainfall_across_runs(self):
        inps = [
            "outputs/original/original_passive.inp",
            "outputs/original/original_controlled.inp",
            "outputs/gravity/gravity_controlled.inp",
            "outputs/pumped/pumped_controlled.inp",
        ]
        ref = read_inp_file(inps[0])
        for p in inps[1:]:
            cur = read_inp_file(p)
            self.assertEqual(ref.OPTIONS["END_TIME"], cur.OPTIONS["END_TIME"])
            self.assertEqual(ref.OPTIONS["ROUTING_STEP"], cur.OPTIONS["ROUTING_STEP"])
            self.assertEqual(ref.OUTFALLS["OUT_MahimCreek"].data, cur.OUTFALLS["OUT_MahimCreek"].data)
            self.assertEqual(ref.TIMESERIES["TS_Cloudburst"].data, cur.TIMESERIES["TS_Cloudburst"].data)

    def test_csv_and_json_metrics_match(self):
        with open("outputs/comparison_metrics.json") as f:
            jdata = {r["scenario"]: r for r in json.load(f)}
        with open("outputs/comparison_metrics.csv") as f:
            cdata = {r["scenario"]: r for r in csv.DictReader(f)}
        self.assertEqual(set(jdata.keys()), set(cdata.keys()))
        for k in jdata:
            self.assertAlmostEqual(jdata[k]["total_flood_vol_12h_m3"], float(cdata[k]["total_flood_vol_12h_m3"]), places=2)


if __name__ == "__main__":
    unittest.main()
