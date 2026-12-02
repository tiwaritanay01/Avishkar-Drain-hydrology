import json
import os
import textwrap
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.patches import (
    FancyBboxPatch, FancyArrowPatch, Circle, Polygon, Rectangle, Wedge
)

# 100 cm x 100 cm = 39.37 x 39.37 inches at 300 DPI
FIG_SIZE = 39.37
DPI = 300

# Print-friendly Light Academic Palette
BG = "#ffffff"
CARD_BG = "#f8fafc"
BORDER = "#cbd5e1"
NAVY = "#0f172a"
BLUE = "#1d4ed8"
BLUE_LIGHT = "#dbeafe"
BLUE_MID = "#0284c7"
EMERALD = "#047857"
EMERALD_LIGHT = "#d1fae5"
AMBER = "#b45309"
AMBER_LIGHT = "#fef3c7"
RED = "#dc2626"
RED_LIGHT = "#fee2e2"
TEXT = "#1e293b"
MUTED = "#475569"


def draw_vector_emblem_left(ax, cx, cy, r=0.028):
    """Vector hydrology + gear/wave emblem (no emojis)."""
    outer = Circle((cx, cy), r, facecolor="#eff6ff", edgecolor=BLUE, linewidth=2.5, zorder=3)
    ax.add_patch(outer)
    # Water wave bands
    for dy, col in [(-0.008, BLUE_MID), (0.001, BLUE), (0.010, EMERALD)]:
        xs = np.linspace(cx - r * 0.65, cx + r * 0.65, 40)
        ys = cy + dy + 0.003 * np.sin((xs - cx) * 160)
        ax.plot(xs, ys, color=col, linewidth=3.2, solid_capstyle="round", zorder=4)
    # Motion chevron above waves
    ax.annotate("", xy=(cx + r * 0.55, cy + r * 0.45), xytext=(cx - r * 0.55, cy + r * 0.45),
                arrowprops=dict(arrowstyle="-|>,head_length=8,head_width=5", color=EMERALD, lw=2.5), zorder=5)


def draw_vector_emblem_right(ax, cx, cy, r=0.028):
    """Vector GNN graph-routing emblem (no emojis)."""
    outer = Circle((cx, cy), r, facecolor="#ecfdf5", edgecolor=EMERALD, linewidth=2.5, zorder=3)
    ax.add_patch(outer)
    pts = [
        (cx - r * 0.48, cy + r * 0.28),
        (cx, cy + r * 0.45),
        (cx + r * 0.48, cy + r * 0.20),
        (cx - r * 0.30, cy - r * 0.35),
        (cx + r * 0.35, cy - r * 0.35),
    ]
    edges = [(0, 1), (1, 2), (0, 3), (1, 3), (1, 4), (2, 4), (3, 4)]
    for i, j in edges:
        ax.plot([pts[i][0], pts[j][0]], [pts[i][1], pts[j][1]], color=BLUE_MID, lw=2.0, zorder=4)
    for idx, (px, py) in enumerate(pts):
        col = RED if idx == 1 else (EMERALD if idx in (3, 4) else BLUE)
        ax.add_patch(Circle((px, py), r * 0.14, facecolor=col, edgecolor="#ffffff", lw=1.2, zorder=5))


def draw_section_card(ax, x, y, w, h, title, hdr_bg=BLUE_LIGHT, accent=BLUE, title_fs=26):
    card = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.002,rounding_size=0.007",
        facecolor=CARD_BG, edgecolor=BORDER, linewidth=1.8, zorder=1
    )
    ax.add_patch(card)
    hdr_h = 0.027
    hdr = FancyBboxPatch(
        (x, y + h - hdr_h), w, hdr_h,
        boxstyle="round,pad=0.002,rounding_size=0.007",
        facecolor=hdr_bg, edgecolor=BORDER, linewidth=1.4, zorder=2
    )
    ax.add_patch(hdr)
    ax.plot([x + 0.003, x + w - 0.003], [y + h - hdr_h - 0.001, y + h - hdr_h - 0.001],
            color=accent, linewidth=3.2, zorder=3)
    ax.text(x + 0.010, y + h - hdr_h / 2.0, title,
            fontsize=title_fs, fontweight="bold", color=NAVY, va="center", ha="left", zorder=4)
    return y + h - hdr_h - 0.011


