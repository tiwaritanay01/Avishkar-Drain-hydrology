import csv
import json
import os
from scripts.run_all_scenarios import run_single

SIX_CONFIGS = [
    ("original_passive", "models/sion_chunabhatti_original.inp", "outputs/original", False, "conduit"),
    ("original_controlled", "models/sion_chunabhatti_original.inp", "outputs/original", True, "conduit"),
    ("gravity_passive", "models/sion_chunabhatti_gravity.inp", "outputs/gravity", False, "conduit"),
    ("gravity_controlled", "models/sion_chunabhatti_gravity.inp", "outputs/gravity", True, "conduit"),
    ("pumped_passive", "models/sion_chunabhatti_pumped.inp", "outputs/pumped", False, "pump"),
    ("pumped_controlled", "models/sion_chunabhatti_pumped.inp", "outputs/pumped", True, "pump"),
]


def main():
    os.makedirs("outputs", exist_ok=True)
    all_metrics = []
    all_series = {}
    for name, src, out_dir, ctrl, otype in SIX_CONFIGS:
        m, s = run_single(name, src, out_dir, ctrl, otype)
        all_metrics.append(m)
        all_series[name] = s

    by_name = {m["scenario"]: m for m in all_metrics}
    orig_p_peak = by_name["original_passive"]["peak_outfall_cms"]
    orig_c_peak = by_name["original_controlled"]["peak_outfall_cms"]
    orig_p_flood = by_name["original_passive"]["total_flood_vol_12h_m3"]

    for m in all_metrics:
        m["flood_reduction_vs_orig_passive_pct"] = round(
            ((orig_p_flood - m["total_flood_vol_12h_m3"]) / orig_p_flood) * 100.0, 2
        )
        m["outfall_diff_vs_orig_passive_cms"] = round(m["peak_outfall_cms"] - orig_p_peak, 4)
        m["outfall_diff_vs_orig_controlled_cms"] = round(m["peak_outfall_cms"] - orig_c_peak, 4)
        print(
            f"[{m['scenario']}] flood={m['total_flood_vol_12h_m3']} m3 "
            f"({m['flood_reduction_vs_orig_passive_pct']}%), "
            f"peak={m['peak_outfall_cms']} cms "
            f"(vs_orig_p={m['outfall_diff_vs_orig_passive_cms']:+.4f}, "
            f"vs_orig_c={m['outfall_diff_vs_orig_controlled_cms']:+.4f}), "
            f"det_final={m['det_final_vol_12h_m3']} m3, rev={m['reverse_flow_vol_m3']} m3"
        )

    with open("outputs/comparison_metrics_v2.json", "w") as f:
        json.dump(all_metrics, f, indent=2)
    with open("outputs/comparison_series_v2.json", "w") as f:
        json.dump(all_series, f)

    csv_keys = [k for k in all_metrics[0].keys() if k != "node_flood_vols_m3"]
    with open("outputs/comparison_metrics_v2.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_keys)
        w.writeheader()
        for row in all_metrics:
            w.writerow({k: row[k] for k in csv_keys})
    print("Saved outputs/comparison_metrics_v2.json and outputs/comparison_metrics_v2.csv")


if __name__ == "__main__":
    main()
