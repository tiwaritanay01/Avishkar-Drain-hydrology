# Historical Real-World Event Validation — 8 July 2024 Mumbai Flood

**Research Question:** *"If the proposed drainage-control strategies had been operating during the documented 8 July 2024 rainfall event, how would the modelled flooding outcomes have differed from passive drainage operation under the same historical rainfall and downstream boundary conditions?"*

**Validation Classification:** **Preliminary Event-Based Evaluation** *(Single primary event; gridded reanalysis + synthetic temporal disaggregation sensitivity; no field gauge calibration.)*

---

## 1. Historical Event Description
Between `01:00` and `07:00 IST` on **8 July 2024**, an intense monsoon cloudburst struck central Mumbai, submerging railway tracks at **Sion** and **Chunabhatti** (Harbour Line suspended between Vadala and Mankhurd from `~09:30 IST` to `~13:15 IST`, water up to `~9 inches` on tracks).

---

## 2. Sources, Provenance & Actual Data Obtained (`data/historical/metadata/manifest.json`)
| Dataset / Report | Classification | Resolution / Window | Total (mm) | Access / Provenance |
| :--- | :---: | :---: | :---: | :--- |
| `MUM_2024_07_08_era5.json` | `OBSERVED_SECONDARY` | `1 h` (`~9 km` ERA5-Land, 72 h) | `118.1` (`14.7 mm/h` peak) | Open-Meteo Archive (`CC BY 4.0`, `0%` missing) |
| Pratikshanagar Municipal School | `REPORTED_DAILY_TOTAL` | `6 h` (`01:00–07:00 IST`) | `220.2` | BMC / Media corroboration (no 15-min CSV) |
| Rawali Camp (Sion–Koliwada) | `REPORTED_DAILY_TOTAL` | `6 h` (`01:00–07:00 IST`) | `176.3` | BMC / Media corroboration (no 15-min CSV) |
| IMD Santacruz / Colaba | `REPORTED_DAILY_TOTAL` | `24 h` ending `08:30 IST` | `268.0` / `84.0` | `mausam.imd.gov.in` (`>170 mm` in `02:30–05:30 IST`) |
| `SYNTH_198MM_*` (`early/center/late`) | `SYNTHETIC_DISAGGREGATION` | `15 min` (`6 h` synthetic shapes) | `198.25` | Mean of Pratikshanagar & Rawali Camp 6h totals |
| Outfall Stage (`2.55 m` / `3.15 m`) | `SYNTHETIC_TIDE` | Fixed reference & sensitivity | — | No verified 8 July 2024 Mahim Creek gauge |

---

## 3. Data Gaps & Quality Assessment (`reports/historical_data_quality.md`)
- **Inaccessible Official Sub-Daily Data:** `dsp.imdpune.gov.in/data_request_form_dsp.php` requires manual registration/request; 15-min BMC AWS CSVs for Sion/Chunabhatti are not publicly downloadable.
- **ERA5-Land Spatial Smoothing:** `118.1 mm` over 72 h (`14.7 mm/h` peak) under-represents the `176.3–220.2 mm` 6-hour convective core by `~40–55%`.
- **Plots:** `outputs/historical_data_quality.png`, `outputs/historical_event_hydrographs.png`, `outputs/historical_flood_comparison.png`.

---

## 4. Counterfactual SWMM Results (`outputs/historical_validation_metrics.csv`, `31` Live Runs)

