import json
import math
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
from swmm_api import read_inp_file


class FaultConfigError(ValueError):
    """Raised when a fault definition has invalid bounds or parameters."""


class FaultApplicabilityError(ValueError):
    """Raised when a fault is applied to a component that does not exist in the model."""


@dataclass(frozen=True)
class FaultSpec:
    fault_type: str       # conduit_blockage, culvert_restriction, orifice_obstruction, orifice_stuck_open, orifice_stuck_closed, orifice_delayed, pump_unavailable, pump_reduced, pump_intermittent, sensor_dropout, sensor_frozen, sensor_bias, sensor_drift, sensor_delayed, sensor_noisy
    target: str           # e.g. 'C3', 'C8', 'C_Det_Out', 'ORIF_Divert_1', 'P_Det_Out', 'J2', 'J6', 'C8_flow'
    severity: float = 0.0 # e.g. blockage fraction [0, 0.90), bias (m), drift (m/hr), noise std (m)
    start_min: int = 0
    end_min: int = 720
    delay_min: int = 0


@dataclass(frozen=True)
class ScenarioSpec:
    scenario_id: str
    model_variant: str    # original, gravity, pumped
    rainfall_profile: str # TS_Cloudburst
    tide_profile: str     # fixed_2.55m, low, rising, high, falling, adverse_coincidence
    faults: List[FaultSpec] = field(default_factory=list)
    seed: int = 42
    description: str = ""


MODEL_PATHS = {
    "original": "models/sion_chunabhatti_original.inp",
    "gravity": "models/sion_chunabhatti_gravity.inp",
    "pumped": "models/sion_chunabhatti_pumped.inp",
}


def validate_fault_spec(spec: FaultSpec, model_variant: str) -> None:
    if spec.start_min < 0 or spec.end_min < spec.start_min:
        raise FaultConfigError(f"Invalid fault timing [{spec.start_min}, {spec.end_min}].")
    if spec.fault_type in ("conduit_blockage", "culvert_restriction", "orifice_obstruction", "pump_reduced"):
        if not (0.0 <= spec.severity <= 0.90):
            raise FaultConfigError(f"Blockage/reduction severity must be in [0.0, 0.90], got {spec.severity}.")
    if spec.fault_type in ("pump_unavailable", "pump_reduced", "pump_intermittent") and model_variant != "pumped":
        raise FaultApplicabilityError(f"Pump fault '{spec.fault_type}' is not applicable to '{model_variant}' model.")
    if spec.target == "C_Det_Out" and model_variant == "pumped":
        raise FaultApplicabilityError("Conduit 'C_Det_Out' does not exist in 'pumped' model.")
    if spec.target == "P_Det_Out" and model_variant != "pumped":
        raise FaultApplicabilityError(f"Pump 'P_Det_Out' does not exist in '{model_variant}' model.")


def apply_structural_faults(src_inp: str, dst_inp: str, model_variant: str, faults: List[FaultSpec]) -> None:
    """Apply non-destructive physical SWMM .inp faults (conduit/culvert/orifice/pump-curve)."""
    inp = read_inp_file(src_inp)
    for spec in faults:
        validate_fault_spec(spec, model_variant)
        b = spec.severity
        if spec.fault_type in ("conduit_blockage", "culvert_restriction"):
            if spec.target not in inp.CONDUITS:
                raise FaultApplicabilityError(f"Conduit '{spec.target}' not found in {model_variant}.")
            xs = inp.XSECTIONS[spec.target]
            cond = inp.CONDUITS[spec.target]
            if xs.shape == "CIRCULAR":
                xs.height = round(xs.height * math.sqrt(1.0 - b), 4)
            elif xs.shape == "RECT_CLOSED":
                # Siltation/obstruction reduces effective height while preserving width
                xs.height = round(xs.height * (1.0 - b), 4)
            cond.roughness = round(cond.roughness * (1.0 + 0.50 * b), 5)

        elif spec.fault_type == "orifice_obstruction":
            if spec.target not in inp.ORIFICES:
                raise FaultApplicabilityError(f"Orifice '{spec.target}' not found in {model_variant}.")
            xs = inp.XSECTIONS[spec.target]
            scale = math.sqrt(1.0 - b)
            xs.height = round(xs.height * scale, 4)
            xs.width = round(xs.width * scale, 4)

        elif spec.fault_type == "pump_reduced":
            if not inp.PUMPS or spec.target not in inp.PUMPS:
                raise FaultApplicabilityError(f"Pump '{spec.target}' not found in {model_variant}.")
            curve_name = inp.PUMPS[spec.target].curve_name
            curve = inp.CURVES[curve_name]
            curve.points = [(h, round(q * (1.0 - b), 5)) for h, q in curve.points]

    inp.write_file(dst_inp)


