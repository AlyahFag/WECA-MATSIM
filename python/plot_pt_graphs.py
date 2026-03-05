#!/usr/bin/env python3
"""
Produce PT graphs like the R scripts in pt/ folder:
- boardingCountPerBusPlot.jpg: boardings per bus vs bus start time, faceted by route
- passengersBPH.html / passengersBPH.png: total boardings by route (and by frequency if comparing runs)
"""
import argparse
import re
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

# RColorBrewer Paired palette (like bphComparison.R)
PAIRED = ["#a6cee3", "#1f78b4", "#b2df8a", "#33a02c", "#fb9a99", "#e31a1c", "#fdbf6f", "#ff7f00"]


def load_events(path: str) -> pd.DataFrame:
    """Load events from parquet, CSV, or .rdata."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix == ".csv":
        return pd.read_csv(path)
    if path.suffix in (".rdata", ".rda") or "rdata" in path.name.lower():
        import pyreadr
        data = pyreadr.read_r(str(path))
        return data[list(data.keys())[0]]
    raise ValueError(f"Unsupported format: {path.suffix}")


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize MATSim event column names."""
    rename = {}
    if "agentId" in df.columns and "person" not in df.columns:
        rename["agentId"] = "person"
    if "vehicleId" in df.columns and "vehicle" not in df.columns:
        rename["vehicleId"] = "vehicle"
    if rename:
        df = df.rename(columns=rename)
    return df


def extract_route_description(transit_route_id: str) -> str:
    """Extract route description from transitRouteId (e.g. pt_6_Kingswood_123 -> 6_Kingswood)."""
    if pd.isna(transit_route_id):
        return "unknown"
    s = str(transit_route_id)
    # Remove leading pt_ and trailing _XXX digits
    s = re.sub(r"^pt_", "", s)
    s = re.sub(r"_\d{2,}$", "", s)
    return s or "unknown"


def get_bus_boardings_per_vehicle(df: pd.DataFrame) -> pd.DataFrame:
    """Boardings per bus per route, with bus start time. Matches busEvents.R + individualBusServicePassengerCount.R."""
    tds = df[df["type"] == "TransitDriverStarts"].copy()
    pev = df[df["type"] == "PersonEntersVehicle"].copy()

    if tds.empty or pev.empty:
        return pd.DataFrame()

    pev = pev[~pev["person"].astype(str).str.startswith("pt_bus", na=False)]
    if pev.empty:
        return pd.DataFrame()

    vcol = "vehicle" if "vehicle" in pev.columns else "vehicleId"
    route_col = "transitRouteId" if "transitRouteId" in tds.columns else None
    tds_col = "vehicleId" if "vehicleId" in tds.columns else "vehicle"

    tds["time"] = pd.to_numeric(tds["time"], errors="coerce")
    pev["time"] = pd.to_numeric(pev["time"], errors="coerce")

    if route_col:
        tds["routeDescription"] = tds[route_col].apply(extract_route_description)
    else:
        tds["routeDescription"] = "route"

    # Boardings per vehicle
    boardings = pev.groupby(vcol).size().reset_index(name="boardings")
    boardings = boardings.rename(columns={vcol: "vehicle"})

    # Join with TDS for route and start time
    tds_sub = tds[[tds_col, "time", "routeDescription"]].rename(
        columns={tds_col: "vehicle", "time": "bus_start_time"}
    )
    result = boardings.merge(tds_sub, on="vehicle", how="inner")
    return result


def plot_boardings_per_bus(result: pd.DataFrame, out_path: Path, bus_frequency: str = ""):
    """Boardings per bus vs bus start time, faceted by route (like boardingCountPerBusPlot.jpg)."""
    if result.empty or "routeDescription" not in result.columns:
        print("No bus boardings data with route info")
        return

    result = result.copy()
    result["time_hms"] = pd.to_datetime(result["bus_start_time"], unit="s").dt.strftime("%H:%M:%S")
    result["time_sec"] = result["bus_start_time"]

    routes = result["routeDescription"].unique()
    n_routes = len(routes)
    ncols = min(2, n_routes)
    nrows = (n_routes + ncols - 1) // ncols

    fig, axes = plt.subplots(nrows, ncols, figsize=(10, 4 * nrows), squeeze=False)
    axes = axes.flatten()

    for i, route in enumerate(routes):
        ax = axes[i]
        sub = result[result["routeDescription"] == route].sort_values("bus_start_time")
        ax.plot(sub["bus_start_time"] / 3600, sub["boardings"], "o-", color="#006ca3")
        ax.set_xlabel("Bus starting time (hour)")
        ax.set_ylabel("Total passenger boardings")
        ax.set_title(route)
        ax.set_xlim(0, 30)
        ax.grid(True, alpha=0.3)

    for j in range(i + 1, len(axes)):
        axes[j].set_visible(False)

    if bus_frequency:
        fig.suptitle(f"Passenger boardings per bus by route ({bus_frequency})", fontsize=12, y=1.02)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved {out_path}")


def plot_boardings_by_route(result: pd.DataFrame, out_path: Path, bus_frequency: str = ""):
    """Bar chart of total boardings by route (single run, like passengersBPH for one frequency)."""
    if result.empty:
        print("No bus boardings data")
        return

    if "routeDescription" in result.columns:
        by_route = result.groupby("routeDescription")["boardings"].sum().reset_index()
        fig, ax = plt.subplots(figsize=(8, 5))
        colors = [PAIRED[i % len(PAIRED)] for i in range(len(by_route))]
        ax.bar(by_route["routeDescription"], by_route["boardings"], color=colors)
        ax.set_xlabel("Route")
        ax.set_ylabel("Passengers boarding per day")
        ax.set_title("Simulated Bus Patronage by Route")
        plt.xticks(rotation=45, ha="right")
    else:
        total = result["boardings"].sum()
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.bar(["Total"], [total], color=PAIRED[0])
        ax.set_ylabel("Passengers boarding per day")
        ax.set_title("Total Bus Boardings")

    if bus_frequency:
        ax.set_title(f"{ax.get_title()} ({bus_frequency})")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved {out_path}")


def main():
    script_dir = Path(__file__).resolve().parent
    default_input = script_dir / "events.parquet"
    default_out = script_dir

    parser = argparse.ArgumentParser(
        description="Produce PT graphs like pt/boardingCountPerBusPlot.jpg and passengersBPH"
    )
    parser.add_argument("-i", "--input", default=str(default_input), help="Events (parquet, csv, rdata)")
    parser.add_argument("-o", "--output-dir", default=str(default_out), help="Output directory")
    parser.add_argument("--bus-frequency", default="", help="Label for bus frequency (e.g. 4bph, 10mins)")
    args = parser.parse_args()

    if not Path(args.input).exists():
        print(f"Input not found: {args.input}")
        print("Create events.parquet first: py parse_matsim_events.py path/to/X.events.xml.gz -o events.parquet")
        return

    df = load_events(args.input)
    df = normalize_columns(df)

    result = get_bus_boardings_per_vehicle(df)
    if result.empty:
        print("No bus boarding events found (need TransitDriverStarts + PersonEntersVehicle)")
        return

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    plot_boardings_per_bus(result, out_dir / "boardingCountPerBusPlot.png", args.bus_frequency)
    plot_boardings_by_route(result, out_dir / "passengersBPH.png", args.bus_frequency)

    print(f"\nPT graphs saved to: {out_dir.resolve()}")
    try:
        import os
        os.startfile(str(out_dir.resolve()))
    except Exception:
        pass


if __name__ == "__main__":
    main()