### Track A — `MUM_2024_07_08_ERA5` (`OBSERVED_SECONDARY`, `118.1 mm / 72 h`, `2.55 m` Outfall)
| Configuration | Flood Vol (m³) | Δ vs Passive | Reduction (%) | Peak Outfall (m³/s) | `DET_Basin` Final (m³) | Continuity Err (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `original_passive` | `1,765.76` | — | `0.00%` | `1.9378` | `531.63` (`1,002.9` rev) | `-0.015` |
| `gravity_passive` | `1,764.69` | `0.00` | `0.00%` | `1.9628` | `7.26` | `-0.007` |
| `gravity_rule_based` | `354.14` | `-1,410.55` | **`+79.93%`** | `2.0238` | `49.44` | `-0.046` |
| `gravity_mpc_swmm` | `276.02` | `-1,488.67` | **`+84.36%`** | `1.9948` | `53.60` | `-0.016` |
| `pumped_passive` | `1,764.69` | `0.00` | `0.00%` | `1.9627` | `120.00` | `-0.007` |
| `pumped_rule_based` | `196.23` | `-1,568.46` | **`+88.88%`** | `2.0330` | `179.33` | `-0.045` |
| `pumped_mpc_swmm` | `303.06` | `-1,461.63` | **`+82.83%`** | `2.0654` | `179.24` | `-0.014` |

### Track B — `SYNTH_198MM` (`SYNTHETIC_DISAGGREGATION`, `198.25 mm / 6 h`, `center_peak`, `2.55 m` Outfall)
| Configuration | Flood Vol (m³) | Δ vs Passive | Reduction (%) | Peak Outfall (m³/s) | `DET_Basin` Max (m³) | Continuity Err (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `gravity_passive` | `49,324.01` | — | `0.00%` | `5.2325` | `119.67` | `-0.049` |
| `gravity_rule_based` | `49,881.91` | `+557.90` | **`-1.13%`** | `5.1780` | `2,220.38` | `+0.154` |
| `gravity_mpc_swmm` | `60,183.18` | `+10,859.17` | **`-22.02%`** | `4.8302` | `2,640.00` (full) | `-0.002` |
| `pumped_passive` | `49,311.45` | — | `0.00%` | `5.2322` | `120.00` | `-0.048` |
| `pumped_rule_based` | `49,031.06` | `-280.39` | **`+0.57%`** | `5.2093` | `2,986.28` | `+0.007` |
| `pumped_mpc_swmm` | `57,259.26` | `+7,947.81` | **`-16.12%`** | `4.8795` | `3,600.00` (full) | `-0.020` |

*(Across `early_peak` and `late_peak` shapes and `3.15 m` tide sensitivity, the same regime holds: Rule-Based stays within `-1.78%` to `+1.15%`, while MPC-SWMM trades `+13.5%` to `+26.4%` extra local flooding for lower peak outfall `4.51–4.98 m³/s`.)*

---

## 5. External Historical Evidence Comparison
| Date / Time (IST) | Reported Rainfall | Location & Disruption | Measured Depth? | Confidence & Source |
| :--- | :--- | :--- | :---: | :--- |
| `2024-07-08 01:00–07:00` | Pratikshanagar `220.2 mm`; Rawali Camp `176.3 mm` | Sion–Kurla & Chunabhatti tracks inundated; Harbour Line suspended `09:30–13:15 IST` | Qualitative (`~9 in` news report, not gauge) | Secondary / Media (`Indian Express`, `HT`, `Rediff`) |
| `2024-07-08` (24h to `08:30`) | Santacruz `268.0 mm`; Colaba `84.0 mm` | City-wide rail/road disruption | No street gauge | Official IMD (`mausam.imd.gov.in`) |

---

## 6. Conclusion: What Is Demonstrated vs. What Remains Unproven
- **Demonstrated:** Under moderate `14.7 mm/h` ERA5-Land rainfall (`Track A`), active diversion cuts modelled flooding by **`80–89%`**. Under extreme `198.25 mm / 6 h` convective totals (`Track B`, `~125,000 m³` runoff vs `3,600 m³` basin), **storage saturates completely**: Rule-Based diversion safely shuts off (`-1.8%` to `+1.2%`), whereas MPC-SWMM's outfall-capping penalty (`w_outfall`) holds water upstream and **worsens local flooding (`-13.5%` to `-26.4%`)**.
- **Unproven / Unsupported:** The system **cannot** claim it would have prevented the actual 8 July 2024 Sion–Chunabhatti flooding; pipe geometry is uncalibrated, 15-min AWS and local tide data are absent, and real-world flood depths were not measured.
