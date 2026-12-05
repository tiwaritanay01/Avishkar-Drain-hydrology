import csv
import hashlib
import json
import os
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import numpy as np
from pyswmm import Simulation, Nodes, Links
from swmm_api import read_inp_file
from swmm_api.input_file.sections import TimeseriesData
from scripts.historical_data_ingestion import generate_synthetic_disaggregation_15min
from scripts.mpc_controller import MPCController
from scripts.run_all_scenarios import NODE_IDS, parse_rpt_continuity

SEVEN_CONFIGS = [
    ("original_passive", "models/sion_chunabhatti_original.inp", "Passive", "conduit"),
    ("gravity_passive", "models/sion_chunabhatti_gravity.inp", "Passive", "conduit"),
    ("gravity_rule_based", "models/sion_chunabhatti_gravity.inp", "Rule-Based", "conduit"),
    ("gravity_mpc_swmm", "models/sion_chunabhatti_gravity.inp", "MPC-SWMM", "conduit"),
    ("pumped_passive", "models/sion_chunabhatti_pumped.inp", "Passive", "pump"),
    ("pumped_rule_based", "models/sion_chunabhatti_pumped.inp", "Rule-Based", "pump"),
    ("pumped_mpc_swmm", "models/sion_chunabhatti_pumped.inp", "MPC-SWMM", "pump"),
]


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def build_forcing_inp(src_inp, dst_inp, ts_name, records, interval_str, outfall_stage_m=2.55):
    inp = read_inp_file(src_inp)
    t0 = datetime.fromisoformat(records[0]["timestamp_ist"])
    t_end = datetime.fromisoformat(records[-1]["timestamp_ist"])
    total_hours = int((t_end - t0).total_seconds() // 3600) + 6  # +6h recession
    end_full = t0 + timedelta(hours=total_hours)

    inp.OPTIONS["START_DATE"] = t0.strftime("%m/%d/%Y")
    inp.OPTIONS["START_TIME"] = t0.strftime("%H:%M:%S")
    inp.OPTIONS["REPORT_START_DATE"] = t0.strftime("%m/%d/%Y")
    inp.OPTIONS["REPORT_START_TIME"] = t0.strftime("%H:%M:%S")
    inp.OPTIONS["END_DATE"] = end_full.strftime("%m/%d/%Y")
    inp.OPTIONS["END_TIME"] = end_full.strftime("%H:%M:%S")

    inp.RAINGAGES["RG_Mumbai"].interval = interval_str
    inp.RAINGAGES["RG_Mumbai"].timeseries = ts_name
    inp.OUTFALLS["OUT_MahimCreek"].data = str(outfall_stage_m)

    ts_pts = []
    for r in records:
        dt = datetime.fromisoformat(r["timestamp_ist"])
        em = int((dt - t0).total_seconds() // 60)
        ts_pts.append((f"{em // 60}:{em % 60:02d}", r["intensity_mm_hr"] or 0.0))
    ts_pts.append((f"{total_hours}:00", 0.0))
    inp.TIMESERIES[ts_name] = TimeseriesData(name=ts_name, data=ts_pts)
    inp.write_file(dst_inp)


def run_config(track_id, classification, cfg_name, src_inp, strategy, outlet_type, records, interval_str, outfall_stage_m=2.55):
    out_dir = os.path.join("outputs", "historical_v2", track_id)
    os.makedirs(out_dir, exist_ok=True)
    run_inp = os.path.join(out_dir, f"{track_id}_{cfg_name}.inp")
    build_forcing_inp(src_inp, run_inp, f"TS_{track_id}", records, interval_str, outfall_stage_m)

    model_variant = "pumped" if "pumped" in cfg_name else ("gravity" if "gravity" in cfg_name else "original")
    mpc = MPCController(model_variant=model_variant) if strategy == "MPC-SWMM" else None

    node_flood_vol = {n: 0.0 for n in NODE_IDS}
    node_max_depth = {n: 0.0 for n in NODE_IDS}
    max_depths_allowed = {"J1": 2.2, "J2": 2.0, "J3": 1.9, "J4": 2.1, "J5": 2.2, "J6": 2.4, "J7": 2.4, "J8": 2.5}
    max_flood_rate = 0.0
    total_flood_min = 0.0
    outfall_series = []
    det_vol_series = []
    flood_series = []
    reverse_flow_vol = 0.0
    switches = 0
    prev_u = (0.0, 0.0, 1.0)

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

        for _ in sim:
            step_f = 0.0
            for nid in NODE_IDS:
                nd = nodes[nid]
                node_max_depth[nid] = max(node_max_depth[nid], nd.depth)
                if nd.flooding > 0:
                    step_f += nd.flooding
                    node_flood_vol[nid] += nd.flooding * 60.0
            if step_f > 0:
                total_flood_min += 1.0
                max_flood_rate = max(max_flood_rate, step_f)

            flood_series.append(round(step_f, 4))
            outfall_series.append(round(c8.flow, 4))
            det_vol_series.append(round(nodes["DET_Basin"].volume, 2))
            if outlet_link.flow < 0:
                reverse_flow_vol += abs(outlet_link.flow) * 60.0

            if strategy == "Rule-Based":
                j2_r = nodes["J2"].depth / 2.0
                j3_r = nodes["J3"].depth / 1.9
                j6_sp = max(0.0, 1.0 - nodes["J6"].depth / 2.4)
                det_max_d = 2.2 if model_variant == "gravity" else 3.0
                det_sp = max(0.0, 1.0 - nodes["DET_Basin"].depth / det_max_d)
                s1 = min(1.0, (j2_r - 0.50) * 2.2 * j6_sp) if (j2_r > 0.55 and j6_sp > 0.25) else 0.0
                s2 = min(1.0, (j3_r - 0.50) * 2.2 * det_sp) if (j3_r > 0.55 and det_sp > 0.20) else 0.0
                so = (0.0 if (c8.flow > 2.2 or nodes["J7"].depth >= 2.28) else 1.0) if outlet_type == "pump" else (0.15 if c8.flow > 2.2 else 1.0)
                if any(abs(a - b) > 0.05 for a, b in zip((s1, s2, so), prev_u)):
                    switches += 1
                    prev_u = (s1, s2, so)
                orif1.target_setting, orif2.target_setting, outlet_link.target_setting = s1, s2, so

            elif strategy == "MPC-SWMM":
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

    rpt_path = os.path.join(out_dir, f"{track_id}_{cfg_name}.rpt")
    rpt = parse_rpt_continuity(rpt_path)
    max_surcharge = max(node_max_depth[j] / max_depths_allowed[j] for j in max_depths_allowed)
    peak_q = max(outfall_series)
    peak_t = outfall_series.index(peak_q)
    flooded_juncs = sum(1 for j in max_depths_allowed if node_flood_vol[j] > 0.1)

    return {
        "track_id": track_id,
        "classification": classification,
        "configuration": cfg_name,
        "model_variant": model_variant,
        "strategy": strategy,
        "outfall_stage_m": outfall_stage_m,
        "input_sha256": sha256(run_inp),
        "rpt_path": rpt_path,
        "total_flood_vol_m3": round(sum(node_flood_vol.values()), 2),
        "max_flood_rate_cms": round(max_flood_rate, 4),
        "flooded_junction_count": flooded_juncs,
        "max_junction_depth_m": round(max(node_max_depth[j] for j in max_depths_allowed), 3),
        "max_surcharge_ratio": round(max_surcharge, 3),
        "total_flood_duration_min": round(total_flood_min, 1),
        "peak_outfall_cms": round(peak_q, 4),
        "peak_outfall_time_min": peak_t,
        "det_max_vol_m3": round(max(det_vol_series), 2),
        "det_final_vol_m3": round(det_vol_series[-1], 2),
        "reverse_flow_vol_m3": round(reverse_flow_vol, 2),
        "actuator_switches": switches,
        "runoff_continuity_err_pct": rpt["runoff_continuity_err_pct"],
        "routing_continuity_err_pct": rpt["routing_continuity_err_pct"],
    }, {"flood": flood_series, "det_vol": det_vol_series, "outfall": outfall_series}


def main():
    all_rows = []
    series_store = {}

    # Track A: 8 July 2024 ERA5-Land 1h Gridded Reanalysis (OBSERVED_SECONDARY)
    with open("data/historical/processed/MUM_2024_07_08.json") as f:
        era5_recs = json.load(f)
    for cfg_name, src_inp, strat, otype in SEVEN_CONFIGS:
        row, ser = run_config("MUM_2024_07_08_ERA5", "OBSERVED_SECONDARY", cfg_name, src_inp, strat, otype, era5_recs, "1:00", 2.55)
        all_rows.append(row)
        series_store[f"ERA5_{cfg_name}"] = ser

    # Track B: Sensitivity — 198.25 mm 6h BMC mean (Pratikshanagar 220.2 + Rawali Camp 176.3) / 2
    for shape in ("center_peak", "early_peak", "late_peak"):
        s_recs, _ = generate_synthetic_disaggregation_15min(198.25, duration_hr=6, shape=shape)
        for cfg_name, src_inp, strat, otype in SEVEN_CONFIGS:
            row, ser = run_config(f"SYNTH_198MM_{shape}", "SYNTHETIC_DISAGGREGATION", cfg_name, src_inp, strat, otype, s_recs, "0:15", 2.55)
            all_rows.append(row)
            if shape == "center_peak":
                series_store[f"SYNTH_CENTER_{cfg_name}"] = ser

    # High-tide sensitivity (3.15 m) on center_peak
    s_recs_c, _ = generate_synthetic_disaggregation_15min(198.25, duration_hr=6, shape="center_peak")
    for cfg_name, src_inp, strat, otype in [("gravity_passive", "models/sion_chunabhatti_gravity.inp", "Passive", "conduit"),
                                            ("gravity_rule_based", "models/sion_chunabhatti_gravity.inp", "Rule-Based", "conduit"),
                                            ("gravity_mpc_swmm", "models/sion_chunabhatti_gravity.inp", "MPC-SWMM", "conduit")]:
        row, _ = run_config("SYNTH_198MM_center_peak_tide315", "SYNTHETIC_DISAGGREGATION", cfg_name, src_inp, strat, otype, s_recs_c, "0:15", 3.15)
        all_rows.append(row)

    # Calculate reduction_percent & abs_diff vs same-track passive baseline
    by_track_cfg = {(r["track_id"], r["configuration"]): r for r in all_rows}
    for r in all_rows:
        base_key = (r["track_id"], f"{r['model_variant']}_passive") if r["model_variant"] != "original" else (r["track_id"], "original_passive")
        base_f = by_track_cfg[base_key]["total_flood_vol_m3"]
        r["abs_flood_diff_m3"] = round(r["total_flood_vol_m3"] - base_f, 2)
        r["reduction_percent"] = round(((base_f - r["total_flood_vol_m3"]) / base_f) * 100.0, 2) if base_f > 0 else 0.0

    with open("outputs/historical_validation_metrics.json", "w") as f:
        json.dump(all_rows, f, indent=2)
    with open("outputs/historical_validation_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)

    # Plot 1: Data Quality & Rainfall Comparison (ERA5-Land vs BMC Reported Totals)
    fig_q, ax_q = plt.subplots(1, 2, figsize=(12, 4.5), dpi=200)
    t_h = np.arange(len(era5_recs))
    ax_q[0].bar(t_h, [r["intensity_mm_hr"] for r in era5_recs], color="#0284c7", alpha=0.85, label="ERA5-Land 1h (OBSERVED_SECONDARY)")
    ax_q[0].set_title("A. July 7–9, 2024 ERA5-Land Hourly Rainfall (0% Missing)", fontweight="bold")
    ax_q[0].set_xlabel("Hours since 2024-07-07 00:00 IST")
    ax_q[0].set_ylabel("Intensity (mm/h)")
    ax_q[0].legend(fontsize=8.5)
    ax_q[0].grid(alpha=0.25)

    bars = ["ERA5-Land\n(72h Grid)", "Rawali Camp\n(6h BMC)", "Pratikshanagar\n(6h BMC)", "Santacruz\n(24h IMD)"]
    vals = [118.1, 176.3, 220.2, 268.0]
    ax_q[1].bar(bars, vals, color=["#0284c7", "#059669", "#059669", "#d97706"], edgecolor="#1e293b")
    for idx, v in enumerate(vals):
        ax_q[1].text(idx, v + 5, f"{v} mm", ha="center", fontweight="bold", fontsize=9)
    ax_q[1].set_title("B. Spatial Smoothing: Grid vs Reported Station Totals", fontweight="bold")
    ax_q[1].set_ylabel("Accumulated Rainfall (mm)")
    ax_q[1].set_ylim(0, 310)
    ax_q[1].grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig("outputs/historical_data_quality.png", dpi=200)

    # Plot 2: Event Hydrographs (Track B Center-Peak)
    fig_h, axes = plt.subplots(2, 1, figsize=(11, 7), dpi=200, sharex=True)
    for cfg, col, ls, lbl in [
        ("gravity_passive", "#64748b", "--", "Gravity Passive"),
        ("gravity_rule_based", "#059669", "-", "Gravity Rule-Based"),
        ("gravity_mpc_swmm", "#1d4ed8", "-.", "Gravity MPC-SWMM"),
    ]:
        s = series_store[f"SYNTH_CENTER_{cfg}"]
        th = [m / 60.0 for m in range(len(s["flood"]))]
        axes[0].plot(th, s["flood"], color=col, ls=ls, lw=2.0, label=lbl)
        axes[1].plot(th, s["outfall"], color=col, ls=ls, lw=2.0, label=lbl)
    axes[0].set_ylabel("Surface Flood Rate (m³/s)")
    axes[0].set_title("8 July 2024 Sensitivity (198.25 mm / 6h SYNTHETIC_DISAGGREGATION Center-Peak)", fontweight="bold")
    axes[0].legend()
    axes[0].grid(alpha=0.25)
    axes[1].set_ylabel("Outfall C8 Flow (m³/s)")
    axes[1].set_xlabel("Elapsed Time (hours)")
    axes[1].legend()
    axes[1].grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig("outputs/historical_event_hydrographs.png", dpi=200)

    # Plot 3: Flood Volume Comparison across Track A & Track B
    fig_c, ax_c = plt.subplots(figsize=(12, 5), dpi=200)
    cfgs = [c[0] for c in SEVEN_CONFIGS]
    x = np.arange(len(cfgs))
    era_v = [by_track_cfg[("MUM_2024_07_08_ERA5", c)]["total_flood_vol_m3"] for c in cfgs]
    syn_v = [by_track_cfg[("SYNTH_198MM_center_peak", c)]["total_flood_vol_m3"] for c in cfgs]
    ax_c.bar(x - 0.18, era_v, 0.35, label="ERA5-Land 1h (OBSERVED_SECONDARY)", color="#0284c7")
    ax_c.bar(x + 0.18, syn_v, 0.35, label="198.25 mm/6h (SYNTHETIC_DISAGGREGATION)", color="#d97706")
    ax_c.set_xticks(x)
    ax_c.set_xticklabels(cfgs, rotation=20, ha="right", fontsize=8.5)
    ax_c.set_ylabel("Total Simulated Flood Volume (m³)")
    ax_c.set_title("Counterfactual Flood Volume: 8 July 2024 Replay vs 6h Disaggregation Sensitivity", fontweight="bold")
    ax_c.legend()
    ax_c.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig("outputs/historical_flood_comparison.png", dpi=200)
    print(f"Completed {len(all_rows)} live SWMM historical/sensitivity runs.")


if __name__ == "__main__":
    main()
