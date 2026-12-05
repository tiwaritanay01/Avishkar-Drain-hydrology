# MPC Detention Overflow Defect — Controlled Fix and Verification

## 1. Executive Summary

A forensic audit of the `MPCController._rollout_cost()` implementation (`scripts/mpc_controller.py`) identified a structural prediction defect: the internal detention storage update silently clamped predicted storage to `self.det_max_d` using `min(self.det_max_d, ...)`, discarding any excess inflow without an overflow penalty. As a result, during extreme `198.25 mm` synthetic storm scenarios (`SYNTH_198MM_*`), the baseline MPC kept `ORIF_Divert_1` and `ORIF_Divert_2` 100% open after `DET_Basin` reached full capacity (`2,640 m³` gravity / `3,600 m³` pumped), causing `18,490–23,299 m³` of simulated `DET_Basin` overflow.

**Fix summary (`scripts/mpc_controller.py`):**
1. Replaced silent `min()` clamping in `_rollout_cost()` with explicit unclamped volume accounting (`v_det_unclamped`), computing `det_overflow_vol = max(0.0, v_det_unclamped - v_det_cap)` and adding `w_det_overflow * det_overflow_vol` (`w_det_overflow = 12.0`) to the rollout objective.
2. Added defensive saturation and availability constraints in `MPCController.step()`:
   - `J6 / 2.4 >= 0.95` blocks `ORIF_Divert_1` (`grid_u1 = (0.0,)`);
   - `DET_Basin / det_max_d >= 0.90` blocks `ORIF_Divert_2` (`grid_u2 = (0.0,)`);
   - `pump_available = False` forces `outlet = 0.0`.

**Verification summary (22 paired live EPA SWMM 5.2.4 runs + 59 unit/integration tests):**
- **Detention overflow eliminated:** `det_overflow_m3` dropped from `18,490.13–23,299.23 m³` to **`0.00 m³`** across all 7 synthetic extreme scenarios.
- **Total system flooding reduced:** Total flooding (`J1–J8` + `DET_Basin`) dropped by **`16–23%`** (`9,393–12,482 m³`) across all 7 synthetic scenarios, bringing MPC-SWMM back below both Passive (`49,324.01 m³`) and Rule-Based (`49,881.91 m³`) in `SYNTH_198MM_center_peak` (`48,119.55 m³` gravity, `47,268.28 m³` pumped).
- **Honest trade-offs:** Because `DET_Basin` is no longer used as an unbounded sink once near capacity, diverted-away storm volume remains in the main trunk (`J1–J8`), increasing `J1–J8` street flooding (`37,265.57 -> 48,119.55 m³` in `SYNTH_198MM_center_peak` gravity), raising peak `C8` outfall (`4.8302 -> 5.1816 m³/s`), and increasing actuator switches (`24 -> 89`).

---

## 2. Baseline Verification and Root Cause

Inspection of the original EPA SWMM 5.2.4 `.rpt` files for `SYNTH_198MM_center_peak` confirmed that the reported overflow was directly measured `DET_Basin` node flooding:
- **Gravity MPC-SWMM (`SYNTH_198MM_center_peak_gravity_mpc_swmm.rpt`):** `DET_Basin` flooded for `5.49 hours`, peaking at `1.566 CMS` (`22.897 × 10⁶ L = 22,897 m³` in `.rpt` summary; `22,917.61 m³` integrated at 60 s steps), while `J1–J7` summed to `37.254 × 10⁶ L` (`37,265.57 m³` at 60 s steps).
- **Pumped MPC-SWMM (`SYNTH_198MM_center_peak_pumped_mpc_swmm.rpt`):** `DET_Basin` flooded for `5.02 hours`, peaking at `1.512 CMS` (`19.765 × 10⁶ L`).

In the baseline `_rollout_cost()`, `d_det_next = min(self.det_max_d, max(0.0, d_det + dv_det / self.det_area))` capped predicted storage at `det_max_d` without charging any cost for `dv_det` exceeding remaining storage. Consequently, opening `ORIF_Divert_1` and `ORIF_Divert_2` reduced predicted trunk depths (`J2, J3, J6, J7`) for "free" even when `DET_Basin` was 100% full.

---

## 3. Implemented Fix (`scripts/mpc_controller.py`)

