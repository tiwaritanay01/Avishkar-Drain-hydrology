# Aavishkar Hydrology (Sion–Chunabhatti) — Complete System Capabilities, Real-Data Validation & Evidence Audit

**Audit Date:** 2026-12-06  
**Project Root:** `C:\dev\avishkar\aavishkar-hydrology`  
**Overall Verification Status:** **59 / 59** automated unit & integration tests passing (WSL 2, EPA SWMM `5.2.4`), **22** paired before/after MPC SWMM runs verified, **102+** robustness/sensitivity SWMM runs audited, and **live Wokwi ESP32 RFC2217** hardware-in-the-loop (HIL) loop verified (`PASSED`).

---

## 1. Complete Context of the Solution

### 1.1 The Problem
The Sion–Chunabhatti urban drainage corridor in Mumbai (`J1–J8` trunk network discharging through `C8` into `OUT_MahimCreek`) experiences severe monsoon waterlogging when intense short-duration rainfall coincides with elevated downstream creek/tidal stages (`2.55 m` reference stage; `3.15 m` adverse high-tide sensitivity). In the baseline (`original`) network, passive operation leaves `DET_Basin` under-utilized or prone to reverse-flow backfeeding (`1,002.93 m³` reverse flow under `MUM_2024_07_08_ERA5`; `1,737.18 m³` under `SYNTH_198MM_center_peak`).

### 1.2 System Architecture (4 Integrated Layers)
1. **Corrected Hydraulic Models (EPA SWMM 5.2.4 / `pyswmm 2.2.0`):**
   - `models/sion_chunabhatti_original.inp`: Unmodified baseline reference preserved byte-for-byte.
   - `models/sion_chunabhatti_gravity.inp`: Raised `DET_Basin` invert (`3.60 m`, MaxDepth `2.2 m`, `2,640 m³` capacity) with flap-gated diversion (`ORIF_Divert_2`) and gravity outlet `C_Det_Out -> J7` (zero reverse flow).
   - `models/sion_chunabhatti_pumped.inp`: `DET_Basin` (`3.00 m` invert, MaxDepth `3.0 m`, `3,600 m³` capacity) with pumped outlet `P_Det_Out` (`PUMP_DET_CURVE` `PUMP3`, `0.15 m³/s` nominal) to `J7` (zero reverse flow).
2. **Real-Time Control Layer (`scripts/mpc_controller.py`):**
   - Evaluates **Passive**, **Rule-Based**, **Original MPC** (`enable_overflow_fix=False`), and **Corrected MPC** (`enable_overflow_fix=True`).
   - Corrected `MPCController` uses a 3-step (`3 × 300 s = 15 min`) physics-based rolling horizon with explicit unclamped detention storage accounting (`det_overflow_vol = max(0.0, v_det_unclamped - v_det_cap)`, penalty `w_det_overflow = 12.0`), downstream `C8` cap protection (`2.22 m³/s`), defensive cutoffs (`J6 / 2.4 >= 0.95` disables `ORIF_Divert_1`; `DET_Basin / det_max_d >= 0.90` disables `ORIF_Divert_2`), `pump_available` enforcement on `P_Det_Out`, and deterministic `_rule_fallback` on sensor fault or `NaN`.
3. **Stress-Testing & Sensitivity Layer:**
   - **Tidal boundary injection** (`2.55 m` fixed vs `3.15 m` high tide).
   - **15-scenario fault engine** (conduit `C3` blockage, sensor dropout, actuator stuck/intermittent).
   - **MPC robustness suite** (`scripts/run_mpc_robustness_audit.py`): actuator dwell-time comparison, `w_det_overflow` sensitivity (`0–48`), and delayed/frozen sensor + pump-unavailability testing.
4. **Live Hardware-in-the-Loop (HIL) Layer (`hardware/wokwi/sketch.ino`, `scripts/hardware_gateway.py`):**
   - ESP32 firmware (`sion-node-01`) communicates JSON telemetry, control commands, and acknowledgements over `rfc2217://localhost:4000` with sequence tracking, bounds checking, duplicate-command rejection, ack-timeout detection, and safe fallback on frozen/disconnected sensors, feeding `outputs/hil_state.json`.

---

## 2. What the System Is Now Capable Of

