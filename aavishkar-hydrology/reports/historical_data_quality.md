# Historical Data Quality Report — 8 July 2024 Mumbai Event

## 1. Machine-Readable & Reported Datasets
- **ERA5-Land Hourly (`MUM_2024_07_08`):** `72` hourly records (`2024-07-07T00:00` to `2024-07-09T23:00 IST`), `0.0%` missing values, `0` duplicates, `0` negative/invalid values, `interpolated: false`. Total `118.1 mm`, peak `14.7 mm/h`. Classification: **`OBSERVED_SECONDARY`**.
- **BMC 6-Hour Reported Totals (`01:00–07:00 IST`, 8 July 2024):** Pratikshanagar `220.2 mm`, Rawali Camp `176.3 mm` (mean `198.25 mm`). Classification: **`REPORTED_DAILY_TOTAL`** (multi-hour cumulative, 15-min AWS CSV unavailable).
- **IMD Santacruz / Colaba (`24 h` ending `08:30 IST`, 8 July 2024):** Santacruz `268.0 mm` (`>170 mm` in `02:30–05:30 IST`), Colaba `84.0 mm` (`110.5 mm` evening). Classification: **`REPORTED_DAILY_TOTAL`**.
- **IMD Data Service Portal (`dsp.imdpune.gov.in/data_request_form_dsp.php`):** Requires manual data request; 15-min station CSVs not publicly downloadable.
- **Tide Gauge:** No verified local Mahim Creek 8 July 2024 tide-gauge series tied to SWMM datum (`SYNTHETIC_TIDE` sensitivity used separately).

## 2. Quality & Spatial Compatibility Assessment
- Because ERA5-Land averages over a `~9 km × 9 km` cell (`~81 km²`) vs our `0.63 km²` Sion–Chunabhatti network, it under-represents the `176.3–220.2 mm` 6-hour convective core by `~40–55%`.
- Therefore, both the `OBSERVED_SECONDARY` ERA5-Land replay and a clearly labeled `SYNTHETIC_DISAGGREGATION` sensitivity experiment (`198.25 mm` over 6 h across `early_peak`, `center_peak`, `late_peak`) are executed.
