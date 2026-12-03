import csv
import json
import os
import time
from pyswmm import Simulation, Nodes, Links
from scripts.mpc_controller import MPCController
from scripts.run_all_scenarios import prepare_extended_inp, parse_rpt_continuity, NODE_IDS


def run_mpc_swmm(model_variant, src_inp):
    out_dir = os.path.join("outputs", "mpc", model_variant)
    os.makedirs(out_dir, exist_ok=True)
    run_inp = os.path.join(out_dir, f"{model_variant}_mpc.inp")
    prepare_extended_inp(src_inp, run_inp, end_time="12:00:00")

    mpc = MPCController(model_variant=model_variant)
    node_flood_vol = {n: 0.0 for n in NODE_IDS}
    node_max_depth = {n: 0.0 for n in NODE_IDS}
    node_flood_min = {n: 0.0 for n in NODE_IDS}
    det_vol_series = []
    outfall_series = []
    reverse_flow_vol = 0.0
    total_outfall_vol = 0.0
    switches = 0
    prev_u = (0.0, 0.0, 1.0)
    ctrl_time_ms = 0.0
    c8_violations = 0

    with Simulation(run_inp) as sim:
        sim.step_advance(60)
        nodes = Nodes(sim)
        links = Links(sim)
        orif1 = links["ORIF_Divert_1"]
        orif2 = links["ORIF_Divert_2"]
        outlet_type = "pump" if model_variant == "pumped" else "conduit"
        outlet_link = links["P_Det_Out"] if outlet_type == "pump" else links["C_Det_Out"]
        c8 = links["C8"]

        orif1.target_setting = 0.0
        orif2.target_setting = 0.0

        for t_min, _ in enumerate(sim):
            for nid in NODE_IDS:
                nd = nodes[nid]
                node_max_depth[nid] = max(node_max_depth[nid], nd.depth)
                if nd.flooding > 0:
                    node_flood_vol[nid] += nd.flooding * 60.0
                    node_flood_min[nid] += 1.0

            det_vol_series.append(round(nodes["DET_Basin"].volume, 2))
            q_c8 = c8.flow
            outfall_series.append(round(q_c8, 4))
            total_outfall_vol += max(0.0, q_c8) * 60.0
            if q_c8 > 2.2937:
                c8_violations += 1
            q_out = outlet_link.flow
            if q_out < 0:
                reverse_flow_vol += abs(q_out) * 60.0

            t0 = time.perf_counter()
            state = {
                "J2": nodes["J2"].depth,
                "J3": nodes["J3"].depth,
                "J6": nodes["J6"].depth,
                "J7": nodes["J7"].depth,
                "DET_Basin": nodes["DET_Basin"].depth,
                "C8_flow": q_c8,
            }
            inflow_est = {
                "J2": max(0.0, nodes["J2"].lateral_inflow + links["C1"].flow),
                "J3": max(0.0, nodes["J3"].lateral_inflow + links["C2"].flow + links["C4"].flow),
                "J6": max(0.0, nodes["J6"].lateral_inflow),
            }
            cmd = mpc.step(state, inflow_est=inflow_est)
            ctrl_time_ms += (time.perf_counter() - t0) * 1000.0

            cur_u = (cmd["ORIF_Divert_1"], cmd["ORIF_Divert_2"], cmd["outlet"])
            if any(abs(a - b) > 0.05 for a, b in zip(cur_u, prev_u)):
                switches += 1
                prev_u = cur_u

            orif1.target_setting = cur_u[0]
            orif2.target_setting = cur_u[1]
            outlet_link.target_setting = cur_u[2]

    rpt = parse_rpt_continuity(os.path.join(out_dir, f"{model_variant}_mpc.rpt"))
    return {
        "scenario": f"{model_variant}_mpc",
        "model_variant": model_variant,
        "controller": "MPC-SWMM",
        "total_flood_vol_12h_m3": round(sum(node_flood_vol.values()), 2),
        "max_flood_depth_m": round(max(node_max_depth.values()), 3),
        "max_flood_duration_min": round(max(node_flood_min.values()), 1),
        "det_max_vol_m3": round(max(det_vol_series), 2),
        "det_final_vol_12h_m3": round(det_vol_series[-1], 2),
        "reverse_flow_vol_m3": round(reverse_flow_vol, 2),
        "peak_outfall_cms": round(max(outfall_series), 4),
        "total_outfall_vol_12h_m3": round(total_outfall_vol, 2),
        "actuator_switches": switches,
        "c8_cap_violations": c8_violations,
        "ctrl_compute_ms_total": round(ctrl_time_ms, 2),
        "runoff_continuity_err_pct": rpt["runoff_continuity_err_pct"],
        "routing_continuity_err_pct": rpt["routing_continuity_err_pct"],
    }


def main():
    with open("outputs/comparison_metrics_v2.json") as f:
        v2 = {r["scenario"]: r for r in json.load(f)}

    rows = []
    for variant, src in [("gravity", "models/sion_chunabhatti_gravity.inp"), ("pumped", "models/sion_chunabhatti_pumped.inp")]:
        mpc_res = run_mpc_swmm(variant, src)
        rows.append(mpc_res)
        rule_res = v2[f"{variant}_controlled"]
        pass_res = v2[f"{variant}_passive"]
        print(f"\n=== {variant.upper()} COMPARISON (12h Live SWMM) ===")
        print(f"  Passive:    flood={pass_res['total_flood_vol_12h_m3']} m3, peak={pass_res['peak_outfall_cms']} cms, det_final={pass_res['det_final_vol_12h_m3']} m3")
        print(f"  Rule-Based: flood={rule_res['total_flood_vol_12h_m3']} m3, peak={rule_res['peak_outfall_cms']} cms, det_final={rule_res['det_final_vol_12h_m3']} m3")
        print(f"  MPC-SWMM:   flood={mpc_res['total_flood_vol_12h_m3']} m3, peak={mpc_res['peak_outfall_cms']} cms, det_final={mpc_res['det_final_vol_12h_m3']} m3, switches={mpc_res['actuator_switches']}, err={mpc_res['routing_continuity_err_pct']}%")

    with open("outputs/mpc_comparison_metrics.json", "w") as f:
        json.dump(rows, f, indent=2)
    with open("outputs/mpc_comparison_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
