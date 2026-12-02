import json
import shutil
import numpy as np
import matplotlib.pyplot as plt
from pyswmm import Simulation, Nodes, Links

BASE_INP = "sion_chunabhatti.inp"

COORDS = {
    "J1": (100, 500), "J2": (280, 450), "J3": (460, 400),
    "J4": (460, 550), "J5": (640, 380), "J6": (280, 220),
    "J7": (500, 200), "J8": (780, 280), "DET_Basin": (460, 260),
    "OUT_MahimCreek": (960, 280)
}

EDGES = [
    ("J1", "J2"), ("J2", "J3"), ("J3", "J5"), ("J4", "J3"),
    ("J5", "J8"), ("J6", "J7"), ("J7", "J8"), ("J8", "OUT_MahimCreek"),
    ("DET_Basin", "J7")
]

DIVERSION_EDGES = [("J2", "J6"), ("J3", "DET_Basin")]

def run_scenario(inp_path, optimized=False):
    max_depths = {n: 0.0 for n in COORDS}
    flood_volumes = {n: 0.0 for n in COORDS}
    flood_minutes = {n: 0.0 for n in COORDS}
    outfall_flows = []
    timestamps = []

    with Simulation(inp_path) as sim:
        sim.step_advance(60)  # 1-minute control timestep
        nodes = Nodes(sim)
        links = Links(sim)

        orif1 = links["ORIF_Divert_1"]
        orif2 = links["ORIF_Divert_2"]
        c_det_out = links["C_Det_Out"]

        # Start with diversion gates closed
        orif1.target_setting = 0.0
        orif2.target_setting = 0.0

        for step in sim:
            timestamps.append(sim.current_time)

            # Record depths and flooding
            for n_id in COORDS:
                node = nodes[n_id]
                d = node.depth
                if d > max_depths[n_id]:
                    max_depths[n_id] = d
                if node.flooding > 0:
                    flood_volumes[n_id] += node.flooding * 60.0  # m^3 over 60s
                    flood_minutes[n_id] += 1.0

            outfall_flows.append(links["C8"].flow)

            # Dynamic Micro-Drainage Route Optimization Logic
            if optimized:
                j2_ratio = nodes["J2"].depth / 2.0  # MaxDepth = 2.0m
                j3_ratio = nodes["J3"].depth / 1.9  # MaxDepth = 1.9m
                j6_spare = max(0.0, 1.0 - (nodes["J6"].depth / 2.4))
                det_spare = max(0.0, 1.0 - (nodes["DET_Basin"].depth / 3.0))

                # Proportional gate opening when surcharge risk exceeds 55%
                if j2_ratio > 0.55 and j6_spare > 0.25:
                    orif1.target_setting = min(1.0, (j2_ratio - 0.50) * 2.2 * j6_spare)
                else:
                    orif1.target_setting = 0.0

                if j3_ratio > 0.55 and det_spare > 0.20:
                    orif2.target_setting = min(1.0, (j3_ratio - 0.50) * 2.2 * det_spare)
                else:
                    orif2.target_setting = 0.0

                # Throttle detention release during peak outfall flow (zero downstream penalty)
                if links["C8"].flow > 2.2:
                    c_det_out.target_setting = 0.15
                else:
                    c_det_out.target_setting = 1.0

    return {
        "max_depths": max_depths,
        "total_flood_vol_m3": round(sum(flood_volumes.values()), 2),
        "node_flood_vols": flood_volumes,
        "max_flood_duration_min": round(max(flood_minutes.values()), 1),
        "peak_outfall_cms": round(max(outfall_flows), 3),
        "outfall_series": outfall_flows,
        "timestamps": timestamps
    }

