#!/usr/bin/env python3
"""
Extract trip statistics from MATSim events DataFrame:
- Total trips by mode
- Average travel time by mode
- Bus boardings per stop per hour
"""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

MODE_COLOURS = {"car": "#00a388", "bike": "#A8C545", "pt": "#006ca3", "walk": "#001ba3"}


def load_events(path: str) -> pd.DataFrame:
    """Load events from parquet, CSV, or Rdata."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix == ".csv":
        return pd.read_csv(path)
    if path.suffix in (".rdata", ".rda") or "rdata" in path.name.lower():
        try:
            import pyreadr
            data = pyreadr.read_r(str(path))
            return data[list(data.keys())[0]]
        except ImportError:
            raise ImportError("pyreadr required for .rdata files: pip install pyreadr")
    raise ValueError(f"Unsupported format: {path.suffix}")


def normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize MATSim event column names (various conventions)."""
    rename = {}
    if "agentId" in df.columns and "person" not in df.columns:
        rename["agentId"] = "person"
    if "mode" in df.columns and "legMode" not in df.columns:
        rename["mode"] = "legMode"
    if rename:
        df = df.rename(columns=rename)
    return df


def extract_trips_by_mode(df: pd.DataFrame) -> pd.DataFrame:
    """Total trips by mode from departure/arrival events."""
    dep = df[df["type"].isin(["departure", "PersonDeparture"])].copy()
    arr = df[df["type"].isin(["arrival", "PersonArrival"])].copy()

    mode_col = "legMode" if "legMode" in df.columns else "mode"
    if mode_col not in dep.columns:
        return pd.DataFrame({"mode": [], "trips": []})

    trips = dep.groupby(mode_col).size().reset_index(name="trips")
    trips = trips.rename(columns={mode_col: "mode"})
    return trips


def extract_avg_travel_time_by_mode(df: pd.DataFrame) -> pd.DataFrame:
    """Average travel time (seconds) by mode."""
    dep = df[df["type"].isin(["departure", "PersonDeparture"])].copy()
    arr = df[df["type"].isin(["arrival", "PersonArrival"])].copy()

    mode_col = "legMode" if "legMode" in df.columns else "mode"
    person_col = "person" if "person" in df.columns else "agentId"
    if mode_col not in dep.columns or person_col not in dep.columns:
        return pd.DataFrame({"mode": [], "avg_travel_time_sec": []})

    dep = dep[[person_col, "time", mode_col]].rename(columns={"time": "dep_time", mode_col: "mode"})
    arr = arr[[person_col, "time"]].rename(columns={"time": "arr_time"})

    # Match departures to arrivals by order within person
    dep = dep.sort_values([person_col, "dep_time"])
    arr = arr.sort_values([person_col, "arr_time"])

    # Pair departures with arrivals by order within person
    dep["_idx"] = dep.groupby(person_col).cumcount()
    arr["_idx"] = arr.groupby(person_col).cumcount()
    merged = dep.merge(arr, on=[person_col, "_idx"])
    merged["travel_time"] = merged["arr_time"] - merged["dep_time"]
    merged = merged[merged["travel_time"] > 0]

    avg = merged.groupby("mode")["travel_time"].mean().reset_index(name="avg_travel_time_sec")
    return avg


