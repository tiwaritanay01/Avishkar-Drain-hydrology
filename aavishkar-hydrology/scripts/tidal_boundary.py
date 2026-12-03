import math
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple
from swmm_api import read_inp_file
from swmm_api.input_file.sections import TimeseriesData


class DatumUnresolvedError(ValueError):
    """Raised when an absolute datum conversion is requested without a verified offset."""


class TideValidationError(ValueError):
    """Raised when a tidal time series fails continuity, finiteness, or physical checks."""


@dataclass(frozen=True)
class DatumTransform:
    """
    Configurable vertical datum converter between Chart Datum (CD),
    Mean Sea Level (MSL), and SWMM local model datum.

    Neither MSL<->SWMM nor local Mahim Creek CD<->SWMM is hardcoded;
    callers must supply verified offsets with source provenance.
    """
    msl_minus_cd_m: Optional[float] = None
    swmm_minus_msl_m: Optional[float] = None
    provenance: str = "UNRESOLVED"

    @staticmethod
    def _check_finite(val: Optional[float], name: str) -> float:
        if val is None:
            raise DatumUnresolvedError(
                f"Vertical datum offset '{name}' is unresolved/unconfigured. "
                "Supply an explicit verified offset rather than assuming an approximate constant."
            )
        if not isinstance(val, (int, float)) or not math.isfinite(val):
            raise TideValidationError(f"Non-finite value for '{name}': {val}")
        return float(val)

    def cd_to_msl(self, cd_m: float) -> float:
        z = self._check_finite(cd_m, "cd_m")
        off = self._check_finite(self.msl_minus_cd_m, "msl_minus_cd_m")
        return z - off

    def msl_to_cd(self, msl_m: float) -> float:
        z = self._check_finite(msl_m, "msl_m")
        off = self._check_finite(self.msl_minus_cd_m, "msl_minus_cd_m")
        return z + off

    def msl_to_swmm(self, msl_m: float) -> float:
        z = self._check_finite(msl_m, "msl_m")
        off = self._check_finite(self.swmm_minus_msl_m, "swmm_minus_msl_m")
        return z + off

    def swmm_to_msl(self, swmm_m: float) -> float:
        z = self._check_finite(swmm_m, "swmm_m")
        off = self._check_finite(self.swmm_minus_msl_m, "swmm_minus_msl_m")
        return z - off

    def cd_to_swmm(self, cd_m: float) -> float:
        return self.msl_to_swmm(self.cd_to_msl(cd_m))

    def swmm_to_cd(self, swmm_m: float) -> float:
        return self.msl_to_cd(self.swmm_to_msl(swmm_m))


def validate_series(
    times_min: Sequence[float],
    stages_m: Sequence[float],
    min_stage_m: float = -2.0,
    max_stage_m: float = 12.0,
) -> Tuple[List[int], List[float]]:
    """Validate monotonicity, finiteness, units, and physical stage bounds."""
    if not times_min or not stages_m:
        raise TideValidationError("Tidal time series cannot be empty.")
    if len(times_min) != len(stages_m):
        raise TideValidationError("times_min and stages_m must have equal length.")

    clean_t: List[int] = []
    clean_h: List[float] = []
    prev_t = -1
    for t, h in zip(times_min, stages_m):
        if not isinstance(t, (int, float)) or not math.isfinite(t) or t < 0:
            raise TideValidationError(f"Invalid timestamp (minutes): {t}")
        ti = int(round(t))
        if ti <= prev_t:
            raise TideValidationError(f"Timestamps must be strictly increasing (got {ti} after {prev_t}).")
        prev_t = ti

        if not isinstance(h, (int, float)) or not math.isfinite(h):
            raise TideValidationError(f"Non-finite stage value at t={ti} min: {h}")
        hf = float(h)
        if hf < min_stage_m or hf > max_stage_m:
            raise TideValidationError(
                f"Stage {hf} m at t={ti} min outside physical bounds [{min_stage_m}, {max_stage_m}] m."
            )
        clean_t.append(ti)
        clean_h.append(round(hf, 4))
    return clean_t, clean_h


def format_swmm_time(minutes: int) -> str:
    h = minutes // 60
    m = minutes % 60
    return f"{h}:{m:02d}"


