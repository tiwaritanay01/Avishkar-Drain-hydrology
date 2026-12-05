import csv
import hashlib
import json
import math
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
VALID_CLASSIFICATIONS = {
    "OBSERVED_OFFICIAL",
    "OBSERVED_SECONDARY",
    "REPORTED_DAILY_TOTAL",
    "SYNTHETIC_DISAGGREGATION",
    "SYNTHETIC_TIDE",
    "UNKNOWN",
}


class IngestionError(ValueError):
    """Raised when rainfall ingestion violates validation or resolution rules."""


def sha256_file(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def parse_ist_datetime(ts_str: str) -> datetime:
    s = ts_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST)
    return dt.astimezone(IST)


def cumulative_to_interval(records: List[Tuple[str, Optional[float]]]) -> List[Tuple[str, Optional[float]]]:
    """Convert monotonically increasing cumulative rainfall (mm) into interval rainfall (mm)."""
    if not records:
        raise IngestionError("Empty cumulative series.")
    out: List[Tuple[str, Optional[float]]] = []
    prev_val: Optional[float] = None
    for ts, val in records:
        if val is None or (isinstance(val, float) and not math.isfinite(val)):
            out.append((ts, None))
            continue
        vf = float(val)
        if vf < 0.0:
            raise IngestionError(f"Negative cumulative rainfall {vf} at {ts}.")
        if prev_val is None:
            out.append((ts, 0.0))
        else:
            diff = vf - prev_val
            if diff < -1e-6:
                raise IngestionError(f"Cumulative rainfall decreased ({prev_val} -> {vf}) at {ts}.")
            out.append((ts, round(max(0.0, diff), 4)))
        prev_val = vf
    return out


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
            raise IngestionError(f"Physically invalid rainfall value {val_f} at {iso}.")

        intensity = convert_rainfall_to_mm_hr(val_f, unit, expected_interval_min)
        clean.append({"timestamp_ist": iso, "intensity_mm_hr": round(intensity, 3)})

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
    missing_pct = round((len(missing_values) / max(1, len(clean))) * 100.0, 2)
    quality_report = {
        "observation_type": observation_type,
        "source_meta": source_meta,
        "record_count": len(clean),
        "valid_count": len(valid_vals),
        "duplicate_count": len(duplicates),
        "missing_value_count": len(missing_values),
        "missing_pct": missing_pct,
        "missing_interval_count": len(missing_intervals),
        "missing_intervals": missing_intervals,
        "total_depth_mm": round(sum(v * (expected_interval_min / 60.0) for v in valid_vals), 2),
        "peak_intensity_mm_hr": round(max(valid_vals), 2) if valid_vals else 0.0,
        "interpolated": False,
    }
    return clean, quality_report


def generate_synthetic_disaggregation_15min(
    total_mm: float,
    duration_hr: int = 6,
    shape: str = "center_peak",
    start_ist: str = "2024-07-08T01:00:00+05:30",
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Generate a clearly labeled SYNTHETIC_DISAGGREGATION 15-min hyetograph constrained
    by an observed multi-hour total (NEVER labeled as observed rainfall).
    """
    if total_mm <= 0 or duration_hr <= 0:
        raise IngestionError("total_mm and duration_hr must be positive.")
    n = duration_hr * 4  # 15-min steps
    if shape == "early_peak":
        raw_w = [max(0.1, n - i) for i in range(n)]
    elif shape == "center_peak":
        mid = (n - 1) / 2.0
        raw_w = [max(0.1, (mid + 1.0) - abs(i - mid)) for i in range(n)]
    elif shape == "late_peak":
        raw_w = [max(0.1, i + 1) for i in range(n)]
    else:
        raise IngestionError(f"Unknown disaggregation shape: {shape}")

    w_sum = sum(raw_w)
    depths_mm = [total_mm * (w / w_sum) for w in raw_w]
    t0 = parse_ist_datetime(start_ist)
    records = [
        {"timestamp_ist": (t0 + timedelta(minutes=15 * i)).isoformat(), "intensity_mm_hr": round(d * 4.0, 3)}
        for i, d in enumerate(depths_mm)
    ]
    meta = {
        "classification": "SYNTHETIC_DISAGGREGATION",
        "shape": shape,
        "constrained_total_mm": total_mm,
        "duration_hr": duration_hr,
        "interval_min": 15,
        "peak_intensity_mm_hr": round(max(r["intensity_mm_hr"] for r in records), 2),
        "is_observed": False,
    }
    return records, meta


def ingest_open_meteo_json(raw_path: str, event_id: str, observation_type: str = "OBSERVED_SECONDARY") -> Tuple[str, str]:
    with open(raw_path, "r") as f:
        d = json.load(f)
    records = list(zip(d["hourly"]["time"], d["hourly"]["precipitation"]))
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
    is_cumulative: bool = False,
    observation_type: str = "OBSERVED_OFFICIAL",
) -> Tuple[str, str]:
    records: List[Tuple[str, Optional[float]]] = []
    with open(csv_path, "r", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw_s = row[val_col].strip()
            val = None if raw_s == "" or raw_s.lower() in ("na", "nan", "null") else float(raw_s)
            records.append((row[ts_col], val))
    if is_cumulative:
        records = cumulative_to_interval(records)
    meta = {"raw_file": csv_path, "raw_sha256": sha256_file(csv_path), "unit_input": unit, "interval_min": interval_min, "is_cumulative": is_cumulative}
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


def main():
    with open("data/historical/events_catalog.json") as f:
        catalog = json.load(f)
    for ev in catalog["events"]:
        obs_cls = "OBSERVED_SECONDARY"
        proc_p, meta_p = ingest_open_meteo_json(ev["raw_file"], ev["event_id"], obs_cls)
        with open(meta_p) as f:
            q = json.load(f)
        print(f"[{ev['event_id']}] cls={q['observation_type']}, total={q['total_depth_mm']} mm, peak={q['peak_intensity_mm_hr']} mm/h, missing={q['missing_pct']}%")


if __name__ == "__main__":
    main()
