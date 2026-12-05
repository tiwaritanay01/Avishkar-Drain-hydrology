import json
import os
import re
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pydeck as pdk
import streamlit as st
import streamlit.components.v1 as components
from scripts.decision_support import explain_scenario, load_all_live_swmm_artifacts

st.set_page_config(
    page_title="Sion-Chunabhatti Flood Mitigation Digital Twin",
    layout="wide"
)

EDGES = [
    ("J1", "J2"), ("J2", "J3"), ("J3", "J5"), ("J4", "J3"),
    ("J5", "J8"), ("J6", "J7"), ("J7", "J8"), ("J8", "OUT_MahimCreek"),
    ("DET_Basin", "J7")
]
DIVERSION_EDGES = [("J2", "J6"), ("J3", "DET_Basin")]

GEO_COORDS = {
    "J1": (72.8615, 19.0485), "J2": (72.8645, 19.0468),
    "J3": (72.8675, 19.0452), "J4": (72.8680, 19.0480),
    "J5": (72.8705, 19.0445), "J6": (72.8645, 19.0428),
    "J7": (72.8685, 19.0420), "J8": (72.8732, 19.0435),
    "DET_Basin": (72.8675, 19.0432), "OUT_MahimCreek": (72.8765, 19.0435),
}
MAX_DEPTHS = {
    "J1": 2.2, "J2": 2.0, "J3": 1.9, "J4": 2.1, "J5": 2.2,
    "J6": 2.4, "J7": 2.4, "J8": 2.5, "DET_Basin": 3.0, "OUT_MahimCreek": 3.0,
}


def _parse_rpt_depths(rpt_path):
    depths = {}
    if not os.path.exists(rpt_path):
        return {k: 0.5 for k in GEO_COORDS}
    in_sec = False
    with open(rpt_path, "r") as f:
        for line in f:
            if "Node Depth Summary" in line:
                in_sec = True
                continue
            if in_sec:
                m = re.match(r"^\s*(\S+)\s+(JUNCTION|STORAGE|OUTFALL)\s+[\d.]+\s+[\d.]+\s+[\d.]+\s+\d+\s+[\d:]+\s+([\d.]+)", line)
                if m:
                    depths[m.group(1)] = float(m.group(3))
                elif depths and line.strip() == "":
                    break
    return depths


@st.cache_data
def load_real_data():
    if os.path.exists("data/mumbai_real_data.json"):
        with open("data/mumbai_real_data.json") as f:
            return json.load(f)
    return None


@st.cache_data
def load_artifacts():
    return load_all_live_swmm_artifacts()


def get_surcharge_color(ratio):
    if ratio >= 0.98:
        return [220, 38, 38, 220]
    if ratio >= 0.75:
        return [245, 158, 11, 220]
    return [22, 163, 74, 210]


def compute_emergency_route(ratios):
    G = nx.Graph()
    for u, v in EDGES + DIVERSION_EDGES:
        w = 100.0 if (ratios[u] >= 0.98 or ratios[v] >= 0.98) else 1.0
        G.add_edge(u, v, weight=w)
    path = nx.shortest_path(G, source="J1", target="J8", weight="weight")
    return [list(GEO_COORDS[n]) for n in path], path


st.title("Sion-Chunabhatti Flood Mitigation Digital Twin (Aavishkar 2026)")
real_data = load_real_data()
artifacts = load_artifacts()

