# Stage 4 (v2) — Six-Configuration Controlled Hydraulic Comparison

**Note:** Versioned update preserving `outputs/comparison_metrics.json` and `reports/stage4_controlled_comparison.md`. All six runs executed live in WSL 2 (`EPA SWMM 5.2.4`, `12:00:00` simulation window, identical rainfall & `2.55 m` fixed outfall).

## Six-Configuration Comparison Table

| Configuration | Flood Vol (12 h, m³) | Reduction vs `orig_passive` | Peak Outfall (m³/s) | Δ Peak vs `orig_passive` | Δ Peak vs `orig_controlled` | `DET_Basin` Final (12 h, m³) | Reverse Flow (m³) | Continuity Err (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `original_passive` | `3,121.48` | `0.00%` | `2.2937` | `+0.0000` | `+0.0952` | `510.07` | `395.27` | `-0.055` |
| `original_controlled` | `1,762.43` | `43.54%` | `2.1985` | `-0.0952` | `+0.0000` | `664.19` | `123.43` | `-0.141` |
| `gravity_passive` *(hypothetical)* | `3,121.54` | `-0.00%` | `2.3433` | `+0.0496` | `+0.1448` | `33.15` | `0.00` | `-0.055` |
| `gravity_controlled` *(hypothetical)* | `1,890.33` | `39.44%` | `2.2528` | `-0.0409` | `+0.0543` | `147.93` | `0.00` | `-0.097` |
| `pumped_passive` *(hypothetical)* | `3,120.28` | `0.04%` | `2.3553` | `+0.0616` | `+0.1568` | `120.00` | `0.00` | `-0.055` |
| `pumped_controlled` *(hypothetical)* | `1,814.26` | `41.88%` | `2.3361` | `+0.0424` | `+0.1376` | `179.30` | `0.00` | `-0.184` |

## Key Corrections
- **Outfall Peak Penalty Correction:** Zero outfall peak penalty is **not** universally achieved across corrected configurations. `gravity_controlled` (`2.2528 m³/s`) is lower than `original_passive` (`-0.0409 m³/s`) but higher than `original_controlled` (`+0.0543 m³/s`). `pumped_controlled` (`2.3361 m³/s`) exceeds **both** baselines (`+0.0424` and `+0.1376 m³/s`), as do `gravity_passive` and `pumped_passive` (because eliminating `J7 → DET_Basin` backflow keeps all `J6/J7` runoff moving downstream).
- **Artifacts:** `outputs/comparison_metrics_v2.json`, `outputs/comparison_metrics_v2.csv`.
