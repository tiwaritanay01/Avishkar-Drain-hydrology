import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class MPCConfig:
    horizon_steps: int = 3          # 3 x 5 min = 15 min rolling horizon
    dt_sec: float = 300.0           # 5-min lookahead step
    outfall_cap_cms: float = 2.22   # strict cap below 2.2937 m3/s passive peak
    w_flood: float = 10.0           # surface flooding penalty (per m3)
    w_det_overflow: float = 12.0    # DET_Basin overflow penalty (per m3, slightly > w_flood to discourage tank spill)
    w_outfall: float = 80.0         # downstream cap exceedance penalty
    w_detention: float = 0.015      # unnecessary detention retention penalty
    w_switch: float = 1.5           # actuator switching penalty


class MPCController:
    """
    Rolling-horizon constrained Model Predictive Controller for Sion-Chunabhatti.

    Uses a physics-based nodal mass-balance & orifice/conduit lookahead model
    over N_p = 3 steps (15 min) to select optimal (orif1, orif2, outlet) settings
    within [0, 1] actuator bounds and downstream C8 capacity constraints,
    with automatic fallback to conservative rule-based control on fault/infeasibility.
    """

    def __init__(self, model_variant: str = "gravity", config: Optional[MPCConfig] = None, enable_overflow_fix: bool = True):
        self.model_variant = model_variant
        self.cfg = config or MPCConfig()
        self.enable_overflow_fix = enable_overflow_fix
        self.prev_u: Tuple[float, float, float] = (0.0, 0.0, 1.0)
        self.fallback_count = 0
        self.solve_count = 0

        # Hydraulic constants matching sion_chunabhatti_*.inp
        self.det_area = 1200.0
        self.det_max_d = 2.2 if model_variant == "gravity" else 3.0
        self.j2_max_d, self.j3_max_d, self.j6_max_d, self.j7_max_d = 2.0, 1.9, 2.4, 2.4
        self.j2_area, self.j3_area, self.j6_area = 800.0, 900.0, 300.0

    def _rule_fallback(self, state: Dict[str, float]) -> Tuple[float, float, float]:
        j2_r = state["J2"] / self.j2_max_d
        j3_r = state["J3"] / self.j3_max_d
        j6_sp = max(0.0, 1.0 - state["J6"] / self.j6_max_d)
        det_sp = max(0.0, 1.0 - state["DET_Basin"] / self.det_max_d)
        s1 = min(1.0, (j2_r - 0.50) * 2.2 * j6_sp) if (j2_r > 0.55 and j6_sp > 0.25) else 0.0
        s2 = min(1.0, (j3_r - 0.50) * 2.2 * det_sp) if (j3_r > 0.55 and det_sp > 0.20) else 0.0
        if self.model_variant == "pumped":
            so = 0.0 if (state["C8_flow"] > 2.2 or state["J7"] >= 2.28) else 1.0
        else:
            so = 0.15 if state["C8_flow"] > 2.2 else 1.0
        return (s1, s2, so)

    def _rollout_cost(
        self,
        state: Dict[str, float],
        inflow_est: Dict[str, float],
        u_seq: Tuple[float, float, float],
        pump_available: bool = True,
    ) -> float:
        u1, u2, u_out = u_seq
        d2, d3, d6 = state["J2"], state["J3"], state["J6"]
        d_det, d7 = state["DET_Basin"], state["J7"]
        q_c8 = state["C8_flow"]

        cost = 0.0
        dt = self.cfg.dt_sec
        v_det_cap = self.det_max_d * self.det_area
        for k in range(self.cfg.horizon_steps):
            # Orifice capacity approximation (Q = Cd * A * sqrt(2 * g * dh))
            dh1 = max(0.0, (3.5 + d2) - (4.0 + d6))
            q_div1 = u1 * 0.65 * 0.1225 * math.sqrt(2.0 * 9.81 * dh1) if d6 < self.j6_max_d else 0.0

            det_inv = 3.6 if self.model_variant == "gravity" else 3.0
            dh2 = max(0.0, (3.1 + d3) - (det_inv + d_det))
            q_div2 = u2 * 0.65 * 0.2025 * math.sqrt(2.0 * 9.81 * dh2) if d_det < self.det_max_d else 0.0

            if self.model_variant == "pumped":
                q_det_out = (u_out * (0.14 if d_det > 0.20 and d7 < 2.28 else 0.0)) if pump_available else 0.0
            else:
                dh_out = max(0.0, (det_inv + d_det) - (3.4 + d7))
                q_det_out = u_out * 0.09 * math.sqrt(max(0.0, dh_out))

            # Update simplified nodal depths over dt
            d2_next = max(0.0, d2 + (inflow_est["J2"] - q_div1) * dt / self.j2_area)
            d3_next = max(0.0, d3 + (inflow_est["J3"] - q_div2) * dt / self.j3_area)
            d6_next = max(0.0, d6 + (inflow_est["J6"] + q_div1 - 0.70) * dt / self.j6_area)

            v_det_unclamped = d_det * self.det_area + (q_div2 - q_det_out) * dt
            if self.enable_overflow_fix:
                det_overflow_vol = max(0.0, v_det_unclamped - v_det_cap)
                d_det_next = max(0.0, min(self.det_max_d, v_det_unclamped / self.det_area))
            else:
                det_overflow_vol = 0.0
                d_det_next = max(0.0, min(self.det_max_d, v_det_unclamped / self.det_area))

            # Surface flood penalty when depth exceeds node MaxDepth
            flood_vol = (
                max(0.0, d2_next - self.j2_max_d) * self.j2_area
                + max(0.0, d3_next - self.j3_max_d) * self.j3_area
                + max(0.0, d6_next - self.j6_max_d) * self.j6_area
            )
            q_c8_next = max(0.0, q_c8 + 0.35 * (q_div1 + q_det_out - 0.15))

            excess_q = max(0.0, q_c8_next - self.cfg.outfall_cap_cms)
            cost += (
                self.cfg.w_flood * flood_vol
                + self.cfg.w_det_overflow * det_overflow_vol
                + self.cfg.w_outfall * (excess_q ** 2) * 100.0
                + self.cfg.w_detention * (d_det_next * self.det_area)
            )
            d2, d3, d6, d_det, q_c8 = d2_next, d3_next, d6_next, d_det_next, q_c8_next

        # Actuator switching penalty
        du2 = (u1 - self.prev_u[0]) ** 2 + (u2 - self.prev_u[1]) ** 2 + (u_out - self.prev_u[2]) ** 2
        cost += self.cfg.w_switch * du2
        return cost

    def step(
        self,
        state: Dict[str, float],
        inflow_est: Optional[Dict[str, float]] = None,
        sensor_fault: bool = False,
        pump_available: bool = True,
    ) -> Dict[str, object]:
        # Validate inputs and trigger safe fallback on sensor fault or non-finite state
        if sensor_fault or any(not math.isfinite(state[k]) for k in ("J2", "J3", "J6", "J7", "DET_Basin", "C8_flow")):
            self.fallback_count += 1
            fb = self._rule_fallback({k: (0.2 if not math.isfinite(v) else v) for k, v in state.items()})
            self.prev_u = fb
            return {"ORIF_Divert_1": fb[0], "ORIF_Divert_2": fb[1], "outlet": fb[2], "mode": "fallback"}

        if inflow_est is None:
            inflow_est = {"J2": 0.25 if state["J2"] > 0.8 else 0.0,
                          "J3": 0.25 if state["J3"] > 0.8 else 0.0,
                          "J6": 0.15 if state["J6"] > 0.8 else 0.0}

        # Discrete feasible candidate grid respecting actuator bounds [0, 1]
        if self.enable_overflow_fix:
            grid_u1 = (0.0,) if (state["J6"] / self.j6_max_d) >= 0.95 else (0.0, 0.35, 0.70, 1.0)
            grid_u2 = (0.0,) if (state["DET_Basin"] / self.det_max_d) >= 0.90 else (0.0, 0.35, 0.70, 1.0)
            if self.model_variant == "pumped" and not pump_available:
                grid_out = (0.0,)
            else:
                grid_out = (0.0, 1.0) if self.model_variant == "pumped" else (0.15, 0.50, 1.0)
        else:
            grid_u1 = (0.0, 0.35, 0.70, 1.0)
            grid_u2 = (0.0, 0.35, 0.70, 1.0)
            grid_out = (0.0, 1.0) if self.model_variant == "pumped" else (0.15, 0.50, 1.0)

        best_u = self._rule_fallback(state)
        best_cost = float("inf")
        for u1 in grid_u1:
            for u2 in grid_u2:
                for u_out in grid_out:
                    # Hard downstream protection: do not pump/release fully if C8 already near cap
                    if state["C8_flow"] > self.cfg.outfall_cap_cms and u_out > 0.2:
                        continue
                    c = self._rollout_cost(state, inflow_est, (u1, u2, u_out), pump_available=pump_available)
                    if c < best_cost:
                        best_cost = c
                        best_u = (u1, u2, u_out)

        self.solve_count += 1
        self.prev_u = best_u
        return {
            "ORIF_Divert_1": best_u[0],
            "ORIF_Divert_2": best_u[1],
            "outlet": best_u[2],
            "mode": "mpc",
            "objective": round(best_cost, 3),
        }