def draw_bold_bullets(fig, ax, x, y_top, items, wrap_w=49, fs=20.5, line_step=0.0118, gap=0.0075):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    inv = ax.transData.inverted()
    y = y_top
    for prefix, body in items:
        # Small vector square bullet
        ax.add_patch(Rectangle((x, y - 0.0068), 0.0045, 0.0045, facecolor=BLUE_MID, edgecolor="none", zorder=3))
        tx = x + 0.0085
        if prefix:
            t_pre = ax.text(tx, y, prefix, fontsize=fs, fontweight="bold", color=NAVY, va="top", ha="left", zorder=3)
            pre_w = t_pre.get_window_extent(renderer=renderer).transformed(inv).width + 0.003
            first_cap = max(14, wrap_w - len(prefix) - 2)
            words = body.split()
            fl = []
            cl = 0
            while words and (cl + len(words[0]) + (1 if fl else 0) <= first_cap):
                w = words.pop(0)
                fl.append(w)
                cl += len(w) + (1 if len(fl) > 1 else 0)
            if fl:
                ax.text(tx + pre_w, y, " ".join(fl), fontsize=fs, color=TEXT, va="top", ha="left", zorder=3)
            y -= line_step
            rest = " ".join(words)
            if rest:
                for line in textwrap.wrap(rest, width=wrap_w):
                    ax.text(tx, y, line, fontsize=fs, color=TEXT, va="top", ha="left", zorder=3)
                    y -= line_step
        else:
            for line in textwrap.wrap(body, width=wrap_w):
                ax.text(tx, y, line, fontsize=fs, color=TEXT, va="top", ha="left", zorder=3)
                y -= line_step
        y -= gap
    return y


