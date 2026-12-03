import csv
import json
import os
import re
import numpy as np
from pyswmm import Simulation, Nodes, Links
from swmm_api import read_inp_file

NODE_IDS = [
    "J1", "J2", "J3", "J4", "J5",
    "J6", "J7", "J8", "DET_Basin", "OUT_MahimCreek"
]

CONFIGS = [
    ("original_passive", "models/sion_chunabhatti_original.inp", "outputs/original", False, "conduit"),
    ("original_controlled", "models/sion_chunabhatti_original.inp", "outputs/original", True, "conduit"),
    ("gravity_controlled", "models/sion_chunabhatti_gravity.inp", "outputs/gravity", True, "conduit"),
    ("pumped_controlled", "models/sion_chunabhatti_pumped.inp", "outputs/pumped", True, "pump"),
]


def prepare_extended_inp(src_inp, dst_inp, end_time="12:00:00"):
    """Create a 12-hour extended simulation copy (4h storm + 8h recession) without altering src_inp."""
    inp = read_inp_file(src_inp)
    inp.OPTIONS["END_TIME"] = end_time
    # Extend TS_Cloudburst to 12:00 with 0.0 mm/h after 04:00 so SWMM does not extrapolate
    ts = inp.TIMESERIES["TS_Cloudburst"]
    pts = list(ts.data)
    if pts[-1][0] != "12:00":
        pts.append(("12:00", 0.0))
    ts.data = pts
    inp.write_file(dst_inp)


def parse_rpt_continuity(rpt_path):
    runoff_err, routing_err = None, None
    det_max_vol_m3, det_max_outflow_cms = 0.0, 0.0
    in_storage = False
    with open(rpt_path, "r") as f:
        for line in f:
            if "Continuity Error (%)" in line:
                val = float(line.split()[-1])
                if runoff_err is None:
                    runoff_err = val
                else:
                    routing_err = val
            if "Storage Volume Summary" in line:
                in_storage = True
                continue
            if in_storage and line.strip().startswith("DET_Basin"):
                parts = line.split()
                # DET_Basin AvgVol AvgPcnt Evap Exfil MaxVol(1000m3) MaxPcnt Time MaxOutflow
                det_max_vol_m3 = float(parts[5]) * 1000.0
                det_max_outflow_cms = float(parts[-1])
                in_storage = False
    return {
        "runoff_continuity_err_pct": runoff_err,
        "routing_continuity_err_pct": routing_err,
        "rpt_det_max_vol_m3": round(det_max_vol_m3, 2),
        "rpt_det_max_outflow_cms": round(det_max_outflow_cms, 4),
    }


