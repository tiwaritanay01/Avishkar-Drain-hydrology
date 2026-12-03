# Historical Real-World Data Ingestion & Validation Report

**Validation Status:** **`PARTIAL`** *(Gridded ERA5-Land hourly historical replays completed; full observational calibration & water-level validation **`BLOCKED`** pending official 15-min IMD/BMC AWS CSVs, measured street flood depths, and local Mahim Creek tide-gauge logs.)*

---

## 1. Data Sources & Access Status
| Source | URL | Access Status | Temporal / Spatial Resolution |
| :--- | :--- | :--- | :--- |
| **IMD Data Service Portal** | `https://dsp.imdpune.gov.in/` | **Registration / Request Required** | Sub-daily / AWS station CSVs (not anonymously downloadable) |
| **IMD 0.25° Gridded NetCDF** | `https://imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html` | Public (SSL cert issue on host) | **Daily (`24 h`, `08:30 IST`)** — insufficient for dynamic-wave urban validation |
| **IMD Mumbai Rainfall Info** | `https://mausam.imd.gov.in/mumbai/rainfall_info.php` | Public HTML summary | Daily/seasonal bulletins (`Santacruz`, `Colaba`), no multi-year 15-min archive |
| **BMC ESR 2024–25 & MCAP** | `https://www.mcgm.gov.in/`, `https://portal.mcgm.gov.in/` | Public PDF policy/audit reports | Qualitative hotspot lists (`Sion`, `Chunabhatti`); no time-series flood-depth CSVs |
| **Open-Meteo ERA5-Land Archive** | `https://archive-api.open-meteo.com/v1/archive` | **Obtained (`CC BY 4.0`)** | **1-hour gridded reanalysis (`~9 km` cell)** |

---

## 2. Actual Files Obtained & Quality (`scripts/historical_data_ingestion.py`)
Raw untouched files preserved in `data/historical/raw/` and processed to IST (`Asia/Kolkata`) without interpolation:
- `MUM_2024_07_08_era5.json` (`72` hourly records, `2024-07-07` to `2024-07-09`, `118.1 mm` total, `14.7 mm/h` peak, `0` missing, `0` duplicates)
- `MUM_2020_07_04_era5.json` (`24` hourly records, `147.2 mm` total, `34.9 mm/h` peak, `0` missing)
- `MUM_2021_09_08_era5.json` (`24` hourly records, `94.7 mm` total, `24.3 mm/h` peak, `0` missing)

---

## 3. Spatial & Temporal Resolution Limitations
- The modelled Sion–Chunabhatti catchment is `63.0 ha` (`0.63 km²`), whereas ERA5-Land is `~9 km × 9 km` (`~81 km²`) at `1-hour` resolution.
- **July 8, 2024 Comparison:** IMD Santacruz reported **`268 mm` in 24 h** (`>170 mm` in 3 h) and Sion AWS reported `42 mm` in the afternoon block, whereas ERA5-Land recorded only **`118.1 mm` over 72 h** (`14.7 mm/h` peak) — demonstrating substantial convective peak smoothing.
- Per protocol, IMD daily `0.25°` totals are explicitly rejected from 15-min disaggregation (`IngestionError`).

---

## 4. Historical SWMM Replay Results (`outputs/historical_validation_metrics.json`)
Executed live in WSL 2 (`EPA SWMM 5.2.4`) on `models/sion_chunabhatti_gravity.inp` (un-tuned, `fixed_2.55m` reference; no local tide gauge exists):

| Event ID | Split Role | Grid Rain (mm) | Peak (mm/h) | Passive Flood (m³) | Rule-Based Flood (m³) | MPC-SWMM Flood (m³) | Continuity Err (%) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `MUM_2020_07_04` | Preliminary Evaluation | `147.2` | `34.9` | `12,231.45` | **`11,340.05`** (`-7.3%`) | `11,660.37` (`-4.7%`) | `-0.01` to `-0.046` |
| `MUM_2021_09_08` | Independent Replay | `94.7` | `24.3` | `8,561.78` | `7,289.67` (`-14.9%`) | **`6,854.10`** (`-19.9%`) | `-0.021` to `+0.026` |
| `MUM_2024_07_08` | Independent Replay | `118.1` | `14.7` | `1,764.69` | `354.14` (`-79.9%`) | **`276.02`** (`-84.4%`) | `-0.008` to `-0.046` |

---

## 5. Observation-vs-Simulation & Remaining Data Requests
- **Supported:** Qualitative flood occurrence (`Sion–Chunabhatti` flooded on July 8, 2024 in IMD/BMC bulletins; SWMM reproduces surface flooding `1,764.69 m³` passive on the July 7–9 ERA5-Land event).
- **Blocked (Cannot Be Computed Without Official Data):** Water-level MAE/RMSE, peak timing error, and binary precision/recall/F1.
- **Required to Unblock Full Validation:**
  1. Official 15-minute AWS rainfall CSVs for `Sion`, `Dharavi`, `Santacruz`, and `Colaba` from `dsp.imdpune.gov.in` / BMC Disaster Management.
  2. Measured street waterlogging depth/duration logs for Sion–Chunabhatti and BMC Ward F/North as-built SWD GIS.
  3. Local Mahim Creek tide-gauge time series tied to Survey of India MSL.