def draw_stage_vector_graphic(ax, stage_idx, x, y, w, h):
    """Crisp vector + motion illustrations for the 5 top pipeline cards (zero emojis)."""
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.001,rounding_size=0.004",
                         facecolor="#ffffff", edgecolor="#e2e8f0", linewidth=1.2, zorder=3)
    ax.add_patch(box)
    cx, cy = x + w / 2.0, y + h / 2.0

    if stage_idx == 1:
        # Rain + Surcharged vs Spare pipe
        for rx in np.linspace(x + w * 0.18, x + w * 0.45, 4):
            ax.plot([rx, rx - 0.004], [y + h * 0.86, y + h * 0.68], color=BLUE_MID, lw=2.0, zorder=4)
        # Left overloaded tank
        ax.add_patch(Rectangle((x + w * 0.12, y + h * 0.16), w * 0.34, h * 0.42, fc=RED_LIGHT, ec=RED, lw=1.6, zorder=4))
        ax.add_patch(Rectangle((x + w * 0.12, y + h * 0.16), w * 0.34, h * 0.36, fc="#ef4444", alpha=0.75, zorder=4))
        ax.text(x + w * 0.29, y + h * 0.08, "SURCHARGE", fontsize=12.5, fontweight="bold", color=RED, ha="center", va="center", zorder=5)
        # Right spare tank
        ax.add_patch(Rectangle((x + w * 0.54, y + h * 0.16), w * 0.34, h * 0.42, fc=EMERALD_LIGHT, ec=EMERALD, lw=1.6, zorder=4))
        ax.add_patch(Rectangle((x + w * 0.54, y + h * 0.16), w * 0.34, h * 0.12, fc="#10b981", alpha=0.75, zorder=4))
        ax.text(x + w * 0.71, y + h * 0.08, "SPARE ROOM", fontsize=12.5, fontweight="bold", color=EMERALD, ha="center", va="center", zorder=5)

    elif stage_idx == 2:
        # SWMM network graph with vector nodes + flow motion arrows
        pts = [(x + w * 0.20, y + h * 0.68), (x + w * 0.45, y + h * 0.58),
               (x + w * 0.72, y + h * 0.55), (x + w * 0.38, y + h * 0.30), (x + w * 0.68, y + h * 0.28)]
        for i, j in [(0, 1), (1, 2), (1, 3), (3, 4), (4, 2)]:
            ax.annotate("", xy=pts[j], xytext=pts[i],
                        arrowprops=dict(arrowstyle="-|>,head_length=5,head_width=3", color=BLUE_MID, lw=1.8), zorder=4)
        for idx, (px, py) in enumerate(pts):
            ax.add_patch(Circle((px, py), 0.0055, fc=RED if idx == 1 else BLUE, ec="#ffffff", lw=1.0, zorder=5))
        ax.text(cx, y + h * 0.11, "EPA SWMM 5.2 · Dynamic-Wave", fontsize=13, fontweight="bold", color=NAVY, ha="center", va="center", zorder=5)

    elif stage_idx == 3:
        # Diversion gate motion diagram J2 -> J6
        ax.add_patch(Circle((x + w * 0.22, y + h * 0.58), 0.011, fc=RED_LIGHT, ec=RED, lw=2.0, zorder=4))
        ax.text(x + w * 0.22, y + h * 0.58, "J2", fontsize=14, fontweight="bold", color=RED, ha="center", va="center", zorder=5)
        ax.add_patch(Circle((x + w * 0.78, y + h * 0.58), 0.011, fc=EMERALD_LIGHT, ec=EMERALD, lw=2.0, zorder=4))
        ax.text(x + w * 0.78, y + h * 0.58, "J6", fontsize=14, fontweight="bold", color=EMERALD, ha="center", va="center", zorder=5)
        # Gate symbol + motion arrow
        ax.add_patch(Rectangle((cx - 0.008, y + h * 0.46), 0.016, h * 0.24, fc=AMBER_LIGHT, ec=AMBER, lw=1.6, zorder=4))
        ax.text(cx, y + h * 0.58, "GATE", fontsize=11.5, fontweight="bold", color=AMBER, ha="center", va="center", zorder=5)
        ax.annotate("", xy=(x + w * 0.68, y + h * 0.30), xytext=(x + w * 0.30, y + h * 0.30),
                    arrowprops=dict(arrowstyle="-|>,head_length=7,head_width=4", color=EMERALD, lw=2.6), zorder=5)
        ax.text(cx, y + h * 0.11, "DIVERSION CONTROL", fontsize=12, fontweight="bold", color=EMERALD, ha="center", va="center", zorder=5)

    elif stage_idx == 4:
        # GCN + GRU block + +15 min forecast curve
        ax.add_patch(FancyBboxPatch((x + w * 0.08, y + h * 0.55), w * 0.34, h * 0.26, boxstyle="round,pad=0.001,rounding_size=0.003",
                                    fc=BLUE_LIGHT, ec=BLUE, lw=1.5, zorder=4))
        ax.text(x + w * 0.25, y + h * 0.68, "GCN [7]", fontsize=13.5, fontweight="bold", color=NAVY, ha="center", va="center", zorder=5)
        ax.add_patch(FancyBboxPatch((x + w * 0.08, y + h * 0.22), w * 0.34, h * 0.26, boxstyle="round,pad=0.001,rounding_size=0.003",
                                    fc=EMERALD_LIGHT, ec=EMERALD, lw=1.5, zorder=4))
        ax.text(x + w * 0.25, y + h * 0.35, "GRU [8]", fontsize=13.5, fontweight="bold", color=NAVY, ha="center", va="center", zorder=5)
        # Forecast curve
        xs = np.linspace(x + w * 0.50, x + w * 0.90, 25)
        ys = y + h * 0.32 + h * 0.42 * np.exp(-((xs - (x + w * 0.70)) / (w * 0.14)) ** 2)
        ax.plot(xs, ys, color=AMBER, lw=2.4, zorder=4)
        ax.text(x + w * 0.70, y + h * 0.14, "+15 MIN FORECAST", fontsize=12, fontweight="bold", color=AMBER, ha="center", va="center", zorder=5)

    elif stage_idx == 5:
        # Before vs After flood volume drop bars + downward motion arrow
        ax.add_patch(Rectangle((x + w * 0.18, y + h * 0.20), w * 0.20, h * 0.64, fc=RED, alpha=0.85, zorder=4))
        ax.add_patch(Rectangle((x + w * 0.62, y + h * 0.20), w * 0.20, h * 0.36, fc=EMERALD, alpha=0.90, zorder=4))
        ax.annotate("", xy=(x + w * 0.58, y + h * 0.52), xytext=(x + w * 0.42, y + h * 0.74),
                    arrowprops=dict(arrowstyle="-|>,head_length=7,head_width=4", color=EMERALD, lw=2.6), zorder=5)
        ax.text(x + w * 0.28, y + h * 0.10, "3,121 m³", fontsize=12.5, fontweight="bold", color=RED, ha="center", va="center", zorder=5)
        ax.text(x + w * 0.72, y + h * 0.10, "1,762 m³ (-43.5%)", fontsize=12.5, fontweight="bold", color=EMERALD, ha="center", va="center", zorder=5)


