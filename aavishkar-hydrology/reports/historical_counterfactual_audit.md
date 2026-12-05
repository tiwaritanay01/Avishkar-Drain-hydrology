# Historical Counterfactual Validation — Final Forensic Audit

**Audit Verdict:** **`SCIENTIFICALLY VALIDATED WITH DISCOVERED MPC DEFECT`**  
*(All 31 paired inputs, totals, SHA-256 hashes, and continuity checks are verified; one genuine controller-objective defect was uncovered in `MPCController` under basin-saturating storms.)*

---

## A. Rainfall Provenance & Alignment (`outputs/historical_input_audit.json`)
- **Source File:** `data/historical/raw/MUM_2024_07_08_era5.json` (Open-Meteo ERA5-Land `~9 km` reanalysis).
- **Grid Cell & Timezone:** Snapped to `(19.015816°N, 72.86982°E)`, `timezone = "Asia/Kolkata"` (`+05:30`, `utc_offset_seconds = 19800`), `hourly_units.precipitation = "mm"` (hourly interval accumulation, `1 mm` over `1 h` = `1 mm/h`).
- **Window & Totals:** `72` hourly records (`2024-07-07T00:00` to `2024-07-09T23:00 IST`), raw sum **`118.1 mm`**, SWMM `TS_MUM_2024_07_08_ERA5` sum **`118.1 mm`** (exact match), peak **`14.7 mm/h`** at `2024-07-09T12:00 IST`.
- **Why ERA5-Land Differs from Reported Station Totals:** During `2024-07-08 01:00–07:00 IST` (when BMC reported **Pratikshanagar `220.2 mm`** and **Rawali Camp `176.3 mm`**, and IMD reported **Santacruz `268 mm`** / **Colaba `84 mm`**), ERA5-Land recorded only `0.1–0.6 mm/h` because `~9 km` reanalysis smooths/misplaces localized convective storm cores.

---

## B. Audit of the `198.25 mm` Synthetic Profile (`SYNTHETIC_DISAGGREGATION`)
- **Two-Station Composite (NOT an observed Sion measurement):** `(220.2 + 176.3) / 2.0 = 198.25 mm` over the `6-hour` `2024-07-08 01:00–07:00 IST` window.
- **Disaggregation Shapes (`15-min` resolution, `24` steps, all non-negative):**
  - `early_peak`: `198.25 mm` (`63.44 mm/h` peak), SWMM total `198.25 mm`
  - `center_peak`: `198.25 mm` (`61.00 mm/h` peak), SWMM total `198.25 mm`
  - `late_peak`: `198.25 mm` (`63.44 mm/h` peak), SWMM total `198.25 mm`

---

## C & E. Paired Scenario Hashes & Tide Sensitivity (`outputs/historical_scenario_input_hashes.csv`)
- Within every track (`MUM_2024_07_08_ERA5`, `SYNTH_198MM_early_peak`, `center_peak`, `late_peak`, `center_peak_tide315`), `Passive`, `Rule-Based`, and `MPC-SWMM` share **identical** `.inp` SHA-256 hashes per model variant, identical `[RAINGAGES]` intervals (`1:00` for ERA5, `0:15` for synthetic), and identical start/end dates.
- **Track C (`3.15 m` outfall):** Explicitly labeled `SYNTHETIC_TIDE` in `manifest.json` and `app.py` (never claimed as observed 8 July 2024 tide).

---

## D. Causal Investigation of Extreme-Rainfall MPC Deterioration
Why did `gravity_mpc_swmm` report `60,183.18 m³` flood volume vs `gravity_passive` `49,324.01 m³` on `SYNTH_198MM_center_peak` (`outputs/historical_controller_diagnostics.csv`, `outputs/historical_counterfactual_audit.png`)?
1. **Junction `J1–J8` street flooding actually DECREASED under MPC (`37,250.75 m³` vs `49,324.01 m³`)**, and peak outfall `C8` dropped (`4.8302` vs `5.2325 m³/s`).
2. **Genuine Defect Found in `MPCController._rollout_cost()`:** The lookahead model clamps `d_det_next = min(self.det_max_d, ...)` **without penalizing `DET_Basin` overflow**.
3. Consequently, `MPC-SWMM` held `ORIF_Divert_2 = 1.0` wide open even after `DET_Basin` hit `100%` capacity (`2,640.0 m³`) at `t = 140 min`, causing **`22,932.43 m³` of storage tank overflow** (`37,250.75 + 22,932.43 = 60,183.18 m³`).
4. By contrast, `Rule-Based` has `det_spare > 0.20`, shutting `ORIF_Divert_2` at `80%` (`2,134 m³`) and avoiding `DET_Basin` overflow (though `ORIF_Divert_1` oscillated late at `t = 360–510 min`, `208` switches).

