import csv
import json
import os
import matplotlib.pyplot as plt
from pyswmm import Simulation, Nodes, Links
from scripts.tidal_boundary import generate_synthetic_tide, inject_tidal_outfall
from scripts.run_all_scenarios import prepare_extended_inp, parse_rpt_continuity, NODE_IDS

MODELS = [
    ("original", "models/sion_chunabhatti_original.inp", "conduit"),
    ("gravity", "models/sion_chunabhatti_gravity.inp", "conduit"),
    ("pumped", "models/sion_chunabhatti_pumped.inp", "pump"),
]

TIDE_SCENARIOS = [
    ("fixed_2.55m", None),
    ("low", dict(scenario="low", base_stage_m=2.55, amplitude_m=0.60)),
    ("rising", dict(scenario="rising", base_stage_m=2.55, amplitude_m=0.60)),
    ("high", dict(scenario="high", base_stage_m=2.55, amplitude_m=0.60)),
    ("falling", dict(scenario="falling", base_stage_m=2.55, amplitude_m=0.60)),
    ("adverse_coincidence", dict(scenario="adverse_coincidence", base_stage_m=2.75, amplitude_m=0.80)),
]


def run_tidal_case(model_name, src_inp, outlet_type, tide_name, tide_kwargs):
    out_dir = os.path.join("outputs", "tidal", model_name)
    os.makedirs(out_dir, exist_ok=True)
    run_inp = os.path.join(out_dir, f"{model_name}_{tide_name}.inp")

    if tide_kwargs is None:
        prepare_extended_inp(src_inp, run_inp, end_time="12:00:00")
        tide_meta = {"scenario": "fixed_2.55m", "type": "fixed_reference"}
    else:
        t_min, stages, tide_meta = generate_synthetic_tide(**tide_kwargs)
        inject_tidal_outfall(src_inp, run_inp, t_min, stages, end_time="12:00:00")

    node_flood_vol = {n: 0.0 for n in NODE_IDS}
    node_max_depth = {n: 0.0 for n in NODE_IDS}
    node_flood_min = {n: 0.0 for n in NODE_IDS}
    det_vol_series = []
    outfall_series = []
    flood_series = []
    reverse_flow_vol = 0.0
    total_outfall_vol = 0.0
    drain_time_min = None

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

        peak_det_reached = False
        for step_idx, _ in enumerate(sim):
            step_flood = 0.0
            for nid in NODE_IDS:
                nd = nodes[nid]
                node_max_depth[nid] = max(node_max_depth[nid], nd.depth)
                if nd.flooding > 0:
                    step_flood += nd.flooding
                    node_flood_vol[nid] += nd.flooding * 60.0
                    node_flood_min[nid] += 1.0

            flood_series.append(round(step_flood, 5))
            det_v = nodes["DET_Basin"].volume
            det_vol_series.append(round(det_v, 2))
            if det_v > 600.0:
                peak_det_reached = True
            if peak_det_reached and drain_time_min is None and det_v <= 200.0:
                drain_time_min = step_idx

            q_c8 = c8.flow
            outfall_series.append(round(q_c8, 4))
            total_outfall_vol += max(0.0, q_c8) * 60.0

            q_out = outlet_link.flow
            if q_out < 0:
                reverse_flow_vol += abs(q_out) * 60.0

            # Rule-based control + pump downstream protection
            j2_ratio = nodes["J2"].depth / 2.0
            j3_ratio = nodes["J3"].depth / 1.9
            j6_spare = max(0.0, 1.0 - (nodes["J6"].depth / 2.4))
            det_max_d = 2.2 if model_name == "gravity" else 3.0
            det_spare = max(0.0, 1.0 - (nodes["DET_Basin"].depth / det_max_d))

            orif1.target_setting = min(1.0, (j2_ratio - 0.50) * 2.2 * j6_spare) if (j2_ratio > 0.55 and j6_spare > 0.25) else 0.0
            orif2.target_setting = min(1.0, (j3_ratio - 0.50) * 2.2 * det_spare) if (j3_ratio > 0.55 and det_spare > 0.20) else 0.0

            if outlet_type == "pump":
                # Do not pump against downstream J7 surcharge (>=95% of 2.4m) or C8 > 2.2 m3/s
                j7_near_full = nodes["J7"].depth >= 2.28
                outlet_link.target_setting = 0.0 if (q_c8 > 2.2 or j7_near_full) else 1.0
            else:
                outlet_link.target_setting = 0.15 if q_c8 > 2.2 else 1.0

    rpt_stats = parse_rpt_continuity(os.path.join(out_dir, f"{model_name}_{tide_name}.rpt"))
    return {
        "model": model_name,
        "tide_scenario": tide_name,
        "tide_type": tide_meta["type"],
        "total_flood_vol_m3": round(sum(node_flood_vol.values()), 2),
        "max_node_depth_m": round(max(node_max_depth.values()), 3),
        "max_flood_duration_min": round(max(node_flood_min.values()), 1),
        "peak_outfall_cms": round(max(outfall_series), 4),
        "total_outfall_vol_m3": round(total_outfall_vol, 2),
        "det_max_vol_m3": round(max(det_vol_series), 2),
        "det_final_vol_m3": round(det_vol_series[-1], 2),
        "det_drain_time_min": drain_time_min if drain_time_min is not None else -1,
        "reverse_flow_vol_m3": round(reverse_flow_vol, 2),
        "outfall_max_depth_m": round(node_max_depth["OUT_MahimCreek"], 3),
        "j8_max_depth_m": round(node_max_depth["J8"], 3),
        "runoff_continuity_err_pct": rpt_stats["runoff_continuity_err_pct"],
        "routing_continuity_err_pct": rpt_stats["routing_continuity_err_pct"],
    }, {"flood": flood_series, "det_vol": det_vol_series, "outfall": outfall_series}


