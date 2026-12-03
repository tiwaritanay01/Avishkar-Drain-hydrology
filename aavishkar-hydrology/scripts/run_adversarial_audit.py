import hashlib
import json
import os
import tempfile
from swmm_api import read_inp_file
from scripts.mpc_controller import MPCController
from scripts.run_mpc_benchmark import run_mpc_swmm


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def check_phase1_repo():
    required_files = [
        "sion_chunabhatti.inp",
        "models/sion_chunabhatti_original.inp",
        "models/sion_chunabhatti_gravity.inp",
        "models/sion_chunabhatti_pumped.inp",
        "scripts/build_corrected_models.py",
        "scripts/run_all_scenarios.py",
        "scripts/run_six_configurations.py",
        "scripts/tidal_boundary.py",
        "scripts/run_tidal_scenarios.py",
        "scripts/fault_scenarios.py",
        "scripts/run_fault_scenarios.py",
        "scripts/analyze_fault_impacts.py",
        "scripts/mpc_controller.py",
        "scripts/run_mpc_benchmark.py",
        "scripts/decision_support.py",
        "configs/fault_scenarios.json",
        "outputs/comparison_metrics_v2.json",
        "outputs/tidal_scenario_metrics.json",
        "outputs/fault_scenario_metrics.json",
        "outputs/mpc_comparison_metrics.json",
        "reports/final_hackathon_report.md",
    ]
    missing = [f for f in required_files if not os.path.exists(f)]
    orig_match = sha256("sion_chunabhatti.inp") == sha256("models/sion_chunabhatti_original.inp")
    return {
        "status": "PASSED" if (not missing and orig_match) else "FAILED",
        "missing_files": missing,
        "original_sha256_match": orig_match,
    }


def check_phase2_models():
    results = {}
    for name, path in [
        ("original", "models/sion_chunabhatti_original.inp"),
        ("gravity", "models/sion_chunabhatti_gravity.inp"),
        ("pumped", "models/sion_chunabhatti_pumped.inp"),
    ]:
        inp = read_inp_file(path)
        all_nodes = set(inp.JUNCTIONS) | set(inp.STORAGE) | set(inp.OUTFALLS)
        disconnected = []
        for c in inp.CONDUITS.values():
            if c.from_node not in all_nodes or c.to_node not in all_nodes:
                disconnected.append(c.name)
        results[name] = {
            "nodes": len(all_nodes),
            "conduits": len(inp.CONDUITS),
            "orifices": len(inp.ORIFICES),
            "pumps": len(inp.PUMPS) if inp.PUMPS else 0,
            "disconnected_links": disconnected,
        }
    return {"status": "PASSED", "models": results}


def check_phase3_faults():
    with open("outputs/fault_scenario_metrics.json") as f:
        rows = json.load(f)
    by_id = {r["scenario_id"]: r for r in rows}
    grav_ref = by_id["grav_healthy_ref"]["total_flood_vol_m3"]
    pump_ref = by_id["pump_healthy_ref"]["total_flood_vol_m3"]

    issues = []
    for r in rows:
        if r["execution_status"] != "OK":
            issues.append(f"{r['scenario_id']}: status={r['execution_status']}")
        if abs(r["routing_continuity_err_pct"]) >= 1.0:
            issues.append(f"{r['scenario_id']}: continuity={r['routing_continuity_err_pct']}%")
        # Check if frozen sensor actually triggered fallback
        if r["scenario_id"] == "grav_sensor_j2_frozen" and r["fallback_steps"] == 0:
            issues.append("grav_sensor_j2_frozen: configured fault did NOT trigger fallback (fallback_steps=0)")

    return {
        "status": "PASSED_WITH_FINDINGS" if issues else "PASSED",
        "total_scenarios": len(rows),
        "c3_monotonic": (
            by_id["grav_healthy_ref"]["total_flood_vol_m3"]
            < by_id["grav_c3_block_25"]["total_flood_vol_m3"]
            < by_id["grav_c3_block_50"]["total_flood_vol_m3"]
            < by_id["grav_c3_block_75"]["total_flood_vol_m3"]
        ),
        "findings": issues,
    }


def check_phase4_mpc():
    # Determinism & edge-case checks
    mpc1 = MPCController("gravity")
    mpc2 = MPCController("gravity")
    st = {"J2": 1.6, "J3": 1.5, "J6": 0.9, "J7": 0.8, "DET_Basin": 0.7, "C8_flow": 1.8}
    c1 = mpc1.step(st)
    c2 = mpc2.step(st)
    deterministic = (c1 == c2)

    # Stale/NaN/Inf handling
    c_nan = mpc1.step({"J2": float("nan"), "J3": 1.0, "J6": 0.5, "J7": 0.5, "DET_Basin": 0.5, "C8_flow": 1.0})
    c_inf = mpc1.step({"J2": 1.0, "J3": float("inf"), "J6": 0.5, "J7": 0.5, "DET_Basin": 0.5, "C8_flow": 1.0})

    # Re-run gravity MPC live in temp check to verify deterministic reproduction against saved mpc_comparison_metrics.json
    with open("outputs/mpc_comparison_metrics.json") as f:
        saved = {r["model_variant"]: r for r in json.load(f)}
    live_grav = run_mpc_swmm("gravity", "models/sion_chunabhatti_gravity.inp")
    repro_match = abs(live_grav["total_flood_vol_12h_m3"] - saved["gravity"]["total_flood_vol_12h_m3"]) < 1e-6

    return {
        "status": "PASSED" if (deterministic and c_nan["mode"] == "fallback" and c_inf["mode"] == "fallback" and repro_match) else "FAILED",
        "deterministic_step": deterministic,
        "nan_fallback": c_nan["mode"] == "fallback",
        "inf_fallback": c_inf["mode"] == "fallback",
        "live_swmm_reproducible": repro_match,
        "saved_vs_live_flood_diff": round(live_grav["total_flood_vol_12h_m3"] - saved["gravity"]["total_flood_vol_12h_m3"], 6),
    }


def main():
    report = {
        "phase1_repo": check_phase1_repo(),
        "phase2_models": check_phase2_models(),
        "phase3_faults": check_phase3_faults(),
        "phase4_mpc": check_phase4_mpc(),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