class SensorFaultInjector:
    """Corrupts sensor measurements at runtime without altering SWMM ground truth."""

    def __init__(self, faults: List[FaultSpec], seed: int = 42):
        self.faults = [f for f in faults if f.fault_type.startswith("sensor_")]
        self.rng = np.random.default_rng(seed)
        self.frozen_vals: Dict[str, float] = {}
        self.delay_buffers: Dict[str, deque] = {}

    def corrupt(self, target: str, actual_val: float, t_min: int) -> Optional[float]:
        val: Optional[float] = actual_val
        for f in self.faults:
            if f.target != target:
                continue
            buf = self.delay_buffers.setdefault(target, deque(maxlen=max(1, f.delay_min + 1)))
            buf.append(actual_val)
            if not (f.start_min <= t_min <= f.end_min):
                continue
            if f.fault_type == "sensor_dropout":
                return None
            elif f.fault_type == "sensor_frozen":
                if target not in self.frozen_vals:
                    self.frozen_vals[target] = actual_val
                val = self.frozen_vals[target]
            elif f.fault_type == "sensor_bias":
                val = val + f.severity
            elif f.fault_type == "sensor_drift":
                elapsed_hr = (t_min - f.start_min) / 60.0
                val = val + f.severity * elapsed_hr
            elif f.fault_type == "sensor_delayed":
                val = buf[0]
            elif f.fault_type == "sensor_noisy":
                val = max(0.0, val + float(self.rng.normal(0.0, f.severity)))
        return val