def generate_synthetic_tide(
    scenario: str,
    base_stage_m: float = 2.55,
    amplitude_m: float = 0.60,
    period_hr: float = 12.42,
    duration_hr: float = 12.0,
    dt_min: int = 5,
    phase_deg: Optional[float] = None,
) -> Tuple[List[int], List[float], dict]:
    """
    Generate a provisional synthetic relative-stage tidal time series
    for SWMM sensitivity testing (semidiurnal M2 period = 12.42 h).

    Scenarios:
      - 'low': trough centered during storm peak (01:15 / 75 min)
      - 'rising': rising limb during storm peak (75 min)
      - 'high': sustained high-water spring-like plateau / peak at storm peak
      - 'falling': falling limb during storm peak (75 min)
      - 'adverse_coincidence': peak stage (base + amplitude) aligned with storm peak (75 min)
    """
    if not math.isfinite(base_stage_m) or not math.isfinite(amplitude_m) or amplitude_m < 0:
        raise TideValidationError("Invalid base_stage_m or negative amplitude_m.")
    if dt_min <= 0 or duration_hr <= 0 or period_hr <= 0:
        raise TideValidationError("dt_min, duration_hr, and period_hr must be positive.")

    # Align phase so sin(omega * t + phi) hits target state at t_storm_peak = 75 min (1.25 h)
    omega = 2.0 * math.pi / (period_hr * 60.0)
    t_peak = 75.0
    if phase_deg is not None:
        phi = math.radians(phase_deg)
    elif scenario == "low":
        phi = -math.pi / 2.0 - omega * t_peak
    elif scenario == "rising":
        phi = 0.0 - omega * t_peak
    elif scenario in ("high", "adverse_coincidence"):
        phi = math.pi / 2.0 - omega * t_peak
    elif scenario == "falling":
        phi = math.pi - omega * t_peak
    else:
        raise TideValidationError(f"Unknown tidal scenario: {scenario}")

    n_steps = int(round((duration_hr * 60.0) / dt_min)) + 1
    times = [i * dt_min for i in range(n_steps)]
    stages = [base_stage_m + amplitude_m * math.sin(omega * t + phi) for t in times]

    clean_t, clean_h = validate_series(times, stages)
    meta = {
        "scenario": scenario,
        "type": "provisional_synthetic_relative_stage",
        "base_stage_m": base_stage_m,
        "amplitude_m": amplitude_m,
        "period_hr": period_hr,
        "phase_rad": round(phi, 4),
    }
    return clean_t, clean_h, meta


def load_observed_tide(
    times_min: Sequence[float],
    stages_m: Sequence[float],
    datum_transform: Optional[DatumTransform] = None,
    input_datum: str = "SWMM",
    source_name: str = "observed_tide",
) -> Tuple[List[int], List[float], dict]:
    """Validate and optionally datum-convert observed tide gauge records."""
    clean_t, raw_h = validate_series(times_min, stages_m)
    if input_datum == "SWMM":
        out_h = raw_h
    elif input_datum == "MSL":
        if datum_transform is None:
            raise DatumUnresolvedError("DatumTransform required to convert MSL to SWMM.")
        out_h = [round(datum_transform.msl_to_swmm(h), 4) for h in raw_h]
    elif input_datum == "CD":
        if datum_transform is None:
            raise DatumUnresolvedError("DatumTransform required to convert CD to SWMM.")
        out_h = [round(datum_transform.cd_to_swmm(h), 4) for h in raw_h]
    else:
        raise TideValidationError(f"Unsupported input_datum: {input_datum}")

    meta = {"scenario": source_name, "type": "observed", "input_datum": input_datum}
    return clean_t, out_h, meta


def inject_tidal_outfall(
    src_inp: str,
    dst_inp: str,
    times_min: Sequence[int],
    stages_m: Sequence[float],
    outfall_name: str = "OUT_MahimCreek",
    ts_name: str = "TS_Tide",
    end_time: str = "12:00:00",
) -> None:
    """Non-destructively inject a dynamic [TIMESERIES] outfall stage into a copy of src_inp."""
    clean_t, clean_h = validate_series(times_min, stages_m)
    inp = read_inp_file(src_inp)
    inp.OPTIONS["END_TIME"] = end_time

    # Extend rainfall TS_Cloudburst to 12:00 with 0.0 if needed
    rain_ts = inp.TIMESERIES["TS_Cloudburst"]
    r_pts = list(rain_ts.data)
    if r_pts[-1][0] != "12:00":
        r_pts.append(("12:00", 0.0))
    rain_ts.data = r_pts

    outfall = inp.OUTFALLS[outfall_name]
    outfall.kind = "TIMESERIES"
    outfall.data = ts_name

    ts_points = [(format_swmm_time(t), h) for t, h in zip(clean_t, clean_h)]
    inp.TIMESERIES[ts_name] = TimeseriesData(name=ts_name, data=ts_points)
    inp.write_file(dst_inp)
