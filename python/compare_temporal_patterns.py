#!/usr/bin/env python3
"""
Compare temporal pattern SHAPE of boardings (real vs MATSim).
Normalise to 0-1 and overlay: do morning/afternoon peaks align?
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def load_ticketing_hourly(path: str, operator_col: str = "Operator") -> pd.DataFrame:
    """Boardings by hour per operator from ticketing CSV."""
    df = pd.read_csv(path)
    df["hour"] = pd.to_datetime(df["Scheduled_Start_Time"], format="%H:%M", errors="coerce").dt.hour
    df["boardings"] = df.get("Passenger_Count", 1).fillna(1).astype(int)
    if operator_col not in df.columns:
        operator_col = "Operator" if "Operator" in df.columns else df.columns[0]
    by_hour = df.groupby([operator_col, "hour"])["boardings"].sum().reset_index()
    return by_hour


def load_matsim_hourly(path: str) -> pd.DataFrame:
    """Boardings by hour from MATSim events or pre-computed CSV."""
    path = Path(path)
    if path.suffix == ".csv":
        df = pd.read_csv(path)
        if "hour" in df.columns and "boardings" in df.columns:
            return df
        if "time" in df.columns:
            df["hour"] = pd.to_numeric(df["time"], errors="coerce") // 3600
            return df.groupby("hour")["boardings"].sum().reset_index()
    return pd.DataFrame()


def get_matsim_boardings_from_events(events_path: str) -> pd.DataFrame:
    """Extract bus boardings by hour from events file."""
    path = Path(events_path)
    if path.suffix == ".parquet":
        events = pd.read_parquet(path)
    elif path.suffix == ".csv":
        events = pd.read_csv(path)
    else:
        import pyreadr
        data = pyreadr.read_r(str(path))
        events = data[list(data.keys())[0]]
    pev = events[events["type"] == "PersonEntersVehicle"]
    pev = pev[~pev["person"].astype(str).str.startswith("pt_bus", na=False)]
    if pev.empty:
        return pd.DataFrame({"hour": [], "boardings": []})
    pev["time"] = pd.to_numeric(pev["time"], errors="coerce")
    pev["hour"] = (pev["time"] // 3600).astype(int)
    return pev.groupby("hour").size().reset_index(name="boardings")


def normalise_by_max(df: pd.DataFrame, value_col: str = "boardings", group_col: str = None) -> pd.DataFrame:
    """Normalise to 0-1 proportion per group."""
    df = df.copy()
    if group_col:
        df["norm"] = df.groupby(group_col)[value_col].transform(lambda x: x / x.max() if x.max() > 0 else x)
    else:
        df["norm"] = df[value_col] / df[value_col].max() if df[value_col].max() > 0 else 0
    return df


def main():
    parser = argparse.ArgumentParser(description="Compare temporal pattern shape")
    parser.add_argument("ticketing", help="Ticketing CSV path")
    parser.add_argument("matsim", help="MATSim events path or boardings CSV")
    parser.add_argument("-o", "--output", default="temporal_comparison.png")
    parser.add_argument("--operator", default="Operator", help="Column for operator grouping")
    args = parser.parse_args()

    real = load_ticketing_hourly(args.ticketing, args.operator)
    real = real.fillna(0)

    matsim_path = Path(args.matsim)
    if matsim_path.suffix == ".csv":
        matsim = pd.read_csv(matsim_path)
        if "hour" not in matsim.columns and "time" in matsim.columns:
            matsim["hour"] = pd.to_numeric(matsim["time"], errors="coerce") // 3600
        if "boardings" not in matsim.columns:
            matsim["boardings"] = 1
        matsim = matsim.groupby("hour")["boardings"].sum().reset_index()
    else:
        matsim = get_matsim_boardings_from_events(args.matsim)

    if matsim.empty or real.empty:
        print("Insufficient data")

    # Normalise per operator for real, single curve for MATSim
    real_norm = normalise_by_max(real, group_col=args.operator)
    matsim_norm = normalise_by_max(matsim, group_col=None)
    matsim_norm = matsim_norm.rename(columns={"norm": "matsim_norm"})

    fig, ax = plt.subplots(figsize=(10, 5))
    for op, grp in real_norm.groupby(args.operator):
        ax.plot(grp["hour"], grp["norm"], label=f"Real ({op})", alpha=0.8)
    ax.plot(matsim_norm["hour"], matsim_norm["matsim_norm"], label="MATSim", color="black", linewidth=2)
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Normalised proportion (0-1)")
    ax.set_title("Temporal Pattern Comparison: Real vs MATSim (shape only)")
    ax.legend()
    ax.set_xticks(range(0, 24, 2))
    ax.set_xlim(0, 23)
    plt.tight_layout()
    plt.savefig(args.output, dpi=150)
    plt.close()
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
