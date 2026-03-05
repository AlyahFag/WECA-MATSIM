#!/usr/bin/env python3
"""
Apply k-anonymity via grid snapping to ticketing coordinates.
Grid sizes: 100m, 250m, 500m, 1km.
Output: unique stops lost, boardings merged, privacy-utility trade-off visualisation.
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
# Approximate meters per degree at Bristol (~51.45 N)
M_PER_DEG_LAT = 111320
M_PER_DEG_LON = 69670  # cos(51.45) * 111320


def snap_to_grid(lat: float, lon: float, cell_m: float) -> tuple:
    """Snap (lat, lon) to grid cell of size cell_m meters. Return cell center (lat, lon)."""
    cell_deg_lat = cell_m / M_PER_DEG_LAT
    cell_deg_lon = cell_m / M_PER_DEG_LON
    cell_lat = round(lat / cell_deg_lat) * cell_deg_lat
    cell_lon = round(lon / cell_deg_lon) * cell_deg_lon
    return cell_lat, cell_lon


def analyze_grid_size(df: pd.DataFrame, cell_m: float) -> dict:
    """For a grid size, compute unique stops lost and boardings merged."""
    df = df.copy()
    df["cell"] = df.apply(lambda r: snap_to_grid(r["Latitude"], r["Longitude"], cell_m), axis=1)
    n_original_stops = len(df.drop_duplicates(["Latitude", "Longitude"]))
    n_cells = df["cell"].nunique()
    stops_lost = max(0, n_original_stops - n_cells)
    # Boardings merged: for each cell with >1 record, (count-1) boardings are "merged"
    cell_counts = df.groupby("cell")["boardings"].sum()
    cell_records = df.groupby("cell").size()
    merged = int((cell_records - 1).clip(lower=0).sum())
    total_boardings = df["boardings"].sum()
    return {
        "grid_m": cell_m,
        "original_stops": n_original_stops,
        "unique_cells": n_cells,
        "stops_lost": stops_lost,
        "boardings_merged": int(merged),
        "total_boardings": int(total_boardings),
    }


def main():
    parser = argparse.ArgumentParser(description="k-anonymity via grid snapping")
    parser.add_argument("input", default="all_ops_ticketer_feb_wk1.csv", nargs="?", help="Ticketing CSV")
    parser.add_argument("-o", "--output-dir", default=".")
    parser.add_argument("--grid-sizes", nargs="+", type=float, default=[100, 250, 500, 1000])
    args = parser.parse_args()

    df = pd.read_csv(args.input)
    df["boardings"] = df.get("Passenger_Count", 1).fillna(1).astype(int)
    df = df.dropna(subset=["Latitude", "Longitude"])

    results = []
    for cell_m in args.grid_sizes:
        r = analyze_grid_size(df, cell_m)
        results.append(r)

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Save CSV
    summary = pd.DataFrame(results)
    summary.to_csv(out / "kanonymity_summary.csv", index=False)
    print(summary.to_string())

    # Trade-off plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    x = [str(int(g)) + "m" for g in summary["grid_m"]]
    ax1.bar(x, summary["stops_lost"], color="#e74c3c")
    ax1.set_xlabel("Grid cell size")
    ax1.set_ylabel("Unique stops lost")
    ax1.set_title("Privacy vs Utility: Stops Lost")

    ax2.bar(x, summary["boardings_merged"], color="#3498db")
    ax2.set_xlabel("Grid cell size")
    ax2.set_ylabel("Boardings merged into same cell")
    ax2.set_title("Privacy vs Utility: Boardings Merged")

    plt.tight_layout()
    plt.savefig(out / "privacy_utility_tradeoff.png", dpi=150)
    plt.close()
    print(f"Saved {out / 'privacy_utility_tradeoff.png'}")


if __name__ == "__main__":
    main()