class ActuatorFaultInjector:
    """Overrides or delays actuator commands at runtime during [start_min, end_min]."""

    def __init__(self, faults: List[FaultSpec]):
        self.faults = [
            f for f in faults
            if f.fault_type in (
                "orifice_stuck_open", "orifice_stuck_closed", "orifice_delayed",
                "pump_unavailable", "pump_intermittent"
            )
        ]
        self.cmd_buffers: Dict[str, deque] = {}

    def apply(self, target: str, commanded: float, t_min: int) -> float:
        out = commanded
        for f in self.faults:
            if f.target != target:
                continue
            buf = self.cmd_buffers.setdefault(target, deque(maxlen=max(1, f.delay_min + 1)))
            buf.append(commanded)
            if not (f.start_min <= t_min <= f.end_min):
                continue
            if f.fault_type == "orifice_stuck_open":
                out = 1.0
            elif f.fault_type in ("orifice_stuck_closed", "pump_unavailable"):
                out = 0.0
            elif f.fault_type == "orifice_delayed":
                out = buf[0]
            elif f.fault_type == "pump_intermittent":
                # 10 min on / 10 min off cycle
                out = commanded if ((t_min - f.start_min) // 10) % 2 == 0 else 0.0
        return out


class SafeRuleController:
    """
    Rule-based controller separating ground-truth state, corrupted sensor readings,
    and validated state estimates with stale/NaN fault detection & safe fallback.
    """

    def __init__(self, model_variant: str, stale_timeout_min: int = 10):
        self.model_variant = model_variant
        self.stale_timeout_min = stale_timeout_min
        self.last_vals: Dict[str, float] = {}
        self.stale_counts: Dict[str, int] = {}
        self.fallback_steps = 0
        self.fault_detected_step: Optional[int] = None
        self.last_valid_est: Dict[str, float] = {"J2": 0.2, "J3": 0.2, "J6": 0.2, "J7": 0.2, "DET_Basin": 0.1, "C8_flow": 0.0}

    def _validate_reading(self, key: str, val: Optional[float], t_min: int, storm_active: bool) -> Tuple[bool, float]:
        if val is None or not math.isfinite(val) or val < 0.0 or val > 8.0:
            return False, self.last_valid_est[key]
        prev = self.last_vals.get(key)
        if prev is not None and abs(val - prev) < 1e-6 and storm_active and val > 0.25:
            self.stale_counts[key] = self.stale_counts.get(key, 0) + 1
        else:
            self.stale_counts[key] = 0
        self.last_vals[key] = val
        if self.stale_counts.get(key, 0) >= self.stale_timeout_min:
            return False, self.last_valid_est[key]
        self.last_valid_est[key] = val
        return True, val

    def step(self, measured: Dict[str, Optional[float]], t_min: int) -> Dict[str, Any]:
        storm_active = 20 <= t_min <= 210
        valid_map = {}
        est = {}
        for k, v in measured.items():
            ok, ev = self._validate_reading(k, v, t_min, storm_active)
            valid_map[k] = ok
            est[k] = ev

        any_fault = not all(valid_map.values())
        if any_fault:
            self.fallback_steps += 1
            if self.fault_detected_step is None:
                self.fault_detected_step = t_min

        # Safe fallback: if receiving node or downstream sensor is faulty, act conservatively
        j2_ratio = est["J2"] / 2.0
        j3_ratio = est["J3"] / 1.9
        j6_spare = max(0.0, 1.0 - (est["J6"] / 2.4))
        det_max_d = 2.2 if self.model_variant == "gravity" else 3.0
        det_spare = max(0.0, 1.0 - (est["DET_Basin"] / det_max_d))

        if not valid_map.get("J2", True) or not valid_map.get("J6", True):
            s1 = 0.0  # fail-safe: do not divert blindly into unmonitored J6
        else:
            s1 = min(1.0, (j2_ratio - 0.50) * 2.2 * j6_spare) if (j2_ratio > 0.55 and j6_spare > 0.25) else 0.0

        if not valid_map.get("J3", True) or not valid_map.get("DET_Basin", True):
            s2 = 0.0
        else:
            s2 = min(1.0, (j3_ratio - 0.50) * 2.2 * det_spare) if (j3_ratio > 0.55 and det_spare > 0.20) else 0.0

        if not valid_map.get("C8_flow", True) or not valid_map.get("J7", True):
            # Conservative outlet throttle when downstream sensor is unavailable
            s_out = 0.0 if self.model_variant == "pumped" else 0.15
        else:
            if self.model_variant == "pumped":
                s_out = 0.0 if (est["C8_flow"] > 2.2 or est["J7"] >= 2.28) else 1.0
            else:
                s_out = 0.15 if est["C8_flow"] > 2.2 else 1.0

        return {
            "ORIF_Divert_1": s1,
            "ORIF_Divert_2": s2,
            "outlet": s_out,
            "in_fallback": any_fault,
            "estimated_state": est,
        }


def load_scenarios_from_json(path: str) -> List[ScenarioSpec]:
    with open(path, "r") as f:
        raw = json.load(f)
    specs = []
    for item in raw["scenarios"]:
        faults = [FaultSpec(**fl) for fl in item.get("faults", [])]
        sc = ScenarioSpec(
            scenario_id=item["scenario_id"],
            model_variant=item["model_variant"],
            rainfall_profile=item.get("rainfall_profile", "TS_Cloudburst"),
            tide_profile=item.get("tide_profile", "fixed_2.55m"),
            faults=faults,
            seed=item.get("seed", 42),
            description=item.get("description", ""),
        )
        for fl in faults:
            validate_fault_spec(fl, sc.model_variant)
        specs.append(sc)
    return specs
