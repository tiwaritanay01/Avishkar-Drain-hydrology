import csv
import json
import os
import re
import sys
from collections import deque
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from pyswmm import Links, Nodes, Simulation

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.mpc_controller import MPCConfig, MPCController
from scripts.run_all_scenarios import parse_rpt_continuity, prepare_extended_inp

OUT_DIR = ROOT / "outputs"
TMP_INP_DIR = OUT_DIR / "mpc_audit_tmp"

BASE_MODELS = {
    "gravity": str(ROOT / "models" / "sion_chunabhatti_gravity.inp"),
    "pumped": str(ROOT / "models" / "sion_chunabhatti_pumped.inp"),
}


def parse_rpt_node_flooding_and_outfall(rpt_path: str) -> Dict[str, object]:
    """Independently parse Node Flooding Summary, Storage Volume Summary, and Outfall Loading from a SWMM .rpt."""
    with open(rpt_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    j1_j8_m3 = 0.0
    det_ovf_m3 = 0.0
    flood_match = re.search(
        r"Node Flooding Summary\s*\n\s*-+.*?\n(.*?)\n\s*\n", text, re.S
    )
    if flood_match:
        for line in flood_match.group(1).splitlines():
            parts = line.split()
            if len(parts) >= 6 and parts[0] in {f"J{i}" for i in range(1, 9)}:
                # Total Flood Vol is in 10^6 ltr -> * 1000 = m3
                j1_j8_m3 += float(parts[4]) * 1000.0
            elif len(parts) >= 6 and parts[0] == "DET_Basin":
                det_ovf_m3 += float(parts[4]) * 1000.0

    det_max_m3 = 0.0
    stor_match = re.search(
        r"Storage Volume Summary\s*\n\s*-+.*?\n(.*?)\n\s*\n", text, re.S
    )
    if stor_match:
        for line in stor_match.group(1).splitlines():
            parts = line.split()
            if len(parts) >= 8 and parts[0] == "DET_Basin":
                det_max_m3 = float(parts[4]) * 1000.0

    peak_outfall_cms = 0.0
    out_match = re.search(
        r"Outfall Loading Summary\s*\n\s*-+.*?\n(.*?)\n\s*\n", text, re.S
    )
    if out_match:
        for line in out_match.group(1).splitlines():
            parts = line.split()
            if len(parts) >= 4 and parts[0] == "OUT_MahimCreek":
                peak_outfall_cms = float(parts[2])

    cont = parse_rpt_continuity(rpt_path)
    return {
        "rpt_j1_j8_m3": round(j1_j8_m3, 2),
        "rpt_det_overflow_m3": round(det_ovf_m3, 2),
        "rpt_total_flood_m3": round(j1_j8_m3 + det_ovf_m3, 2),
        "rpt_det_max_m3": round(det_max_m3, 2),
        "rpt_peak_outfall_cms": round(peak_outfall_cms, 4),
        "rpt_continuity_err_pct": cont.get("routing_continuity_err_pct"),
    }


def build_scenario_inp(scenario_id: str, variant: str) -> str:
    TMP_INP_DIR.mkdir(parents=True, exist_ok=True)
    if scenario_id == "nominal":
        p = TMP_INP_DIR / f"nominal_{variant}.inp"
        if not p.exists():
            prepare_extended_inp(BASE_MODELS[variant], str(p), end_time="12:00:00")
        return str(p)
    return str(ROOT / "outputs" / "historical_v2" / scenario_id / f"{scenario_id}_{variant}_passive.inp")


def run_swmm_strategy(
    scenario_id: str,
    variant: str,
    strategy: str,
    tag: str,
    enable_fix: bool = True,
    cfg: Optional[MPCConfig] = None,
    min_dwell_steps: int = 0,
    sensor_delay_steps: int = 0,
    freeze_at_min: Optional[int] = None,
    pump_available: bool = True,
) -> Tuple[Dict[str, object], List[Dict[str, object]]]:
    base_inp = build_scenario_inp(scenario_id, variant)
    run_inp = str(TMP_INP_DIR / f"{scenario_id}_{variant}_{tag}.inp")
    with open(base_inp, "r", encoding="utf-8") as f:
        txt = f.read()
    with open(run_inp, "w", encoding="utf-8") as f:
        f.write(txt)

    mpc = MPCController(model_variant=variant, config=cfg, enable_overflow_fix=enable_fix) if "mpc" in strategy else None

    street_flood_vol = 0.0
    det_overflow_vol = 0.0
    flood_minutes = 0.0
    det_vols: List[float] = []
    outfalls: List[float] = []
    max_junc_depth = 0.0
    flooded_nodes = set()

    prev_u = (0.0, 0.0, 1.0)
    switches_total = 0
    switches_u1 = 0
    switches_u2 = 0
    switches_uout = 0
    adj_oscillations = 0
    last_u_hist: List[Tuple[float, float, float]] = []
    dwell_rem = [0, 0, 0]
    threshold_zone_switches = 0

    sensor_buf: deque = deque(maxlen=max(1, sensor_delay_steps + 1))
    frozen_state: Optional[Dict[str, float]] = None
    post_90_max_det_vol = 0.0
    diversion_disabled_seen = False

    trace: List[Dict[str, object]] = []

    with Simulation(run_inp) as sim:
        sim.step_advance(60)
        nodes = Nodes(sim)
        links = Links(sim)
        orif1 = links["ORIF_Divert_1"]
        orif2 = links["ORIF_Divert_2"]
        outlet_link = links["P_Det_Out" if variant == "pumped" else "C_Det_Out"]
        c8 = links["C8"]
        orif1.target_setting, orif2.target_setting = 0.0, 0.0

        for step_idx, _ in enumerate(sim):
            t_min = step_idx + 1
            step_sf = 0.0
            for j in range(1, 9):
                jn = f"J{j}"
                nd = nodes[jn]
                max_junc_depth = max(max_junc_depth, nd.depth)
                fl = nd.flooding
                if fl > 0.0:
                    step_sf += fl
                    flooded_nodes.add(jn)

            det_node = nodes["DET_Basin"]
            det_f = det_node.flooding
            street_flood_vol += step_sf * 60.0
            det_overflow_vol += det_f * 60.0
            if step_sf > 0.0 or det_f > 0.0:
                flood_minutes += 1.0

            det_vol = det_node.volume
            det_vols.append(det_vol)
            outfalls.append(c8.flow)

            raw_st = {
                "J2": nodes["J2"].depth,
                "J3": nodes["J3"].depth,
                "J6": nodes["J6"].depth,
                "J7": nodes["J7"].depth,
                "DET_Basin": det_node.depth,
                "C8_flow": c8.flow,
            }
            sensor_buf.append(raw_st)

            if freeze_at_min is not None and t_min >= freeze_at_min:
                if frozen_state is None:
                    frozen_state = dict(raw_st)
                obs_st = dict(frozen_state)
            elif sensor_delay_steps > 0:
                obs_st = dict(sensor_buf[0])
            else:
                obs_st = raw_st

            if strategy == "passive":
                cur_u = (0.0, 0.0, 1.0 if pump_available or variant == "gravity" else 0.0)
            elif strategy == "rule_based":
                j2_r = obs_st["J2"] / 2.0
                j3_r = obs_st["J3"] / 1.9
                j6_sp = max(0.0, 1.0 - obs_st["J6"] / 2.4)
                det_max = 2.2 if variant == "gravity" else 3.0
                det_sp = max(0.0, 1.0 - obs_st["DET_Basin"] / det_max)
                s1 = min(1.0, (j2_r - 0.50) * 2.2 * j6_sp) if (j2_r > 0.55 and j6_sp > 0.25) else 0.0
                s2 = min(1.0, (j3_r - 0.50) * 2.2 * det_sp) if (j3_r > 0.55 and det_sp > 0.20) else 0.0
                if variant == "pumped":
                    so = 0.0 if (not pump_available or obs_st["C8_flow"] > 2.2 or obs_st["J7"] >= 2.28) else 1.0
                else:
                    so = 0.15 if obs_st["C8_flow"] > 2.2 else 1.0
                cur_u = (s1, s2, so)
            else:
                assert mpc is not None
                cmd = mpc.step(obs_st, pump_available=pump_available)
                cand_u = [cmd["ORIF_Divert_1"], cmd["ORIF_Divert_2"], cmd["outlet"]]

                if min_dwell_steps > 0 and step_idx > 0:
                    det_max = 2.2 if variant == "gravity" else 3.0
                    safety_u1 = (obs_st["J6"] / 2.4) >= 0.95
                    safety_u2 = (obs_st["DET_Basin"] / det_max) >= 0.90
                    safety_out = (variant == "pumped" and not pump_available)
                    safety_flags = [safety_u1, safety_u2, safety_out]
                    for idx_a in range(3):
                        if dwell_rem[idx_a] > 0 and not safety_flags[idx_a]:
                            cand_u[idx_a] = prev_u[idx_a]
                            dwell_rem[idx_a] -= 1
                        elif abs(cand_u[idx_a] - prev_u[idx_a]) > 0.05:
                            dwell_rem[idx_a] = min_dwell_steps - 1
                    mpc.prev_u = tuple(cand_u)
                cur_u = tuple(cand_u)

            det_max = 2.2 if variant == "gravity" else 3.0
            det_ratio = raw_st["DET_Basin"] / det_max
            j6_ratio = raw_st["J6"] / 2.4
            if det_ratio >= 0.90 and cur_u[1] == 0.0:
                diversion_disabled_seen = True
            if diversion_disabled_seen:
                post_90_max_det_vol = max(post_90_max_det_vol, det_vol)

            c1 = abs(cur_u[0] - prev_u[0]) > 0.05
            c2 = abs(cur_u[1] - prev_u[1]) > 0.05
            c3 = abs(cur_u[2] - prev_u[2]) > 0.05
            if c1 or c2 or c3:
                switches_total += 1
                if c1:
                    switches_u1 += 1
                if c2:
                    switches_u2 += 1
                if c3:
                    switches_uout += 1
                if (0.88 <= det_ratio <= 0.92) or (0.93 <= j6_ratio <= 0.97):
                    threshold_zone_switches += 1
                if len(last_u_hist) >= 2:
                    # Adjacent 1-min reversal (A -> B -> A)
                    u_prev2 = last_u_hist[-2]
                    if any(abs(cur_u[k] - u_prev2[k]) < 0.05 and abs(cur_u[k] - prev_u[k]) > 0.05 for k in range(3)):
                        adj_oscillations += 1
                prev_u = cur_u

            last_u_hist.append(cur_u)
            orif1.target_setting, orif2.target_setting, outlet_link.target_setting = cur_u

            if t_min <= 420 and t_min % 5 == 0:
                trace.append({
                    "t_min": t_min, "u1": round(cur_u[0], 2), "u2": round(cur_u[1], 2), "u_out": round(cur_u[2], 2),
                    "det_ratio": round(det_ratio, 4), "j6_ratio": round(j6_ratio, 4),
                    "det_vol_m3": round(det_vol, 2), "c8_cms": round(c8.flow, 4),
                })

    rpt_info = parse_rpt_node_flooding_and_outfall(run_inp.replace(".inp", ".rpt"))
    summary = {
        "scenario_id": scenario_id,
        "variant": variant,
        "strategy": strategy,
        "tag": tag,
        "street_flood_j1_j8_m3": round(street_flood_vol, 2),
        "det_overflow_m3": round(det_overflow_vol, 2),
        "total_flood_m3": round(street_flood_vol + det_overflow_vol, 2),
        "peak_outfall_cms": round(max(outfalls), 4),
        "det_max_vol_m3": round(max(det_vols), 2),
        "det_final_vol_m3": round(det_vols[-1], 2),
        "flood_duration_min": round(flood_minutes, 1),
        "switches_total": switches_total,
        "switches_orif1": switches_u1,
        "switches_orif2": switches_u2,
        "switches_outlet": switches_uout,
        "adj_1min_oscillations": adj_oscillations,
        "threshold_zone_switches": threshold_zone_switches,
        "post_90_max_det_vol_m3": round(post_90_max_det_vol, 2),
        **rpt_info,
    }
    return summary, trace


def write_csv(path: Path, rows: List[Dict[str, object]]) -> None:
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    # 1. Switching analysis (with and without dwell time)
    switching_rows = []
    for scen, var in [("SYNTH_198MM_center_peak", "gravity"), ("SYNTH_198MM_center_peak", "pumped"), ("nominal", "gravity")]:
        r_base, _ = run_swmm_strategy(scen, var, "mpc", "orig_mpc", enable_fix=False)
        switching_rows.append({"config": "original_mpc", "min_dwell_min": 0, **r_base})
        for dwell in (0, 3, 5):
            r_corr, _ = run_swmm_strategy(scen, var, "mpc", f"corr_dwell{dwell}", enable_fix=True, min_dwell_steps=dwell)
            switching_rows.append({"config": f"corrected_dwell_{dwell}m", "min_dwell_min": dwell, **r_corr})
    write_csv(OUT_DIR / "mpc_switching_analysis.csv", switching_rows)
    print("Saved mpc_switching_analysis.csv")

    # 2. Overflow penalty sensitivity
    sens_rows = []
    for scen, var in [
        ("SYNTH_198MM_center_peak", "gravity"),
        ("SYNTH_198MM_center_peak", "pumped"),
        ("SYNTH_198MM_early_peak", "gravity"),
        ("SYNTH_198MM_late_peak", "gravity"),
        ("MUM_2024_07_08_ERA5", "gravity"),
        ("nominal", "gravity"),
    ]:
        for w in (0.0, 3.0, 6.0, 12.0, 24.0, 48.0):
            cfg = MPCConfig(w_det_overflow=w)
            r, _ = run_swmm_strategy(scen, var, "mpc", f"w_{int(w)}", enable_fix=(w > 0.0), cfg=cfg)
            sens_rows.append({"w_det_overflow": w, **r})
    write_csv(OUT_DIR / "mpc_overflow_weight_sensitivity.csv", sens_rows)
    print("Saved mpc_overflow_weight_sensitivity.csv")

    # 3. Threshold & fault robustness
    thresh_rows = []
    cases = [
        ("SYNTH_198MM_center_peak", "gravity", "baseline_nominal_sensors", dict(sensor_delay_steps=0, freeze_at_min=None, pump_available=True)),
        ("SYNTH_198MM_center_peak", "gravity", "delayed_sensors_5min", dict(sensor_delay_steps=5, freeze_at_min=None, pump_available=True)),
        ("SYNTH_198MM_center_peak", "gravity", "frozen_sensors_120m", dict(sensor_delay_steps=0, freeze_at_min=120, pump_available=True)),
        ("SYNTH_198MM_center_peak", "gravity", "pump_unavailable_flag", dict(sensor_delay_steps=0, freeze_at_min=None, pump_available=False)),
        ("SYNTH_198MM_center_peak", "pumped", "baseline_nominal_sensors", dict(sensor_delay_steps=0, freeze_at_min=None, pump_available=True)),
        ("SYNTH_198MM_center_peak", "pumped", "delayed_sensors_5min", dict(sensor_delay_steps=5, freeze_at_min=None, pump_available=True)),
        ("SYNTH_198MM_center_peak", "pumped", "frozen_sensors_120m", dict(sensor_delay_steps=0, freeze_at_min=120, pump_available=True)),
        ("SYNTH_198MM_center_peak", "pumped", "pump_unavailable_flag", dict(sensor_delay_steps=0, freeze_at_min=None, pump_available=False)),
        ("SYNTH_198MM_early_peak", "gravity", "rapid_rise_rainfall", dict(sensor_delay_steps=0, freeze_at_min=None, pump_available=True)),
        ("SYNTH_198MM_center_peak_tide315", "gravity", "high_tide_315m", dict(sensor_delay_steps=0, freeze_at_min=None, pump_available=True)),
    ]
    for scen, var, cond, kw in cases:
        r, _ = run_swmm_strategy(scen, var, "mpc", cond, enable_fix=True, **kw)
        thresh_rows.append({"condition": cond, **r})
    write_csv(OUT_DIR / "mpc_threshold_robustness.csv", thresh_rows)
    print("Saved mpc_threshold_robustness.csv")

    # 4. Final comparison (Passive, Rule-Based, Original MPC, Corrected MPC) across all 11 (scenario, variant) pairs
    pairs = [
        ("nominal", "gravity"),
        ("nominal", "pumped"),
        ("MUM_2024_07_08_ERA5", "gravity"),
        ("MUM_2024_07_08_ERA5", "pumped"),
        ("SYNTH_198MM_early_peak", "gravity"),
        ("SYNTH_198MM_early_peak", "pumped"),
        ("SYNTH_198MM_center_peak", "gravity"),
        ("SYNTH_198MM_center_peak", "pumped"),
        ("SYNTH_198MM_late_peak", "gravity"),
        ("SYNTH_198MM_late_peak", "pumped"),
        ("SYNTH_198MM_center_peak_tide315", "gravity"),
    ]
    comp_rows = []
    for scen, var in pairs:
        for strat, label, fix in [
            ("passive", "Passive", False),
            ("rule_based", "Rule-Based", False),
            ("mpc", "Original_MPC", False),
            ("mpc", "Corrected_MPC", True),
        ]:
            r, _ = run_swmm_strategy(scen, var, strat, label.lower(), enable_fix=fix)
            comp_rows.append({"controller": label, **r})
    write_csv(OUT_DIR / "mpc_final_comparison.csv", comp_rows)
    print("Saved mpc_final_comparison.csv")


if __name__ == "__main__":
    main()
