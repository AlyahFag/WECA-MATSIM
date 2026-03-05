#!/usr/bin/env python3
"""
Compare simulated bus patronage across frequencies from R .rds or CSV files.
Recreates the bphComparison bar chart style.
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

# RColorBrewer Paired palette
PAIRED = ["#a6cee3", "#1f78b4", "#b2df8a", "#33a02c", "#fb9a99", "#e31a1c", "#fdbf6f", "#ff7f00"]


def load_rds(path: str) -> pd.DataFrame:
    import pyreadr
    data = pyreadr.read_r(str(path))
    return data[list(data.keys())[0]]


def main():
    parser = argparse.ArgumentParser(description="Compare simulated patronage by frequency")
    parser.add_argument("inputs", nargs="+", help="Paths to boardingCount*.rds or CSV files")
    parser.add_argument("-o", "--output", default="simulated_patronage_comparison.png")
    parser.add_argument("--labels", nargs="+", help="Labels for each frequency (e.g. 1bph 2bph 4bph 6bph)")
    args = parser.parse_args()

    all_data = []
    for i, path in enumerate(args.inputs):
        path = Path(path)
        if not path.exists():
            print(f"Skip: {path}")
            continue
        label = path.stem.replace("boardingCount", "").replace("boardingCountPerBus", "").replace(".rds", "").replace(".csv", "")
        if args.labels and i < len(args.labels):
            label = args.labels[i]

        if path.suffix == ".rds":
            df = load_rds(path)
        else:
            df = pd.read_csv(path)

        # Expect columns: bus_frequency or similar, boardings, routeDescription (optional)
        board_col = "boardings" if "boardings" in df.columns else None
        if not board_col:
            for c in df.columns:
                if "board" in c.lower():
                    board_col = c
                    break
        total = df[board_col].sum() if board_col else len(df)

        freq_col = "bus_frequency" if "bus_frequency" in df.columns else None
        route_col = "routeDescription" if "routeDescription" in df.columns else None

        if route_col and freq_col:
            for (freq, route), grp in df.groupby([freq_col, route_col]):
                all_data.append({"frequency": freq or label, "route": route, "boardings": grp["boardings"].sum()})
        else:
            all_data.append({"frequency": label, "route": "total", "boardings": total})

    if not all_data:
        print("No data to plot")
        return

    df = pd.DataFrame(all_data)

    if "route" in df.columns and df["route"].nunique() > 1 and df["route"].iloc[0] != "total":
        # Grouped bar chart by route
        pivot = df.pivot_table(index="frequency", columns="route", values="boardings", fill_value=0)
        fig, ax = plt.subplots(figsize=(10, 6))
        pivot.plot(kind="bar", ax=ax, color=PAIRED[:pivot.shape[1]], width=0.8)
        ax.set_ylabel("Passengers boarding per day")
        ax.set_xlabel("Bus frequency")
        ax.set_title("Simulated Bus Patronage by Frequency and Route")
        ax.legend(title="Route", bbox_to_anchor=(1.02, 1))
        plt.xticks(rotation=0)
    else:
        # Simple bar chart
        fig, ax = plt.subplots(figsize=(8, 5))
        totals = df.groupby("frequency")["boardings"].sum()
        bars = ax.bar(totals.index, totals.values, color=PAIRED[0])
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
