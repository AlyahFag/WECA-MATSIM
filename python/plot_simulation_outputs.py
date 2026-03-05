#!/usr/bin/env python3
"""
Plot graphs from MATSim simulation output (scorestats, modestats, legHistogram).
No events file needed – uses CSV and TXT that MATSim always writes.
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def plot_scorestats(csv_path: Path, out_path: Path):
    """Plot average score per iteration."""
    df = pd.read_csv(csv_path, sep=";")
    if df.empty:
        print("No scorestats data")
        return

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(df["iteration"], df["avg_executed"], "o-", label="avg executed", linewidth=2)
    ax.plot(df["iteration"], df["avg_worst"], "--", alpha=0.7, label="avg worst")
    ax.plot(df["iteration"], df["avg_best"], "--", alpha=0.7, label="avg best")
    ax.set_xlabel("Iteration")
    ax.set_ylabel("Score")
    ax.set_title("MATSim score over iterations")
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"Saved {out_path}")


def plot_modestats(csv_path: Path, out_path: Path):
    """Plot mode share (bike, car, pt, walk) per iteration."""
    df = pd.read_csv(csv_path, sep=";")
    if df.empty:
        print("No modestats data")
        return

    modes = [c for c in df.columns if c != "iteration"]
    fig, ax = plt.subplots(figsize=(8, 5))
    x = df["iteration"]
    bottom = 0
    colors = {"bike": "#A8C545", "car": "#00a388", "pt": "#006ca3", "walk": "#001ba3"}
    for m in modes:
        ax.bar(x, df[m], bottom=bottom, label=m, color=colors.get(m, "gray"))
        bottom = bottom + df[m].values

    ax.set_xlabel("Iteration")
    ax.set_ylabel("Mode share")
    ax.set_title("Mode share over iterations")
    ax.legend()
    ax.set_ylim(0, 1)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"Saved {out_path}")


def plot_leg_histogram(txt_path: Path, out_path: Path):
    """Plot departures over time of day from legHistogram."""
    df = pd.read_csv(txt_path, sep="\t")
    if df.empty or "departures_all" not in df.columns:
        print("No legHistogram data or wrong format")
        return

    # legHistogram has: time(HH:MM:SS), time(seconds), departures_all, ...
    # Column index 1 = seconds
    hours = pd.to_numeric(df.iloc[:, 1], errors="coerce") / 3600

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.fill_between(hours, df["departures_all"], alpha=0.6)
    ax.plot(hours, df["departures_all"], linewidth=1)
    ax.set_xlabel("Time of day (hours)")
    ax.set_ylabel("Departures")
    ax.set_title("Departures over time of day (all modes)")
    ax.set_xlim(0, 24)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"Saved {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Plot MATSim output graphs")

    parser.add_argument(
        "output_dir",
        nargs="?",
        default=r"C:\Users\ek23960\Downloads\Codes\matsim-example-project-master\matsim-example-project-master\simulation_output\bus6or7_4bph",
        help="Path to simulation output folder (e.g. simulation_output/bus6or7_4bph)",
    )
    parser.add_argument("-o", "--out-dir", help="Where to save PNGs (default: same as output_dir)")
    args = parser.parse_args()

    out_root = Path(args.output_dir)
    save_dir = Path(args.out_dir) if args.out_dir else out_root
    save_dir.mkdir(parents=True, exist_ok=True)

    # 1. Score stats
    score_path = out_root / "scorestats.csv"
    if score_path.exists():
        plot_scorestats(score_path, save_dir / "scorestats.png")
    else:
        print(f"Not found: {score_path}")

    # 2. Mode stats
    mode_path = out_root / "modestats.csv"
    if mode_path.exists():
        plot_modestats(mode_path, save_dir / "modestats.png")
    else:
        print(f"Not found: {mode_path}")

    # 3. Leg histogram (use last iteration)
    iters = out_root / "ITERS"
    if iters.exists():
        leg_dirs = sorted([d for d in iters.iterdir() if d.is_dir() and d.name.startswith("it.")],
                         key=lambda x: int(x.name.replace("it.", "")))
        for d in reversed(leg_dirs):
            num = d.name.replace("it.", "")
            hist = d / f"{num}.legHistogram.txt"
            if hist.exists():
                plot_leg_histogram(hist, save_dir / "legHistogram.png")
                break
    else:
        print("No ITERS folder")

    print(f"\nGraphs saved to: {save_dir}")


if __name__ == "__main__":
    main()
