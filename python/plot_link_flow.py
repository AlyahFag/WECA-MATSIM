#!/usr/bin/env python3
"""
Produce link flow graphs like linkFlow_lubridate.R and linkFlow2.R:
- linkViolin.png: violin plot of link flow rate by hour of day (excludes buses)
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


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


def extract_link_flows(df: pd.DataFrame) -> pd.DataFrame:
    """Extract entered link events, exclude buses, add hour. Matches linkFlow2.R."""
    # MATSim uses "entered link" or "EnteredLink"
    entered = df[df["type"].str.lower().str.contains("entered link", na=False)].copy()
    if entered.empty:
        return pd.DataFrame()

    vcol = "vehicle" if "vehicle" in entered.columns else "vehicleId"
    if vcol not in entered.columns:
        return pd.DataFrame()

    # Exclude buses
    entered = entered[~entered[vcol].astype(str).str.lower().str.contains("bus", na=False)]

    entered["time"] = pd.to_numeric(entered["time"], errors="coerce")
    entered = entered.dropna(subset=["time"])

    link_col = "link" if "link" in entered.columns else "linkId"
    if link_col not in entered.columns:
        return pd.DataFrame()

    # Hour of day (seconds since midnight -> hour 0-23)
    entered["hour"] = (entered["time"] // 3600).astype(int)
    entered = entered[entered["hour"].between(0, 30)]  # typical sim day

    # Flow per link per hour
    flows = entered.groupby([link_col, "hour"]).size().reset_index(name="flow")
    return flows


def plot_link_violin(flows: pd.DataFrame, out_path: Path):
    """Violin plot of link flow by hour (like linkFlow_lubridate.R ggsave linkViolin.png)."""
    if flows.empty or len(flows) < 10:
        print("Not enough link flow data")
        return

    hours = sorted(flows["hour"].unique())
    hours = [h for h in hours if 6 <= h <= 23]

    if not hours:
        print("No data in hours 6-23")
        return

    fig, ax = plt.subplots(figsize=(10, 6))
    parts = ax.violinplot(
        [flows[flows["hour"] == h]["flow"].values for h in hours],
        positions=range(len(hours)),
        showmeans=True,
        showmedians=True,
    )
    for pc in parts["bodies"]:
        pc.set_facecolor("#4a90d9")
        pc.set_alpha(0.6)
    ax.set_xticks(range(len(hours)))
    ax.set_xticklabels([str(h) for h in hours])
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Link flow rate (vehicles/hour)")
    ax.set_title("Link flow by hour of day (excluding buses)")
    ax.set_ylim(0, None)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved {out_path}")


def main():
    script_dir = Path(__file__).resolve().parent
    default_input = script_dir / "events.parquet"
    default_out = script_dir

    parser = argparse.ArgumentParser(
        description="Produce link flow violin plot (like linkFlow_lubridate.R)"
    )
    parser.add_argument("-i", "--input", default=str(default_input), help="Events (parquet, csv, rdata)")
    parser.add_argument("-o", "--output-dir", default=str(default_out), help="Output directory")
    args = parser.parse_args()

    if not Path(args.input).exists():
        print(f"Input not found: {args.input}")
        print("Create events.parquet first: py parse_matsim_events.py path/to/X.events.xml.gz -o events.parquet")
        return

    df = load_events(args.input)
    flows = extract_link_flows(df)

    if flows.empty:
        print("No 'entered link' events found (or all filtered out)")
        return

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    plot_link_violin(flows, out_dir / "linkViolin.png")

    print(f"\nLink flow graph saved to: {out_dir.resolve()}")
    try:
        import os
        os.startfile(str(out_dir.resolve()))
    except Exception:
        pass


if __name__ == "__main__":
    main()