with st.sidebar:
    st.header("Scenario Controls")
    variant = st.selectbox("Hydraulic Model Variant", ["gravity", "pumped", "original"])
    strategy = st.radio("Control Strategy", ["Passive", "Rule-Based", "MPC-SWMM"])

    storm_options = ["Design Cloudburst (105 mm/h peak, 4h)"]
    if real_data and real_data.get("top_real_4h_storms"):
        for sw in real_data["top_real_4h_storms"][:6]:
            storm_options.append(f"ERA5-Land: {sw['start_time']} ({sw['total_4h_mm']} mm/4h)")
    selected_storm = st.selectbox("Rainfall Scenario", storm_options)

    tide = st.selectbox("Tidal Boundary (Provisional Relative Stage)", [
        "fixed_2.55m", "low", "rising", "high", "falling", "adverse_coincidence"
    ])

    fault_list = ["None (Fault-Free)"]
    fault_map = {}
    for fr in artifacts.get("faults", []):
        fault_list.append(fr["scenario_id"])
        fault_map[fr["scenario_id"]] = fr
    selected_fault = st.selectbox("Infrastructure / Sensor Fault", fault_list)
    show_evac = st.checkbox("Overlay Drainage-Graph Route (J1 -> J8, schematic only)", value=True)

if artifacts.get("errors"):
    st.error("Data loading errors: " + "; ".join(artifacts["errors"]))

# Resolve active metrics from verified WSL 2 SWMM outputs
v2_by_name = {r["scenario"]: r for r in artifacts.get("v2", [])}
tidal_by_key = {(r["model"], r["tide_scenario"]): r for r in artifacts.get("tidal", [])}
mpc_by_var = {r["model_variant"]: r for r in artifacts.get("mpc", [])}
fault_row = fault_map.get(selected_fault)

if fault_row:
    active_metrics = fault_row
    rpt_path = fault_row["rpt_path"]
    st.info(
        f"Fault scenario `{fault_row['scenario_id']}` uses its fixed configuration "
        f"(model=`{fault_row['model_variant']}`, tide=`{fault_row['tide_profile']}`, Rule-Based + SafeFallback)."
    )
elif strategy == "MPC-SWMM":
    if variant in mpc_by_var:
        active_metrics = mpc_by_var[variant]
        rpt_path = f"outputs/mpc/{variant}/{variant}_mpc.rpt"
    else:
        st.warning(f"MPC-SWMM was not benchmarked on '{variant}' (defective outlet). Showing '{variant}' Rule-Based fallback instead.")
        active_metrics = v2_by_name.get(f"{variant}_controlled", {})
        rpt_path = f"outputs/{variant}/{variant}_controlled.rpt"
elif strategy == "Rule-Based" and (variant, tide) in tidal_by_key:
    active_metrics = tidal_by_key[(variant, tide)]
    rpt_path = f"outputs/tidal/{variant}/{variant}_{tide}.rpt"
else:
    if strategy == "Passive" and tide != "fixed_2.55m":
        st.caption(f"Note: Passive baseline is benchmarked under `fixed_2.55m` reference tide (not `{tide}`).")
    key = f"{variant}_passive" if strategy == "Passive" else f"{variant}_controlled"
    active_metrics = v2_by_name.get(key, {})
    rpt_path = f"outputs/{variant}/{key}.rpt"

depths = _parse_rpt_depths(rpt_path)
rain_scale = 1.0
if selected_storm.startswith("ERA5-Land:") and real_data:
    idx = storm_options.index(selected_storm) - 1
    sw_sel = real_data["top_real_4h_storms"][idx]
    rain_scale = round(max(0.35, min(1.1, sw_sel["peak_1h_mm"] / 55.0)), 2)
    st.caption(f"ERA5-Land storm scales node depth ratios in-memory ({rain_scale}x); KPIs reflect the 105 mm/h live SWMM run.")

ratios = {nid: min(1.8, (depths.get(nid, 0.5) / MAX_DEPTHS[nid]) * rain_scale) for nid in GEO_COORDS}

# Top KPI Row
c1, c2, c3, c4 = st.columns(4)
flood_val = active_metrics.get("total_flood_vol_12h_m3", active_metrics.get("total_flood_vol_m3", 0.0))
c1.metric("12h Flood Volume (m³)", f"{flood_val:,.2f}")
c2.metric("Peak Outfall C8 (m³/s)", f"{active_metrics.get('peak_outfall_cms', 0.0):.4f}")
det_fin = active_metrics.get("det_final_vol_12h_m3", active_metrics.get("det_final_vol_m3", 0.0))
c3.metric("DET_Basin Final (12h, m³)", f"{det_fin:,.2f}")
c4.metric("Routing Continuity Error", f"{active_metrics.get('routing_continuity_err_pct', 0.0)}%")

