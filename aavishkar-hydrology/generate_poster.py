import json
import os
import textwrap
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

# 100 cm x 100 cm = 39.37 x 39.37 inches at 300 DPI
FIG_SIZE_IN = 39.37
DPI = 300

# Print-friendly Light Palette (no heavy dark ink blocks)
BG_COLOR = "#ffffff"
CARD_BG = "#f8fafc"
CARD_BORDER = "#cbd5e1"
NAVY = "#0f172a"
BLUE_ACCENT = "#1d4ed8"
BLUE_TINT = "#e0f2fe"
EMERALD = "#047857"
EMERALD_TINT = "#d1fae5"
TEXT_DARK = "#1e293b"
TEXT_MUTED = "#475569"


def draw_card(ax, x, y, w, h, title, title_bg=BLUE_TINT, title_fg=NAVY, accent=BLUE_ACCENT, header_fontsize=30):
    """Draw a light, clean print-friendly card with a soft-tinted header bar."""
    card = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.003,rounding_size=0.008",
        facecolor=CARD_BG, edgecolor=CARD_BORDER, linewidth=2.0, zorder=1
    )
    ax.add_patch(card)

    hdr_h = 0.032
    hdr = FancyBboxPatch(
        (x, y + h - hdr_h), w, hdr_h,
        boxstyle="round,pad=0.003,rounding_size=0.008",
        facecolor=title_bg, edgecolor=CARD_BORDER, linewidth=1.5, zorder=2
    )
    ax.add_patch(hdr)

    # Crisp accent line under header
    ax.plot([x + 0.004, x + w - 0.004], [y + h - hdr_h - 0.002, y + h - hdr_h - 0.002],
            color=accent, linewidth=3.5, zorder=3)

    ax.text(
        x + 0.012, y + h - hdr_h / 2.0, title,
        fontsize=header_fontsize, fontweight="bold", color=title_fg,
        va="center", ha="left", zorder=3
    )
    return y + h - hdr_h - 0.015