### 3.1 Explicit Overflow Accounting in `_rollout_cost()`
When `enable_overflow_fix=True` (default):
- `v_det_cap = self.det_max_d * self.det_area` (`2,640 m³` gravity; `3,600 m³` pumped).
- `v_det_unclamped = max(0.0, d_det * self.det_area + dv_det)`.
- `det_overflow_vol = max(0.0, v_det_unclamped - v_det_cap)`.
- `d_det = min(self.det_max_d, v_det_unclamped / self.det_area)` (physical tank state remains bounded after recording overflow).
- Stage cost adds `self.cfg.w_det_overflow * det_overflow_vol`.

**Penalty coefficient rationale (`w_det_overflow = 12.0`):**
In the rollout, `1 m³` of diverted water reduces trunk volume and lowers junction surcharge penalties by approximately `w_surcharge * dt / A_junc` (order `1–5` per `m³` depending on junction surcharge). Setting `w_det_overflow = 12.0` per `m³` of overflow ensures that spilling `DET_Basin` is strictly more expensive than retaining water in the trunk, while preserving full use of `DET_Basin` whenever remaining capacity exists.

### 3.2 Defensive Control Constraints (`MPCController.step()`)
- `J6 / 2.4 >= 0.95` -> `grid_u1 = (0.0,)` (prevents diverting into a surcharged/full `J6` branch).
- `DET_Basin / det_max_d >= 0.90` -> `grid_u2 = (0.0,)` (90% storage cap prevents late-horizon overshoot between control steps).
- `pump_available = False` -> `grid_out = (0.0,)` (respects pump/outlet unavailability).
- Existing sensor dropout / NaN fallback (`_fallback()`) remains intact.

---

## 4. Paired Before/After Experimental Results

All 11 `(scenario_id, variant)` combinations were executed in WSL 2 with EPA SWMM 5.2.4 (`pyswmm 2.2.0`) under identical `.inp` geometry, rainfall, downstream boundary conditions, initial states, and 60 s control intervals (`scripts/run_mpc_overflow_experiments.py`, saved to `outputs/mpc_overflow_before_after.csv`).

| Scenario | Variant | Baseline Street (`m³`) | Baseline DET Ovf (`m³`) | Baseline Total (`m³`) | Corrected Street (`m³`) | Corrected DET Ovf (`m³`) | Corrected Total (`m³`) | Total Change (`m³`) | Peak C8 (`m³/s` Base -> Corr) | Switches (Base -> Corr) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `nominal` | `gravity` | 1,799.56 | 0.00 | 1,799.56 | 1,810.19 | 0.00 | 1,810.19 | +10.63 | 2.2822 -> 2.2836 | 9 -> 13 |
| `nominal` | `pumped` | 1,736.56 | 0.00 | 1,736.56 | 1,756.35 | 0.00 | 1,756.35 | +19.79 | 2.3514 -> 2.3425 | 11 -> 15 |
| `MUM_2024_07_08_ERA5` | `gravity` | 276.02 | 0.00 | 276.02 | 276.02 | 0.00 | 276.02 | 0.00 | 1.9948 -> 1.9948 | 73 -> 73 |
| `MUM_2024_07_08_ERA5` | `pumped` | 303.06 | 0.00 | 303.06 | 303.06 | 0.00 | 303.06 | 0.00 | 2.0654 -> 2.0654 | 76 -> 76 |
| `SYNTH_198MM_early_peak` | `gravity` | 31,308.65 | 23,299.23 | 54,607.89 | 42,125.48 | 0.00 | 42,125.48 | -12,482.41 | 4.5145 -> 4.8221 | 12 -> 70 |
| `SYNTH_198MM_early_peak` | `pumped` | 31,687.78 | 19,821.59 | 51,509.37 | 41,523.21 | 0.00 | 41,523.21 | -9,986.16 | 4.5862 -> 4.8648 | 18 -> 123 |
| `SYNTH_198MM_center_peak` | `gravity` | 37,265.57 | 22,917.61 | 60,183.18 | 48,119.55 | 0.00 | 48,119.55 | -12,063.63 | 4.8302 -> 5.1816 | 24 -> 89 |
| `SYNTH_198MM_center_peak` | `pumped` | 37,513.43 | 19,745.83 | 57,259.26 | 47,268.28 | 0.00 | 47,268.28 | -9,990.98 | 4.8795 -> 5.2097 | 26 -> 116 |
| `SYNTH_198MM_late_peak` | `gravity` | 40,734.18 | 21,805.21 | 62,539.39 | 51,237.19 | 0.00 | 51,237.19 | -11,302.20 | 4.9141 -> 5.3363 | 39 -> 112 |
| `SYNTH_198MM_late_peak` | `pumped` | 41,093.40 | 18,490.13 | 59,583.53 | 50,190.33 | 0.00 | 50,190.33 | -9,393.20 | 4.9763 -> 5.3671 | 27 -> 138 |
| `SYNTH_198MM_center_peak_tide315` | `gravity` | 37,315.63 | 22,961.11 | 60,276.73 | 48,182.90 | 0.00 | 48,182.90 | -12,093.83 | 4.8284 -> 5.1815 | 22 -> 85 |

