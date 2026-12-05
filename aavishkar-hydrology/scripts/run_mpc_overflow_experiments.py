import csv
import json
import os
import matplotlib.pyplot as plt
import numpy as np
from pyswmm import Simulation, Nodes, Links
from scripts.mpc_controller import MPCController
from scripts.run_all_scenarios import prepare_extended_inp, parse_rpt_continuity

STREET_NODES = ("J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8")
MAX_DEPTHS = {"J1": 2.2, "J2": 2.0, "J3": 1.9, "J4": 2.1, "J5": 2.2, "J6": 2.4, "J7": 2.4, "J8": 2.5}


def run_mpc_case(scenario_id, variant, inp_src, enable_fix, record_timeline=False):
    out_dir = os.path.join("outputs", "mpc_fix", scenario_id)
    os.makedirs(out_dir, exist_ok=True)
    tag = "corrected" if enable_fix else "baseline"
    run_inp = os.path.join(out_dir, f"{scenario_id}_{variant}_mpc_{tag}.inp")
    if not os.path.exists(run_inp):
        if scenario_id == "nominal":
            prepare_extended_inp(inp_src, run_inp, end_time="12:00:00")
        else:
            import shutil
            shutil.copy2(inp_src, run_inp)

    mpc = MPCController(model_variant=variant, enable_overflow_fix=enable_fix)
    street_flood_vol = 0.0
    det_overflow_vol = 0.0
    flood_minutes = 0.0
    flooded_nodes = set()
    node_max_d = {n: 0.0 for n in STREET_NODES}
    det_vols = []
    outfalls = []
    switches = 0
    prev_u = (0.0, 0.0, 1.0)
    timeline = []

    with Simulation(run_inp) as sim:
        sim.step_advance(60)
        nodes = Nodes(sim)
        links = Links(sim)
        orif1, orif2 = links["ORIF_Divert_1"], links["ORIF_Divert_2"]
        outlet_link = links["P_Det_Out"] if variant == "pumped" else links["C_Det_Out"]
        c8 = links["C8"]
        orif1.target_setting, orif2.target_setting = 0.0, 0.0

        for t_min, _ in enumerate(sim):
            step_sf = 0.0
            for n in STREET_NODES:
                nd = nodes[n]
                node_max_d[n] = max(node_max_d[n], nd.depth)
                if nd.flooding > 0:
                    step_sf += nd.flooding
                    street_flood_vol += nd.flooding * 60.0
                    flooded_nodes.add(n)
            det_f = max(0.0, nodes["DET_Basin"].flooding)
            det_overflow_vol += det_f * 60.0
            if step_sf + det_f > 0:
                flood_minutes += 1.0

            det_vols.append(round(nodes["DET_Basin"].volume, 2))
            outfalls.append(round(c8.flow, 4))

            st = {
                "J2": nodes["J2"].depth, "J3": nodes["J3"].depth,
                "J6": nodes["J6"].depth, "J7": nodes["J7"].depth,
                "DET_Basin": nodes["DET_Basin"].depth, "C8_flow": c8.flow,
            }
            cmd = mpc.step(st)
            cur_u = (cmd["ORIF_Divert_1"], cmd["ORIF_Divert_2"], cmd["outlet"])
            if any(abs(a - b) > 0.05 for a, b in zip(cur_u, prev_u)):
                switches += 1
                prev_u = cur_u
            orif1.target_setting, orif2.target_setting, outlet_link.target_setting = cur_u

            if record_timeline and t_min % 15 == 0 and t_min <= 420:
                timeline.append({
                    "scenario_id": scenario_id, "variant": variant, "mpc_version": tag, "t_min": t_min,
                    "orif1": round(cur_u[0], 2), "orif2": round(cur_u[1], 2), "outlet": round(cur_u[2], 2),
                    "det_vol_m3": det_vols[-1], "det_overflow_cms": round(det_f, 4),
                    "street_flood_cms": round(step_sf, 4), "c8_flow_cms": outfalls[-1],
                })

    rpt = parse_rpt_continuity(run_inp.replace(".inp", ".rpt"))
    total_flood = round(street_flood_vol + det_overflow_vol, 2)
    return {
        "scenario_id": scenario_id,
        "variant": variant,
        "mpc_version": tag,
        "street_flood_j1_j8_m3": round(street_flood_vol, 2),
        "det_overflow_m3": round(det_overflow_vol, 2),
        "total_flood_m3": total_flood,
        "peak_outfall_cms": round(max(outfalls), 4),
        "flood_duration_min": round(flood_minutes, 1),
        "flooded_node_count": len(flooded_nodes) + (1 if det_overflow_vol > 0.1 else 0),
        "max_junction_depth_m": round(max(node_max_d.values()), 3),
        "det_max_vol_m3": round(max(det_vols), 2),
        "det_final_vol_m3": round(det_vols[-1], 2),
        "switches": switches,
        "routing_continuity_err_pct": rpt["routing_continuity_err_pct"],
    }, timeline