# 3D PyDeck Map (no pandas)
elev_map = real_data.get("elevations_m_asl", {}) if real_data else {}
node_rows = [
    {
        "name": nid,
        "lon": GEO_COORDS[nid][0],
        "lat": GEO_COORDS[nid][1],
        "elevation": max(15.0, ratios[nid] * 220.0),
        "dem_m": elev_map.get(nid, "N/A"),
        "ratio_pct": round(ratios[nid] * 100, 1),
        "color": get_surcharge_color(ratios[nid]),
    }
    for nid in GEO_COORDS
]
edge_rows = [
    {"start": list(GEO_COORDS[u]), "end": list(GEO_COORDS[v]),
     "color": [2, 132, 199, 200] if u in ("J6", "J7", "DET_Basin") else [100, 116, 139, 180], "width": 5}
    for u, v in EDGES
] + [
    {"start": list(GEO_COORDS[u]), "end": list(GEO_COORDS[v]),
     "color": [16, 185, 129, 230] if strategy != "Passive" else [203, 213, 225, 110],
     "width": 6 if strategy != "Passive" else 2}
    for u, v in DIVERSION_EDGES
]

layers = [
    pdk.Layer("LineLayer", data=edge_rows, get_source_position="start", get_target_position="end",
              get_color="color", get_width="width", width_min_pixels=2),
    pdk.Layer("ColumnLayer", data=node_rows, get_position=["lon", "lat"], get_elevation="elevation",
              elevation_scale=1, radius=45, get_fill_color="color", pickable=True),
]
if show_evac:
    rcoords, rnodes = compute_emergency_route(ratios)
    layers.append(pdk.Layer("PathLayer", data=[{"path": rcoords}], get_path="path",
                            get_color=[250, 204, 21, 240], width_min_pixels=5))

deck = pdk.Deck(
    layers=layers,
    initial_view_state=pdk.ViewState(latitude=19.0452, longitude=72.8685, zoom=14.6, pitch=48, bearing=-15),
    tooltip={"text": "{name}\nDEM: {dem_m} m ASL\nSurcharge: {ratio_pct}%"},
)
components.html(deck.to_html(as_string=True), height=460)

col_l, col_r = st.columns(2)
with col_l:
    st.subheader("Explainable Decision Support & Provenance")
    exp = explain_scenario(variant, strategy, tide, fault_row, artifacts)
    for r in exp["reasons"]:
        st.write(f"- {r}")
    for c in exp["constraints"]:
        st.caption(f"Constraint / Scope: {c}")
    st.info(exp["provenance"])

with col_r:
    st.subheader("Node Surcharge Status (from SWMM .rpt)")
    lines = ["| Node | DEM (m ASL) | Max Depth (%) | Status |", "| :--- | :---: | :---: | :--- |"]
    for row in node_rows:
        pct = row["ratio_pct"]
        st_lbl = "Surcharged" if pct >= 98 else ("Near Capacity" if pct >= 75 else "Safe")
        lines.append(f"| **{row['name']}** | {row['dem_m']} | {pct}% | {st_lbl} |")
    st.markdown("\n".join(lines))

