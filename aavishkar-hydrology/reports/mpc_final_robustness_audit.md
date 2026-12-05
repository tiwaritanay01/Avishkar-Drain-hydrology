# Final MPC Robustness and Trade-off Audit

## 1. Executive Summary

This audit evaluates the corrected Model Predictive Controller (`MPCController(..., enable_overflow_fix=True)` in `scripts/mpc_controller.py`) across hydraulic accounting, actuator switching stability, overflow-penalty sensitivity, defensive threshold robustness, and a unified 4-strategy comparison (`Passive`, `Rule-Based`, `Original_MPC`, `Corrected_MPC`) without modifying any SWMM network geometry or rainfall inputs.

**Key verdict:** The corrected MPC is hydraulically sound, eliminates `DET_Basin` overflow (`0.00 m³` across all 11 nominal, historical, and extreme cloudburst scenarios), and is highly insensitive to `w_det_overflow` across `[3.0, 48.0]`. However, it is **not universally superior** across every metric and storm regime: it trades higher `ORIF_Divert_2` switching near the `90%` storage cutoff (`68–109` switches, reducible by `42–49%` in 1-minute oscillations with a 5-minute dwell time) and, under `MUM_2024_07_08_ERA5` (pumped), trails `Rule-Based` (`303.06 m³` vs `196.23 m³`).

---

## 2. Hydraulic Accounting Verification (22 Paired Runs)

Independent extraction of EPA SWMM 5.2.4 `.rpt` summaries (`Node Flooding Summary` for `J1–J8` and `DET_Basin`, `Storage Volume Summary`, `Outfall Loading Summary`, and `Flow Routing Continuity`) against `outputs/mpc_overflow_before_after.csv` confirms:

1. **No double counting:** `total_flood_m3 == street_flood_j1_j8_m3 + det_overflow_m3` holds within `<= 0.02 m³` rounding across all 22 runs. `DET_Basin` is never included in `J1–J8`.
2. **CSV vs `.rpt` agreement:** On all extreme `SYNTH_198MM_*` runs, 60-second step integration agrees with SWMM's internal sub-minute `.rpt` totals within `0.01–0.07%` (e.g., `SYNTH_198MM_center_peak` gravity: Original MPC `60,183.18 m³` CSV vs `60,151.0 m³` RPT [`37,254.0` `J1–J8` + `22,897.0` `DET_Basin`]; Corrected MPC `48,119.55 m³` CSV vs `48,126.0 m³` RPT [`48,126.0` `J1–J8` + `0.0` `DET_Basin`]).
3. **Mass balance:** Routing continuity errors remain within `[-0.132%, -0.002%]` across all 22 runs.

---

## 3. Actuator Switching Investigation (`outputs/mpc_switching_analysis.csv`)

In `SYNTH_198MM_center_peak` (gravity), total switches increased from `24` (Original MPC) to `89` (Corrected MPC):

- **Dominant actuator:** `ORIF_Divert_2` causes **68 / 89** (`76%`) of switches in gravity (`ORIF_Divert_1`: `13`, `C_Det_Out`: `10`) and **109 / 116** (`94%`) in pumped (`ORIF_Divert_1`: `12`, `P_Det_Out`: `2`).
- **Oscillation mechanism:** **45 / 89** (`51%`) gravity switches and **60 / 116** (`52%`) pumped switches are adjacent 1-minute `A -> B -> A` reversals, and **59 / 89** (`66%`) / **85 / 116** (`73%`) occur in the `88–92%` `DET_Basin` / `93–97%` `J6` threshold band. When `DET_Basin >= 90%`, the hard cutoff forces `ORIF_Divert_2 = 0.0`; `C_Det_Out` / `P_Det_Out` drains the tank slightly below `90%` on the next minute, re-enabling `ORIF_Divert_2` and immediately refilling it above `90%`.
- **Physical feasibility:** A `0.45 m × 0.45 m` sluice gate typically requires ~30–60 s per full stroke, making 1-minute full-stroke reversals physically aggressive.
- **Controlled minimum dwell-time comparison** (enforced externally without altering default `MPCController`, while preserving immediate safety closure at `DET_Basin >= 90%` or `J6 >= 95%`):

