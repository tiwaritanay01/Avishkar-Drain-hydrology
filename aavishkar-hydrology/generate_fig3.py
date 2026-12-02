import os
import networkx as nx
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
from matplotlib.lines import Line2D
from run_optimization import run_scenario, BASE_INP, COORDS, EDGES, DIVERSION_EDGES

MAX_DEPTHS = {
    "J1": 2.2, "J2": 2.0, "J3": 1.9, "J4": 2.1, "J5": 2.2,
    "J6": 2.4, "J7": 2.4, "J8": 2.5, "DET_Basin": 3.0, "OUT_MahimCreek": 3.0,
}

# Custom clean label offsets (dx, dy, dz) in plot units so zero labels overlap
LABEL_OFFSETS = {
    "J1": (-45, 35, 10),
    "J2": (0, 40, 12),
    "J3": (45, 35, 10),
    "J4": (45, 30, 10),
    "J5": (45, 15, 10),
    "J6": (-55, -35, 10),
    "J7": (0, -45, 12),
    "J8": (35, -35, 10),
    "DET_Basin": (-50, 25, 14),
    "OUT_MahimCreek": (55, -20, 12),
}


def compute_safe_route(ratios):
    G = nx.Graph()
    for u, v in EDGES + DIVERSION_EDGES:
        # Penalize edges proportional to max surcharge of endpoints so route prefers safer corridors
        w = 1.0 + (10.0 if ratios[u] >= 0.98 else 0.0) + (10.0 if ratios[v] >= 0.98 else 0.0)
        G.add_edge(u, v, weight=w)
    return nx.shortest_path(G, source="J1", target="J8", weight="weight")


def main():
    os.makedirs("outputs", exist_ok=True)
    opt_res = run_scenario(BASE_INP, optimized=True)
    ratios = {nid: opt_res["max_depths"][nid] / MAX_DEPTHS[nid] for nid in COORDS}
    safe_path = compute_safe_route(ratios)

    fig = plt.figure(figsize=(12.5, 5.6), dpi=300, facecolor="#ffffff")
    ax = fig.add_subplot(111, projection="3d", facecolor="#ffffff", computed_zorder=False)
    fig.subplots_adjust(left=0.0, right=1.0, top=0.90, bottom=0.12)

    # Use well-spaced schematic coordinates (meters-like grid)
    pos = {n: (float(x), float(y)) for n, (x, y) in COORDS.items()}

    # Subtle ground grid
    gx = np.linspace(40, 1020, 10)
    gy = np.linspace(140, 600, 8)
    GX, GY = np.meshgrid(gx, gy)
    ax.plot_wireframe(GX, GY, np.zeros_like(GX), color="#e2e8f0", linewidth=0.7, alpha=0.85)

    # Drainage conduits
    for u, v in EDGES:
        x1, y1 = pos[u]
        x2, y2 = pos[v]
        c = "#0284c7" if u in ["J6", "J7", "DET_Basin"] else "#94a3b8"
        ax.plot([x1, x2], [y1, y2], [1, 1], color=c, lw=2.5, alpha=0.9, zorder=2)

    for u, v in DIVERSION_EDGES:
        x1, y1 = pos[u]
        x2, y2 = pos[v]
        ax.plot([x1, x2], [y1, y2], [2, 2], color="#059669", lw=3.0, linestyle="--", alpha=0.95, zorder=3)

    # Safe emergency route overlay (elevated amber corridor)
    rx = [pos[n][0] for n in safe_path]
    ry = [pos[n][1] for n in safe_path]
    rz = [6.0] * len(safe_path)
    ax.plot(rx, ry, rz, color="#d97706", lw=4.5, zorder=10)

    # 3D Surcharge Columns (compact height so bars never occlude neighbors)
    for nid, (x, y) in pos.items():
        r = ratios[nid]
        h = max(8.0, r * 48.0)
        if r >= 0.98:
            col = "#dc2626"
        elif r >= 0.75:
            col = "#f59e0b"
        else:
            col = "#16a34a"
        ax.bar3d(x - 16, y - 16, 0, 32, 32, h, color=col, alpha=0.9, edgecolor="#1e293b", linewidth=0.6, zorder=5)

        dx, dy, dz = LABEL_OFFSETS[nid]
        lx, ly, lz = x + dx, y + dy, h + dz
        ax.plot([x, lx], [y, ly], [h, lz], color="#64748b", lw=0.9, alpha=0.8, zorder=6)
        short_name = "DET" if nid == "DET_Basin" else ("OUT" if nid == "OUT_MahimCreek" else nid)
        ax.text(
            lx, ly, lz, f"{short_name} ({r*100:.0f}%)",
            color="#0f172a", fontsize=8.5, fontweight="bold",
            ha="center", va="center", zorder=12,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#ffffff", edgecolor="#cbd5e1", alpha=0.95)
        )

    ax.set_title(
        "Sion-Chunabhatti 3D Surcharge Twin & Safe Emergency Corridor (J1 → J8)",
        color="#0f172a", fontsize=13, fontweight="bold", pad=6
    )
    ax.view_init(elev=38, azim=-72)
    ax.set_box_aspect((2.0, 1.15, 0.62))
    ax.set_xlim(30, 1040)
    ax.set_ylim(130, 610)
    ax.set_zlim(0, 105)
    ax.set_axis_off()

    legend_handles = [
        Line2D([0], [0], color="#d97706", lw=4, label=f"Emergency Route ({' → '.join(safe_path)})"),
        Line2D([0], [0], color="#059669", lw=2.8, ls="--", label="Active Micro-Drainage Diversion"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor="#dc2626", markersize=9, lw=0, label="Surcharged (≥98%)"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor="#16a34a", markersize=9, lw=0, label="Safe (<75%)"),
    ]
    ax.legend(handles=legend_handles, loc="lower center", bbox_to_anchor=(0.5, -0.02), ncol=4,
              frameon=True, facecolor="#f8fafc", edgecolor="#cbd5e1", labelcolor="#0f172a", fontsize=8.5)

    plt.savefig("outputs/fig3_emergency_3d_map.png", dpi=300, facecolor="#ffffff", bbox_inches="tight", pad_inches=0.12)
    print("Saved clean outputs/fig3_emergency_3d_map.png")


if __name__ == "__main__":
    main()