All 22 runs maintained routing continuity errors within `[-0.132%, -0.002%]`.

### Comparison Against Passive and Rule-Based (`SYNTH_198MM_center_peak`, `outputs/historical_validation_metrics.csv`)
- **Gravity:** Passive = `49,324.01 m³` | Rule-Based = `49,881.91 m³` | Baseline MPC = `60,183.18 m³` | **Corrected MPC = `48,119.55 m³`** (`-2.44%` vs Passive).
- **Pumped:** Passive = `49,311.45 m³` | Rule-Based = `49,031.06 m³` | Baseline MPC = `57,259.26 m³` | **Corrected MPC = `47,268.28 m³`** (`-4.14%` vs Passive).

---

## 5. Timeline & Physical Mechanism (`SYNTH_198MM_center_peak`, Gravity)

From `outputs/mpc_overflow_controller_timeline.csv`:
- **Baseline MPC:** `DET_Basin` reaches `2,640.0 m³` at `t=150 min` and overflows (`0.8373 CMS`, peaking at `1.5657 CMS` at `t=270 min`) while `orif1=1.0, orif2=1.0` stay open through `t=420 min`.
- **Corrected MPC:** `orif1` throttles to `0.0` at `t=105 min`, and both `orif1=0.0, orif2=0.0` close at `t=135 min` (`det_vol_m3 = 2,391.57 m³`, ~90.6% capacity). `DET_Basin` peaks at `2,485.03 m³` with `0.00 m³` overflow throughout.

---

## 6. Genuine Improvements, Trade-offs, and Remaining Limitations

- **Genuine improvements:**
  - Completely eliminates `DET_Basin` overflow (`0.00 m³` in all 11 pairs) and cuts total system flooding by `9,393–12,482 m³` in extreme storms.
  - Preserves `MUM_2024_07_08_ERA5` performance identically (`276.02 m³` gravity, `303.06 m³` pumped) and keeps `nominal` within `1%` (`1,799.56 -> 1,810.19 m³` gravity).
  - Reduces total flood duration in `SYNTH_198MM_*` from `402–435 min` down to `236–293 min`.
- **Trade-offs:**
  - `J1–J8` street flooding increases by `~9,100–10,900 m³` in `SYNTH_198MM_*` because storm volume is no longer spilled out of `DET_Basin`.
  - Peak `C8` outfall discharge increases by `~0.28–0.42 m³/s` in `SYNTH_198MM_*`.
  - Actuator switching increases (`24 -> 89` in `SYNTH_198MM_center_peak` gravity) as `orif2` modulates near the 90% storage threshold.
- **Remaining limitations:**
  - Under a `198.25 mm` 6-hour cloudburst, `2,640–3,600 m³` of detention storage is physically small relative to `~47,000–51,000 m³` of total runoff excess; no control policy can eliminate street flooding without additional physical storage or conveyance capacity.
  - The controller still uses a simplified linear-reservoir internal model and persistent rainfall-runoff assumption; real-time rainfall forecasting and smoother rate-of-change penalties could reduce actuator switching near the 90% threshold.

---

## 7. Regression Test Results (`outputs/mpc_overflow_test_results.json`)

Full WSL 2 test suite (`unittest discover -s tests -v`): **59 / 59 tests passed** in `0.402 s` (`0` failed, `0` skipped), including the 2 new regression tests in `tests/test_mpc_overflow_fix.py`.