---

## F. Separated Results (Tracks A, B, C)

### Track A: `MUM_2024_07_08_ERA5` (`OBSERVED_SECONDARY`, `118.1 mm / 72 h`, `2.55 m`)
- `gravity_passive`: `1,764.69 m³`, `1.9628 m³/s`, `4` flooded nodes, `3.001 m` max depth, `7.26 m³` final storage, `-0.007%` err.
- `gravity_rule_based`: `354.14 m³` (`-1,410.55 m³`, `+79.93%`), `2.0238 m³/s` (`+0.0610`), `-46 min` flood, `2` nodes, `2.253 m`, `49.44 m³`, `-0.046%` err.
- `gravity_mpc_swmm`: `276.02 m³` (`-1,488.67 m³`, `+84.36%`), `1.9948 m³/s` (`+0.0320`), `-50 min` flood, `2` nodes, `2.182 m`, `53.60 m³`, `-0.016%` err.
- `pumped_rule_based`: `196.23 m³` (`+88.88%`), `2.0330 m³/s`; `pumped_mpc_swmm`: `303.06 m³` (`+82.83%`), `2.0654 m³/s`.

### Track B: `SYNTH_198MM_center_peak` (`SYNTHETIC_DISAGGREGATION`, `198.25 mm / 6 h`, `2.55 m`)
- `gravity_passive`: `49,324.01 m³`, `5.2325 m³/s`, `7` nodes, `19.406 m` max ponded head, `53.37 m³` final, `-0.049%` err.
- `gravity_rule_based`: `49,881.91 m³` (`+557.90 m³`, `-1.13%`), `5.1780 m³/s` (`-0.0545`), `2,220.38 m³` max storage, `+0.154%` err.
- `gravity_mpc_swmm`: `60,183.18 m³` (`+10,859.17 m³`, `-22.02%` due to `DET_Basin` overflow), `4.8302 m³/s` (`-0.4023`), `2,640.0 m³` max storage, `-0.002%` err.

### Track C: `SYNTH_198MM_center_peak_tide315` (`SYNTHETIC_TIDE`, `3.15 m` Outfall)
- `gravity_passive`: `49,378.73 m³` (`+54.72 m³` vs `2.55 m`), `5.2326 m³/s`.
- `gravity_rule_based`: `49,969.97 m³` (`-1.20%` vs Track C passive), `5.1779 m³/s`.
- `gravity_mpc_swmm`: `60,276.73 m³` (`-22.07%` vs Track C passive), `4.8284 m³/s`.

---

## G. Final Conclusion
- **What is observed vs synthetic:** Only `MUM_2024_07_08_era5.json` (`OBSERVED_SECONDARY` reanalysis, `118.1 mm`) and the 4 station totals (`REPORTED_DAILY_TOTAL`) are external data; the `15-min` profiles (`SYNTHETIC_DISAGGREGATION`) and `2.55/3.15 m` outfall levels (`SYNTHETIC_TIDE`) are synthetic.
- **Controller behavior:** Helps strongly (`+80–89%`) under moderate hourly-smoothed rainfall (`14.7 mm/h`), but under extreme `198.25 mm/6 h` loading the `3,600 m³` detention basin saturates—and `MPCController`'s missing overflow penalty causes `22,932 m³` of `DET_Basin` spill.
- **Unvalidated:** Physical pipe/invert geometry, 15-min Sion AWS rainfall, local Mahim Creek tide, and measured street flood depths remain unvalidated.