def extract_bus_boardings_per_stop_per_hour(df: pd.DataFrame) -> pd.DataFrame:
    """Bus boardings per stop per hour. Excludes pt_bus drivers."""
    pev = df[df["type"] == "PersonEntersVehicle"].copy()
    pev = pev[~pev["person"].astype(str).str.startswith("pt_bus", na=False)]

    varr = df[df["type"] == "VehicleArrivesAtFacility"].copy()
    vdep = df[df["type"] == "VehicleDepartsAtFacility"].copy()

    if pev.empty or varr.empty or vdep.empty:
        return pd.DataFrame({"facility": [], "hour": [], "boardings": []})

    # Get facility for each boarding: vehicle at facility when person boards
    pev["time"] = pd.to_numeric(pev["time"], errors="coerce")
    varr["time"] = pd.to_numeric(varr["time"], errors="coerce")
    vdep["time"] = pd.to_numeric(vdep["time"], errors="coerce")

    facility_col = "facility" if "facility" in varr.columns else "atStop"
    vehicle_col = "vehicle" if "vehicle" in pev.columns else "vehicleId"

    varr = varr.rename(columns={"time": "arr_time"})
    vdep = vdep.rename(columns={"time": "dep_time"})
    vcol = "vehicle" if "vehicle" in varr.columns else "vehicleId"
    stops = varr.merge(vdep, on=[vcol, facility_col], suffixes=("", "_dep"))

    boardings = []
    for _, row in pev.iterrows():
        v = row.get("vehicle", row.get("vehicleId"))
        t = row["time"]
        matches = stops[(stops[vcol] == v) & (stops["arr_time"] <= t) & (stops["dep_time"] >= t)]
        if not matches.empty:
            fac = matches.iloc[0][facility_col]
            boardings.append({"facility": fac, "time": t})

    if not boardings:
        return pd.DataFrame({"facility": [], "hour": [], "boardings": []})

    bdf = pd.DataFrame(boardings)
    bdf["hour"] = (bdf["time"] // 3600).astype(int)
    result = bdf.groupby(["facility", "hour"]).size().reset_index(name="boardings")
    return result


def plot_trips_by_mode(trips: pd.DataFrame, save_path: Path):
    """Bar chart of trips by mode."""
    if trips.empty:
        return
    colors = [MODE_COLOURS.get(m, "#888888") for m in trips["mode"]]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(trips["mode"], trips["trips"], color=colors)
    ax.set_xlabel("Mode")
    ax.set_ylabel("Trips")
    ax.set_title("Trips by mode")
    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close()
    print(f"Saved {save_path}")


def plot_avg_travel_time(avg_tt: pd.DataFrame, save_path: Path):
    """Bar chart of average travel time by mode (minutes)."""
    if avg_tt.empty:
        return
    avg_tt = avg_tt.copy()
    avg_tt["avg_min"] = avg_tt["avg_travel_time_sec"] / 60
    colors = [MODE_COLOURS.get(m, "#888888") for m in avg_tt["mode"]]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(avg_tt["mode"], avg_tt["avg_min"], color=colors)
    ax.set_xlabel("Mode")
    ax.set_ylabel("Avg travel time (min)")
    ax.set_title("Average travel time by mode")
    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close()
    print(f"Saved {save_path}")


def plot_bus_boardings_by_hour(bus_boardings: pd.DataFrame, save_path: Path):
    """Line chart of bus boardings by hour."""
    if bus_boardings.empty:
        return
    by_hour = bus_boardings.groupby("hour")["boardings"].sum().reset_index()
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.fill_between(by_hour["hour"], by_hour["boardings"], alpha=0.6)
    ax.plot(by_hour["hour"], by_hour["boardings"], "o-")
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Boardings")
    ax.set_title("Bus boardings by hour")
    ax.set_xlim(0, 30)
    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close()
    print(f"Saved {save_path}")


def main():
    script_dir = Path(__file__).resolve().parent
    default_input = script_dir / "events.parquet"
    parser = argparse.ArgumentParser(description="Extract trip stats from MATSim events")
    parser.add_argument("-i", "--input", default=str(default_input), help="Path to events (parquet, csv, or rdata)")
    parser.add_argument("-o", "--output-dir", default=str(script_dir), help="Output directory for CSVs")
    parser.add_argument("--json", action="store_true", help="Also output JSON summary")
    args = parser.parse_args()

    if not Path(args.input).exists():
        print(f"Input file not found: {args.input}")
        print("Create it first: py parse_matsim_events.py path/to/X.events.xml.gz -o events.parquet")
        return

    df = load_events(args.input)
    df = normalize_column_names(df)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    trips = extract_trips_by_mode(df)
    trips.to_csv(out_dir / "trips_by_mode.csv", index=False)
    print(f"Trips by mode:\n{trips.to_string()}")

    avg_tt = extract_avg_travel_time_by_mode(df)
    if not avg_tt.empty:
        avg_tt.to_csv(out_dir / "avg_travel_time_by_mode.csv", index=False)
        print(f"\nAvg travel time by mode:\n{avg_tt.to_string()}")

    bus_boardings = extract_bus_boardings_per_stop_per_hour(df)
    bus_boardings.to_csv(out_dir / "bus_boardings_per_stop_per_hour.csv", index=False)
    print(f"\nBus boardings (sample):\n{bus_boardings.head(10).to_string()}")

    # Visual plots
    plot_trips_by_mode(trips, out_dir / "trips_by_mode.png")
    if not avg_tt.empty:
        plot_avg_travel_time(avg_tt, out_dir / "avg_travel_time_by_mode.png")
    plot_bus_boardings_by_hour(bus_boardings, out_dir / "bus_boardings_by_hour.png")

    print(f"\nPlots saved to: {out_dir.resolve()}")
    try:
        import os
        os.startfile(str(out_dir.resolve()))
    except Exception:
        pass

    if args.json:
        summary = {
            "trips_by_mode": trips.to_dict(orient="records"),
            "avg_travel_time_by_mode": avg_tt.to_dict(orient="records") if not avg_tt.empty else [],
            "total_bus_boardings": int(bus_boardings["boardings"].sum()),
        }
        with open(out_dir / "trip_stats_summary.json", "w") as f:
            json.dump(summary, f, indent=2)
        print(f"\nSaved JSON summary to {out_dir / 'trip_stats_summary.json'}") 


if __name__ == "__main__":
    main()
