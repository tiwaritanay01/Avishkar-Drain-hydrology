import csv
import hashlib
import json
import math
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


class IngestionError(ValueError):
    """Raised when rainfall ingestion violates validation or resolution rules."""


def sha256_file(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def parse_ist_datetime(ts_str: str) -> datetime:
    dt = datetime.fromisoformat(ts_str.strip())
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST)
    return dt.astimezone(IST)


def convert_rainfall_to_mm_hr(value: float, unit: str, interval_min: int) -> float:
    if unit == "mm/h":
        return float(value)
    if unit == "mm":
        if interval_min <= 0:
            raise IngestionError("interval_min must be > 0 for depth-to-intensity conversion.")
        if interval_min >= 1440:
            raise IngestionError(
                "Refusing to disaggregate daily (24h) rainfall into sub-daily intensity. "
                "Daily totals are insufficient for dynamic-wave urban validation."
            )
        return float(value) * (60.0 / float(interval_min))
    raise IngestionError(f"Unsupported rainfall unit: {unit}")


def validate_and_process_records(
    raw_records: List[Tuple[str, Optional[float]]],
    unit: str,
    expected_interval_min: int,
    observation_type: str,
    source_meta: Dict[str, Any],
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Validate timestamps, detect duplicates & missing intervals without silent interpolation,
    and reject negative or physically impossible (> 400 mm/h) values.
    """
    if not raw_records:
        raise IngestionError("Empty rainfall record list.")

    seen_ts = set()
    duplicates = []
    missing_values = []
    invalid_values = []
    clean: List[Dict[str, Any]] = []

    for ts_str, raw_val in raw_records:
        dt = parse_ist_datetime(ts_str)
        iso = dt.isoformat()
        if iso in seen_ts:
            duplicates.append(iso)
            continue
        seen_ts.add(iso)

        if raw_val is None or (isinstance(raw_val, float) and not math.isfinite(raw_val)):
            missing_values.append(iso)
            clean.append({"timestamp_ist": iso, "intensity_mm_hr": None})
            continue

        val_f = float(raw_val)
        if val_f < 0.0 or val_f > 400.0:
            invalid_values.append({"timestamp_ist": iso, "raw_val": val_f})
            raise IngestionError(f"Physically invalid rainfall value {val_f} at {iso}.")

        intensity = convert_rainfall_to_mm_hr(val_f, unit, expected_interval_min)
        clean.append({"timestamp_ist": iso, "intensity_mm_hr": round(intensity, 3)})

    # Check ordering and missing intervals
    clean.sort(key=lambda r: r["timestamp_ist"])
    missing_intervals = []
    expected_delta = timedelta(minutes=expected_interval_min)
    for i in range(1, len(clean)):
        t_prev = datetime.fromisoformat(clean[i - 1]["timestamp_ist"])
        t_cur = datetime.fromisoformat(clean[i]["timestamp_ist"])
        if t_cur - t_prev > expected_delta:
            missing_intervals.append({
                "after": clean[i - 1]["timestamp_ist"],
                "before": clean[i]["timestamp_ist"],
                "gap_minutes": int((t_cur - t_prev).total_seconds() // 60),
            })

    valid_vals = [r["intensity_mm_hr"] for r in clean if r["intensity_mm_hr"] is not None]
    quality_report = {
        "observation_type": observation_type,
        "source_meta": source_meta,
        "record_count": len(clean),
        "valid_count": len(valid_vals),
        "duplicate_count": len(duplicates),
        "missing_value_count": len(missing_values),
        "missing_interval_count": len(missing_intervals),
        "missing_intervals": missing_intervals,
        "total_depth_mm": round(sum(v * (expected_interval_min / 60.0) for v in valid_vals), 2),
        "peak_intensity_mm_hr": round(max(valid_vals), 2) if valid_vals else 0.0,
        "interpolated": False,
    }
    return clean, quality_report


def ingest_open_meteo_json(raw_path: str, event_id: str, observation_type: str = "gridded_reanalysis") -> Tuple[str, str]:
    with open(raw_path, "r") as f:
        d = json.load(f)
    times = d["hourly"]["time"]
    precip = d["hourly"]["precipitation"]
    records = list(zip(times, precip))
    meta = {
        "raw_file": raw_path,
        "raw_sha256": sha256_file(raw_path),
        "latitude": d.get("latitude"),
        "longitude": d.get("longitude"),
        "timezone": d.get("timezone"),
    }
    clean, qreport = validate_and_process_records(
        records, unit="mm/h", expected_interval_min=60,
        observation_type=observation_type, source_meta=meta
    )
    os.makedirs("data/historical/processed", exist_ok=True)
    os.makedirs("data/historical/metadata", exist_ok=True)
    proc_path = f"data/historical/processed/{event_id}.json"
    meta_path = f"data/historical/metadata/{event_id}_quality.json"
    with open(proc_path, "w") as f:
        json.dump(clean, f, indent=2)
    with open(meta_path, "w") as f:
        json.dump(qreport, f, indent=2)
    return proc_path, meta_path


def ingest_csv_rainfall(
    csv_path: str,
    event_id: str,
    ts_col: str = "timestamp",
    val_col: str = "rain_mm",
    unit: str = "mm",
    interval_min: int = 15,
    observation_type: str = "measured_station",
) -> Tuple[str, str]:
    records: List[Tuple[str, Optional[float]]] = []
    with open(csv_path, "r", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw_s = row[val_col].strip()
            val = None if raw_s == "" or raw_s.lower() in ("na", "nan", "null") else float(raw_s)
            records.append((row[ts_col], val))
    meta = {"raw_file": csv_path, "raw_sha256": sha256_file(csv_path), "unit_input": unit, "interval_min": interval_min}
    clean, qreport = validate_and_process_records(
        records, unit=unit, expected_interval_min=interval_min,
        observation_type=observation_type, source_meta=meta
    )
    os.makedirs("data/historical/processed", exist_ok=True)
    os.makedirs("data/historical/metadata", exist_ok=True)
    proc_path = f"data/historical/processed/{event_id}.json"
    meta_path = f"data/historical/metadata/{event_id}_quality.json"
    with open(proc_path, "w") as f:
        json.dump(clean, f, indent=2)
    with open(meta_path, "w") as f:
        json.dump(qreport, f, indent=2)
    return proc_path, meta_path


def ingest_netcdf_rainfall(nc_path: str, event_id: str) -> Tuple[str, str]:
    """Ingest IMD 0.25-deg daily NetCDF (explicitly rejects sub-daily disaggregation)."""
    try:
        import netCDF4  # noqa: F401
    except ImportError as exc:
        raise IngestionError(
            "netCDF4 package not installed; cannot read .nc directly. "
            "Note: IMD 0.25-deg NetCDF is daily (24h) resolution and cannot be disaggregated to 15-min SWMM input."
        ) from exc
    raise IngestionError("IMD daily NetCDF requires explicit daily-only handling (cannot generate 15-min intensities).")


def main():
    with open("data/historical/events_catalog.json") as f:
        catalog = json.load(f)
    for ev in catalog["events"]:
        proc_p, meta_p = ingest_open_meteo_json(ev["raw_file"], ev["event_id"], ev["observation_type"])
        with open(meta_p) as f:
            q = json.load(f)
        print(f"[{ev['event_id']}] records={q['record_count']}, total={q['total_depth_mm']} mm, "
              f"peak={q['peak_intensity_mm_hr']} mm/h, missing_vals={q['missing_value_count']}, "
              f"missing_intervals={q['missing_interval_count']}")


if __name__ == "__main__":
    main()
