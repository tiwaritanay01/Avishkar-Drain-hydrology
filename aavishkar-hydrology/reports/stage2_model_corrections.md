# Stage 2 — Corrected Hydraulic Model Variants

Both corrected variants were generated programmatically via `scripts/build_corrected_models.py` without modifying `sion_chunabhatti.inp`.

## Model Files
- `models/sion_chunabhatti_original.inp` — Verified byte-for-byte copy of `sion_chunabhatti.inp`
- `models/sion_chunabhatti_gravity.inp` — **Variant A (Hypothetical Gravity Detention + Backflow Prevention)**
- `models/sion_chunabhatti_pumped.inp` — **Variant B (Hypothetical Subsurface Pumped Detention)**

---

## Before / After Geometry Comparison

| Parameter | Original (`original.inp`) | Variant A (`gravity.inp`) | Variant B (`pumped.inp`) |
| :--- | :--- | :--- | :--- |
| `DET_Basin` Invert Elev (m) | `3.00` | **`3.60`** | `3.00` |
| `DET_Basin` MaxDepth (m) | `3.00` (crown `6.00 m`) | **`2.20`** (crown `5.80 m`, aligns with `J7` rim) | `3.00` (crown `6.00 m`) |
| `DET_Basin` Plan Area (m²) | `1,200` | `1,200` | `1,200` |
| `DET_Basin` Capacity (m³) | `3,600` | `2,640` | `3,600` |
| `DET_Basin` Outlet Link | `C_Det_Out` (conduit) | `C_Det_Out` (conduit) | **`P_Det_Out` (`[PUMPS]`)** |
| Outlet Upstream Invert / Offset | `3.20 m` (`InOffset 0.20 m`) | **`3.60 m` (`InOffset 0.00 m`)** | Pump intake at `3.00 m` |
| `J7` Invert Elev (m) | `3.40` | `3.40` | `3.40` |
| Outlet Slope (`DET_Basin → J7`) | `-0.133%` (adverse uphill) | **`+0.133%` (positive gravity)** | Pumped lift (`0.5–3.2 m` TDH) |
| Outlet Backflow Prevention | None (`NO`) | **`[LOSSES] Flap Gate = YES`** | Inherent one-way `[PUMPS]` |
| `ORIF_Divert_2` Backflow Prevention | `Gated = NO` | **`Gated = YES`** | `Gated = NO` (`3.00 m < 3.40 m`) |
| Network Outside Detention | Unchanged | Unchanged | Unchanged |

---

## Hypothetical Pump Curve Disclosure (Variant B)
Because no physical municipal pump specification exists in the repository, `PUMP_DET_CURVE` (`PUMP3` head-discharge curve) is explicitly defined as a **hypothetical engineering assumption**:
- `(0.5 m TDH, 0.15 m³/s)`, `(1.5 m TDH, 0.12 m³/s)`, `(2.5 m TDH, 0.06 m³/s)`, `(3.2 m TDH, 0.00 m³/s)`
- Wet-well control: `depth_on = 0.35 m`, `depth_off = 0.15 m` (prevents dry running below `0.15 m`).
- Nominal capacity (`0.15 m³/s`) is matched to the original `0.30 m` conduit scale so `J7 → J8 → C8` is not artificially overloaded.
