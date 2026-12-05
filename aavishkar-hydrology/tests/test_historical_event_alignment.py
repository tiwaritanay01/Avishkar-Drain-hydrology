import unittest
from swmm_api import read_inp_file


class TestHistoricalEventAlignment(unittest.TestCase):
    def test_era5_and_synth_swmm_intervals_and_dates_aligned(self):
        era_inp = read_inp_file("outputs/historical_v2/MUM_2024_07_08_ERA5/MUM_2024_07_08_ERA5_gravity_passive.inp")
        self.assertEqual(str(era_inp.RAINGAGES["RG_Mumbai"].interval), "1:00")
        self.assertEqual(str(era_inp.OPTIONS["START_DATE"]), "2024-07-07")

        syn_inp = read_inp_file("outputs/historical_v2/SYNTH_198MM_center_peak/SYNTH_198MM_center_peak_gravity_passive.inp")
        self.assertEqual(str(syn_inp.RAINGAGES["RG_Mumbai"].interval), "0:15")
        self.assertEqual(str(syn_inp.OPTIONS["START_DATE"]), "2024-07-08")


if __name__ == "__main__":
    unittest.main()
