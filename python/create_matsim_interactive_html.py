#!/usr/bin/env python3
"""
Create interactive HTML dashboard from MATSim run (like dygraphtest.html).
Uses Plotly for zoomable/panable charts. Run extract_trip_stats first.
"""
import argparse
from pathlib import Path

import pandas as pd

try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False


def load_or_extract_data(script_dir: Path) -> dict:
    """Load CSVs from extract_trip_stats, or run it if missing."""
    trips_path = script_dir / "trips_by_mode.csv"
    boardings_path = script_dir / "bus_boardings_per_stop_per_hour.csv"
    by_hour_path = script_dir / "bus_boardings_by_hour.png"  # we need the data, not the PNG

    data = {}
    if trips_path.exists():
        data["trips"] = pd.read_csv(trips_path)
    else:
        data["trips"] = pd.DataFrame()

    if boardings_path.exists():
        data["boardings"] = pd.read_csv(boardings_path)
        # Aggregate by hour for the time-series chart
        by_hour = data["boardings"].groupby("hour")["boardings"].sum().reset_index()
        data["boardings_by_hour"] = by_hour
    else:
        data["boardings"] = pd.DataFrame()
        data["boardings_by_hour"] = pd.DataFrame()

    return data


def build_html(data: dict, out_path: Path) -> None:
    """Build interactive HTML with Plotly charts (like dygraphtest.html)."""
    full_html = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>MATSim Run - Interactive Dashboard</title></head>
<body style="font-family:Arial;margin:20px;background:#f5f5f5">
<h1>MATSim Run - Interactive Dashboard</h1>
<p>Zoom, pan, hover. Generated from this run (like dygraphtest).</p>
"""

    if HAS_PLOTLY and (not data["trips"].empty or not data["boardings_by_hour"].empty):
        first_chart = True
        if not data["trips"].empty:
            f1 = go.Figure(data=[go.Bar(x=data["trips"]["mode"], y=data["trips"]["trips"],
                                        marker_color=["#00a388", "#A8C545", "#006ca3", "#001ba3"][:len(data["trips"])])])
            f1.update_layout(title="Trips by mode", template="plotly_white")
            full_html += '<div style="background:white;padding:20px;margin:20px 0;border-radius:8px">'
            full_html += f1.to_html(full_html=False, include_plotlyjs="cdn" if first_chart else False)
            full_html += "</div>"
            first_chart = False
        if not data["boardings_by_hour"].empty:
            f2 = go.Figure()
            f2.add_trace(go.Scatter(x=data["boardings_by_hour"]["hour"], y=data["boardings_by_hour"]["boardings"],
                                   mode="lines+markers", fill="tozeroy", line=dict(color="#006ca3")))
            f2.update_layout(title="Bus boardings by hour", xaxis_title="Hour", yaxis_title="Boardings",
                            template="plotly_white", xaxis=dict(range=[0, 30]))
            full_html += '<div style="background:white;padding:20px;margin:20px 0;border-radius:8px">'
            full_html += f2.to_html(full_html=False, include_plotlyjs="cdn" if first_chart else False)
            full_html += "</div>"
    else:
        if not data["trips"].empty:
            full_html += '<div style="background:white;padding:20px"><h2>Trips by mode</h2><pre>' + data["trips"].to_string() + "</pre></div>"
        if not data["boardings_by_hour"].empty:
            full_html += '<div style="background:white;padding:20px"><h2>Bus boardings by hour</h2><pre>' + data["boardings_by_hour"].to_string() + "</pre></div>"

    full_html += "</body></html>"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(full_html)
    print(f"Saved {out_path}")


def main():
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Create interactive HTML from MATSim run (like dygraphtest)")
    parser.add_argument("-i", "--input-dir", default=str(script_dir), help="Folder with trips_by_mode.csv, bus_boardings_per_stop_per_hour.csv")
    parser.add_argument("-o", "--output", default=str(script_dir.parent / "presentation" / "matsim_interactive.html"))
    args = parser.parse_args()

    if not HAS_PLOTLY:
        print("Install Plotly for interactive charts: py -m pip install plotly")
        print("Falling back to static HTML.")

    data_dir = Path(args.input_dir)
    data = load_or_extract_data(data_dir)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    build_html(data, out_path)

    if data["trips"].empty and data["boardings_by_hour"].empty:
        print("No data found. Run extract_trip_stats.py first to create trips_by_mode.csv and bus_boardings_per_stop_per_hour.csv")

    try:
        import os
        os.startfile(str(out_path.resolve()))
    except Exception:
        pass


if __name__ == "__main__":
    main()