st.divider()
st.subheader("8 July 2024 Historical Event Replay & Counterfactual Comparison")
if os.path.exists("outputs/historical_validation_metrics.json"):
    with open("outputs/historical_validation_metrics.json") as f:
        hist_rows = json.load(f)
    tracks = sorted(list({r["track_id"] for r in hist_rows}))
    sel_track = st.selectbox("Select 8 July 2024 Forcing Track", tracks)
    t_rows = [r for r in hist_rows if r["track_id"] == sel_track]
    cls_lbl = t_rows[0]["classification"] if t_rows else "UNKNOWN"
    if cls_lbl == "SYNTHETIC_DISAGGREGATION":
        st.warning(
            f"Track `{sel_track}` uses `{cls_lbl}` (198.25 mm/6h BMC Pratikshanagar–Rawali Camp mean distributed into 15-min shapes) "
            "— NOT observed 15-min rainfall. Outfall stage={t_rows[0]['outfall_stage_m']} m (SYNTHETIC_TIDE)."
        )
    else:
        st.info(
            f"Track `{sel_track}` uses `{cls_lbl}` (ERA5-Land ~9 km 1h gridded reanalysis, 118.1 mm/72h, 0% missing). "
            "Official 15-min IMD/BMC AWS CSVs and local Mahim Creek tide gauge are unavailable."
        )
    h_lines = [
        "| Configuration | Strategy | Outfall (m) | Sim Flood Vol (m³) | Reduction (%) | Sim Peak Outfall (m³/s) | Continuity Err (%) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for hr in t_rows:
        h_lines.append(
            f"| **{hr['configuration']}** | {hr['strategy']} | {hr['outfall_stage_m']} | "
            f"{hr['total_flood_vol_m3']:,.2f} | {hr['reduction_percent']:+.2f}% | {hr['peak_outfall_cms']:.4f} | {hr['routing_continuity_err_pct']}% |"
        )
    st.markdown("\n".join(h_lines))
    st.caption(
        "External corroboration (8 July 2024): IMD Santacruz 268 mm/24h, BMC Pratikshanagar 220.2 mm/6h, Rawali Camp 176.3 mm/6h; "
        "Harbour Line suspended at Chunabhatti (09:30–13:15 IST). Simulated flood volumes are NOT observed street flood volumes."
    )

st.divider()
st.subheader("Hardware-in-the-Loop Demonstration (Simulated ESP32 / Wokwi RFC2217)")
hil_path = "outputs/hil_state.json"
if os.path.exists(hil_path):
    try:
        with open(hil_path) as f:
            hil = json.load(f)
        tel = hil.get("latest_telemetry") or {}
        req = hil.get("requested_command") or {}
        ack = hil.get("acknowledged_state") or {}

        h1, h2, h3, h4 = st.columns(4)
        h1.metric("Device / Connection", f"{hil.get('device_id', 'unknown')}", "Connected" if hil.get("connected") else "Disconnected")
        h2.metric("Water Level (HC-SR04)", f"{tel.get('water_level_cm', 0.0)} cm", f"Status: {tel.get('sensor_status', 'N/A')}")
        h3.metric("Gate (Req / Ack)", f"{req.get('gate_position', 0)}° / {ack.get('actual_gate_position', 0)}°",
                  "Ack Confirmed" if hil.get("ack_confirmed") else "Unconfirmed")
        h4.metric("Pump (Req / Ack)", f"{req.get('pump_status', 'off')} / {ack.get('pump_status', 'off')}",
                  f"Warn: {req.get('warning_level', 'normal')}")

        st.caption(
            f"**Controller Mode:** `{hil.get('controller_mode', 'N/A')}` | "
            f"**Rainfall Input:** `{tel.get('rainfall_mm_h', 0.0)} mm/h` | "
            f"**Last Ack:** `{hil.get('last_ack_utc', 'N/A')}` | "
            f"**Active Faults:** `{hil.get('active_faults') or 'None'}`"
        )
        if req.get("reason"):
            st.write(f"**Latest Command Reason:** {req['reason']}")
        if hil.get("timeline"):
            with st.expander("Communication Timeline (Telemetry -> Decision -> Command -> Ack)"):
                for ev in hil["timeline"]:
                    st.text(f"[{ev['wall_utc']}] {ev['stage']}: {ev['detail']}")
        st.caption("Provenance: Simulated ESP32 HIL telemetry/acknowledgements only — distinct from SWMM hydraulic runs and historical observations.")
    except Exception as exc:
        st.error(f"Failed to read HIL state ({hil_path}): {exc}")
else:
    st.info("No live HIL state file (`outputs/hil_state.json`) found yet. Start Wokwi simulator + `scripts/hardware_gateway.py` or run `tests/test_hardware_integration.py`.")
