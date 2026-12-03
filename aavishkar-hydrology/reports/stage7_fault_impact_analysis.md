# Stage 7 — Fault Impact & Resilience Analysis

All 15 scenarios in `configs/fault_scenarios.json` were executed live in WSL 2 (`EPA SWMM 5.2.4`, `12:00:00` simulation window). All faults are **explicitly synthetic sensitivity experiments** (not field-measured BMC blockage or equipment failure records).

**Artifacts:** `outputs/fault_scenario_metrics.json`, `outputs/fault_scenario_metrics.csv`, `outputs/stage7_fault_impacts.png`.

---

## 1. Component Criticality & Fault Impact Summary

| Scenario ID | Flood Vol (m³) | Δ vs Healthy Ref | `DET_Basin` Final (m³) | Peak Outfall (m³/s) | Fallback Steps | Routing Err (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `grav_healthy_ref` | `1,890.33` | `0.0%` | `147.93` | `2.2528` | `0` | `-0.097` |
| `grav_c3_block_25` | `2,628.26` | `+39.0%` | `208.72` | `1.9008` | `0` | `-0.062` |
| `grav_c3_block_50` | `3,949.96` | `+109.0%` | `275.68` | `1.4742` | `0` | `-0.127` |
| `grav_c3_block_75` | `5,933.81` | **`+213.9%`** | `452.57` | `1.0670` | `0` | `-0.223` |
| `grav_c8_culvert_50` | `2,065.87` | `+9.3%` | `162.72` | `2.0911` | `0` | `-0.162` |
| `grav_cdet_restrict_75` | `1,897.87` | `+0.4%` | **`1,514.59`** | `2.2518` | `0` | `-0.045` |
| `grav_orif1_stuck_open` | `1,805.39` | `-4.5%` | `147.62` | `2.2873` | `0` | `-0.115` |
| `grav_orif2_stuck_closed` | `2,756.87` | **`+45.8%`** | `34.26` | **`2.3813`** | `0` | `-0.043` |
| `grav_sensor_j2_frozen` | `2,128.25` | `+12.6%` | `163.00` | `2.2240` | `0` *(missed)* | `-0.094` |
| `grav_sensor_j6_dropout` | `2,120.76` | `+12.2%` | `163.21` | `2.2240` | `121` | `-0.068` |
| `grav_multi_fault_adverse` | `4,478.31` | **`+136.9%`** | `293.01` | `1.5237` | `90` | `+0.006` |
| `pump_healthy_ref` | `1,814.26` | `0.0%` | `179.30` | `2.3361` | `0` | `-0.184` |
| `pump_unavailable_adverse_tide` | `1,918.67` | `+5.8%` | **`416.71`** | `2.3046` | `109` | `-0.052` |
| `pump_reduced_50` | `1,770.20` | `-2.4%` | `179.63` | `2.2829` | `0` | `-0.146` |
| `pump_intermittent` | `1,822.11` | `+0.4%` | `179.50` | `2.3379` | `0` | `-0.183` |

- **Highest-Risk Single Component:** Main trunk **`C3`** (`J3 → J5`). A `75%` blockage increases surface flooding by `+213.9%` (`5,933.81 m³`) while choking downstream outfall to `1.067 m³/s`.
- **Latent Resilience Risk:** Restricting `C_Det_Out` by `75%` barely changes single-storm flooding (`+0.4%`), but leaves `1,514.59 m³` (`57%` of basin capacity) trapped at `12 h`, creating severe compounding risk for back-to-back monsoon spells.

---

## 2. Resilience & Fail-Safe Evaluation (Questions 1–7)

1. **Missing/stale sensor detection:** `SafeRuleController` immediately detects `None`/`NaN` dropouts (`grav_sensor_j6_dropout`: `121` fallback steps) and gradual drift/stale readings (`grav_multi_fault_adverse`: `90` fallback steps). **Honest gap observed:** In `grav_sensor_j2_frozen` (frozen at `t = 50 min` before peak rise when depth was `< 0.25 m`), the `val > 0.25` guard in `_validate_reading` prevented stale detection (`fallback_steps = 0`), causing `ORIF_Divert_1` to stay closed (`2,128.25 m³` flood).
2. **Frozen sensor & unsafe diversion:** Because `J2` froze at a low pre-storm depth, it failed *safe* with respect to downstream overload (`2.2240 < 2.2528 m³/s`), at the cost of `+12.6%` local flooding.
3. **Orifice stuck open (`ORIF_Divert_1`):** Slightly reduces upstream flooding (`-4.5%`) while raising peak outfall from `2.2528` to `2.2873 m³/s` (`+0.0345 m³/s`), remaining just below `original_passive` (`2.2937 m³/s`).
4. **Orifice stuck closed (`ORIF_Divert_2`):** Increases upstream flooding by `+45.8%` (`2,756.87 m³`) and increases peak outfall to `2.3813 m³/s` (`+5.7%` above healthy gravity) because `J3` floodwater stays in the main trunk.
5. **Gravity outlet restriction (`C_Det_Out` `75%`):** Continues operating safely without backflow (`0.0 m³`), but post-storm recovery slows sharply (`1,514.59 m³` remaining at `12 h`).
6. **Pump failure during storm + adverse tide:** Retains `416.71 m³` in `DET_Basin` at `12 h` (vs `179.30 m³` healthy) and raises flooding to `1,918.67 m³` (`+5.8%` over `pump_healthy_ref`).
7. **Return to safe operating mode:** When `J6` sensor recovers at `t = 181 min` (`grav_sensor_j6_dropout`), `SafeRuleController` exits fallback and resumes normal rule-based operation. *(Note: this is a synthetic software simulation, not safety certification.)*