def generate_fig1(base_res, opt_res):
    fig, axes = plt.subplots(1, 2, figsize=(14, 6), dpi=300)
    scenarios = [
        ("A. Baseline Network (Static Drains)", base_res, False),
        ("B. Optimized Network (Active Micro-Routing)", opt_res, True)
    ]

    max_allowed = {
        "J1": 2.2, "J2": 2.0, "J3": 1.9, "J4": 2.1, "J5": 2.2,
        "J6": 2.4, "J7": 2.4, "J8": 2.5, "DET_Basin": 3.0, "OUT_MahimCreek": 3.0
    }

    for ax, (title, res, is_opt) in zip(axes, scenarios):
        # Draw primary & relief conduits
        for u, v in EDGES:
            x1, y1 = COORDS[u]
            x2, y2 = COORDS[v]
            color = "#0284c7" if (u in ["J6", "J7", "DET_Basin"] and is_opt) else "#64748b"
            lw = 3.5 if color == "#0284c7" else 2.2
            ax.plot([x1, x2], [y1, y2], color=color, linewidth=lw, zorder=1)

        # Draw diversion links
        for u, v in DIVERSION_EDGES:
            x1, y1 = COORDS[u]
            x2, y2 = COORDS[v]
            style = "-" if is_opt else "--"
            color = "#10b981" if is_opt else "#cbd5e1"
            ax.plot([x1, x2], [y1, y2], linestyle=style, color=color, linewidth=2.5, zorder=1)

        # Draw junctions colored by surcharge severity
        for n_id, (x, y) in COORDS.items():
            ratio = res["max_depths"][n_id] / max_allowed[n_id]
            if ratio >= 0.98:
                c, status = "#dc2626", "SURCHARGED"
            elif ratio >= 0.75:
                c, status = "#f59e0b", "HIGH"
            else:
                c, status = "#16a34a", "SAFE"

            marker = "s" if n_id in ["DET_Basin", "OUT_MahimCreek"] else "o"
            ax.scatter(x, y, s=340, color=c, edgecolors="white", linewidth=2, marker=marker, zorder=3)
            ax.text(x, y + 26, f"{n_id}\n({ratio*100:.0f}%)", fontsize=8.5, fontweight="bold",
                    ha="center", va="bottom", color="#0f172a")

        ax.set_title(title, fontsize=12, fontweight="bold", pad=12, color="#0f172a")
        ax.set_xlim(40, 1030)
        ax.set_ylim(130, 630)
        ax.axis("off")

    # Shared Legend
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], marker='o', color='w', label='Surcharged / Flooded (>=98%)', markerfacecolor='#dc2626', markersize=10),
        Line2D([0], [0], marker='o', color='w', label='Near Capacity (75-97%)', markerfacecolor='#f59e0b', markersize=10),
        Line2D([0], [0], marker='o', color='w', label='Safe Capacity (<75%)', markerfacecolor='#16a34a', markersize=10),
        Line2D([0], [0], color='#10b981', lw=2.5, label='Active Micro-Drainage Diversion')
    ]
    fig.legend(handles=legend_elements, loc="lower center", ncol=4, frameon=True, fontsize=9.5)
    plt.tight_layout(rect=[0, 0.06, 1, 1])
    plt.savefig("outputs/fig1_network_comparison.png", dpi=300)
    print("Saved outputs/fig1_network_comparison.png")

if __name__ == "__main__":
    shutil.copy(BASE_INP, "run_base.inp")
    shutil.copy(BASE_INP, "run_opt.inp")

    base_results = run_scenario("run_base.inp", optimized=False)
    opt_results = run_scenario("run_opt.inp", optimized=True)

    flood_reduction_pct = round(
        ((base_results["total_flood_vol_m3"] - opt_results["total_flood_vol_m3"])
         / max(1.0, base_results["total_flood_vol_m3"])) * 100, 1
    )
    duration_reduction_min = round(
        base_results["max_flood_duration_min"] - opt_results["max_flood_duration_min"], 1
    )

    summary = {
        "baseline_flood_volume_m3": base_results["total_flood_vol_m3"],
        "optimized_flood_volume_m3": opt_results["total_flood_vol_m3"],
        "flood_volume_reduction_pct": flood_reduction_pct,
        "baseline_max_flood_duration_min": base_results["max_flood_duration_min"],
        "optimized_max_flood_duration_min": opt_results["max_flood_duration_min"],
        "duration_saved_min": duration_reduction_min,
        "baseline_peak_outfall_cms": base_results["peak_outfall_cms"],
        "optimized_peak_outfall_cms": opt_results["peak_outfall_cms"]
    }

    with open("outputs/metrics.json", "w") as f:
        json.dump(summary, f, indent=2)

    print("Simulation Summary:", json.dumps(summary, indent=2))
    generate_fig1(base_results, opt_results)
