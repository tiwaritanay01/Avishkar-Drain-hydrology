import csv
import hashlib
import json
import os
from pyswmm import Simulation, Nodes, Links
from scripts.fault_scenarios import (
    MODEL_PATHS,
    ActuatorFaultInjector,
    SafeRuleController,
    SensorFaultInjector,
    apply_structural_faults,
    load_scenarios_from_json,
)
from scripts.tidal_boundary import generate_synthetic_tide, inject_tidal_outfall
from scripts.run_all_scenarios import prepare_extended_inp, parse_rpt_continuity, NODE_IDS


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def run_fault_scenario(sc):
    out_dir = os.path.join("outputs", "faults", sc.scenario_id)
    os.makedirs(out_dir, exist_ok=True)
    src_inp = MODEL_PATHS[sc.model_variant]

    # 1. Structural faults
    struct_inp = os.path.join(out_dir, f"{sc.scenario_id}_struct.inp")
    apply_structural_faults(src_inp, struct_inp, sc.model_variant, sc.faults)

    # 2. Boundary & 12h extension
    run_inp = os.path.join(out_dir, f"{sc.scenario_id}.inp")
    if sc.tide_profile == "fixed_2.55m":
        prepare_extended_inp(struct_inp, run_inp, end_time="12:00:00")
    else:
        t_kw = dict(scenario="adverse_coincidence", base_stage_m=2.75, amplitude_m=0.80) if sc.tide_profile == "adverse_coincidence" else dict(scenario=sc.tide_profile, base_stage_m=2.55, amplitude_m=0.60)
        t_min, stages, _ = generate_synthetic_tide(**t_kw)
        inject_tidal_outfall(struct_inp, run_inp, t_min, stages, end_time="12:00:00")

    inp_hash = sha256(run_inp)

    sensor_inj = SensorFaultInjector(sc.faults, seed=sc.seed)
    act_inj = ActuatorFaultInjector(sc.faults)
    ctrl = SafeRuleController(sc.model_variant, stale_timeout_min=10)

    node_flood_vol = {n: 0.0 for n in NODE_IDS}
    node_max_depth = {n: 0.0 for n in NODE_IDS}
    node_max_hgl = {n: 0.0 for n in NODE_IDS}
    node_flood_min = {n: 0.0 for n in NODE_IDS}
    det_vol_series = []
    outfall_series = []
    reverse_flow_vol = 0.0
    total_outfall_vol = 0.0
    peak_conduit_flow = 0.0
    pump_on_min = 0
    prev_cmds = (0.0, 0.0, 1.0)
    control_transitions = 0
    effective_failures = 0

    with Simulation(run_inp) as sim:
        sim.step_advance(60)
        nodes = Nodes(sim)
        links = Links(sim)
        orif1 = links["ORIF_Divert_1"]
        orif2 = links["ORIF_Divert_2"]
        outlet_type = "pump" if sc.model_variant == "pumped" else "conduit"
        outlet_link = links["P_Det_Out"] if outlet_type == "pump" else links["C_Det_Out"]
        c8 = links["C8"]

        orif1.target_setting = 0.0
        orif2.target_setting = 0.0

        for t_min, _ in enumerate(sim):
            for nid in NODE_IDS:
                nd = nodes[nid]
                node_max_depth[nid] = max(node_max_depth[nid], nd.depth)
                node_max_hgl[nid] = max(node_max_hgl[nid], nd.head)
                if nd.flooding > 0:
                    node_flood_vol[nid] += nd.flooding * 60.0
                    node_flood_min[nid] += 1.0

            det_vol_series.append(round(nodes["DET_Basin"].volume, 2))
            q_c8 = c8.flow
            outfall_series.append(round(q_c8, 4))
            total_outfall_vol += max(0.0, q_c8) * 60.0

            q_out = outlet_link.flow
            if q_out < 0:
                reverse_flow_vol += abs(q_out) * 60.0
            if outlet_type == "pump" and q_out > 0.005:
                pump_on_min += 1
            for lid in ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"]:
                peak_conduit_flow = max(peak_conduit_flow, abs(links[lid].flow))

            # Separate ground truth from corrupted sensor readings
            actual = {
                "J2": nodes["J2"].depth,
                "J3": nodes["J3"].depth,
                "J6": nodes["J6"].depth,
                "J7": nodes["J7"].depth,
                "DET_Basin": nodes["DET_Basin"].depth,
                "C8_flow": q_c8,
            }
            measured = {k: sensor_inj.corrupt(k, v, t_min) for k, v in actual.items()}
            cmd = ctrl.step(measured, t_min)

            s1 = act_inj.apply("ORIF_Divert_1", cmd["ORIF_Divert_1"], t_min)
            s2 = act_inj.apply("ORIF_Divert_2", cmd["ORIF_Divert_2"], t_min)
            out_name = "P_Det_Out" if outlet_type == "pump" else "C_Det_Out"
            so = act_inj.apply(out_name, cmd["outlet"], t_min)

            if abs(s1 - cmd["ORIF_Divert_1"]) > 1e-3 or abs(s2 - cmd["ORIF_Divert_2"]) > 1e-3 or abs(so - cmd["outlet"]) > 1e-3:
                effective_failures += 1

            cur_cmds = (s1, s2, so)
            if any(abs(a - b) > 0.05 for a, b in zip(cur_cmds, prev_cmds)):
                control_transitions += 1
                prev_cmds = cur_cmds

            orif1.target_setting = s1
            orif2.target_setting = s2
            outlet_link.target_setting = so

    rpt_path = os.path.join(out_dir, f"{sc.scenario_id}.rpt")
    rpt = parse_rpt_continuity(rpt_path)
    flooded_nodes = [n for n, v in node_flood_vol.items() if v > 0.1]

    return {
        "scenario_id": sc.scenario_id,
        "model_variant": sc.model_variant,
        "tide_profile": sc.tide_profile,
        "description": sc.description,
        "input_sha256": inp_hash,
        "swmm_version": "5.2.4",
        "execution_status": "OK",
        "rpt_path": rpt_path,
        "total_flood_vol_m3": round(sum(node_flood_vol.values()), 2),
        "max_flood_depth_m": round(max(node_max_depth.values()), 3),
        "max_flood_duration_min": round(max(node_flood_min.values()), 1),
        "flooded_node_count": len(flooded_nodes),
        "peak_conduit_flow_cms": round(peak_conduit_flow, 3),
        "peak_outfall_cms": round(max(outfall_series), 4),
        "total_outfall_vol_m3": round(total_outfall_vol, 2),
        "reverse_flow_vol_m3": round(reverse_flow_vol, 2),
        "det_max_vol_m3": round(max(det_vol_series), 2),
        "det_final_vol_m3": round(det_vol_series[-1], 2),
        "pump_on_minutes": pump_on_min,
        "control_transitions": control_transitions,
        "fallback_steps": ctrl.fallback_steps,
        "fault_detected_step": ctrl.fault_detected_step if ctrl.fault_detected_step is not None else -1,
        "actuator_override_steps": effective_failures,
        "runoff_continuity_err_pct": rpt["runoff_continuity_err_pct"],
        "routing_continuity_err_pct": rpt["routing_continuity_err_pct"],
        "node_flood_vols_m3": {k: round(v, 2) for k, v in node_flood_vol.items() if v > 0},
    }


def main():
    scenarios = load_scenarios_from_json("configs/fault_scenarios.json")
    results = []
    for sc in scenarios:
        res = run_fault_scenario(sc)
        results.append(res)
        print(
            f"[{res['scenario_id']}] flood={res['total_flood_vol_m3']} m3, "
            f"peak_out={res['peak_outfall_cms']} cms, det_final={res['det_final_vol_m3']} m3, "
            f"fallback={res['fallback_steps']}, err={res['routing_continuity_err_pct']}%"
        )

    with open("outputs/fault_scenario_metrics.json", "w") as f:
        json.dump(results, f, indent=2)
    csv_keys = [k for k in results[0].keys() if k != "node_flood_vols_m3"]
    with open("outputs/fault_scenario_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_keys)
        w.writeheader()
        for r in results:
            w.writerow({k: r[k] for k in csv_keys})
    print("Saved outputs/fault_scenario_metrics.json and outputs/fault_scenario_metrics.csv")


if __name__ == "__main__":
    main()
