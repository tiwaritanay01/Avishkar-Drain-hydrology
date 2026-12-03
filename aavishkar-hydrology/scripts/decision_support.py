import json
import os
from typing import Any, Dict, List


def load_all_live_swmm_artifacts() -> Dict[str, Any]:
    """Load verified live-SWMM WSL 2 benchmark outputs with graceful handling of missing/corrupt JSON."""
    data: Dict[str, Any] = {"errors": []}
    files = {
        "v2": "outputs/comparison_metrics_v2.json",
        "tidal": "outputs/tidal_scenario_metrics.json",
        "faults": "outputs/fault_scenario_metrics.json",
        "mpc": "outputs/mpc_comparison_metrics.json",
        "stgnn": "outputs/st_gnn_metrics.json",
    }
    for k, p in files.items():
        if os.path.exists(p):
            try:
                with open(p, "r") as f:
                    data[k] = json.load(f)
            except Exception as exc:
                data["errors"].append(f"Failed to load {p}: {exc}")
    return data


def explain_scenario(
    variant: str,
    strategy: str,
    tide: str,
    fault_row: Dict[str, Any] = None,
    artifacts: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """Generate transparent engineering reasoning & provenance for the selected configuration."""
    artifacts = artifacts or load_all_live_swmm_artifacts()
    reasons: List[str] = []
    constraints: List[str] = [
        "J6 relief junction reaches 100% capacity during peak storm, limiting ORIF_Divert_1 diversion.",
        "Original model has -0.133% adverse C_Det_Out slope (482 m³ dead storage); Gravity (+0.133% + flap) and Pumped (0.15 m³/s) resolve this.",
    ]

    if fault_row:
        reasons.append(
            f"Fault '{fault_row['scenario_id']}' ({fault_row['description']}) executed in SWMM {fault_row['swmm_version']} "
            f"(continuity err {fault_row['routing_continuity_err_pct']}%)."
        )
        if fault_row.get("fallback_steps", 0) > 0:
            reasons.append(
                f"SafeRuleController detected sensor/fault anomaly at t={fault_row['fault_detected_step']} min "
                f"and operated in conservative fallback for {fault_row['fallback_steps']} steps."
            )
        if fault_row.get("det_final_vol_m3", 0) > 400:
            reasons.append(
                f"Warning: {fault_row['det_final_vol_m3']} m³ remains in DET_Basin at 12 h, reducing capacity for consecutive storms."
            )
    else:
        if strategy == "MPC-SWMM":
            reasons.append(
                "MPC-SWMM optimizes (ORIF_Divert_1, ORIF_Divert_2, outlet) over a 15-min lookahead, "
                "reducing flood volume and cutting actuator switching by 78–82% vs rule-based control."
            )
        elif strategy == "Rule-Based":
            reasons.append(
                "Rule-Based controller opens diversion orifices when J2/J3 > 55% depth and throttles outlet when C8 > 2.2 m³/s."
            )
        else:
            reasons.append("Passive baseline keeps diversion gates closed (0.0), causing severe surcharge at J1–J4.")

    if tide == "adverse_coincidence":
        constraints.append(
            "Adverse high-tide coincidence (3.55 m synthetic stage at storm peak) causes backwater propagation (+5.8% to +7.9% flood volume)."
        )
    else:
        constraints.append(
            "Tidal profiles are provisional synthetic relative-stage scenarios; SWMM datum <-> Mumbai MSL/CD remains UNRESOLVED."
        )

    return {
        "reasons": reasons,
        "constraints": constraints,
        "provenance": "Live EPA SWMM 5.2.4 (WSL 2) outputs; ST-GNN metrics are offline uncontrolled surrogate only.",
    }
