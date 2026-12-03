import hashlib
import json
import os
from datetime import datetime
from pyswmm import Simulation, Nodes, Links
from swmm_api import read_inp_file
from swmm_api.input_file.sections import TimeseriesData
from scripts.mpc_controller import MPCController
from scripts.run_all_scenarios import NODE_IDS, parse_rpt_continuity


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def build_historical_inp(src_inp, dst_inp, event_id, records):
    inp = read_inp_file(src_inp)
    t0 = datetime.fromisoformat(records[0]["timestamp_ist"])
    t_end = datetime.fromisoformat(records[-1]["timestamp_ist"])
    total_hours = int((t_end - t0).total_seconds() // 3600) + 5  # +5h post-event recession

    days = total_hours // 24
    rem_h = total_hours % 24
    start_dt = t0.strftime("%m/%d/%Y")
    end_dt = (t0.replace(hour=0, minute=0, second=0))
    from datetime import timedelta
    end_full = t0 + timedelta(hours=total_hours)

    inp.OPTIONS["START_DATE"] = start_dt
    inp.OPTIONS["START_TIME"] = t0.strftime("%H:%M:%S")
    inp.OPTIONS["REPORT_START_DATE"] = start_dt
    inp.OPTIONS["REPORT_START_TIME"] = t0.strftime("%H:%M:%S")
    inp.OPTIONS["END_DATE"] = end_full.strftime("%m/%d/%Y")
    inp.OPTIONS["END_TIME"] = end_full.strftime("%H:%M:%S")

    # Preserve hourly resolution (1:00) — never fabricate 15-min peaks
    inp.RAINGAGES["RG_Mumbai"].interval = "1:00"
    inp.RAINGAGES["RG_Mumbai"].timeseries = f"TS_{event_id}"

    ts_pts = []
    for r in records:
        dt = datetime.fromisoformat(r["timestamp_ist"])
        elapsed_min = int((dt - t0).total_seconds() // 60)
        ts_pts.append((f"{elapsed_min // 60}:{elapsed_min % 60:02d}", r["intensity_mm_hr"] or 0.0))
    # Zero padding for recession
    ts_pts.append((f"{total_hours}:00", 0.0))
    inp.TIMESERIES[f"TS_{event_id}"] = TimeseriesData(name=f"TS_{event_id}", data=ts_pts)
    inp.write_file(dst_inp)


def run_event_replay(event_id, model_variant, src_inp, strategy):
    with open(f"data/historical/processed/{event_id}.json") as f:
        records = json.load(f)
    with open(f"data/historical/metadata/{event_id}_quality.json") as f:
        qmeta = json.load(f)

    out_dir = os.path.join("outputs", "historical", event_id)
    os.makedirs(out_dir, exist_ok=True)
    run_inp = os.path.join(out_dir, f"{event_id}_{model_variant}_{strategy}.inp")
    build_historical_inp(src_inp, run_inp, event_id, records)

    mpc = MPCController(model_variant=model_variant) if strategy == "MPC-SWMM" else None
    node_flood_vol = {n: 0.0 for n in NODE_IDS}
    node_max_depth = {n: 0.0 for n in NODE_IDS}
    outfall_series = []
    det_vol_series = []

    with Simulation(run_inp) as sim:
        sim.step_advance(60)
        nodes = Nodes(sim)
        links = Links(sim)
        orif1 = links["ORIF_Divert_1"]
        orif2 = links["ORIF_Divert_2"]
        c_det_out = links["C_Det_Out"]
        c8 = links["C8"]
        orif1.target_setting = 0.0
        orif2.target_setting = 0.0

        for _ in sim:
            for nid in NODE_IDS:
                nd = nodes[nid]
                node_max_depth[nid] = max(node_max_depth[nid], nd.depth)
                if nd.flooding > 0:
                    node_flood_vol[nid] += nd.flooding * 60.0
            outfall_series.append(round(c8.flow, 4))
            det_vol_series.append(round(nodes["DET_Basin"].volume, 2))

            if strategy == "Rule-Based":
                j2_r = nodes["J2"].depth / 2.0
                j3_r = nodes["J3"].depth / 1.9
                j6_sp = max(0.0, 1.0 - nodes["J6"].depth / 2.4)
                det_sp = max(0.0, 1.0 - nodes["DET_Basin"].depth / 2.2)
                orif1.target_setting = min(1.0, (j2_r - 0.50) * 2.2 * j6_sp) if (j2_r > 0.55 and j6_sp > 0.25) else 0.0
                orif2.target_setting = min(1.0, (j3_r - 0.50) * 2.2 * det_sp) if (j3_r > 0.55 and det_sp > 0.20) else 0.0
                c_det_out.target_setting = 0.15 if c8.flow > 2.2 else 1.0
            elif strategy == "MPC-SWMM":
                st = {
                    "J2": nodes["J2"].depth, "J3": nodes["J3"].depth,
                    "J6": nodes["J6"].depth, "J7": nodes["J7"].depth,
                    "DET_Basin": nodes["DET_Basin"].depth, "C8_flow": c8.flow,
                }
                cmd = mpc.step(st)
                orif1.target_setting = cmd["ORIF_Divert_1"]
                orif2.target_setting = cmd["ORIF_Divert_2"]
                c_det_out.target_setting = cmd["outlet"]

    rpt_path = os.path.join(out_dir, f"{event_id}_{model_variant}_{strategy}.rpt")
    rpt = parse_rpt_continuity(rpt_path)
    return {
        "event_id": event_id,
        "observation_type": qmeta["observation_type"],
        "split_role": "preliminary_evaluation" if event_id == "MUM_2020_07_04" else "independent_un_tuned_replay",
        "model_variant": model_variant,
        "strategy": strategy,
        "input_sha256": sha256(run_inp),
        "rpt_path": rpt_path,
        "observed_total_rain_mm": qmeta["total_depth_mm"],
        "observed_peak_rain_mm_hr": qmeta["peak_intensity_mm_hr"],
        "total_flood_vol_m3": round(sum(node_flood_vol.values()), 2),
        "max_node_depth_m": round(max(node_max_depth.values()), 3),
        "peak_outfall_cms": round(max(outfall_series), 4),
        "det_final_vol_m3": round(det_vol_series[-1], 2),
        "runoff_continuity_err_pct": rpt["runoff_continuity_err_pct"],
        "routing_continuity_err_pct": rpt["routing_continuity_err_pct"],
    }


def main():
    results = []
    for eid in ("MUM_2020_07_04", "MUM_2021_09_08", "MUM_2024_07_08"):
        for strat in ("Passive", "Rule-Based", "MPC-SWMM"):
            r = run_event_replay(eid, "gravity", "models/sion_chunabhatti_gravity.inp", strat)
            results.append(r)
            print(f"[{eid} | {strat}] rain={r['observed_total_rain_mm']} mm (peak {r['observed_peak_rain_mm_hr']} mm/h) -> "
                  f"flood={r['total_flood_vol_m3']} m3, peak_out={r['peak_outfall_cms']} cms, err={r['routing_continuity_err_pct']}%")

    with open("outputs/historical_validation_metrics.json", "w") as f:
        json.dump(results, f, indent=2)
    print("Saved outputs/historical_validation_metrics.json")


if __name__ == "__main__":
    main()
