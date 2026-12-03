# Stage 1 — Physical Interpretation of `DET_Basin`

**Status:** **UNRESOLVED** (Both Gravity and Pumped variants retained as explicitly hypothetical engineering scenarios)  
**Model Inspected:** `sion_chunabhatti.inp` (preserved unmodified), `run_optimization.py`, `run_base.rpt`, `run_opt.rpt`, `data/mumbai_real_data.json`

---

## 1. Evidence from Repository Files

Inspection of `sion_chunabhatti.inp` and `run_optimization.py` establishes:
- **No `[PUMPS]`, `[CURVES]`, or `[CONTROLS]` sections** exist in `sion_chunabhatti.inp`.
- **`[OPTIONS]`:** `FLOW_UNITS = CMS`, `FLOW_ROUTING = DYNWAVE`, `LINK_OFFSETS = DEPTH`, `ALLOW_PONDING = YES`.
- **`[STORAGE]`:** `DET_Basin` has `Elev. = 3.0 m`, `MaxDepth = 3.0 m` (crown `6.0 m`), `InitDepth = 0.1 m` (`120 m³`), `FUNCTIONAL` area `= 1,200 m²` (total capacity `3,600 m³`).
- **Inlet (`[ORIFICES]` / `[XSECTIONS]`):** `ORIF_Divert_2` connects `J3 → DET_Basin` (`SIDE`, `Offset = 0.3 m`, `Qcoeff = 0.65`, `Gated = NO`, `RECT_CLOSED 0.45 m × 0.45 m`). With `J3` invert `= 3.10 m`, the orifice sill is at `3.40 m` and crown is at `3.85 m`.
- **Outlet (`[CONDUITS]` / `[XSECTIONS]`):** `C_Det_Out` connects `DET_Basin → J7` (`Length = 150 m`, `Roughness = 0.013`, `InOffset = 0.2 m`, `OutOffset = 0.0 m`, `CIRCULAR 0.30 m`).
- **Receiving Node (`[JUNCTIONS]`):** `J7` has `Elevation = 3.40 m`, `MaxDepth = 2.40 m` (rim `5.80 m`), `InitDepth = 0.20 m` (`HGL = 3.60 m`).
- **Outfall (`[OUTFALLS]`):** `OUT_MahimCreek` has `Elevation = 2.20 m`, `FIXED` stage `2.55 m`.
- **Repository Docs:** `architecture.md` is empty (`0 bytes`); no BMC as-built drawings, structural plans, or pump specifications exist in the workspace.

---

## 2. Existing Hydraulic Geometry & Defect

Because `LINK_OFFSETS = DEPTH`:
- `C_Det_Out` upstream invert (`DET_Basin` end) = `3.00 + 0.20 = 3.20 m`.
- `C_Det_Out` downstream invert (`J7` end) = `3.40 + 0.00 = 3.40 m`.
- **Conduit slope:** `-0.20 m` over `150 m` = **`-0.133%` (adverse / uphill)**.
- **Trapped dead storage:** Below `J7`'s `3.40 m` invert, `1,200 m² × (3.40 − 3.00) m = 480 m³` cannot drain by gravity. In `run_base.rpt`, `DET_Basin` reaches `482 m³` (`0.40 m` depth) via **reverse backflow** from `J7 → DET_Basin` (`|Flow| = 0.065 CMS` at `01:37`) and records `Maximum Outflow = 0.000 CMS`.

---

## 3. Feasibility Analysis of Both Physical Interpretations

### Interpretation A: Gravity-Fed Surface / Shallow Detention Basin
- **Candidate modification:** Raise `DET_Basin` invert from `3.00 m` to `3.60 m` and set `C_Det_Out InOffset = 0.00 m` (with `J7` retained at `3.40 m`), yielding a positive `+0.133%` gravity slope (`3.60 → 3.40 m`), plus a flap gate on `C_Det_Out` (`Gated = YES` or flap-gated conduit) to block `J7 → DET_Basin` backflow.
- **Inlet (`ORIF_Divert_2`) impact:** At `3.60 m` basin invert, `ORIF_Divert_2` sill (`3.40 m` at `J3`) is `0.20 m` below the basin floor. During surcharge (`J3` HGL `5.48–6.10 m`), flow still enters `DET_Basin`, **but** `ORIF_Divert_2` (`Gated = NO`) will backflow from `DET_Basin → J3` during recession unless gated (`Gated = YES`) or closed by control rules.
- **Rim/Crown consistency:** Keeping `MaxDepth = 3.00 m` at `3.60 m` invert places the basin crown at `6.60 m` (`0.80 m` above `J7`'s `5.80 m` rim and `1.60 m` above `J3`'s `5.00 m` rim). To avoid an unphysical elevated tank above local street rims, `MaxDepth` or surface-pond geometry would need to match local ground, or `3.60 m` would represent a shallow excavated basin with `~2.2 m` max depth (`5.80 m` rim).
- **Downstream head:** At `J7` peak (`HGL ≈ 4.35–5.03 m` in `run_opt.rpt`), gravity discharge is temporarily head-limited until `J7` recedes below `DET_Basin` HGL, requiring a flap gate on `C_Det_Out`.

### Interpretation B: Subsurface Detention Tank with Pumped Discharge
- **Physical plausibility:** `DET_Basin` at `3.00 m` invert (`0.40 m` below `J7`, `0.10 m` below `J3`) is hydraulically consistent with a buried concrete stormwater tank beneath an urban road/park.
- **Inlet (`ORIF_Divert_2`) compatibility:** Preserves `3.00 m` invert (`0.40 m` below `ORIF_Divert_2` sill `3.40 m`), avoiding inlet submergence/backflow at low basin depths.
- **Outlet requirement:** Requires a `[PUMPS]` unit lifting from `3.00 m` to `J7` (`3.40 m` + friction/headloss, total dynamic head `~0.5–2.5 m`) with wet-well level control (`ON` above `0.30 m`, `OFF` below `0.15 m`, throttled when `C8 > 2.2 m³/s`) and a check valve/flap gate to prevent backflow when the pump is off.

---

## 4. Missing Information
1. BMC Ward F/North as-built invert elevations, pipe diameters, and ground-survey rim elevations (note: Copernicus DEM GLO-90 `90 m` grid values of `5–29 m` ASL are not drain invert elevations).
2. Verified vertical datum offset between SWMM model datum (`2.20–4.20 m`), Mumbai Chart Datum, and MSL.
3. Confirmation of whether a real detention site exists at Sion–Chunabhatti and whether municipal power/pumping is available.

---

## 5. Engineering Decision Gate
- **Decision:** **`DET_Basin` physical interpretation is marked `UNRESOLVED`.**
- **Action:** Per Stage 1 protocol, **both** Variant A (`sion_chunabhatti_gravity.inp`, hypothetical gravity-sloped basin with backflow prevention) and Variant B (`sion_chunabhatti_pumped.inp`, hypothetical subsurface tank with pump curve) will be constructed and evaluated separately in Stage 2 without claiming either is an installed BMC asset.