def add_bullets(fig, ax, x, y_top, items, wrap_width=44, fontsize=26, line_step=0.0142, item_gap=0.011):
    """Render wrapped lines with bold lead-in labels and generous spacing."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    inv = ax.transData.inverted()

    y = y_top
    for prefix, body in items:
        if prefix:
            t_pre = ax.text(
                x, y, prefix,
                fontsize=fontsize, fontweight="bold", color=NAVY,
                va="top", ha="left", zorder=3
            )
            bbox = t_pre.get_window_extent(renderer=renderer).transformed(inv)
            pre_w = bbox.width + 0.0035

            first_cap = max(14, wrap_width - len(prefix) - 1)
            words = body.split()
            first_line_words = []
            cur_len = 0
            while words and (cur_len + len(words[0]) + (1 if first_line_words else 0) <= first_cap):
                w = words.pop(0)
                first_line_words.append(w)
                cur_len += len(w) + (1 if len(first_line_words) > 1 else 0)

            if first_line_words:
                ax.text(
                    x + pre_w, y, " ".join(first_line_words),
                    fontsize=fontsize, fontweight="normal", color=TEXT_DARK,
                    va="top", ha="left", zorder=3
                )
            y -= line_step

            rest = " ".join(words)
            if rest:
                for line in textwrap.wrap(rest, width=wrap_width):
                    ax.text(
                        x, y, line,
                        fontsize=fontsize, fontweight="normal", color=TEXT_DARK,
                        va="top", ha="left", zorder=3
                    )
                    y -= line_step
        else:
            for line in textwrap.wrap(body, width=wrap_width):
                ax.text(
                    x, y, line,
                    fontsize=fontsize, fontweight="normal", color=TEXT_DARK,
                    va="top", ha="left", zorder=3
                )
                y -= line_step
        y -= item_gap
    return y


def draw_architecture_diagram(ax, x, y, w, h):
    """Draw clean 3-layer System Architecture diagram on light background."""
    layers = [
        ("1. EDGE TELEMETRY", "ESP32 + IP67 Ultrasonic ToF\nDepth & Siltation → PostGIS", "#ffffff", "#0284c7"),
        ("2. ST-GNN INTELLIGENCE", "EPA SWMM 5.2 → GCN + GRU\n15-Min Forecast in 1.17 ms", "#ffffff", "#059669"),
        ("3. ACTUATION & MOBILITY", "Dynamic Orifice Routing +\n3D Safe Ambulance Corridor", "#ffffff", "#d97706"),
    ]
    box_h = (h - 0.042) / 3.0
    for i, (lbl, desc, bg, edge) in enumerate(layers):
        by = y + h - (i + 1) * box_h - i * 0.017
        box = FancyBboxPatch(
            (x + 0.014, by), w - 0.028, box_h,
            boxstyle="round,pad=0.003,rounding_size=0.006",
            facecolor=bg, edgecolor=edge, linewidth=2.8, zorder=3
        )
        ax.add_patch(box)
        ax.text(
            x + w / 2.0, by + box_h * 0.68, lbl,
            fontsize=25.5, fontweight="bold", color=edge,
            ha="center", va="center", zorder=4
        )
        ax.text(
            x + w / 2.0, by + box_h * 0.30, desc,
            fontsize=23.5, color=TEXT_DARK,
            ha="center", va="center", zorder=4
        )
        if i < 2:
            arr = FancyArrowPatch(
                (x + w / 2.0, by - 0.002), (x + w / 2.0, by - 0.015),
                arrowstyle="-|>,head_length=10,head_width=7",
                color=TEXT_MUTED, linewidth=2.8, zorder=4
            )
            ax.add_patch(arr)


def main():
    os.makedirs("outputs", exist_ok=True)
    with open("outputs/metrics.json") as f:
        m = json.load(f)
    with open("outputs/st_gnn_metrics.json") as f:
        gnn = json.load(f)

    fig = plt.figure(figsize=(FIG_SIZE_IN, FIG_SIZE_IN), dpi=DPI, facecolor=BG_COLOR)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=BG_COLOR)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # ---------------- TOP HEADER BANNER (LIGHT & PRINT-FRIENDLY) ----------------
    banner = FancyBboxPatch(
        (0.020, 0.868), 0.960, 0.114,
        boxstyle="round,pad=0.003,rounding_size=0.010",
        facecolor="#f0f9ff", edgecolor="#93c5fd", linewidth=2.5, zorder=1
    )
    ax.add_patch(banner)
    # Top accent stripe
    ax.plot([0.025, 0.975], [0.980, 0.980], color=BLUE_ACCENT, linewidth=6.0, zorder=2)

    ax.text(0.50, 0.962, "AAVISHKAR CONVENTION - 2026",
            fontsize=31, fontweight="bold", color=EMERALD, ha="center", va="center", zorder=2)
    ax.text(0.50, 0.930, "PREDICTIVE URBAN HYDROLOGY & MICRO-DRAINAGE ROUTE OPTIMIZATION",
            fontsize=44, fontweight="bold", color=NAVY, ha="center", va="center", zorder=2)
    ax.text(0.50, 0.899,
            "Real-Time Stormwater Surcharge Forecasting & Dynamic Flow Rerouting Using EPA SWMM & Spatio-Temporal Graph Neural Networks",
            fontsize=26.5, style="italic", color=TEXT_MUTED, ha="center", va="center", zorder=2)

    meta_bar = FancyBboxPatch(
        (0.06, 0.873), 0.88, 0.019,
        boxstyle="round,pad=0.002,rounding_size=0.004",
        facecolor="#ffffff", edgecolor="#cbd5e1", linewidth=1.4, zorder=2
    )
    ax.add_patch(meta_bar)
    ax.text(0.50, 0.8825,
            "Category: Engineering and Technology    |    Slot No.: ____________    |    Level: UG",
            fontsize=26, fontweight="bold", color=NAVY, ha="center", va="center", zorder=3)

    # ---------------- 3-COLUMN GRID (CLEAN WHITESPACE) ----------------
    col1_x, col1_w = 0.020, 0.292
    col2_x, col2_w = 0.326, 0.348
    col3_x, col3_w = 0.688, 0.292

    # === COLUMN 1 (LEFT) ===
    y_cur = draw_card(ax, col1_x, 0.568, col1_w, 0.282, "1. INTRODUCTION & PROBLEM")
    add_bullets(fig, ax, col1_x + 0.012, y_cur, [
        ("• Urban Bottleneck:", "During intense Mumbai monsoons (Sion-Chunabhatti), primary storm drains surcharge while parallel micro-drains stay under-utilized."),
        ("• Static Model Limits:", "Conventional EPA SWMM models are too slow for sub-5-minute real-time control and miss sudden catch-basin siltation."),
        ("• Proposed Solution:", "An Edge-IoT + ST-GNN digital twin forecasting surcharge 15 min ahead, actuating diversion gates, and routing emergency vehicles.")
    ], wrap_width=44, fontsize=26, line_step=0.0145, item_gap=0.011)

    y_cur = draw_card(ax, col1_x, 0.298, col1_w, 0.252, "2. AIM & OBJECTIVES")
    add_bullets(fig, ax, col1_x + 0.012, y_cur, [
        ("• Aim:", "Build a real-time predictive hydrology and automated micro-drainage routing framework for dense urban catchments."),
        ("1.", "Monitor catch-basin depth & dry-baseline siltation drift via ultrasonic nodes."),
        ("2.", "Train a fast ST-GNN surrogate on EPA SWMM 5.2 Dynamic Wave physics."),
        ("3.", "Dynamically actuate diversion orifices without raising outfall peak."),
        ("4.", "Compute live 3D flood-aware safe corridors for emergency response.")
    ], wrap_width=44, fontsize=26, line_step=0.014, item_gap=0.008)

    draw_card(ax, col1_x, 0.022, col1_w, 0.258, "3. SYSTEM ARCHITECTURE",
              title_bg=EMERALD_TINT, title_fg="#065f46", accent=EMERALD)
    draw_architecture_diagram(ax, col1_x, 0.028, col1_w, 0.210)

    # === COLUMN 2 (CENTER — VISUAL HERO) ===
    kpis = [
        (f"-{m['flood_volume_reduction_pct']}%", "Flood Volume\nReduction", "#f0fdf4", "#15803d"),
        (f"{m['duration_saved_min']:.0f} min", "Faster Flood\nClearance", "#f0f9ff", "#0369a1"),
        (f"{gnn['speedup_x']}x", f"AI Speedup\n(R² = {gnn['val_r2']:.2f})", "#fffbeb", "#b45309"),
        (f"{m['optimized_peak_outfall_cms']} CMS", "Peak Outfall\n(vs 2.294 Base)", "#f8fafc", "#0f172a"),
    ]
    kpi_w = (col2_w - 0.024) / 4.0
    for i, (val, lbl, bg, fg) in enumerate(kpis):
        kx = col2_x + i * (kpi_w + 0.008)
        kbox = FancyBboxPatch(
            (kx, 0.778), kpi_w, 0.072,
            boxstyle="round,pad=0.003,rounding_size=0.006",
            facecolor=bg, edgecolor=fg, linewidth=2.2, zorder=2
        )
        ax.add_patch(kbox)
        ax.text(kx + kpi_w / 2.0, 0.825, val, fontsize=30, fontweight="bold", color=fg, ha="center", va="center", zorder=3)
        ax.text(kx + kpi_w / 2.0, 0.794, lbl, fontsize=20.5, fontweight="bold", color=TEXT_DARK, ha="center", va="center", zorder=3)

    # Fig. 1
    draw_card(ax, col2_x, 0.528, col2_w, 0.236, "FIG. 1: SWMM BASELINE VS. ACTIVE MICRO-ROUTING", header_fontsize=27)
    img1 = mpimg.imread("outputs/fig1_network_comparison.png")
    ax_f1 = fig.add_axes([col2_x + 0.010, 0.558, col2_w - 0.020, 0.164])
    ax_f1.imshow(img1)
    ax_f1.axis("off")
    ax.text(col2_x + col2_w / 2.0, 0.542,
            f"Flood volume cut {m['baseline_flood_volume_m3']:,.1f} → {m['optimized_flood_volume_m3']:,.1f} m³; continuity error < 0.06%.",
            fontsize=21, fontweight="bold", color=TEXT_MUTED, ha="center", va="center", zorder=3)

    # Fig. 2
    draw_card(ax, col2_x, 0.275, col2_w, 0.238, "FIG. 2: ST-GNN SURCHARGE FORECAST VALIDATION", header_fontsize=27)
    img2 = mpimg.imread("outputs/fig2_st_gnn_validation.png")
    ax_f2 = fig.add_axes([col2_x + 0.010, 0.305, col2_w - 0.020, 0.166])
    ax_f2.imshow(img2)
    ax_f2.axis("off")
    ax.text(col2_x + col2_w / 2.0, 0.289,
            f"100 synthetic storms: {gnn['stgnn_avg_ms']} ms inference vs {gnn['swmm_avg_ms']} ms SWMM (MAE = {gnn['val_mae_ratio']:.3f}).",
            fontsize=21, fontweight="bold", color=TEXT_MUTED, ha="center", va="center", zorder=3)

    # Fig. 3
    draw_card(ax, col2_x, 0.022, col2_w, 0.238, "FIG. 3: 3D EMERGENCY SAFE ROUTE (J1 → J8)",
              title_bg=EMERALD_TINT, title_fg="#065f46", accent=EMERALD, header_fontsize=27)
    img3 = mpimg.imread("outputs/fig3_emergency_3d_map.png")
    ax_f3 = fig.add_axes([col2_x + 0.010, 0.055, col2_w - 0.020, 0.164])
    ax_f3.imshow(img3)
    ax_f3.axis("off")
    ax.text(col2_x + col2_w / 2.0, 0.037,
            "Live 3D surcharge twin dynamically reroutes ambulances around flooded junctions.",
            fontsize=21, fontweight="bold", color=TEXT_MUTED, ha="center", va="center", zorder=3)

    # === COLUMN 3 (RIGHT) ===
    y_cur = draw_card(ax, col3_x, 0.498, col3_w, 0.352, "4. MULTI-DIMENSIONAL IMPACT")
    add_bullets(fig, ax, col3_x + 0.012, y_cur, [
        ("• Civic & Social:", "Prevents chronic road inundation at Sion-Chunabhatti transit chokepoints and keeps ambulance corridors open during cloudbursts."),
        ("• Economic:", "Avoids crores in road excavation and pipe-widening by unlocking spare capacity in existing parallel micro-drains."),
        ("• Environmental:", "Early siltation detection prevents drain choking; detention throttling against Mahim Creek tide (2.55 m) cuts peak outfall 2.294 → 2.198 CMS.")
    ], wrap_width=44, fontsize=26, line_step=0.015, item_gap=0.014)

    y_cur = draw_card(ax, col3_x, 0.258, col3_w, 0.224, "5. CONCLUSION & FUTURE SCOPE",
                      title_bg=EMERALD_TINT, title_fg="#065f46", accent=EMERALD)
    add_bullets(fig, ax, col3_x + 0.012, y_cur, [
        ("• Validated Twin:", f"EPA SWMM 5.2 (<0.06% continuity error) + GCN-GRU achieves {gnn['speedup_x']}x speedup (R² = {gnn['val_r2']:.2f})."),
        ("• Zero Penalty:", f"Active routing cuts flood volume by {m['flood_volume_reduction_pct']}% and saves {m['duration_saved_min']:.0f} min with lower peak outfall."),
        ("• Future Scope:", "Solar LoRaWAN ultrasonic nodes across BMC Ward F/North and PLC pump-station integration.")
    ], wrap_width=44, fontsize=26, line_step=0.0145, item_gap=0.009)

    y_cur = draw_card(ax, col3_x, 0.022, col3_w, 0.220, "6. REFERENCES")
    add_bullets(fig, ax, col3_x + 0.012, y_cur, [
        ("[1]", "Rossman, L. A., Storm Water Management Model User's Manual v5.2, U.S. EPA, 2022."),
        ("[2]", "BMC, BRIMSTOWAD & Ward F/North Stormwater Drainage Master Plan, Mumbai."),
        ("[3]", "Bentivoglio, R. et al., 'Deep Learning Methods for Flood Mapping,' HESS, 26, 2022."),
        ("[4]", "OpenStreetMap Contributors & Copernicus DEM GLO-30 Geospatial Datasets, 2025.")
    ], wrap_width=45, fontsize=25.5, line_step=0.014, item_gap=0.008)

    pdf_path = "outputs/aavishkar_2026_poster.pdf"
    png_path = "outputs/aavishkar_2026_poster.png"
    fig.savefig(pdf_path, dpi=DPI, facecolor=BG_COLOR)
    fig.savefig(png_path, dpi=DPI, facecolor=BG_COLOR)
    print(f"Saved light print-ready {pdf_path} and {png_path}")


if __name__ == "__main__":
    main()