def draw_fig1_network(ax, x, y, w, h):
    """Draw FIG. 1: BEFORE vs AFTER network comparison cleanly as vector graphics."""
    sub_w = (w - 0.012) / 2.0
    panels = [
        ("A. BEFORE: NO CONTROL", False, x),
        ("B. AFTER: DIVERSION CONTROL", True, x + sub_w + 0.012)
    ]
    coords = {
        "J1": (0.10, 0.72), "J2": (0.28, 0.64), "J3": (0.48, 0.55), "J4": (0.48, 0.85),
        "J5": (0.68, 0.55), "J6": (0.28, 0.24), "J7": (0.50, 0.20), "J8": (0.78, 0.42),
        "DET": (0.50, 0.38), "OUT": (0.93, 0.42)
    }
    edges = [
        ("J1", "J2"), ("J2", "J3"), ("J3", "J5"), ("J4", "J3"),
        ("J5", "J8"), ("J6", "J7"), ("J7", "J8"), ("J8", "OUT"), ("DET", "J7")
    ]
    base_pct = {"J1": 133, "J2": 174, "J3": 158, "J4": 121, "J5": 75, "J6": 100, "J7": 29, "J8": 28, "DET": 13, "OUT": 17}
    opt_pct = {"J1": 118, "J2": 152, "J3": 125, "J4": 106, "J5": 63, "J6": 100, "J7": 40, "J8": 28, "DET": 62, "OUT": 17}

    for title, is_opt, px0 in panels:
        box = FancyBboxPatch((px0, y), sub_w, h, boxstyle="round,pad=0.001,rounding_size=0.004",
                             facecolor="#ffffff", edgecolor="#e2e8f0", lw=1.2, zorder=2)
        ax.add_patch(box)
        ax.text(px0 + sub_w / 2.0, y + h - 0.012, title, fontsize=18.5, fontweight="bold", color=NAVY, ha="center", va="center", zorder=3)

        def map_pt(nx, ny):
            return px0 + 0.012 + nx * (sub_w - 0.024), y + 0.015 + ny * (h - 0.036)

        for u, v in edges:
            x1, y1 = map_pt(*coords[u])
            x2, y2 = map_pt(*coords[v])
            col = BLUE_MID if (is_opt and u in ("J6", "J7", "DET")) else "#94a3b8"
            ax.plot([x1, x2], [y1, y2], color=col, lw=2.2, zorder=3)

        if is_opt:
            for u, v, lbl in [("J2", "J6", "orifice 1"), ("J3", "DET", "orifice 2")]:
                x1, y1 = map_pt(*coords[u])
                x2, y2 = map_pt(*coords[v])
                ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                            arrowprops=dict(arrowstyle="-|>,head_length=7,head_width=4", color=EMERALD, lw=2.6, ls="--"), zorder=4)
                ax.text((x1 + x2) / 2.0 - 0.012, (y1 + y2) / 2.0, lbl, fontsize=13.5, fontweight="bold", color=EMERALD, ha="right", va="center", zorder=5)

        pcts = opt_pct if is_opt else base_pct
        for nid, (nx, ny) in coords.items():
            cx, cy = map_pt(nx, ny)
            p = pcts[nid]
            col = RED if p >= 100 else (BLUE_MID if nid in ("DET", "OUT") else EMERALD)
            if nid in ("DET", "OUT"):
                ax.add_patch(Rectangle((cx - 0.0055, cy - 0.0055), 0.011, 0.011, fc=col, ec="#ffffff", lw=1.2, zorder=5))
            else:
                ax.add_patch(Circle((cx, cy), 0.0062, fc=col, ec="#ffffff", lw=1.2, zorder=5))
            dy = -0.013 if nid in ("J6", "J7", "DET") else 0.012
            ax.text(cx, cy + dy, f"{nid}\n{p}%", fontsize=13.5, fontweight="bold", color=NAVY, ha="center", va="center", zorder=6)


def draw_fig3_bars(fig, ax_rect):
    """Draw FIG. 3: Peak Surcharge per Junction grouped bar chart."""
    ax_b = fig.add_axes(ax_rect, facecolor="#ffffff")
    nodes = ["J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8", "DET", "OUT"]
    before = [133, 174, 158, 121, 75, 100, 29, 28, 13, 17]
    after = [118, 152, 125, 106, 63, 100, 40, 28, 62, 17]
    x = np.arange(len(nodes))
    w = 0.36
    b1 = ax_b.bar(x - w / 2, before, w, label="Before", color="#94a3b8", edgecolor="#475569", linewidth=0.7)
    b2 = ax_b.bar(x + w / 2, after, w, label="After control", color=BLUE_MID, edgecolor=NAVY, linewidth=0.7)
    ax_b.axhline(100, color=RED, linestyle="--", linewidth=1.6, label="100% = flooding threshold")
    for bar in list(b1) + list(b2):
        hv = bar.get_height()
        ax_b.text(bar.get_x() + bar.get_width() / 2, hv + 3, f"{hv}", ha="center", va="bottom", fontsize=11.5, fontweight="bold", color=NAVY)
    ax_b.set_xticks(x)
    ax_b.set_xticklabels(nodes, fontsize=13, fontweight="bold", color=NAVY)
    ax_b.set_ylim(0, 205)
    ax_b.set_ylabel("Peak depth ÷ max depth (%)", fontsize=13, fontweight="bold", color=NAVY)
    ax_b.tick_params(axis="y", labelsize=12)
    ax_b.legend(loc="upper right", ncol=3, fontsize=11.5, frameon=True, facecolor="#f8fafc")
    ax_b.grid(axis="y", alpha=0.25)


