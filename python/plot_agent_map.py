#!/usr/bin/env python3
"""
Map agent locations every 15 minutes using folium on Bristol OpenStreetMap.
"""
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import folium
from pyproj import Transformer

# EPSG:27700 (British National Grid) -> WGS84
TRANSFORMER = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)


def load_network(network_path: str):
    """Parse MATSim network XML; return nodes {id: (x,y)}, links {id: (x,y)}."""
    tree = ET.parse(network_path)
    root = tree.getroot()

    nodes = {}
    for node in root.findall(".//node"):
        nid = node.get("id")
        x, y = float(node.get("x")), float(node.get("y"))
        nodes[nid] = (x, y)

    links = {}
    for link in root.findall(".//link"):
        lid = link.get("id")
        from_node = link.get("from")
        if from_node in nodes:
            links[lid] = nodes[from_node]
        else:
            to_node = link.get("to")
            if to_node in nodes:
                links[lid] = nodes[to_node]

    return nodes, links


def to_wgs84(x: float, y: float) -> tuple[float, float]:
    """Convert EPSG:27700 to (lat, lon)."""
    lon, lat = TRANSFORMER.transform(x, y)
    return lat, lon


def load_events(path: str) -> pd.DataFrame:
    """Load events from parquet, CSV, or Rdata."""
    path = Path(path)
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix == ".csv":
        return pd.read_csv(path)
    if path.suffix in (".rdata", ".rda") or "rdata" in path.name.lower():
        import pyreadr
        data = pyreadr.read_r(str(path))
        return data[list(data.keys())[0]]
    raise ValueError(f"Unsupported format: {path.suffix}")


def build_agent_locations(events: pd.DataFrame, links: dict, bin_minutes: int = 15) -> pd.DataFrame:
    """Build (person, time_bin, lat, lon, activity/mode) from events."""
    person_col = "person" if "person" in events.columns else "agentId"
    link_col = "link" if "link" in events.columns else "linkId"
    events = events[events[person_col].notna()].copy()
    events = events[~events[person_col].astype(str).str.startswith("pt_bus", na=False)]

    # Use actstart (activity location) and departure/arrival (link during travel)
    relevant = events[events["type"].isin(["actstart", "departure", "arrival", "ActivityStart", "PersonDeparture", "PersonArrival"])]
    if relevant.empty:
        return pd.DataFrame()

    relevant = relevant[[person_col, "time", "type", link_col, "legMode", "actType"]].copy()
    relevant["time"] = pd.to_numeric(relevant["time"], errors="coerce")
    relevant = relevant.dropna(subset=["time", link_col])

    mode_col = "legMode" if "legMode" in relevant.columns else "mode"
    act_col = "actType" if "actType" in relevant.columns else "actType"

    # Map link to coords
    relevant["coords"] = relevant[link_col].map(links)
    relevant = relevant[relevant["coords"].notna()]

    if relevant.empty:
        return pd.DataFrame()

    relevant["x"] = relevant["coords"].apply(lambda c: c[0])
    relevant["y"] = relevant["coords"].apply(lambda c: c[1])
    relevant["time_bin"] = (relevant["time"] // (bin_minutes * 60)).astype(int) * (bin_minutes * 60)
    relevant["activity"] = relevant[act_col].fillna(relevant[mode_col]).fillna("other")

    # For each (person, time_bin), take last known location
    result = relevant.sort_values("time").groupby([person_col, "time_bin"]).last().reset_index()
    result["lat"], result["lon"] = zip(*[to_wgs84(r["x"], r["y"]) for _, r in result.iterrows()])
    return result[["person", "time_bin", "lat", "lon", "activity"]]


def main():
    parser = argparse.ArgumentParser(description="Map agent locations in 15-min intervals")
    parser.add_argument("events", help="Path to events (parquet, csv, rdata)")
    parser.add_argument("network", help="Path to MATSim network XML")
    parser.add_argument("-o", "--output", default="agent_locations_map.html")
    parser.add_argument("--bin-minutes", type=int, default=15)
    args = parser.parse_args()

    nodes, links = load_network(args.network)
    events = load_events(args.events)
    df = build_agent_locations(events, links, args.bin_minutes)

    if df.empty:
        print("No agent locations to plot")
        return

    # Bristol center (approx)
    center_lat = df["lat"].mean()
    center_lon = df["lon"].mean()
    m = folium.Map(location=[center_lat, center_lon], zoom_start=10, tiles="OpenStreetMap")

    # Colour by activity type
    act_colours = {"home": "red", "work": "blue", "shop": "green", "leisure": "orange", "pt": "purple", "car": "darkblue", "walk": "lightblue", "bike": "green", "other": "gray"}

    # Add FeatureGroup per time bin with layer control
    time_bins = sorted(df["time_bin"].unique())
    for time_bin in time_bins[:96]:  # Up to 24 hours in 15-min bins
        sub = df[df["time_bin"] == time_bin]
        hour = int(time_bin // 3600)
        minute = int((time_bin % 3600) // 60)
        fg = folium.FeatureGroup(name=f"{hour:02d}:{minute:02d}")
        for _, row in sub.iterrows():
            colour = act_colours.get(row["activity"], "gray")
            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=3,
                color=colour,
                fill=True,
                popup=f"{row['person']} @ {hour:02d}:{minute:02d} - {row['activity']}",
            ).add_to(fg)
        m.add_child(fg)
    folium.LayerControl(collapsed=False).add_to(m)

    m.save(args.output)
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
