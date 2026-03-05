#!/usr/bin/env python3
"""
Map real bus stops from ticketing data onto MATSim network boundary.
Colour stops by inside/outside model boundary.
"""
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

import folium
import pandas as pd
from pyproj import Transformer
from shapely.geometry import Point
from shapely.ops import unary_union
from shapely.prepared import prep

TRANSFORMER_WGS84_TO_BNG = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
TRANSFORMER_BNG_TO_WGS84 = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)


def load_network_boundary(network_path: str):
    """Parse MATSim network and return convex hull of nodes (model boundary)."""
    tree = ET.parse(network_path)
    root = tree.getroot()
    points = []
    for node in root.findall(".//node"):
        x, y = float(node.get("x")), float(node.get("y"))
        points.append(Point(x, y))
    if not points:
        return None
    return unary_union(points).convex_hull


def load_ticketing_stops(path: str) -> pd.DataFrame:
    """Load ticketing CSV and aggregate by stop."""
    df = pd.read_csv(path)
    df["boardings"] = df.get("Passenger_Count", 1).fillna(1).astype(int)
    if "Bus_Stop" in df.columns:
        agg = df.groupby(["Bus_Stop", "Latitude", "Longitude"]).agg({"boardings": "sum"}).reset_index()
    else:
        agg = df.groupby(["Latitude", "Longitude"]).agg({"boardings": "sum"}).reset_index()
        agg["Bus_Stop"] = "Stop"
    return agg.dropna(subset=["Latitude", "Longitude"])


def main():
    parser = argparse.ArgumentParser(description="Map real stops vs MATSim network boundary")
    parser.add_argument("ticketing", help="Ticketing CSV path")
    parser.add_argument("network", help="MATSim network XML path")
    parser.add_argument("-o", "--output", default="stops_network_boundary.html")
    args = parser.parse_args()

    boundary = load_network_boundary(args.network)
    if boundary is None:
        print("Could not compute network boundary")
        return

    boundary_prep = prep(boundary)
    stops = load_ticketing_stops(args.ticketing)

    # Transform stops to BNG for point-in-polygon
    stops["x_bng"], stops["y_bng"] = zip(*[
        TRANSFORMER_WGS84_TO_BNG.transform(row["Longitude"], row["Latitude"])
        for _, row in stops.iterrows()
    ])
    stops["inside"] = stops.apply(lambda r: boundary_prep.contains(Point(r["x_bng"], r["y_bng"])), axis=1)

    # Get boundary in WGS84 for map
    try:
        from shapely.ops import transform
        boundary_wgs84 = transform(
            lambda x, y: TRANSFORMER_BNG_TO_WGS84.transform(x, y)[::-1],
            boundary
        )
    except Exception:
        boundary_wgs84 = None

    center_lat = stops["Latitude"].mean()
    center_lon = stops["Longitude"].mean()
    m = folium.Map(location=[center_lat, center_lon], zoom_start=10, tiles="OpenStreetMap")

    # Add boundary polygon
    if boundary_wgs84 is not None:
        try:
            coords = list(zip(*boundary_wgs84.exterior.xy))
            folium.PolyLine(
                [(c[1], c[0]) for c in coords],
                color="blue",
                weight=2,
                opacity=0.7,
                popup="MATSim model boundary",
            ).add_to(m)
        except Exception:
            pass

    # Add stops
    for _, row in stops.iterrows():
        colour = "green" if row["inside"] else "red"
        folium.CircleMarker(
            location=[row["Latitude"], row["Longitude"]],
            radius=6,
            color=colour,
            fill=True,
            popup=f"{row['Bus_Stop']}: {'Inside' if row['inside'] else 'Outside'} ({int(row['boardings'])} boardings)",
        ).add_to(m)

    # Legend (folium/branca)
    try:
        from branca.element import Element
        legend_html = '''
        <div style="position:fixed;bottom:20px;left:20px;z-index:1000;background:white;padding:10px;border:1px solid grey">
        <div>Green = Inside model boundary</div>
        <div>Red = Outside model boundary</div>
        </div>
        '''
        m.get_root().html.add_child(Element(legend_html))
    except Exception:
        pass
    m.save(args.output)
    print(f"Saved {args.output}")
    print(f"Inside: {stops['inside'].sum()}, Outside: {(~stops['inside']).sum()}")


if __name__ == "__main__":
    main()