- **Real-time flood & detention optimization:** Coordinates `ORIF_Divert_1`, `ORIF_Divert_2`, and `C_Det_Out` / `P_Det_Out` every 60 s using a 15-minute predictive lookahead without overflowing `DET_Basin` (`0.00 m³` detention overflow across all 11 nominal, historical, and extreme cloudburst scenarios).
- **Safe operation under physical & telemetry faults:** Automatically falls back to conservative rule-based control on `sensor_fault=True` or non-finite inputs, disables `P_Det_Out` when `pump_available=False` (while respecting that `C_Det_Out` in `gravity` is an unpumped gravity conduit), and supports optional minimum dwell-time enforcement to cut 1-minute gate chattering by `42–49%`.
- **Reproducible counterfactual & sensitivity evaluation:** Runs deterministic, SHA-256-verified SWMM experiments comparing `Passive`, `Rule-Based`, `Original_MPC`, and `Corrected_MPC` under identical rainfall, geometry, and boundary conditions.
- **Live ESP32 closed-loop actuation:** Streams live telemetry from Wokwi ESP32 over RFC2217, dispatches MPC/rule-based gate-angle and pump commands, verifies physical/simulated execution via matching command acknowledgements, and logs every exchange to `outputs/hil_state.json`.

---

## 3. Proof of Testing with Real Data & Live Hardware

### 3.1 Real Historical Rainfall Event (`MUM_2024_07_08_ERA5`)
- **Provenance (`data/historical/metadata/manifest.json`, `MUM_2024_07_08_quality.json`):**
  - Source: Open-Meteo / Copernicus ERA5-Land `~9 km` reanalysis (`data/historical/raw/MUM_2024_07_08_era5.json`, SHA-256 `e51f43d31e1462e75d922b5bea212759618c9cd6fc1fcb240a5b2413a6a72c8a`).
  - Grid cell: `(19.015816°N, 72.86982°E)`, `Asia/Kolkata` (`+05:30`), `72` hourly records (`2024-07-07T00:00` to `2024-07-09T23:00 IST`), `0.0%` missing, `interpolated: false`, exact `118.1 mm` total, `14.7 mm/h` peak.
- **Counterfactual Results (`outputs/mpc_final_comparison.csv`, `2.55 m` outfall):**
  - **Gravity:** Passive = `1,764.68 m³` -> Rule-Based = `354.14 m³` (`-79.9%`) -> **Corrected MPC = `276.02 m³` (`-84.4%`, `0.00 m³` DET overflow)**.
  - **Pumped:** Passive = `1,764.68 m³` -> **Rule-Based = `196.23 m³` (`-88.9%`)** -> Corrected MPC = `303.06 m³` (`-82.8%`, `0.00 m³` DET overflow).

### 3.2 Real BMC Station-Anchored Extreme Cloudburst Sensitivity (`SYNTH_198MM_*`)
Because ERA5-Land (`~9 km`) smoothed the localized 8 July 2024 convective core, the system was also stress-tested against `198.25 mm / 6 h` (the exact mean of **BMC Pratikshanagar `220.2 mm`** and **BMC Rawali Camp `176.3 mm`** during `2024-07-08 01:00–07:00 IST`, IMD Santacruz `268.0 mm`), disaggregated across 3 temporal profiles (`early_peak`, `center_peak`, `late_peak`) plus `3.15 m` high tide:

| Scenario | Variant | Passive (`m³`) | Rule-Based (`m³`) | Original MPC (`m³` [Street + DET]) | Corrected MPC (`m³` [Street + DET]) |
|---|---|---:|---:|---:|---:|
| `nominal` (12 h) | `gravity` | 3,125.77 | 1,890.33 | 1,799.56 (`0.0`) | 1,810.19 (`0.0`) |
| `nominal` (12 h) | `pumped` | 3,127.07 | 1,814.26 | 1,736.56 (`0.0`) | 1,756.35 (`0.0`) |
| `SYNTH_198MM_early_peak` | `gravity` | 43,230.28 | 43,971.46 | 54,607.89 (`23,299.2`) | **42,125.48** (`0.0`) |
| `SYNTH_198MM_early_peak` | `pumped` | 43,224.49 | 43,299.56 | 51,509.37 (`19,821.6`) | **41,523.21** (`0.0`) |
| `SYNTH_198MM_center_peak` | `gravity` | 49,353.41 | 49,881.91 | 60,183.18 (`22,917.6`) | **48,119.55** (`0.0`) |
| `SYNTH_198MM_center_peak` | `pumped` | 49,341.33 | 49,031.06 | 57,259.26 (`19,745.8`) | **47,268.28** (`0.0`) |
| `SYNTH_198MM_late_peak` | `gravity` | 52,525.29 | 52,903.37 | 62,539.39 (`21,805.2`) | **51,237.19** (`0.0`) |
| `SYNTH_198MM_late_peak` | `pumped` | 52,513.28 | 51,875.37 | 59,583.53 (`18,490.1`) | **50,190.33** (`0.0`) |
| `SYNTH_198MM_center_peak_tide315` | `gravity` | 49,421.90 | 49,969.97 | 60,276.73 (`22,961.1`) | **48,182.90** (`0.0`) |