| Scenario & Variant | Config | Total Flood (`m³`) | DET Ovf (`m³`) | Total Switches | `ORIF_Divert_2` Switches | 1-min Oscillations |
|---|---|---:|---:|---:|---:|---:|
| `SYNTH_198MM_center_peak` (`gravity`) | `original_mpc` | 60,183.18 | 22,917.61 | 24 | 12 | 10 |
| `SYNTH_198MM_center_peak` (`gravity`) | `corrected_dwell_0m` | 48,119.55 | 0.00 | 89 | 68 | 45 |
| `SYNTH_198MM_center_peak` (`gravity`) | `corrected_dwell_3m` | 48,110.16 | 0.00 | 77 | 60 | 26 |
| `SYNTH_198MM_center_peak` (`gravity`) | `corrected_dwell_5m` | 48,137.48 | 0.00 | 69 | 55 | 23 |
| `SYNTH_198MM_center_peak` (`pumped`) | `corrected_dwell_0m` | 47,268.28 | 0.00 | 116 | 109 | 60 |
| `SYNTH_198MM_center_peak` (`pumped`) | `corrected_dwell_5m` | 47,254.53 | 0.00 | 96 | 87 | 35 |
| `nominal` (`gravity`) | `corrected_dwell_0m` | 1,810.19 | 0.00 | 13 | 5 | 3 |
| `nominal` (`gravity`) | `corrected_dwell_5m` | 1,907.58 | 0.00 | 9 | 3 | 0 |

A 5-minute dwell time cuts 1-minute oscillations by **42–49%** (`45 -> 23` gravity, `60 -> 35` pumped) with `<0.04%` impact on extreme-storm flooding and `0.00 m³` detention overflow. Adding hysteresis (e.g., closing at `>= 90%` and re-enabling below `85%`) is recommended for future field deployment.

---

## 4. Overflow Penalty Sensitivity (`outputs/mpc_overflow_weight_sensitivity.csv`)

Testing `w_det_overflow` across `{0.0, 3.0, 6.0, 12.0, 24.0, 48.0}` shows strong robustness:

| Scenario (`gravity` unless noted) | `w = 0.0` (Base) Total / Ovf (`m³`) | `w = 3.0` Total / Ovf / Sw | `w = 6.0` Total / Ovf / Sw | `w = 12.0` Total / Ovf / Sw | `w = 24.0` Total / Ovf / Sw | `w = 48.0` Total / Ovf / Sw |
|---|---|---|---|---|---|---|
| `SYNTH_198MM_center_peak` (`gravity`) | 60,183 / 22,918 | 48,113 / 0.0 / 83 | 48,113 / 0.0 / 83 | 48,120 / 0.0 / 89 | 48,113 / 0.0 / 116 | 48,171 / 0.0 / 144 |
| `SYNTH_198MM_center_peak` (`pumped`) | 57,259 / 19,746 | 47,263 / 0.0 / 127 | 47,263 / 0.0 / 127 | 47,268 / 0.0 / 116 | 47,262 / 0.0 / 114 | 47,216 / 0.0 / 141 |
| `SYNTH_198MM_early_peak` (`gravity`) | 54,608 / 23,299 | 42,139 / 0.0 / 70 | 42,139 / 0.0 / 70 | 42,125 / 0.0 / 70 | 42,097 / 0.0 / 107 | 42,099 / 0.0 / 125 |
| `SYNTH_198MM_late_peak` (`gravity`) | 62,539 / 21,805 | 51,220 / 0.0 / 107 | 51,220 / 0.0 / 107 | 51,237 / 0.0 / 112 | 51,250 / 0.0 / 139 | 51,273 / 0.0 / 164 |
| `MUM_2024_07_08_ERA5` (`gravity`) | 276.02 / 0.0 | 276.02 / 0.0 / 73 | 276.02 / 0.0 / 73 | 276.02 / 0.0 / 73 | 276.02 / 0.0 / 73 | 276.02 / 0.0 / 73 |
| `nominal` (`gravity`) | 1,799.56 / 0.0 | 1,810.19 / 0.0 / 13 | 1,810.19 / 0.0 / 13 | 1,810.19 / 0.0 / 13 | 1,810.19 / 0.0 / 13 | 1,810.19 / 0.0 / 13 |

- **Robustness conclusion:** For every `w_det_overflow >= 3.0`, `det_overflow_m3` is `0.00 m³`, `total_flood_m3` varies by `< 0.14%`, and `peak_outfall_cms` varies by `< 0.01 m³/s`. Weights `>= 24.0` increase switching (`116–164`) without reducing flooding; `w_det_overflow = 12.0` is well-conditioned.

---

## 5. Defensive Threshold & Fault Robustness (`outputs/mpc_threshold_robustness.csv`)

