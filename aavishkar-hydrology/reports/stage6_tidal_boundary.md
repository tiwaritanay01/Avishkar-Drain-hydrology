# Stage 6 — Dynamic Tidal Boundary & Vertical Datum Analysis

## 1. Vertical Datum Investigation & Provenance
- **Authoritative Harbour Reference (Mumbai Port Authority / Apollo Bunder):**
  - Published tidal datums at Apollo Bunder: `MSL ≈ +2.50–2.51 m` above Mumbai Chart Datum (CD), `MHWS ≈ +4.42 m CD`, `MLWS ≈ +0.76 m CD`, `HHW ≈ +5.39 m CD`, `LLW ≈ -0.44 to -0.46 m CD`.
- **SWMM Model Datum Status — `UNRESOLVED`:**
  - `sion_chunabhatti.inp` uses an unreferenced local model datum (`OUT_MahimCreek` invert `2.20 m`, `FIXED` stage `2.55 m`, `J1–J8` inverts `2.70–4.20 m`). No benchmark survey links this local datum to Apollo Bunder CD, Mahim Creek local gauge zero, or Survey of India MSL.
  - **Policy enforced in `scripts/tidal_boundary.py`:** `DatumTransform` does **not** hardcode `2.51 m` or directly insert MSL/CD into SWMM. Requesting an unconfigured absolute conversion raises `DatumUnresolvedError`.
  - **Sensitivity Method:** All dynamic tidal runs below are **provisional synthetic relative-stage sensitivity scenarios** anchored to SWMM's existing `2.55 m` outfall stage (`base ± amplitude`, semidiurnal `12.42 h` M2 period) over `12:00:00`.

---

## 2. Compound Rainfall–Tide Results (18 Live SWMM Runs)
Full data: `outputs/tidal_scenario_metrics.json`, `outputs/tidal_scenario_metrics.csv`, `outputs/stage6_tide_profiles.png`, `outputs/stage6_compound_hydrographs.png`.

| Model | Tide Scenario | Flood Vol (m³) | Peak Outfall (m³/s) | `DET_Basin` Final (m³) | Reverse Flow (m³) | Routing Err (%) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `original` | `fixed_2.55m` | `1,762.43` | `2.1985` | `664.19` | `123.43` | `-0.141` |
| `original` | `low` (`1.95 m` @ 75m) | `1,762.14` | `2.1998` | `668.39` | `123.15` | `-0.192` |
| `original` | `high` (`3.15 m` @ 75m) | `1,762.76` | `2.2029` | `665.12` | `122.05` | `-0.003` |
| `original` | `adverse_coincidence` (`3.55 m` @ 75m) | **`1,900.10`** | `2.1987` | `683.94` | `154.45` | `+0.056` |
| `gravity` | `fixed_2.55m` | `1,890.33` | `2.2528` | `147.93` | `0.00` | `-0.097` |
| `gravity` | `low` (`1.95 m` @ 75m) | `1,890.65` | `2.2529` | `151.80` | `0.00` | `-0.120` |
| `gravity` | `high` (`3.15 m` @ 75m) | `1,899.88` | `2.2594` | `150.18` | `0.00` | `+0.055` |
| `gravity` | `adverse_coincidence` (`3.55 m` @ 75m) | **`2,039.89`** | `2.2569` | `157.89` | `0.00` | `+0.062` |
| `pumped` | `fixed_2.55m` | `1,814.26` | `2.3361` | `179.30` | `0.00` | `-0.184` |
| `pumped` | `low` (`1.95 m` @ 75m) | `1,814.39` | `2.3361` | `179.37` | `0.00` | `-0.197` |
| `pumped` | `high` (`3.15 m` @ 75m) | `1,815.33` | `2.3421` | `179.17` | `0.00` | `-0.045` |
| `pumped` | `adverse_coincidence` (`3.55 m` @ 75m) | **`1,919.17`** | `2.3042` | `179.29` | `0.00` | `-0.048` |

---

## 3. Key Findings
1. **Backwater & Compound Flooding:** When coastal stage peaks at `3.55 m` (`adverse_coincidence`, `0.85 m` above `J8` invert `2.70 m`) simultaneously with storm peak (`75 min`), backwater propagates upstream and increases surface flood volume across all three models (`+7.8%` original, `+7.9%` gravity, `+5.8%` pumped).
2. **Flap-Gate & Pump Resilience:** Both corrected variants maintain **`0.00 m³` reverse flow** under all tidal phases (vs `154.45 m³` in `original` under adverse tide) and drain `DET_Basin` to `147.9–179.3 m³` by `12 h`.
3. **Pump Downstream Protection:** Enforcing `J7 < 2.28 m` and `C8 <= 2.2 m³/s` interlocks keeps `P_Det_Out` from pumping into a surcharged receiving junction, though peak `C8` still reaches `2.304–2.342 m³/s` under simple threshold control.
