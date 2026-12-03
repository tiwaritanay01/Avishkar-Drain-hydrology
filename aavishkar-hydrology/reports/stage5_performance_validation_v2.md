# Stage 5 (v2) — Reassessment with Six-Configuration Baselines

- **Original Claim (`43.5%` flood reduction, zero outfall peak penalty):** **REVISED.**
- When compared against all six configurations (`outputs/comparison_metrics_v2.json`):
  1. **Hypothetical Gravity + Flap (`gravity_controlled`):** Achieves **`39.44%`** flood-volume reduction (`3,121.48 → 1,890.33 m³`) with `0.00 m³` reverse flow and `147.93 m³` final storage at 12 h. Peak outfall (`2.2528 m³/s`) is `-0.0409 m³/s` below `original_passive` (`-0.0905 m³/s` below `gravity_passive`), though `+0.0543 m³/s` above `original_controlled`.
  2. **Hypothetical Pumped (`pumped_controlled`):** Achieves **`41.88%`** flood-volume reduction (`3,121.48 → 1,814.26 m³`) with `0.00 m³` reverse flow and `179.30 m³` final storage, **but incurs a `+0.0424 m³/s` (`+1.85%`) outfall peak penalty** vs `original_passive` (`+0.1376 m³/s` vs `original_controlled`), showing why predictive throttling (MPC) is required before claiming zero downstream penalty.
  3. **Hypothetical Status:** Both corrected designs remain explicitly hypothetical until verified against BMC as-built invert/rim surveys and pump specifications.