- **In-transit water after 90% cutoff (nominal & rapid-rise rainfall):** After `DET_Basin >= 90%` (`2,376 m³` gravity / `3,240 m³` pumped) disables `ORIF_Divert_2`, water in transit raises `DET_Basin` to `2,485.03 m³` (`94.1%`, center peak gravity), `2,484.84 m³` (`94.1%`, rapid-rise early peak), and `3,345.22 m³` (`92.9%`, center peak pumped) — leaving a `5.9–7.1%` buffer and **`0.00 m³` overflow**.
- **High downstream tide (`3.15 m`):** `DET_Basin` peaks at `2,484.90 m³` with `0.00 m³` overflow (`48,182.90 m³` total flood).
- **Delayed sensors (`5 min`):** Late cutoff allows `DET_Basin` to spill `524.75 m³` (gravity) and `904.16 m³` (pumped) — a `95–98%` reduction vs Original MPC, but confirming that telemetry latency directly erodes the `10%` headroom.
- **Frozen sensors (`t >= 120 min`, without `sensor_fault=True`):** Freezing below `90%` blinds the threshold guard and causes `24,710.91 m³` (gravity) / `21,292.73 m³` (pumped) overflow, confirming that upstream stale-data detection (`sensor_fault=True` -> `_rule_fallback`) is mandatory.
- **Pump unavailability (`pump_available=False`):**
  - In `gravity`, `C_Det_Out` is a gravity conduit (no `[PUMPS]` element in `models/sion_chunabhatti_gravity.inp`), so `pump_available=False` leaves `C_Det_Out` active (`48,119.55 m³`, identical to baseline).
  - In `pumped`, `P_Det_Out` (`[PUMPS]`) is forced to `0.0` (`47,276.05 m³` total flood, `0.00 m³` overflow, `switches_outlet = 1`).

---

## 6. Final 4-Strategy Comparison (`outputs/mpc_final_comparison.csv`)

| Scenario | Variant | Passive (`m³`) | Rule-Based (`m³`) | Original MPC (`m³` [Street+DET]) | Corrected MPC (`m³` [Street+DET]) | Best Total Flood |
|---|---|---:|---:|---:|---:|---|
| `nominal` | `gravity` | 3,125.77 | 1,890.33 | 1,799.56 (0.0) | 1,810.19 (0.0) | Original / Corrected MPC |
| `nominal` | `pumped` | 3,127.07 | 1,814.26 | 1,736.56 (0.0) | 1,756.35 (0.0) | Original / Corrected MPC |
| `MUM_2024_07_08_ERA5` | `gravity` | 1,764.68 | 354.14 | 276.02 (0.0) | 276.02 (0.0) | Original / Corrected MPC |
| `MUM_2024_07_08_ERA5` | `pumped` | 1,764.68 | **196.23** | 303.06 (0.0) | 303.06 (0.0) | **Rule-Based** |
| `SYNTH_198MM_early_peak` | `gravity` | 43,230.28 | 43,971.46 | 54,607.89 (23,299) | **42,125.48** (0.0) | **Corrected MPC** |
| `SYNTH_198MM_early_peak` | `pumped` | 43,224.49 | 43,299.56 | 51,509.37 (19,822) | **41,523.21** (0.0) | **Corrected MPC** |
| `SYNTH_198MM_center_peak` | `gravity` | 49,353.41 | 49,881.91 | 60,183.18 (22,918) | **48,119.55** (0.0) | **Corrected MPC** |
| `SYNTH_198MM_center_peak` | `pumped` | 49,341.33 | 49,031.06 | 57,259.26 (19,746) | **47,268.28** (0.0) | **Corrected MPC** |
| `SYNTH_198MM_late_peak` | `gravity` | 52,525.29 | 52,903.37 | 62,539.39 (21,805) | **51,237.19** (0.0) | **Corrected MPC** |
| `SYNTH_198MM_late_peak` | `pumped` | 52,513.28 | 51,875.37 | 59,583.53 (18,490) | **50,190.33** (0.0) | **Corrected MPC** |
| `SYNTH_198MM_center_peak_tide315` | `gravity` | 49,421.90 | 49,969.97 | 60,276.73 (22,961) | **48,182.90** (0.0) | **Corrected MPC** |

### Conclusions & Trade-offs
- **Best overall under extreme cloudbursts (`SYNTH_198MM_*`) and `MUM_2024_07_08_ERA5` (gravity):** `Corrected_MPC` achieves the lowest total flooding (`0.00 m³` detention overflow) and shortest flood duration (`236–293 min`), at the cost of higher `ORIF_Divert_2` switching near the `90%` cutoff and higher `J1–J8` volume than `Original_MPC` (which achieved lower `J1–J8` volume only by spilling `18,490–23,299 m³` from `DET_Basin`).
- **Best under `MUM_2024_07_08_ERA5` (pumped):** `Rule-Based` (`196.23 m³` vs `303.06 m³` for MPC), because MPC's `2.22 m³/s` outfall cap is more conservative during moderate runoff.
- **No universal superiority:** Real-time control cannot eliminate street flooding under a `198.25 mm` 6-hour cloudburst (`41,500–51,200 m³` residual flooding) when detention capacity is `2,640–3,600 m³`.
