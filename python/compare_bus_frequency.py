#!/usr/bin/env python3
"""
Compare bus patronage across MATSim runs with different bus frequencies.
Bar chart of boardings by frequency.
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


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


def count_bus_boardings(events: pd.DataFrame) -> int:
    """Count bus boardings (PersonEntersVehicle exclude pt_bus drivers)."""
    pev = events[events["type"] == "PersonEntersVehicle"]
    pev = pev[~pev["person"].astype(str).str.startswith("pt_bus", na=False)]
    return len(pev)


def main():
    parser = argparse.ArgumentParser(description="Compare bus patronage by frequency")
    parser.add_argument("inputs", nargs="+", help="Paths to events files or (label,path) pairs")
    parser.add_argument("-o", "--output", default="bus_frequency_comparison.png")
    parser.add_argument("--labels", nargs="+", help="Labels for each frequency (e.g. 2bph 4bph 6bph)")
    args = parser.parse_args()

    # Parse inputs: either (label, path) or just paths
    if len(args.inputs) % 2 == 0 and args.labels is None:
        # Assume pairs: label1 path1 label2 path2
        pairs = [(args.inputs[i], args.inputs[i + 1]) for i in range(0, len(args.inputs), 2)]
    else:
        pairs = [(Path(p).stem or f"run{i}", p) for i, p in enumerate(args.inputs)]

    if args.labels and len(args.labels) == len(pairs):
        pairs = [(args.labels[i], p[1]) for i, p in enumerate(pairs)]

    results = []
    for label, path in pairs:
        if not Path(path).exists():
            print(f"Warning: {path} not found, skipping")
            continue
        events = load_events(path)
        count = count_bus_boardings(events)
        results.append({"frequency": label, "boardings": count})

    if not results:
        print("No data to plot")
        return

    df = pd.DataFrame(results)

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(df["frequency"], df["boardings"], color="#4e79a7", edgecolor="black")
    ax.set_ylabel("Passengers boarding per day")
    ax.set_xlabel("Bus frequency")
    ax.set_title("Simulated Bus Patronage by Frequency")
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 5,
                str(int(bar.get_height())), ha="center", va="bottom", fontsize=10)
    plt.tight_layout()
    plt.savefig(args.output, dpi=150)
    plt.close()
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