def run_single(name, src_inp, out_dir, controlled, outlet_type):
    os.makedirs(out_dir, exist_ok=True)
    run_inp = os.path.join(out_dir, f"{name}.inp")
    prepare_extended_inp(src_inp, run_inp, end_time="12:00:00")

    node_flood_vol = {n: 0.0 for n in NODE_IDS}
    node_flood_vol_4h = {n: 0.0 for n in NODE_IDS}
    node_max_depth = {n: 0.0 for n in NODE_IDS}
    node_max_hgl = {n: 0.0 for n in NODE_IDS}
    node_flood_min = {n: 0.0 for n in NODE_IDS}

    flood_rate_series = []
    det_vol_series = []
    outfall_series = []
    det_outlet_flow_series = []
    times_min = []

    flood_onset_min = None
    flood_recession_min = None
    prev_orif1, prev_orif2, prev_pump_on = 0.0, 0.0, False
    actuator_switches = 0
    pump_on_minutes = 0
    pump_switches = 0
    reverse_flow_vol_m3 = 0.0
    det_inflow_vol_m3 = 0.0
    det_outflow_vol_m3 = 0.0
    total_outfall_vol_m3 = 0.0
    peak_conduit_flow = 0.0
    c8_violations = 0

    with Simulation(run_inp) as sim:
        sim.step_advance(60)
        nodes = Nodes(sim)
        links = Links(sim)

        orif1 = links["ORIF_Divert_1"]
        orif2 = links["ORIF_Divert_2"]
        outlet_link = links["P_Det_Out"] if outlet_type == "pump" else links["C_Det_Out"]
        c8 = links["C8"]

        orif1.target_setting = 0.0
        orif2.target_setting = 0.0

        step_idx = 0
        for _ in sim:
            t_min = step_idx
            times_min.append(t_min)
            step_idx += 1

            step_flood_cms = 0.0
            for nid in NODE_IDS:
                nd = nodes[nid]
                node_max_depth[nid] = max(node_max_depth[nid], nd.depth)
                node_max_hgl[nid] = max(node_max_hgl[nid], nd.head)
                if nd.flooding > 0:
                    step_flood_cms += nd.flooding
                    vol_step = nd.flooding * 60.0
                    node_flood_vol[nid] += vol_step
                    if t_min <= 240:
                        node_flood_vol_4h[nid] += vol_step
                    node_flood_min[nid] += 1.0

            if step_flood_cms > 0:
                if flood_onset_min is None:
                    flood_onset_min = t_min
                flood_recession_min = t_min

            flood_rate_series.append(round(step_flood_cms, 5))
            det_vol_series.append(round(nodes["DET_Basin"].volume, 2))
            q_c8 = c8.flow
            outfall_series.append(round(q_c8, 4))
            total_outfall_vol_m3 += max(0.0, q_c8) * 60.0
            if q_c8 > 2.294:
                c8_violations += 1

            q_out = outlet_link.flow
            det_outlet_flow_series.append(round(q_out, 5))
            if q_out < 0:
                reverse_flow_vol_m3 += abs(q_out) * 60.0
            else:
                det_outflow_vol_m3 += q_out * 60.0

            det_inflow_vol_m3 += max(0.0, orif2.flow) * 60.0

            for lid in ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"]:
                peak_conduit_flow = max(peak_conduit_flow, abs(links[lid].flow))

            if outlet_type == "pump":
                is_on = q_out > 0.005
                if is_on:
                    pump_on_minutes += 1
                if is_on != prev_pump_on:
                    pump_switches += 1
                    prev_pump_on = is_on

            if controlled:
                j2_ratio = nodes["J2"].depth / 2.0
                j3_ratio = nodes["J3"].depth / 1.9
                j6_spare = max(0.0, 1.0 - (nodes["J6"].depth / 2.4))
                det_max_d = 2.2 if "gravity" in name else 3.0
                det_spare = max(0.0, 1.0 - (nodes["DET_Basin"].depth / det_max_d))

                s1 = min(1.0, (j2_ratio - 0.50) * 2.2 * j6_spare) if (j2_ratio > 0.55 and j6_spare > 0.25) else 0.0
                s2 = min(1.0, (j3_ratio - 0.50) * 2.2 * det_spare) if (j3_ratio > 0.55 and det_spare > 0.20) else 0.0

                if abs(s1 - prev_orif1) > 0.05:
                    actuator_switches += 1
                if abs(s2 - prev_orif2) > 0.05:
                    actuator_switches += 1
                prev_orif1, prev_orif2 = s1, s2

                orif1.target_setting = s1
                orif2.target_setting = s2

                if outlet_type == "pump":
                    outlet_link.target_setting = 0.0 if q_c8 > 2.2 else 1.0
                else:
                    outlet_link.target_setting = 0.15 if q_c8 > 2.2 else 1.0

    rpt_path = os.path.join(out_dir, f"{name}.rpt")
    rpt_stats = parse_rpt_continuity(rpt_path)
    flooded_nodes = [n for n, v in node_flood_vol.items() if v > 0.1]

    metrics = {
        "scenario": name,
        "total_flood_vol_12h_m3": round(sum(node_flood_vol.values()), 2),
        "total_flood_vol_4h_m3": round(sum(node_flood_vol_4h.values()), 2),
        "max_flood_depth_m": round(max(node_max_depth.values()), 3),
        "max_flood_duration_min": round(max(node_flood_min.values()), 1),
        "flooded_node_count": len(flooded_nodes),
        "flood_onset_min": flood_onset_min,
        "flood_recession_min": flood_recession_min,
        "det_max_vol_m3": round(max(det_vol_series), 2),
        "det_final_vol_12h_m3": round(det_vol_series[-1], 2),
        "det_vol_at_4h_m3": round(det_vol_series[min(240, len(det_vol_series) - 1)], 2),
        "det_inflow_vol_m3": round(det_inflow_vol_m3, 2),
        "det_outflow_vol_m3": round(det_outflow_vol_m3, 2),
        "reverse_flow_vol_m3": round(reverse_flow_vol_m3, 2),
        "peak_outfall_cms": round(max(outfall_series), 4),
        "total_outfall_vol_12h_m3": round(total_outfall_vol_m3, 2),
        "peak_conduit_flow_cms": round(peak_conduit_flow, 3),
        "actuator_switches": actuator_switches,
        "pump_on_minutes": pump_on_minutes,
        "pump_switches": pump_switches,
        "c8_cap_violations": c8_violations,
        "node_flood_vols_m3": {k: round(v, 2) for k, v in node_flood_vol.items() if v > 0},
        **rpt_stats,
    }
    series = {
        "times_min": times_min,
        "flood_rate_cms": flood_rate_series,
        "det_vol_m3": det_vol_series,
        "outfall_cms": outfall_series,
        "det_outlet_cms": det_outlet_flow_series,
    }
    return metrics, series


def main():
    all_metrics = []
    all_series = {}
    for name, src, out_dir, ctrl, otype in CONFIGS:
        m, s = run_single(name, src, out_dir, ctrl, otype)
        all_metrics.append(m)
        all_series[name] = s
        print(f"[{name}] flood_12h={m['total_flood_vol_12h_m3']} m3, peak_outfall={m['peak_outfall_cms']} cms, "
              f"det_final={m['det_final_vol_12h_m3']} m3, rev_flow={m['reverse_flow_vol_m3']} m3, "
              f"err={m['routing_continuity_err_pct']}%")

    with open("outputs/comparison_metrics.json", "w") as f:
        json.dump(all_metrics, f, indent=2)
    with open("outputs/comparison_series.json", "w") as f:
        json.dump(all_series, f)

    csv_keys = [k for k in all_metrics[0].keys() if k != "node_flood_vols_m3"]
    with open("outputs/comparison_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_keys)
        w.writeheader()
        for row in all_metrics:
            w.writerow({k: row[k] for k in csv_keys})
    print("Saved outputs/comparison_metrics.json, outputs/comparison_metrics.csv, outputs/comparison_series.json")


if __name__ == "__main__":
    main()
