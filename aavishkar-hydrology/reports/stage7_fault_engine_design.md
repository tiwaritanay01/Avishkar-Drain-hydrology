# Stage 7 — Fault, Blockage & Degradation Engine Design

## 1. Inspected Network Inventory
All three preserved models (`models/sion_chunabhatti_original.inp`, `models/sion_chunabhatti_gravity.inp`, `models/sion_chunabhatti_pumped.inp`) share:
- **Junctions (`8`):** `J1`–`J8` (`MaxDepth` `1.9–2.5 m`).
- **Storage (`1`):** `DET_Basin` (`3.00 m` invert / `3.00 m` max depth in Original & Pumped; `3.60 m` invert / `2.20 m` max depth in Gravity).
- **Outfall (`1`):** `OUT_MahimCreek` (`2.20 m` invert; `FIXED 2.55 m` or `TIMESERIES TS_Tide` via `scripts/tidal_boundary.py`).
- **Trunk & Relief Conduits (`8` common):** `C1` (`0.90 m` circ), `C2` (`0.90 m` circ), `C3` (`1.00 m` circ), `C4` (`0.80 m` circ), `C5` (`1.10 m` circ), `C6` (`0.70 m` circ), `C7` (`0.75 m` circ), `C8` (`1.50 m × 2.00 m` `RECT_CLOSED` box culvert).
- **Detention Outlet (`model-specific`):**
  - `original` & `gravity`: `C_Det_Out` (`0.30 m` circ conduit; `gravity` has `[LOSSES]` Flap Gate = `YES`).
  - `pumped`: `P_Det_Out` (`[PUMPS]`, `PUMP_DET_CURVE` `PUMP3`, `depth_on = 0.35 m`, `depth_off = 0.15 m`). No `C_Det_Out` conduit exists.
- **Controllable Orifices (`2`):** `ORIF_Divert_1` (`J2 → J6`, `0.35 × 0.35 m`), `ORIF_Divert_2` (`J3 → DET_Basin`, `0.45 × 0.45 m`; `Gated = YES` in `gravity`).

---

## 2. Fault Applicability Matrix

| Fault Class | Original | Gravity | Pumped | Rejected / Non-Applicable |
| :--- | :---: | :---: | :---: | :--- |
| **Conduit Blockage (`C1–C8`)** | Yes | Yes | Yes | — |
| **Detention Conduit Restriction (`C_Det_Out`)** | Yes | Yes | **No** | `C_Det_Out` does not exist in `pumped` |
| **Orifice Malfunction (`ORIF_Divert_1/2`)** | Yes | Yes | Yes | — |
| **Pump Failure (`P_Det_Out`)** | **No** | **No** | Yes | No `[PUMPS]` in `original` or `gravity` |
| **Runtime Sensor & Actuator Faults** | Yes | Yes | Yes | — |

---

## 3. Physically Defensible Fault Representations (Synthetic)
All fault parameters are **explicitly synthetic sensitivity parameters** (not field-measured blockage logs):
1. **Conduit / Culvert Blockage ($b \in \{0.00, 0.25, 0.50, 0.75\}$):**
   - **Circular pipes:** $D_{\text{eff}} = D_0 \sqrt{1 - b}$ (preserves exact cross-sectional area reduction $A_{\text{eff}} = (1 - b) A_0$).
   - **Rectangular culvert (`C8`):** $H_{\text{eff}} = H_0 (1 - b)$ (models floor siltation reducing clear barrel height while preserving width `2.00 m`).
   - **Hydraulic resistance:** $n_{\text{eff}} = n_0 (1 + 0.50 \, b)$ (models increased bed/debris roughness).
2. **Orifice Malfunction:**
   - `stuck_open`: controller command overridden to `1.0` during `[t_start, t_end]`.
   - `stuck_closed`: controller command overridden to `0.0` during `[t_start, t_end]`.
   - `partial_obstruction`: orifice `Geom1`/`Geom2` scaled by $\sqrt{1 - b}$.
   - `delayed_operation`: actuator target setting delayed by `delay_min` minutes via FIFO buffer.
3. **Pump Failure (`pumped` only):**
   - `stuck_off` / `pump_unavailable`: `P_Det_Out.target_setting = 0.0` during fault window.
   - `reduced_capacity`: `PUMP_DET_CURVE` flow values scaled by `(1 - b)`.
   - `intermittent`: alternating on/off cycling (`10 min` on / `10 min` off) during fault window.
4. **Runtime Sensor Faults & Safe Fallback:**
   - Ground-truth SWMM node/link state (`actual_state`) is **never** overwritten; `SensorFaultModel` produces `measured_state` (`dropout`, `frozen`, `bias`, `drift`, `delayed`, `noisy`).
   - `SafeRuleController` validates `measured_state` (checks finiteness, physical range `[0, 6.0 m]`, and stale/frozen timeout `> 10 min` during active rainfall/flow) to form `estimated_state`. When a fault is detected, `in_fallback = True` and the controller transitions to conservative fail-safe settings (closing diversion into unmonitored receiving nodes and capping `C_Det_Out` / `P_Det_Out` if `C8` flow is unmonitored).
