# Stage 4 — Controlled 12-Hour Hydraulic Comparison

All four configurations were executed live under EPA SWMM 5.2.4 (`pyswmm 2.2.0` in WSL 2 Ubuntu 22.04) with identical rainfall (`TS_Cloudburst` 0–4 h, `0.0 mm/h` 4–12 h), identical initial conditions, identical `2.55 m` tidal boundary, and `12:00:00` simulation duration (4 h storm + 8 h post-storm drainage recession).

**Artifacts:**
- `outputs/comparison_metrics.json` & `outputs/comparison_metrics.csv`
- `outputs/stage4_comparison_hydrographs.png`
- Individual `.inp`, `.rpt`, `.out` in `outputs/original/`, `outputs/gravity/`, `outputs/pumped/`

---

## Summary Comparison Table (12-Hour Live SWMM)

| Metric | Original Passive | Original Controlled | Variant A: Gravity + Flap | Variant B: Pumped (`0.15 m³/s`) |
| :--- | :---: | :---: | :---: | :---: |
| **Total Flood Vol (12 h, m³)** | `3,121.48` | `1,762.43` | **`1,890.33`** | **`1,814.26`** |
| **Total Flood Vol (4 h, m³)** | `3,121.48` | `1,762.43` | `1,890.33` | `1,814.26` |
| **Max Node Flood Depth (m)** | `3.481` | `3.044` | `3.080` | `3.101` |
| **Max Flood Duration (min)** | `51.0` | `34.0` | `37.0` | `33.0` |
| **Flooded Nodes** | `4` (`J1–J4`) | `5` (`J1–J4, J6`) | `5` (`J1–J4, J6`) | `5` (`J1–J4, J6`) |
| **Flood Onset → Recession (min)** | `70 → 130` | `76 → 127` | `76 → 127` | `76 → 137` |
| **`DET_Basin` Max Volume (m³)** | `513.84` | `2,235.46` | `1,750.29` | `1,913.69` |
| **`DET_Basin` Vol at 4 h (m³)** | `482.20` | `1,762.20` | `1,316.03` | `1,080.27` |
| **`DET_Basin` Final Vol at 12 h (m³)** | `510.07` (trapped) | `664.19` (trapped) | **`147.93`** | **`179.30`** |
| **`DET_Basin` Inflow / Outflow (m³)** | `0.0 / 3.85` | `2,172.7 / 1,706.3` | `1,879.7 / 1,860.5` | `2,467.6 / 2,382.1` |
| **Outlet Reverse Flow (m³)** | **`395.27`** | **`123.43`** | **`0.00`** | **`0.00`** |
| **Peak Outfall `C8` Flow (m³/s)** | `2.2937` | `2.1985` | **`2.2528`** | **`2.3361`** (+1.8%!) |
| **Total Outfall Vol (12 h, m³)** | `17,374.84` | `17,223.57` | `17,741.02` | `17,730.53` |
| **Actuator / Pump Switches** | `0 / 0` | `46 / 0` | `49 / 0` | `56 / 2` (`267 min` on) |
| **`C8 > 2.294` Violations (min)** | `0` | `0` | `0` | **`5`** |
| **Runoff / Routing Continuity (%)** | `-0.029 / -0.055` | `-0.029 / -0.141` | `-0.029 / -0.097` | `-0.029 / -0.184` |

---

## Automated Validation Results
All 12 tests in `tests/` (`test_model_integrity.py`, `test_hydraulic_validation.py`, `test_comparison_consistency.py`) passed (`12/12 OK`), confirming:
- Continuity errors `< 0.20%` across all runs.
- `0.0 m³` reverse flow in both corrected variants (`gravity_controlled`, `pumped_controlled`).
- Identical rainfall, boundary conditions, and reporting intervals across all runs.
