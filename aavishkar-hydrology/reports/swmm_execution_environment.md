# Stage 3 — SWMM Execution Environment & Reproducibility

## 1. Host Blocker & Recovery Path
- **Windows Host Blocker:** Windows Application Control blocks `venv\Lib\site-packages\swmm\toolkit\_solver.pyd` (`ImportError: DLL load failed while importing _solver`). Official `EPA.SWMM` (`5.2.4`, SHA256 `c32b4faad3f8f0e510d3c96b2490a4f0837654bac5939b3fb6d631d1411fc5ca`) installer via `winget` also exited with code `1` on the Windows host.
- **Permitted Recovery Path (Route B):** WSL 2 (`Ubuntu-22.04`) running on the same physical host with direct mount to `/mnt/c/dev/avishkar/aavishkar-hydrology`. No Windows security controls were disabled or bypassed.

## 2. Environment Specifications
- **OS / Kernel:** `Linux tanay 6.6.87.2-microsoft-standard-WSL2 #1 SMP PREEMPT_DYNAMIC x86_64` (`Ubuntu 22.04`)
- **Python:** `3.10.12` (`/home/tanay/.venvs/swmm_env/bin/python`, created via `uv 0.13.12`)
- **Hydraulic Engine:** `pyswmm==2.2.0`, `swmm-toolkit==0.17.0` (EPA SWMM `5.2.4` C-engine)
- **Supporting Packages:** `swmm-api==0.4.76`, `numpy==2.2.6`, `pandas==2.3.3`, `matplotlib==3.10.9`

## 3. Input Model SHA-256 Hashes
| Model File | SHA-256 |
| :--- | :--- |
| `models/sion_chunabhatti_original.inp` | `817983fa11e328b63fc221c57d0b5168c6f016cfcb676e4241eabfddef5420ea` |
| `models/sion_chunabhatti_gravity.inp` | `fcf87ae268e1eec99db0a1706cf13851b3358239620dba0ff6eb813aea979e47` |
| `models/sion_chunabhatti_pumped.inp` | `b08ac3f0dbd69d3a690fcdc627d3f7d79536ef353aad17b7f0a42d6f92eb86c5` |

## 4. Original Model Live Verification
Executed via WSL 2 on `models/sion_chunabhatti_original.inp` (4 h window):
- **Baseline (orifices closed):** Flood volume = `3121.48 m³`, Peak outfall = `2.294 m³/s` (matches `outputs/metrics.json` exactly).
- **Rule-based controlled:** Flood volume = `1762.43 m³`, Peak outfall = `2.198 m³/s` (matches `outputs/metrics.json` exactly).
- **Continuity Error:** `-0.059%` (runoff) / `-0.085%` (uncontrolled routing).

## 5. Reproducible Execution Command
```bash
wsl -e bash -lc "cd /mnt/c/dev/avishkar/aavishkar-hydrology && ~/.venvs/swmm_env/bin/python scripts/run_all_scenarios.py"
```
Outputs are written to `outputs/original/`, `outputs/gravity/`, `outputs/pumped/`, `outputs/comparison_metrics.json`, and `outputs/comparison_metrics.csv`.