def main():
    os.makedirs("outputs", exist_ok=True)
    fig = plt.figure(figsize=(FIG_SIZE, FIG_SIZE), dpi=DPI, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=BG)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # ---------------- 1. TOP HEADER BANNER WITH VECTOR EMBLEMS ----------------
    banner = FancyBboxPatch((0.018, 0.888), 0.964, 0.098, boxstyle="round,pad=0.002,rounding_size=0.008",
                            fc="#f0f9ff", ec="#93c5fd", lw=2.2, zorder=1)
    ax.add_patch(banner)
    ax.plot([0.022, 0.978], [0.984, 0.984], color=BLUE, lw=5.5, zorder=2)

    draw_vector_emblem_left(ax, 0.062, 0.937, r=0.032)
    draw_vector_emblem_right(ax, 0.938, 0.937, r=0.032)

    ax.text(0.50, 0.969, "AAVISHKAR CONVENTION – 2026", fontsize=28, fontweight="bold", color=EMERALD, ha="center", va="center", zorder=3)
    ax.text(0.50, 0.941, "PREDICTIVE URBAN HYDROLOGY & MICRO-DRAINAGE CONTROL", fontsize=41, fontweight="bold", color=NAVY, ha="center", va="center", zorder=3)
    ax.text(0.50, 0.916, "SWMM-based hydraulic simulation, graph neural network forecasting and rule-based diversion for a Mumbai-inspired urban drainage network",
            fontsize=21, style="italic", color=MUTED, ha="center", va="center", zorder=3)
    ax.text(0.50, 0.896, "Category: Engineering and Technology   |   Slot No.: ____________   |   Level: UG",
            fontsize=21.5, fontweight="bold", color=NAVY, ha="center", va="center", zorder=3)

    # ---------------- 2. HOW THE SYSTEM WORKS (5-STAGE VECTOR + MOTION STRIP) ----------------
    strip = FancyBboxPatch((0.018, 0.658), 0.964, 0.222, boxstyle="round,pad=0.002,rounding_size=0.007",
                           fc="#f8fafc", ec=BORDER, lw=1.8, zorder=1)
    ax.add_patch(strip)
    ax.text(0.028, 0.867, "HOW THE SYSTEM WORKS — FROM RAINFALL TO FLOOD REDUCTION  (simulated network, not field-deployed)",
            fontsize=23.5, fontweight="bold", color=NAVY, va="center", ha="left", zorder=3)

    stages = [
        ("1", "THE PROBLEM: HEAVY RAINFALL", "During heavy rain, some junctions receive more water than they can carry. Water collects on the road while a connected drain may still have spare room.", BLUE_LIGHT),
        ("2", "THE NETWORK IS OBSERVED", "Drains are modelled as connected pipes and junctions (SWMM [1]). Estimates depth and flow at each junction. Simulated state only.", BLUE_LIGHT),
        ("3", "A DIVERSION OPPORTUNITY", "Rule-based controller opens an orifice only if the receiving junction has room. Reads SWMM depths, not the GCN+GRU forecast.", EMERALD_LIGHT),
        ("4", "A SEPARATE MODEL FORECASTS", "GCN [7] learns spatial links; GRU [8] learns temporal change. Forecasts surcharge 15 min ahead on synthetic storms.", AMBER_LIGHT),
        ("5", "THE RESULT: LESS FLOODING", "Simulated flood volume fell 43.5% (3,121 → 1,762 m³), longest flooding 51 → 34 min, peak outfall −4.2%. Local diversion has limits.", EMERALD_LIGHT),
    ]
    sw = (0.944 - 0.048) / 5.0
    for idx, (num, stitle, sdesc, sbg) in enumerate(stages):
        sx = 0.028 + idx * (sw + 0.012)
        scard = FancyBboxPatch((sx, 0.720), sw, 0.136, boxstyle="round,pad=0.001,rounding_size=0.005",
                               fc="#ffffff", ec=BORDER, lw=1.4, zorder=2)
        ax.add_patch(scard)
        ax.add_patch(FancyBboxPatch((sx, 0.834), sw, 0.022, boxstyle="round,pad=0.001,rounding_size=0.004",
                                    fc=sbg, ec=BORDER, lw=1.0, zorder=3))
        ax.text(sx + 0.006, 0.845, f"{num}. {stitle}", fontsize=15.5, fontweight="bold", color=NAVY, va="center", ha="left", zorder=4)
        draw_stage_vector_graphic(ax, idx + 1, sx + 0.006, 0.772, sw - 0.012, 0.056)
        ax.text(sx + 0.006, 0.766, "\n".join(textwrap.wrap(sdesc, width=32)),
                fontsize=14.5, color=TEXT, va="top", ha="left", zorder=4)
        if idx < 4:
            # Double-chevron motion arrow between stages
            ax.annotate("", xy=(sx + sw + 0.011, 0.790), xytext=(sx + sw + 0.001, 0.790),
                        arrowprops=dict(arrowstyle="-|>,head_length=7,head_width=4.5", color=BLUE, lw=2.5), zorder=5)

    ax.text(0.028, 0.706, "CONTROL RULES (stage 3):  Junction depth > 55% of max depth  ·  Receiving node has spare capacity  ·  Detention outlet throttled when trunk flow > 2.2 m³/s",
            fontsize=16, fontweight="bold", color=NAVY, va="center", ha="left", zorder=3)
    ax.text(0.028, 0.688, "CONTROL BRANCH (BUILT):  RAINFALL → DRAINS OVERLOAD → SWMM SIMULATES FLOW → RULES FIND FEASIBLE DIVERSION → WATER USES SPARE CAPACITY → LESS FLOODING",
            fontsize=15, fontweight="bold", color=EMERALD, va="center", ha="left", zorder=3)
    ax.text(0.028, 0.671, "FORECAST BRANCH (TESTED SEPARATELY):  SIMULATED STORMS → GCN [7] + GRU [8] → 15-MIN SURCHARGE FORECAST → TESTED ON HELD-OUT STORMS  ⇢  PROPOSED: PREDICTIVE CONTROL",
            fontsize=15, fontweight="bold", color=AMBER, va="center", ha="left", zorder=3)

    # ---------------- 3. THREE-COLUMN BODY (BALANCED & COMFORTABLE) ----------------
    c1_x, c1_w = 0.018, 0.282
    c2_x, c2_w = 0.312, 0.376
    c3_x, c3_w = 0.700, 0.282

    # === COLUMN 1 (LEFT) ===
    y_cur = draw_section_card(ax, c1_x, 0.452, c1_w, 0.196, "1. PROBLEM & RESEARCH GAP")
    draw_bold_bullets(fig, ax, c1_x + 0.009, y_cur, [
        ("Recurring problem:", "Sion, Hindmata and Chunabhatti–Kurla keep waterlogging."),
        ("Local overload:", "In intense rain some junctions surcharge while a connected drain still has spare capacity."),
        ("Why simulation alone lags:", "Repeated hydraulic runs are costly on large networks, so a fast forecaster is worth testing."),
        ("What exists:", "iFLOWS-Mumbai warns 6–72 h ahead [5]. GNN surrogates [2, 3] and SWMM RTC [4, 6] are published separately."),
        ("Gap tested here:", "An open bench joining SWMM, rule-based diversion and a GNN surrogate on a tidally forced Mumbai network.")
    ], wrap_w=47, fs=18.5, line_step=0.0108, gap=0.005)

    y_cur = draw_section_card(ax, c1_x, 0.282, c1_w, 0.160, "2. AIM & OBJECTIVES")
    draw_bold_bullets(fig, ax, c1_x + 0.009, y_cur, [
        ("Aim:", "Measure how much diversion into spare drain capacity reduces simulated flooding without raising outfall peak."),
        ("1.", "Build an EPA SWMM 5.2 dynamic-wave network [1]."),
        ("2.", "Implement rule-based diversion from junction depth & receiving capacity."),
        ("3.", "Train and test a GCN [7] + GRU [8] surrogate on 100 synthetic storms."),
        ("4.", "Compare baseline and controlled hydraulic performance.")
    ], wrap_w=47, fs=18.5, line_step=0.0108, gap=0.005)

    # Section 3: METHOD & STATUS — filled cleanly with status cards + Benchmark Table + Literature Grounding (NO empty void!)
    y_cur = draw_section_card(ax, c1_x, 0.016, c1_w, 0.256, "3. METHOD & STATUS", hdr_bg=EMERALD_LIGHT, accent=EMERALD)
    status_cards = [
        ("BUILT", "SWMM 5.2 network [1]", "8 junctions, 1 detention basin, 1 tidal outfall (2.55 m). 60 s control step, 105 mm/h peak storm over 4 h.", EMERALD, "#f0fdf4"),
        ("BUILT", "Rule-based controller", "Reads SWMM depths & spare room; throttles detention at C8 > 2.2 m³/s.", EMERALD, "#f0fdf4"),
        ("TESTED (OFF-LOOP)", "GCN [7] + GRU [8] surrogate", "100 synthetic storms (80 train / 20 test). 30-min lookback → 15-min forecast.", AMBER, "#fffbeb"),
        ("PROPOSED", "Field IoT & Predictive Control", "ESP32 + ultrasonic depth sensors, field calibration, forecast-driven gates, road-graph routing.", MUTED, "#f8fafc"),
    ]
    sy = y_cur
    for badge, st_t, st_d, bcol, sfill in status_cards:
        sh = 0.038
        ax.add_patch(FancyBboxPatch((c1_x + 0.008, sy - sh), c1_w - 0.016, sh,
                                    boxstyle="round,pad=0.001,rounding_size=0.004", fc=sfill, ec=bcol, lw=1.3, zorder=2))
        ax.add_patch(FancyBboxPatch((c1_x + 0.012, sy - 0.013), 0.064 if len(badge) > 9 else 0.038, 0.011,
                                    boxstyle="round,pad=0.001,rounding_size=0.002", fc=bcol, ec="none", zorder=3))
        ax.text(c1_x + (0.044 if len(badge) > 9 else 0.031), sy - 0.0075, badge, fontsize=11.5, fontweight="bold", color="#ffffff", ha="center", va="center", zorder=4)
        ax.text(c1_x + (0.082 if len(badge) > 9 else 0.056), sy - 0.0075, st_t, fontsize=16, fontweight="bold", color=NAVY, va="center", ha="left", zorder=4)
        ax.text(c1_x + 0.013, sy - 0.017, "\n".join(textwrap.wrap(st_d, width=54)), fontsize=14.5, color=TEXT, va="top", ha="left", zorder=4)
        sy -= (sh + 0.0055)

    # Compact Benchmark Parameters & Literature Grounding Table filling remaining space comfortably
    tbl_y = 0.021
    tbl_h = sy - tbl_y - 0.002
    ax.add_patch(FancyBboxPatch((c1_x + 0.008, tbl_y), c1_w - 0.016, tbl_h,
                                boxstyle="round,pad=0.001,rounding_size=0.004", fc="#ffffff", ec=BORDER, lw=1.2, zorder=2))
    ax.text(c1_x + 0.014, tbl_y + tbl_h - 0.0075, "EXPERIMENTAL BENCHMARK & LITERATURE BASIS",
            fontsize=14, fontweight="bold", color=BLUE, va="center", ha="left", zorder=3)
    bench_rows = [
        ("Hydraulic Solver:", "EPA SWMM 5.2 Dynamic Wave [1]; continuity err < 0.06%"),
        ("AI Architecture:", "Spatial GCN [7] + Temporal GRU [8]; 74.9× faster (1.17 ms)"),
        ("Control Benchmark:", "Astlingen-style rule/MPC [4, 6] adapted to Mumbai tide"),
        ("Domain Context:", "BRIMSTOWAD Ward F/N [9] & iFLOWS-Mumbai [5] flood zones"),
    ]
    ry = tbl_y + tbl_h - 0.0165
    for k, v in bench_rows:
        ax.text(c1_x + 0.014, ry, f"• {k}", fontsize=13, fontweight="bold", color=NAVY, va="top", ha="left", zorder=3)
        ax.text(c1_x + 0.095, ry, v, fontsize=13, color=TEXT, va="top", ha="left", zorder=3)
        ry -= 0.0098

    # === COLUMN 2 (CENTER — ALL 3 FIGURES INTACT) ===
    y_cur = draw_section_card(ax, c2_x, 0.436, c2_w, 0.212, "4. RESULTS — FIG. 1: BEFORE vs AFTER")
    draw_fig1_network(ax, c2_x + 0.008, 0.474, c2_w - 0.016, 0.132)
    ax.text(c2_x + c2_w / 2.0, 0.454,
            "Same network, 105 mm/h design storm (% = peak depth ÷ max depth × 100).\nLargest cuts: J2 174→152, J3 158→125, J1 133→118.",
            fontsize=14.5, fontweight="bold", color=MUTED, va="center", ha="center", zorder=3)

    draw_section_card(ax, c2_x, 0.224, c2_w, 0.202, "FIG. 2: SURROGATE vs SWMM, 15 MIN AHEAD")
    img2 = mpimg.imread("outputs/fig2_st_gnn_validation.png")
    ax_f2 = fig.add_axes([c2_x + 0.008, 0.256, c2_w - 0.016, 0.132])
    ax_f2.imshow(img2)
    ax_f2.axis("off")
    ax.text(c2_x + c2_w / 2.0, 0.239,
            "Predicted vs SWMM surcharge on 20 held-out test storms (R² 0.90, MAE 0.097).\nOn the J2 test storm, the forecast peaks ~10 min late.",
            fontsize=14.5, fontweight="bold", color=MUTED, va="center", ha="center", zorder=3)

    draw_section_card(ax, c2_x, 0.016, c2_w, 0.198, "FIG. 3: PEAK SURCHARGE PER JUNCTION", hdr_bg=EMERALD_LIGHT, accent=EMERALD)
    draw_fig3_bars(fig, [c2_x + 0.032, 0.056, c2_w - 0.044, 0.118])
    ax.text(c2_x + c2_w / 2.0, 0.028,
            "J6 stays at 100% after control: relief junction is full, limiting diversion. Detention basin rises from 13% to 62%.",
            fontsize=14, fontweight="bold", color=MUTED, va="center", ha="center", zorder=3)

    # === COLUMN 3 (RIGHT) ===
    y_cur = draw_section_card(ax, c3_x, 0.494, c3_w, 0.154, "5. WHAT THE RESULTS SHOW", hdr_bg=EMERALD_LIGHT, accent=EMERALD)
    draw_bold_bullets(fig, ax, c3_x + 0.009, y_cur, [
        ("Flood volume:", "3,121 → 1,762 m³ (−43.5%). Longest flooding 51 → 34 min (−17 min)."),
        ("Outfall:", "Peak flow 2.294 → 2.198 m³/s (−4.2%), so relief was not pushed downstream."),
        ("Surrogate:", "R² 0.90, MAE 0.097. One forecast takes 1.172 ms vs 87.79 ms for SWMM (74.9×)."),
        ("Not solved:", "J1–J4 and J6 still reach 100% or more. All results are simulation-based.")
    ], wrap_w=48, fs=18.5, line_step=0.0106, gap=0.0045)

    y_cur = draw_section_card(ax, c3_x, 0.344, c3_w, 0.140, "6. LIMITATIONS", hdr_bg=AMBER_LIGHT, accent=AMBER)
    draw_bold_bullets(fig, ax, c3_x + 0.009, y_cur, [
        ("", "Pipe sizes, elevations and the 2.55 m tide are assumed; one design storm for control."),
        ("", "Surrogate tested on same network only and is not yet connected to the controller."),
        ("", "No field/sensor data used; orifice sizes tuned in model; J6 remains a bottleneck.")
    ], wrap_w=48, fs=18.5, line_step=0.0106, gap=0.0045)

    y_cur = draw_section_card(ax, c3_x, 0.228, c3_w, 0.106, "7. NEXT STEPS (PROPOSED)")
    draw_bold_bullets(fig, ax, c3_x + 0.009, y_cur, [
        ("Field & Storms:", "Calibrate to BMC flood points & IMD rainfall; test 2-, 10-, 50-year storms."),
        ("Control & Routing:", "Drive orifices from ST-GNN forecasts; install depth sensors; build road-graph routing.")
    ], wrap_w=48, fs=18.5, line_step=0.0106, gap=0.0045)

    y_cur = draw_section_card(ax, c3_x, 0.016, c3_w, 0.202, "8. REFERENCES & LITERATURE")
    refs = [
        "[1] Rossman, L.A., & Simon, M. (2022). SWMM User's Manual v5.2. U.S. EPA.",
        "[2] Zhang, Z. et al. (2024). GNN surrogate for urban drainage. Water Research, 263, 122142.",
        "[3] Garzón, A. et al. (2024). Auto-regressive GNN metamodeling. Water Research, 266, 122396.",
        "[4] Sun, C. et al. (2020). MPC-Enabled SWMM Astlingen RTC. Water, 12(4), 1034.",
        "[5] MoES (2020). iFLOWS-Mumbai: Integrated Flood Warning System. Govt. of India.",
        "[6] Dantzer, T.A., & Kerkez, B. (2024). Data-driven drainage control. Water Sci. Tech., 89(11).",
        "[7] Kipf, T.N., & Welling, M. (2017). Graph Convolutional Networks. ICLR.",
        "[8] Cho, K. et al. (2014). RNN Encoder–Decoder (GRU). EMNLP, 1724–1734.",
        "[9] BMC (2006/2021). BRIMSTOWAD & Ward F/North Stormwater Master Plan, Mumbai.",
        "[10] Bentivoglio, R. et al. (2022). Deep learning for flood mapping. HESS, 26, 4345–4378."
    ]
    ry = y_cur
    for rtxt in refs:
        for line in textwrap.wrap(rtxt, width=62):
            ax.text(c3_x + 0.009, ry, line, fontsize=13.2, color=TEXT, va="top", ha="left", zorder=3)
            ry -= 0.0084
        ry -= 0.0015

    pdf_out = "outputs/aavishkar_2026_poster_final_v3.pdf"
    png_out = "outputs/aavishkar_2026_poster_final_v3.png"
    fig.savefig(pdf_out, dpi=DPI, facecolor=BG)
    fig.savefig(png_out, dpi=DPI, facecolor=BG)
    print(f"Saved {pdf_out} and {png_out}")


if __name__ == "__main__":
    main()
