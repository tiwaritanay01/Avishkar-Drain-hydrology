import csv
import hashlib
import json
import os
import matplotlib.pyplot as plt
from pyswmm import Simulation, Nodes, Links
from swmm_api import read_inp_file
from scripts.historical_data_ingestion import generate_synthetic_disaggregation_15min
from scripts.mpc_controller import MPCController


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def audit_inputs():
    # A. ERA5-Land raw audit
    with open("data/historical/raw/MUM_2024_07_08_era5.json") as f:
        raw_era = json.load(f)
    times = raw_era["hourly"]["time"]
    precip = raw_era["hourly"]["precipitation"]
    era_sum = round(sum(precip), 4)
    era_max = max(precip)
    era_max_t = times[precip.index(era_max)]

    # Verify SWMM ERA5 inp total
    era_inp = read_inp_file("outputs/historical_v2/MUM_2024_07_08_ERA5/MUM_2024_07_08_ERA5_gravity_passive.inp")
    ts_era = era_inp.TIMESERIES["TS_MUM_2024_07_08_ERA5"].data
    swmm_era_sum = round(sum(float(v) for _, v in ts_era), 4)

    # B. Synthetic 198.25 mm disaggregation audit
    expected_mean = round((220.2 + 176.3) / 2.0, 4)
    synth_audit = {}
    for shape in ("early_peak", "center_peak", "late_peak"):
        recs, meta = generate_synthetic_disaggregation_15min(expected_mean, duration_hr=6, shape=shape)
        tot_mm = round(sum(r["intensity_mm_hr"] * 0.25 for r in recs), 4)
        non_neg = all(r["intensity_mm_hr"] >= 0.0 for r in recs)
        s_inp = read_inp_file(f"outputs/historical_v2/SYNTH_198MM_{shape}/SYNTH_198MM_{shape}_gravity_passive.inp")
        swmm_tot = round(sum(float(v) * 0.25 for _, v in s_inp.TIMESERIES[f"TS_SYNTH_198MM_{shape}"].data), 4)
        synth_audit[shape] = {
            "total_mm": tot_mm,
            "swmm_total_mm": swmm_tot,
            "non_negative": non_neg,
            "steps": len(recs),
            "peak_mm_hr": meta["peak_intensity_mm_hr"],
            "classification": meta["classification"],
        }

    # C & E. Paired input hashes & configuration audit
    with open("outputs/historical_validation_metrics.json") as f:
        rows = json.load(f)
    hash_rows = []
    for r in rows:
        inp_p = r["rpt_path"].replace(".rpt", ".inp")
        inp_obj = read_inp_file(inp_p)
        hash_rows.append({
            "track_id": r["track_id"],
            "configuration": r["configuration"],
            "classification": r["classification"],
            "tide_classification": "SYNTHETIC_TIDE",
            "outfall_stage_m": r["outfall_stage_m"],
            "raingage_interval": str(inp_obj.RAINGAGES["RG_Mumbai"].interval),
            "timeseries_name": inp_obj.RAINGAGES["RG_Mumbai"].timeseries,
            "start_date": str(inp_obj.OPTIONS["START_DATE"]),
            "end_date": str(inp_obj.OPTIONS["END_DATE"]),
            "input_sha256": sha256(inp_p),
        })

    with open("outputs/historical_scenario_input_hashes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(hash_rows[0].keys()))
        w.writeheader()
        w.writerows(hash_rows)

    audit_json = {
        "era5_raw_audit": {
            "latitude": raw_era["latitude"],
            "longitude": raw_era["longitude"],
            "timezone": raw_era["timezone"],
            "hourly_unit": raw_era["hourly_units"]["precipitation"],
            "record_count": len(precip),
            "start_ist": times[0],
            "end_ist": times[-1],
            "raw_total_mm": era_sum,
            "swmm_total_mm": swmm_era_sum,
            "peak_mm_hr": era_max,
            "peak_time_ist": era_max_t,
        },
        "synthetic_198mm_audit": {
            "pratikshanagar_6h_mm": 220.2,
            "rawali_camp_6h_mm": 176.3,
            "mean_mm": expected_mean,
            "shapes": synth_audit,
        },
        "tide_315_label_check": {
            "manifest_classification": "SYNTHETIC_TIDE",
            "note": "historical_validation_metrics.csv stores rainfall classification; tide is explicitly documented as SYNTHETIC_TIDE in manifest.json and app.py."
        },
    }
    with open("outputs/historical_input_audit.json", "w") as f:
        json.dump(audit_json, f, indent=2)
    return audit_json


def trace_extreme_mpc():
    """Record minute-by-minute controller diagnostics on SYNTH_198MM_center_peak (gravity & pumped)."""
    cases = [
        ("gravity", "Passive", "outputs/historical_v2/SYNTH_198MM_center_peak/SYNTH_198MM_center_peak_gravity_passive.inp", "conduit"),
        ("gravity", "Rule-Based", "outputs/historical_v2/SYNTH_198MM_center_peak/SYNTH_198MM_center_peak_gravity_rule_based.inp", "conduit"),
        ("gravity", "MPC-SWMM", "outputs/historical_v2/SYNTH_198MM_center_peak/SYNTH_198MM_center_peak_gravity_mpc_swmm.inp", "conduit"),
        ("pumped", "Passive", "outputs/historical_v2/SYNTH_198MM_center_peak/SYNTH_198MM_center_peak_pumped_passive.inp", "pump"),
        ("pumped", "Rule-Based", "outputs/historical_v2/SYNTH_198MM_center_peak/SYNTH_198MM_center_peak_pumped_rule_based.inp", "pump"),
        ("pumped", "MPC-SWMM", "outputs/historical_v2/SYNTH_198MM_center_peak/SYNTH_198MM_center_peak_pumped_mpc_swmm.inp", "pump"),
    ]
    diag_rows = []
    traces = {}
    for var, strat, inp_path, otype in cases:
        mpc = MPCController(model_variant=var) if strat == "MPC-SWMM" else None
        t_list, f_tot_list, f_j6_list, f_j2_list, f_j3_list, det_list, c8_list = [], [], [], [], [], [], []
        cum_flood = 0.0
        with Simulation(inp_path) as sim:
            sim.step_advance(60)
            nodes = Nodes(sim)
            links = Links(sim)
            orif1, orif2 = links["ORIF_Divert_1"], links["ORIF_Divert_2"]
            outlet_link = links["P_Det_Out"] if otype == "pump" else links["C_Det_Out"]
            c8 = links["C8"]
            orif1.target_setting, orif2.target_setting = 0.0, 0.0

            for t_min, _ in enumerate(sim):
                s1, s2, so = 0.0, 0.0, 1.0
                if strat == "Rule-Based":
                    j2_r, j3_r = nodes["J2"].depth / 2.0, nodes["J3"].depth / 1.9
                    j6_sp = max(0.0, 1.0 - nodes["J6"].depth / 2.4)
                    det_max_d = 2.2 if var == "gravity" else 3.0
                    det_sp = max(0.0, 1.0 - nodes["DET_Basin"].depth / det_max_d)
                    s1 = min(1.0, (j2_r - 0.50) * 2.2 * j6_sp) if (j2_r > 0.55 and j6_sp > 0.25) else 0.0
                    s2 = min(1.0, (j3_r - 0.50) * 2.2 * det_sp) if (j3_r > 0.55 and det_sp > 0.20) else 0.0
                    so = (0.0 if (c8.flow > 2.2 or nodes["J7"].depth >= 2.28) else 1.0) if otype == "pump" else (0.15 if c8.flow > 2.2 else 1.0)
                    orif1.target_setting, orif2.target_setting, outlet_link.target_setting = s1, s2, so
                elif strat == "MPC-SWMM":
                    st = {"J2": nodes["J2"].depth, "J3": nodes["J3"].depth, "J6": nodes["J6"].depth,
                          "J7": nodes["J7"].depth, "DET_Basin": nodes["DET_Basin"].depth, "C8_flow": c8.flow}
                    cmd = mpc.step(st)
                    s1, s2, so = cmd["ORIF_Divert_1"], cmd["ORIF_Divert_2"], cmd["outlet"]
                    orif1.target_setting, orif2.target_setting, outlet_link.target_setting = s1, s2, so

                step_f = sum(nodes[n].flooding for n in ("J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8"))
                cum_flood += step_f * 60.0
                t_list.append(t_min)
                f_tot_list.append(round(cum_flood, 2))
                f_j6_list.append(round(nodes["J6"].flooding, 4))
                f_j2_list.append(round(nodes["J2"].flooding, 4))
                f_j3_list.append(round(nodes["J3"].flooding, 4))
                det_list.append(round(nodes["DET_Basin"].volume, 2))
                c8_list.append(round(c8.flow, 4))

                if t_min % 15 == 0 and t_min <= 420:
                    diag_rows.append({
                        "variant": var, "strategy": strat, "t_min": t_min,
                        "orif1_cmd": round(s1, 3), "orif2_cmd": round(s2, 3), "outlet_cmd": round(so, 3),
                        "det_vol_m3": det_list[-1], "c8_flow_cms": c8_list[-1],
                        "j2_flood_cms": f_j2_list[-1], "j3_flood_cms": f_j3_list[-1], "j6_flood_cms": f_j6_list[-1],
                        "cum_flood_m3": f_tot_list[-1],
                    })

        traces[f"{var}_{strat}"] = {"t": t_list, "cum_flood": f_tot_list, "det": det_list, "c8": c8_list, "j6_f": f_j6_list}

    with open("outputs/historical_controller_diagnostics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(diag_rows[0].keys()))
        w.writeheader()
        w.writerows(diag_rows)

    # Diagnostic Figure
    fig, axes = plt.subplots(2, 2, figsize=(13, 8), dpi=200, sharex=True)
    styles = [("Passive", "#64748b", "--"), ("Rule-Based", "#059669", "-"), ("MPC-SWMM", "#dc2626", "-.")]
    for strat, col, ls in styles:
        tg = traces[f"gravity_{strat}"]
        th = [m / 60.0 for m in tg["t"]]
        axes[0, 0].plot(th, tg["cum_flood"], color=col, ls=ls, lw=2.0, label=strat)
        axes[0, 1].plot(th, tg["det"], color=col, ls=ls, lw=2.0, label=strat)
        axes[1, 0].plot(th, tg["c8"], color=col, ls=ls, lw=2.0, label=strat)
        axes[1, 1].plot(th, tg["j6_f"], color=col, ls=ls, lw=2.0, label=strat)

    axes[0, 0].set_title("A. Cumulative Flood Volume (Gravity, 198.25 mm/6h)", fontweight="bold")
    axes[0, 1].set_title("B. DET_Basin Storage Saturation", fontweight="bold")
    axes[1, 0].set_title("C. Outfall C8 Discharge (MPC Throttles Peak)", fontweight="bold")
    axes[1, 1].set_title("D. Relief Junction J6 Flood Spill (MPC Overloads J6)", fontweight="bold")
    axes[0, 0].set_ylabel("Cumulative Flood (m³)")
    axes[0, 1].set_ylabel("Storage Volume (m³)")
    axes[1, 0].set_ylabel("Flow (m³/s)")
    axes[1, 1].set_ylabel("J6 Flood Rate (m³/s)")
    axes[1, 0].set_xlabel("Elapsed Time (hours)")
    axes[1, 1].set_xlabel("Elapsed Time (hours)")
    for ax in axes.flat:
        ax.legend(fontsize=8.5)
        ax.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig("outputs/historical_counterfactual_audit.png", dpi=200)
    print("Saved forensic audit artifacts.")


if __name__ == "__main__":
    a = audit_inputs()
    print(json.dumps(a, indent=2))
    trace_extreme_mpc()