def main():
    os.makedirs("outputs/tidal", exist_ok=True)
    all_rows = []
    all_series = {}

    for m_name, src_inp, otype in MODELS:
        for t_name, t_kw in TIDE_SCENARIOS:
            row, ser = run_tidal_case(m_name, src_inp, otype, t_name, t_kw)
            all_rows.append(row)
            all_series[f"{m_name}_{t_name}"] = ser
            print(
                f"[{m_name} | {t_name}] flood={row['total_flood_vol_m3']} m3, "
                f"peak_outfall={row['peak_outfall_cms']} cms, det_final={row['det_final_vol_m3']} m3, "
                f"rev={row['reverse_flow_vol_m3']} m3, err={row['routing_continuity_err_pct']}%"
            )

    with open("outputs/tidal_scenario_metrics.json", "w") as f:
        json.dump(all_rows, f, indent=2)
    with open("outputs/tidal_scenario_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)

    # Plot 1: Synthetic Tidal Stage Profiles
    fig1, ax1 = plt.subplots(figsize=(10, 4.5), dpi=200)
    ax1.axhline(2.55, color="#0f172a", ls="--", lw=1.5, label="Fixed 2.55 m Reference")
    for t_name, t_kw in TIDE_SCENARIOS[1:]:
        t_min, stages, _ = generate_synthetic_tide(**t_kw)
        ax1.plot([x / 60.0 for x in t_min], stages, lw=2.0, label=t_name)
    ax1.axvspan(1.0, 1.5, color="#fee2e2", alpha=0.5, label="Storm Peak Window (60–90 min)")
    ax1.set_title("Provisional Synthetic Relative-Stage Tidal Scenarios (SWMM Model Datum)", fontweight="bold")
    ax1.set_xlabel("Elapsed Time (hours)")
    ax1.set_ylabel("Outfall Stage (m, SWMM Model Datum)")
    ax1.legend(ncol=3, fontsize=8.5)
    ax1.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig("outputs/stage6_tide_profiles.png", dpi=200)

    # Plot 2: Compound Rainfall-Tide Impact on Gravity & Pumped Variants
    fig2, axes = plt.subplots(2, 2, figsize=(12, 8), dpi=200, sharex=True)
    t_hr = [m / 60.0 for m in range(len(all_series["gravity_low"]["det_vol"]))]
    for t_name in ["fixed_2.55m", "low", "high", "adverse_coincidence"]:
        axes[0, 0].plot(t_hr, all_series[f"gravity_{t_name}"]["det_vol"], lw=1.8, label=t_name)
        axes[0, 1].plot(t_hr, all_series[f"pumped_{t_name}"]["det_vol"], lw=1.8, label=t_name)
        axes[1, 0].plot(t_hr, all_series[f"gravity_{t_name}"]["outfall"], lw=1.8, label=t_name)
        axes[1, 1].plot(t_hr, all_series[f"pumped_{t_name}"]["outfall"], lw=1.8, label=t_name)

    axes[0, 0].set_title("Variant A (Gravity): Detention Storage", fontweight="bold")
    axes[0, 1].set_title("Variant B (Pumped): Detention Storage", fontweight="bold")
    axes[1, 0].set_title("Variant A (Gravity): Outfall C8 Flow", fontweight="bold")
    axes[1, 1].set_title("Variant B (Pumped): Outfall C8 Flow", fontweight="bold")
    axes[0, 0].set_ylabel("DET_Basin Volume (m³)")
    axes[1, 0].set_ylabel("Outfall Flow (m³/s)")
    axes[1, 0].set_xlabel("Elapsed Time (hours)")
    axes[1, 1].set_xlabel("Elapsed Time (hours)")
    for ax in axes.flat:
        ax.legend(fontsize=8)
        ax.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig("outputs/stage6_compound_hydrographs.png", dpi=200)
    print("Saved tidal metrics and hydrographs.")


if __name__ == "__main__":
    main()
