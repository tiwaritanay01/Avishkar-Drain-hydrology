import json
import matplotlib.pyplot as plt
import numpy as np


def main():
    with open("outputs/fault_scenario_metrics.json") as f:
        rows = json.load(f)

    by_id = {r["scenario_id"]: r for r in rows}
    grav_ref = by_id["grav_healthy_ref"]["total_flood_vol_m3"]
    pump_ref = by_id["pump_healthy_ref"]["total_flood_vol_m3"]

    ranked = []
    for r in rows:
        ref = pump_ref if r["model_variant"] == "pumped" else grav_ref
        delta_flood = round(r["total_flood_vol_m3"] - ref, 2)
        pct_change = round((delta_flood / ref) * 100.0, 1)
        ranked.append((r["scenario_id"], r["total_flood_vol_m3"], delta_flood, pct_change, r["det_final_vol_m3"], r["peak_outfall_cms"]))

    ranked.sort(key=lambda x: x[2], reverse=True)
    print("Fault Impact Ranking (by Delta Flood Volume vs Healthy Ref):")
    for sid, fv, df, pc, det_f, pk in ranked:
        print(f"  {sid:<30} flood={fv:7.2f} m3 ({df:+7.2f}, {pc:+6.1f}%), det_final={det_f:7.2f} m3, peak={pk:.4f} cms")

    # Comparative Plot
    fig, axes = plt.subplots(1, 2, figsize=(14, 6), dpi=200)
    labels = [x[0] for x in ranked]
    floods = [x[1] for x in ranked]
    det_finals = [x[4] for x in ranked]
    y = np.arange(len(labels))

    colors = ["#dc2626" if f > 2500 else ("#f59e0b" if f > 1950 else "#059669") for f in floods]
    axes[0].barh(y, floods, color=colors, edgecolor="#1e293b", linewidth=0.6)
    axes[0].axvline(grav_ref, color="#0284c7", ls="--", lw=1.5, label=f"Healthy Gravity ({grav_ref:.0f} m³)")
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(labels, fontsize=8.5)
    axes[0].invert_yaxis()
    axes[0].set_xlabel("Total 12h Surface Flood Volume (m³)")
    axes[0].set_title("A. Flood Volume Impact Across Fault Scenarios", fontweight="bold")
    axes[0].legend(fontsize=8.5)
    axes[0].grid(axis="x", alpha=0.25)

    axes[1].barh(y, det_finals, color="#0284c7", edgecolor="#1e293b", linewidth=0.6)
    axes[1].set_yticks(y)
    axes[1].set_yticklabels([""] * len(labels))
    axes[1].invert_yaxis()
    axes[1].set_xlabel("Final DET_Basin Volume at 12h (m³)")
    axes[1].set_title("B. Post-Storm Detention Retention Under Faults", fontweight="bold")
    axes[1].grid(axis="x", alpha=0.25)

    plt.tight_layout()
    plt.savefig("outputs/stage7_fault_impacts.png", dpi=200)
    print("Saved outputs/stage7_fault_impacts.png")


if __name__ == "__main__":
    main()
