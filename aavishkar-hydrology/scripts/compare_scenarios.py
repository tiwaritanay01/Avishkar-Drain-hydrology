import json
import os
import matplotlib.pyplot as plt


def main():
    with open("outputs/comparison_series.json") as f:
        series = json.load(f)
    with open("outputs/comparison_metrics.json") as f:
        metrics = json.load(f)

    colors = {
        "original_passive": ("#64748b", "--", "Original Passive"),
        "original_controlled": ("#2563eb", ":", "Original Controlled (Adverse Slope)"),
        "gravity_controlled": ("#059669", "-", "Variant A: Gravity + Flap Gate"),
        "pumped_controlled": ("#d97706", "-.", "Variant B: Pumped Detention"),
    }

    fig, axes = plt.subplots(3, 1, figsize=(11, 10), dpi=200, sharex=True)

    for key, (col, ls, lbl) in colors.items():
        t_hr = [m / 60.0 for m in series[key]["times_min"]]
        axes[0].plot(t_hr, series[key]["flood_rate_cms"], color=col, ls=ls, lw=2.0, label=lbl)
        axes[1].plot(t_hr, series[key]["det_vol_m3"], color=col, ls=ls, lw=2.0, label=lbl)
        axes[2].plot(t_hr, series[key]["outfall_cms"], color=col, ls=ls, lw=2.0, label=lbl)

    axes[0].set_ylabel("Surface Flood Rate (m³/s)")
    axes[0].set_title("12-Hour Controlled Hydraulic Comparison (4h Storm + 8h Recession)", fontweight="bold")
    axes[0].legend(loc="upper right", fontsize=9)
    axes[0].grid(alpha=0.25)

    axes[1].set_ylabel("DET_Basin Volume (m³)")
    axes[1].grid(alpha=0.25)

    axes[2].axhline(2.2937, color="#dc2626", ls="--", lw=1.2, label="Baseline Peak Cap (2.294 m³/s)")
    axes[2].set_ylabel("Outfall C8 Flow (m³/s)")
    axes[2].set_xlabel("Elapsed Time (hours)")
    axes[2].legend(loc="upper right", fontsize=9)
    axes[2].grid(alpha=0.25)

    plt.tight_layout()
    out_png = "outputs/stage4_comparison_hydrographs.png"
    plt.savefig(out_png, dpi=200)
    print(f"Saved {out_png}")


if __name__ == "__main__":
    main()
