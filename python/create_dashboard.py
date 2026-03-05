#!/usr/bin/env python3
"""
Create presentation-ready HTML dashboard: real bus data vs MATSim simulated.
For WECA leadership comparison.
"""
import argparse
import base64
import html
from pathlib import Path


def img_to_base64(path: str) -> str:
    """Embed image as base64 data URI."""
    if not Path(path).exists():
        return ""
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def html_to_base64(path: str) -> str:
    """Read HTML file for iframe."""
    if not Path(path).exists():
        return ""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def main():
    parser = argparse.ArgumentParser(description="Create WECA dashboard")
    parser.add_argument("--ticketing", default="all_ops_ticketer_feb_wk1.csv", help="Ticketing CSV")
    parser.add_argument("--network", default="../../WofEnet/WofEnet.xml", help="Network XML")
    parser.add_argument("--matsim-events", help="MATSim events path (optional)")
    parser.add_argument("--output-dir", default=".", help="Where to save assets and dashboard")
    parser.add_argument("-o", "--output", default="weca_dashboard.html")
    args = parser.parse_args()

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Generate assets if scripts exist
    script_dir = Path(__file__).parent
    import subprocess
    import sys

    def run_script(script: str, *extra_args):
        try:
            subprocess.run([sys.executable, str(script_dir / script)] + list(extra_args), cwd=out, check=True, capture_output=True)
        except Exception as e:
            print(f"Note: {script} failed: {e}")

    # Run ticketing analysis
    ticketing_path = Path(args.ticketing)
    if ticketing_path.exists():
        run_script("ticketing_analysis.py", str(ticketing_path.resolve()), "-o", str(out))
    # Run map stops vs network
    network_path = Path(args.network)
    if network_path.exists() and (out / "ticketing_stops_map.html").exists():
        run_script("map_stops_vs_network.py", str(ticketing_path.resolve()), str(network_path.resolve()), "-o", str(out / "stops_network_boundary.html"))

    # Build dashboard HTML
    assets = {
        "ticketing_map": out / "ticketing_stops_map.html",
        "ticketing_hour": out / "ticketing_boardings_by_hour.png",
        "ticketing_passenger": out / "ticketing_by_passenger_type.png",
        "ticketing_service": out / "ticketing_by_service.png",
        "ticketing_heatmap": out / "ticketing_heatmap_hour_dow.png",
        "stops_boundary": out / "stops_network_boundary.html",
    }

    html_parts = []
    html_parts.append("""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>WECA Bus Model: Real vs MATSim</title>
<style>
body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
h1 { color: #333; }
h2 { color: #555; margin-top: 30px; border-bottom: 1px solid #ccc; }
.section { background: white; padding: 20px; margin: 20px 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
@media (max-width: 900px) { .grid { grid-template-columns: 1fr; } }
img { max-width: 100%; height: auto; }
iframe { width: 100%; height: 400px; border: none; }
</style>
</head>
<body>
<h1>WECA Bus Model: Real vs MATSim Comparison</h1>
<p>Presentation dashboard for model validation.</p>
""")

    # Real data section
    html_parts.append('<div class="section"><h2>1. Real Bus Ticketing Data</h2>')
    if assets["ticketing_map"].exists():
        map_name = assets["ticketing_map"].name
        html_parts.append(f'<h3>Stops by Boardings</h3><iframe src="{map_name}" style="height:450px"></iframe>')
    if assets["ticketing_hour"].exists():
        b64 = img_to_base64(assets["ticketing_hour"])
        html_parts.append(f'<h3>Boardings by Hour</h3><img src="data:image/png;base64,{b64}" alt="by hour">')
    if assets["ticketing_passenger"].exists():
        b64 = img_to_base64(assets["ticketing_passenger"])
        html_parts.append(f'<h3>Passenger Type Breakdown</h3><img src="data:image/png;base64,{b64}" alt="by type">')
    if assets["ticketing_service"].exists():
        b64 = img_to_base64(assets["ticketing_service"])
        html_parts.append(f'<h3>Boardings per Service</h3><img src="data:image/png;base64,{b64}" alt="by service">')
    if assets["ticketing_heatmap"].exists():
        b64 = img_to_base64(assets["ticketing_heatmap"])
        html_parts.append(f'<h3>Heatmap: Hour x Day of Week</h3><img src="data:image/png;base64,{b64}" alt="heatmap">')
    html_parts.append("</div>")

    # MATSim section
    html_parts.append('<div class="section"><h2>2. MATSim Simulated</h2>')
    html_parts.append("<p>Run MATSim and use extract_trip_stats, plot_activity_timeline, etc. to generate MATSim outputs.</p>")
    html_parts.append("<p>Place agentActivityHeatmap.png, agentModeHeatmap.png, bus_boardings CSV here.</p>")
    html_parts.append("</div>")

    # Comparison section
    html_parts.append('<div class="section"><h2>3. Comparison</h2>')
    if assets["stops_boundary"].exists():
        html_parts.append(f'<h3>Real Stops vs Model Boundary</h3><iframe src="{assets["stops_boundary"].name}" style="height:450px"></iframe>')
    html_parts.append("<p>Run compare_temporal_patterns.py for temporal shape comparison.</p>")
    html_parts.append("</div>")

    html_parts.append("</body></html>")

    full_html = "\n".join(html_parts)
    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = out / output_path
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(full_html)
    print(f"Saved {output_path}")


if __name__ == "__main__":
    main()