- **Key proof:** `Corrected_MPC` eliminates `100%` of `DET_Basin` overflow (`0.00 m³` across all 7 extreme runs) and achieves the lowest total flooding in every extreme cloudburst scenario.

### 3.3 Live Wokwi ESP32 Hardware-in-the-Loop Verification (`reports/live_wokwi_verification.md`)
- **Environment:** `Wokwi.wokwi-vscode v4.1.0`, `arduino-cli 1.6.0` (`esp32:esp32@4.0.0`, `ESP32Servo@3.2.1`, `ArduinoJson@7.4.3`), `pyserial 3.5` on `rfc2217://localhost:4000` (`TcpTestSucceeded: True`).
- **Observed Live Results (`used_real_wokwi: true`, `outputs/live_wokwi_run_log.json`):**
  - Live telemetry (`sion-node-01`, `seq=69..78`).
  - Bidirectional actuation (`cmd-live-0065`: `65°` servo, pump ON, warning LED) acknowledged (`applied=true, actual_gate_position=65, pump_status="on"`) and confirmed on next telemetry (`seq=70`), latency `515.25–617.25 ms`.
  - Live fault handling verified: out-of-bounds rejection (`gate=120 -> gate_out_of_bounds`), duplicate rejection (`duplicate_command`), frozen & disconnected sensors (`safe_fallback`), and missing-ack timeout (`ack_timeout`).

---

## 4. Supporting Evidence Index & Honest Limitations

### 4.1 Supporting Artifacts & Test Suite
- **Automated Regression Suite (`WSL 2`, `unittest discover -s tests -v`):** **`59 / 59` tests passed in `0.346 s`** (`0` failed, `0` skipped), covering model integrity, hydraulic continuity, tidal boundaries, fault scenarios, historical data ingestion/alignment, MPC overflow & fallback unit tests (`tests/test_mpc_overflow_fix.py`), and hardware protocol/gateway/adapter tests (`outputs/mpc_overflow_test_results.json`).
- **Key Supporting Reports & Datasets:**
  - `reports/mpc_overflow_defect_and_fix.md` & `outputs/mpc_overflow_before_after.csv` (22 paired SWMM runs)
  - `reports/mpc_final_robustness_audit.md` (switching, penalty sensitivity `w_det_overflow = 0..48`, sensor delay/freeze/pump-loss robustness, 4-strategy comparison)
  - `outputs/mpc_switching_analysis.csv`, `outputs/mpc_overflow_weight_sensitivity.csv`, `outputs/mpc_threshold_robustness.csv`, `outputs/mpc_final_comparison.csv`
  - `reports/historical_counterfactual_audit.md` & `reports/live_wokwi_verification.md`

### 4.2 Honest Limitations & Trade-offs
1. **No universal MPC superiority:** On `MUM_2024_07_08_ERA5` (`pumped`), `Rule-Based` (`196.23 m³`) outperforms `Corrected_MPC` (`303.06 m³`) because MPC's `2.22 m³/s` `C8` outfall cap is conservative during moderate runoff.
2. **Physical capacity ceiling:** Under a `198.25 mm / 6 h` cloudburst, `2,640–3,600 m³` of detention storage cannot eliminate street flooding (`41,523–51,237 m³` residual flooding remains).
3. **Threshold chattering & dwell-time trade-off:** The `90% DET_Basin` cutoff causes `ORIF_Divert_2` 1-minute oscillations (`45–60`); adding a 5-minute dwell time reduces 1-minute oscillations by `42–49%` with `< 0.04%` flood-volume impact.
4. **Telemetry dependency:** 5-minute sensor delay causes minor overflow (`524.75–904.16 m³`), and frozen sensors below `90%` without `sensor_fault=True` blind the threshold guard — confirming that upstream stale-sensor detection in `HardwareGateway` is required in deployment.