def main():
    scenarios = [
        ("nominal", "gravity", "models/sion_chunabhatti_gravity.inp"),
        ("nominal", "pumped", "models/sion_chunabhatti_pumped.inp"),
        ("MUM_2024_07_08_ERA5", "gravity", "outputs/historical_v2/MUM_2024_07_08_ERA5/MUM_2024_07_08_ERA5_gravity_passive.inp"),
        ("MUM_2024_07_08_ERA5", "pumped", "outputs/historical_v2/MUM_2024_07_08_ERA5/MUM_2024_07_08_ERA5_pumped_passive.inp"),
        ("SYNTH_198MM_early_peak", "gravity", "outputs/historical_v2/SYNTH_198MM_early_peak/SYNTH_198MM_early_peak_gravity_passive.inp"),
        ("SYNTH_198MM_early_peak", "pumped", "outputs/historical_v2/SYNTH_198MM_early_peak/SYNTH_198MM_early_peak_pumped_passive.inp"),
        ("SYNTH_198MM_center_peak", "gravity", "outputs/historical_v2/SYNTH_198MM_center_peak/SYNTH_198MM_center_peak_gravity_passive.inp"),
        ("SYNTH_198MM_center_peak", "pumped", "outputs/historical_v2/SYNTH_198MM_center_peak/SYNTH_198MM_center_peak_pumped_passive.inp"),
        ("SYNTH_198MM_late_peak", "gravity", "outputs/historical_v2/SYNTH_198MM_late_peak/SYNTH_198MM_late_peak_gravity_passive.inp"),
        ("SYNTH_198MM_late_peak", "pumped", "outputs/historical_v2/SYNTH_198MM_late_peak/SYNTH_198MM_late_peak_pumped_passive.inp"),
        ("SYNTH_198MM_center_peak_tide315", "gravity", "outputs/historical_v2/SYNTH_198MM_center_peak_tide315/SYNTH_198MM_center_peak_tide315_gravity_passive.inp"),
    ]

    rows = []
    timelines = []
    for sid, var, inp_p in scenarios:
        rec_tl = (sid == "SYNTH_198MM_center_peak" and var == "gravity")
        r_base, tl_b = run_mpc_case(sid, var, inp_p, enable_fix=False, record_timeline=rec_tl)
        r_corr, tl_c = run_mpc_case(sid, var, inp_p, enable_fix=True, record_timeline=rec_tl)
        rows.extend([r_base, r_corr])
        timelines.extend(tl_b + tl_c)
        print(
            f"[{sid} | {var}] BASE_MPC: street={r_base['street_flood_j1_j8_m3']}, det_ovf={r_base['det_overflow_m3']}, tot={r_base['total_flood_m3']} | "
            f"CORR_MPC: street={r_corr['street_flood_j1_j8_m3']}, det_ovf={r_corr['det_overflow_m3']}, tot={r_corr['total_flood_m3']}"
        )

    with open("outputs/mpc_overflow_before_after.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with open("outputs/mpc_overflow_controller_timeline.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(timelines[0].keys()))
        w.writeheader()
        w.writerows(timelines)

    # Plot Before vs After on extreme scenarios
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), dpi=200)
    extreme_labels = ["early\n(grav)", "center\n(grav)", "late\n(grav)", "tide315\n(grav)", "center\n(pump)"]
    keys = [
        ("SYNTH_198MM_early_peak", "gravity"),
        ("SYNTH_198MM_center_peak", "gravity"),
        ("SYNTH_198MM_late_peak", "gravity"),
        ("SYNTH_198MM_center_peak_tide315", "gravity"),
        ("SYNTH_198MM_center_peak", "pumped"),
    ]
    by_k = {(r["scenario_id"], r["variant"], r["mpc_version"]): r for r in rows}
    x = np.arange(len(keys))
    ovf_b = [by_k[(s, v, "baseline")]["det_overflow_m3"] for s, v in keys]
    ovf_c = [by_k[(s, v, "corrected")]["det_overflow_m3"] for s, v in keys]
    tot_b = [by_k[(s, v, "baseline")]["total_flood_m3"] for s, v in keys]
    tot_c = [by_k[(s, v, "corrected")]["total_flood_m3"] for s, v in keys]

    axes[0].bar(x - 0.18, ovf_b, 0.35, label="Baseline MPC", color="#dc2626")
    axes[0].bar(x + 0.18, ovf_c, 0.35, label="Corrected MPC", color="#059669")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(extreme_labels)
    axes[0].set_ylabel("DET_Basin Overflow Volume (m³)")
    axes[0].set_title("A. DET_Basin Overflow Eliminated by Objective Fix", fontweight="bold")
    axes[0].legend()
    axes[0].grid(axis="y", alpha=0.25)

    axes[1].bar(x - 0.18, tot_b, 0.35, label="Baseline MPC", color="#dc2626")
    axes[1].bar(x + 0.18, tot_c, 0.35, label="Corrected MPC", color="#059669")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(extreme_labels)
    axes[1].set_ylabel("Total Flood Volume (J1–J8 + DET_Basin, m³)")
    axes[1].set_title("B. Total Flood Volume (Before vs After Fix)", fontweight="bold")
    axes[1].legend()
    axes[1].grid(axis="y", alpha=0.25)

    plt.tight_layout()
    plt.savefig("outputs/mpc_overflow_before_after.png", dpi=200)
    print("Saved outputs/mpc_overflow_before_after.png")


if __name__ == "__main__":
    main()
