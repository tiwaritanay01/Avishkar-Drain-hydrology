# Day 3 — Constrained MPC-SWMM Benchmark

Executed live in WSL 2 (`EPA SWMM 5.2.4`, `12:00:00` window) comparing **Passive**, **Rule-Based**, and **MPC-SWMM** (`scripts/mpc_controller.py`, `scripts/run_mpc_benchmark.py`).

## Results (`outputs/mpc_comparison_metrics.json`)

| Variant | Strategy | Flood Vol (12 h, m³) | Peak Outfall (m³/s) | `DET_Basin` Final (m³) | Actuator Switches | Routing Err (%) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `gravity` | Passive | `3,121.54` | `2.3433` | `33.15` | `0` | `-0.055` |
| `gravity` | Rule-Based | `1,890.33` (`-39.4%`) | **`2.2528`** | `147.93` | `49` | `-0.097` |
| `gravity` | **MPC-SWMM** | **`1,833.33` (`-41.3%`)** | `2.2973` | `164.29` | **`9`** | `-0.108` |
| `pumped` | Passive | `3,120.28` | `2.3553` | `120.00` | `0` | `-0.055` |
| `pumped` | Rule-Based | `1,814.26` (`-41.9%`) | **`2.3361`** | `179.30` | `56` | `-0.184` |
| `pumped` | **MPC-SWMM** | **`1,715.15` (`-45.0%`)** | `2.3475` | `179.36` | **`12`** | `-0.107` |

## Honest Assessment
- **Where MPC-SWMM improves:** Reduces flood volume further than rule-based control (`1,833.33 vs 1,890.33 m³` gravity; `1,715.15 vs 1,814.26 m³` pumped) and cuts actuator switching by **78–82%** (`9` vs `49`; `12` vs `56`).
- **Trade-off observed:** MPC-SWMM's peak outfall flow is slightly higher than rule-based (`+0.0445 m³/s` gravity, `+0.0114 m³/s` pumped) because `ORIF_Divert_1` routes flow through `J6 → J7 → J8` faster than the rule-based throttle. Both remain below their respective passive baselines (`2.3433` and `2.3553 m³/s`).
