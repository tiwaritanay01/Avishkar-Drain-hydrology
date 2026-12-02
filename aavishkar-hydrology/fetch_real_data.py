import json
import os
import urllib.request

GEO_COORDS = {
    "J1": (19.0485, 72.8615),          # Sion North
    "J2": (19.0468, 72.8645),          # Sion Station
    "J3": (19.0452, 72.8675),          # Chunabhatti West
    "J4": (19.0480, 72.8680),          # Chunabhatti East
    "J5": (19.0445, 72.8705),          # Downstream Trunk
    "J6": (19.0428, 72.8645),          # Relief Zone
    "J7": (19.0420, 72.8685),          # Relief Collector
    "J8": (19.0435, 72.8732),          # Outfall Junction
    "DET_Basin": (19.0432, 72.8675),   # Detention Basin
    "OUT_MahimCreek": (19.0435, 72.8765),
}


def fetch_json(url):
    with urllib.request.urlopen(url, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    os.makedirs("data", exist_ok=True)

    # 1. Real Copernicus DEM GLO-90 ground elevations via Open-Meteo Elevation API
    lats = ",".join(str(GEO_COORDS[k][0]) for k in GEO_COORDS)
    lons = ",".join(str(GEO_COORDS[k][1]) for k in GEO_COORDS)
    elev_data = fetch_json(f"https://api.open-meteo.com/v1/elevation?latitude={lats}&longitude={lons}")
    elevations = dict(zip(GEO_COORDS.keys(), elev_data["elevation"]))

    # 2. Real Mumbai Monsoon Hourly Rainfall (June–Sept 2020–2025) from Open-Meteo ERA5-Land Archive
    storm_windows = []
    for yr in [2020, 2021, 2022, 2023, 2024, 2025]:
        url = (
            f"https://archive-api.open-meteo.com/v1/archive?"
            f"latitude=19.0452&longitude=72.8675&start_date={yr}-06-15&end_date={yr}-09-15"
            f"&hourly=precipitation,rain&timezone=Asia%2FKolkata"
        )
        d = fetch_json(url)
        times = d["hourly"]["time"]
        precip = d["hourly"]["precipitation"]
        # Extract top 4-hour continuous storm windows (total >= 20 mm)
        for i in range(len(precip) - 4):
            w = precip[i:i + 4]
            if all(v is not None for v in w) and sum(w) >= 20.0:
                storm_windows.append({
                    "start_time": times[i],
                    "total_4h_mm": round(sum(w), 2),
                    "peak_1h_mm": round(max(w), 2),
                    "hourly_mm": [round(x, 2) for x in w]
                })

    # Sort by total 4h rainfall descending and deduplicate overlapping windows
    storm_windows.sort(key=lambda x: x["total_4h_mm"], reverse=True)
    selected_storms = []
    seen_days = set()
    for sw in storm_windows:
        day = sw["start_time"][:10]
        if day not in seen_days:
            seen_days.add(day)
            selected_storms.append(sw)
        if len(selected_storms) >= 30:
            break

    # 3. Real Mumbai Coastal Sea Level / Tide proxy via Open-Meteo Marine API
    marine_url = (
        "https://marine-api.open-meteo.com/v1/marine?"
        "latitude=19.04&longitude=72.84&hourly=sea_level_height_msl,wave_height"
        "&forecast_days=3&timezone=Asia%2FKolkata"
    )
    try:
        marine = fetch_json(marine_url)
        tide_sample = {
            "source": "Open-Meteo Marine API (19.04N, 72.84E)",
            "min_msl_m": round(min(x for x in marine["hourly"]["sea_level_height_msl"] if x is not None), 3),
            "max_msl_m": round(max(x for x in marine["hourly"]["sea_level_height_msl"] if x is not None), 3),
        }
    except Exception as e:
        tide_sample = {"error": str(e)}

    out = {
        "sources": {
            "elevation": "Open-Meteo Elevation API (Copernicus DEM GLO-90, 90m)",
            "rainfall": "Open-Meteo Historical Weather API (ERA5-Land, 2020-2025 Mumbai Monsoon)",
            "marine": tide_sample.get("source", "Open-Meteo Marine API")
        },
        "elevations_m_asl": elevations,
        "tide_msl_range": tide_sample,
        "top_real_4h_storms": selected_storms
    }

    with open("data/mumbai_real_data.json", "w") as f:
        json.dump(out, f, indent=2)

    print(f"Saved data/mumbai_real_data.json with {len(selected_storms)} real Mumbai monsoon storm events.")
    print("Top 5 real 4h storms:", json.dumps(selected_storms[:5], indent=2))
    print("Real DEM elevations (m):", elevations)
    print("Real Marine MSL range:", tide_sample)


if __name__ == "__main__":
    main()
