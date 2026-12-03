# Final Hackathon Validation & Demonstration Report — Sion–Chunabhatti Flood Mitigation System

## 1. System Architecture

```mermaid
flowchart LR
    A["External Datasets (Open-Meteo ERA5-Land, Copernicus DEM GLO-90, Marine MSL, Apollo Bunder CD)"] --> B["Boundary & Scenario Engines (tidal_boundary.py, fault_scenarios.py)"]
    B --> C["EPA SWMM 5.2.4 Models (original, gravity, pumped) via WSL 2"]
    C --> D["Control Layer (Rule-Based + SafeRuleController Fallback + MPC-SWMM)"]
    C --> E["Offline ST-GNN Surrogate (GCN + GRU, 15-min uncontrolled forecast)"]
    D --> F["Explainable Decision Support & 3D PyDeck Twin (decision_support.py + app.py)"]
```

---

## 2. Final Reproducible Metrics (12-Hour Live EPA SWMM 5.2.4, WSL 2)

| Configuration | Flood Vol (12 h, m³) | Reduction vs `orig_passive` | Peak Outfall `C8` (m³/s) | `DET_Basin` Final (12 h, m³) | Reverse Flow (m³) | Switches | Continuity Err (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `original_passive` *(defective outlet)* | `3,121.48` | `0.00%` | `2.2937` | `510.07` | `395.27` | `0` | `-0.055` |
| `original_controlled` *(defective outlet)* | `1,762.43` | `43.54%` | `2.1985` | `664.19` | `123.43` | `46` | `-0.141` |
| `gravity_passive` *(hypothetical)* | `3,121.54` | `-0.00%` | `2.3433` | `33.15` | `0.00` | `0` | `-0.055` |
| `gravity_controlled` *(Rule-Based)* | `1,890.33` | `39.44%` | `2.2528` | `147.93` | `0.00` | `49` | `-0.097` |
| `gravity_mpc` *(MPC-SWMM)* | **`1,833.33`** | **`41.27%`** | `2.2973` | `164.29` | `0.00` | **`9`** | `-0.108` |
| `pumped_passive` *(hypothetical)* | `3,120.28` | `0.04%` | `2.3553` | `120.00` | `0.00` | `0` | `-0.055` |
| `pumped_controlled` *(Rule-Based)* | `1,814.26` | `41.88%` | `2.3361` | `179.30` | `0.00` | `56` | `-0.184` |
| `pumped_mpc` *(MPC-SWMM)* | **`1,715.15`** | **`45.04%`** | `2.3475` | `179.36` | `0.00` | **`12`** | `-0.107` |

- **Compound Tide (`adverse_coincidence`, `3.55 m` synthetic stage):** Increases flood volume by `+7.9%` (`2,039.89 m³`) in `gravity` and `+5.8%` (`1,919.17 m³`) in `pumped`, while flap gate/pump prevent reverse flow (`0.00 m³`).
- **Critical Infrastructure Fault:** `75%` blockage of main trunk `C3` increases gravity flooding by `+213.9%` (`5,933.81 m³`). `75%` restriction of `C_Det_Out` leaves `1,514.59 m³` trapped in `DET_Basin` at `12 h`.
- **Offline ST-GNN Surrogate:** $R^2 = 0.8999$, $\text{MAE} = 0.0967$, `1.172 ms` inference (`74.9×` vs SWMM) on uncontrolled synthetic storms (not in control loop).

---

## 3. Assumption & Limitation Register
1. **Unverified Infrastructure Geometry:** Pipe diameters, invert elevations, and both corrected `DET_Basin` variants (`gravity` and `pumped`) are hypothetical; no BMC Ward F/North as-built GIS or field gauge calibration exists.
2. **Unresolved Vertical Datum:** SWMM local datum (`2.20–4.20 m`) has no verified survey tie to Apollo Bunder Chart Datum (`MSL ≈ +2.50–2.51 m CD`). Tidal runs are provisional synthetic relative-stage sensitivity tests.
3. **Rainfall & DEM Resolution:** Open-Meteo ERA5-Land (`~9 km`, `1 h`) and Copernicus DEM GLO-90 (`90 m`) are regional/surface datasets, not street-level rain gauges or drain invert surveys.
4. **Windows Host Execution:** Windows Application Control blocks `swmm_toolkit._solver.pyd` and `pandas` on the Windows host; all live SWMM 5.2.4 simulations execute reproducibly in WSL 2 (`Ubuntu-22.04`), while `app.py` visualizes verified WSL 2 `.rpt`/`.json` outputs on Windows without `pandas`.
5. **Routing & Control Scope:** Emergency routing uses the 10-node drainage graph (not OSM roads); `STGNN` is offline/uncontrolled; `SafeRuleController` missed a low-depth (`< 0.25 m`) pre-storm frozen sensor (`grav_sensor_j2_frozen`).

---

## 4. 3–5 Minute Hackathon Demonstration Sequence
1. **0:00–0:45 (Problem & Audit):** Show `J1–J4` surcharge in `sion_chunabhatti_original.inp` and explain the `-0.133%` adverse `C_Det_Out` slope discovery (`482 m³` dead storage, `123.43 m³` reverse flow) and why `43.5%` was honestly revised to `39.4%–45.0%` across corrected variants.
2. **0:45–1:45 (Live 3D Digital Twin):** Open `http://localhost:8501`. Toggle `Passive` → `Rule-Based` → `MPC-SWMM` on `gravity` and `pumped` variants; show 3D surcharge drop and explainable reasoning panel.
3. **1:45–2:45 (Compound Tide & Fault Stress-Testing):** Select `adverse_coincidence` tide (`+7.9%` backwater impact) and `grav_c3_block_75` (`+213.9%` flood surge) / `grav_sensor_j6_dropout` (`121` safe fallback steps).
4. **2:45–3:30 (MPC-SWMM & Reproducibility):** Highlight `MPC-SWMM` cutting flood volume (`1,833.33 m³` gravity, `1,715.15 m³` pumped) with **78–82% fewer actuator switches**, `33/33` passing automated tests, and `< 0.2%` SWMM continuity error.
