# Stage 5 — Reassessment of the 43.5% Flood-Volume Reduction Claim

## 1. Historical Claim vs. Live 12-Hour Reproduction
- **Historical reported values (`outputs/metrics.json`, 4 h):** Baseline `3,121.48 m³` → Optimized `1,762.43 m³` (**`43.5%`** reduction), Peak outfall `2.294 → 2.198 m³/s`.
- **Reproduced original model (12 h live SWMM):** `3,121.48 → 1,762.43 m³` (**`43.5%`**), **but** relied on an unphysical adverse-slope outlet (`-0.133%`) with `123.43 m³` reverse flow and `664.19 m³` trapped/undrained volume at `12 h`.

---

## 2. Flood-Volume Reduction Across Checkpoints

\[
\text{Flood Reduction (\%)} = \frac{V_{\text{baseline}} - V_{\text{scenario}}}{V_{\text{baseline}}} \times 100
\]

| Configuration | End of Peak (`130–137 min`) | End of Rainfall (`4 h`) | End of Recession (`12 h`) | Peak Outfall vs Baseline (`2.2937 m³/s`) |
| :--- | :---: | :---: | :---: | :---: |
| **Original Controlled** *(defective outlet)* | `43.5%` | `43.5%` | `43.5%` | `2.1985 m³/s` (`-4.2%`) |
| **Variant A: Gravity + Flap Gate** | **`39.4%`** | **`39.4%`** | **`39.4%`** | `2.2528 m³/s` (`-1.8%`) |
| **Variant B: Pumped (`0.15 m³/s`)** | **`41.9%`** | **`41.9%`** | **`41.9%`** | **`2.3361 m³/s` (`+1.8%` violation)** |

---

## 3. Recession, Retained Storage & Genuine Mitigation
1. **Surface flood volume reduction is genuine (not an artifact of the 4 h cutoff):** All surface flooding occurs during `70–137 min` and completely recedes by `137 min` (`ALLOW_PONDING = YES`). No additional surface flooding occurs between `4 h` and `12 h`.
2. **Detention drainage is fixed in both corrected variants:**
   - In the original controlled model, `DET_Basin` still held `1,762.20 m³` at `4 h` and `664.19 m³` at `12 h`.
   - In **Variant A (Gravity + Flap)**, `DET_Basin` drains cleanly to `147.93 m³` at `12 h` (`1,879.7 m³` in / `1,860.5 m³` out), discharging `17,741 m³` total at `OUT_MahimCreek` without exceeding the `2.2937 m³/s` peak cap (`2.2528 m³/s`).
   - In **Variant B (Pumped)**, `DET_Basin` pumps down cleanly to `179.30 m³` (its `0.15 m` pump-off deadband = `180 m³`), **but** simple threshold control (`C8 > 2.2`) allowed a `5-minute` downstream outfall exceedance (`2.3361 m³/s`, `+1.8%`).
3. **Node-level trade-off:** Relief junction `J6` experiences `2.05–9.40 m³` of minor flooding in controlled runs (vs `0.0 m³` in passive baseline) while `J1–J4` flood volumes drop sharply (`J3`: `1,133.8 → 584.3 m³` gravity / `479.6 m³` pumped).

---

## 4. Formal Decision on the 43.5% Claim
- **Decision:** **REVISED (Not Retained As-Is).**
- The **`43.5%`** figure belongs to the defective adverse-slope original model (`664.19 m³` trapped at `12 h`, `123.43 m³` reverse flow).
- Under physically valid detention designs on the same 105 mm/h design storm:
  - **Hypothetical Gravity + Flap-Gate Design:** **`39.4%`** flood-volume reduction (`3,121.48 → 1,890.33 m³`) with **zero downstream peak penalty** (`2.2528 < 2.2937 m³/s`).
  - **Hypothetical Pumped Design (`0.15 m³/s`):** **`41.9%`** flood-volume reduction (`3,121.48 → 1,814.26 m³`), requiring tighter predictive throttling to eliminate the `+1.8%` (`2.3361 m³/s`) outfall peak exceedance.
- **Unresolved Scope:** Neither `DET_Basin` variant is field-verified against BMC as-built blueprints; dynamic tidal boundaries (`tidal_boundary.py`), fault scenarios (`fault_scenarios.py`), and MPC-SWMM (`Priority 1–3`) are the next authorized steps.
