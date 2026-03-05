#!/usr/bin/env python3
"""
Load eventsDF from .rdata and recreate agent activity and mode heatmaps.
Matches agentPlansHeatmap.R style.
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyreadr

ACT_COLOURS = {
    "home": "#e96b56",
    "work": "#fafa6e",
    "shop": "#ffc953",
    "leisure": "#fc994f",
    "education": "#9b2764",
    "escort": "#c8445f",
    "business": "#651962",
    "other": "#e5e5e5",
}

MODE_COLOURS = {
    "car": "#00a388",
    "bike": "#A8C545",
    "pt": "#006ca3",
    "walk": "#001ba3",
    "other": "#e5e5e5",
}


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
        data = pyreadr.read_r(str(path))
        for name, df in data.items():
            if isinstance(df, pd.DataFrame) and ("person" in df.columns or "type" in df.columns):
                return df
        return data[list(data.keys())[0]]
    raise ValueError(f"Unsupported format: {path.suffix}. Use .parquet, .csv, or .rdata")


def build_timeline(events: pd.DataFrame, sample_size: int = 30, bin_minutes: int = 5) -> pd.DataFrame:
    """Build agent x time_bin dataframe with activity/mode per cell."""
    person_col = "person" if "person" in events.columns else "agentId"
    events = events[events[person_col].notna()].copy()
    events = events[~events[person_col].astype(str).str.startswith("pt_bus", na=False)]

    relevant = events[events["type"].isin(["departure", "actstart"])]
    if relevant.empty:
        return pd.DataFrame()

    mode_col = "legMode" if "legMode" in relevant.columns else "mode"
    act_col = "actType" if "actType" in relevant.columns else "actType"

    relevant = relevant[[person_col, "time", "type", mode_col, act_col]].copy()
    relevant["time"] = pd.to_numeric(relevant["time"], errors="coerce")
    relevant = relevant.dropna(subset=["time"])

    persons = relevant[person_col].unique()
    if sample_size and len(persons) > sample_size:
        np.random.seed(42)
        persons = np.random.choice(persons, sample_size, replace=False)

    relevant["activity"] = relevant[act_col].fillna(relevant[mode_col])
    relevant["activity"] = relevant["activity"].fillna("other")
    relevant.loc[relevant["type"] == "departure", "activity"] = (
        relevant.loc[relevant["type"] == "departure", mode_col]
    ).fillna("other")

    # Parse time - may be "HH:MM:SS" string or seconds
    if relevant["time"].dtype == object or relevant["time"].dtype.kind == "O":
        base = pd.Timestamp("1980-07-10")
        relevant["dt"] = pd.to_datetime(base.strftime("%Y-%m-%d ") + relevant["time"].astype(str), errors="coerce")
        relevant = relevant.dropna(subset=["dt"])
    else:
        relevant["dt"] = pd.Timestamp("1980-07-10") + pd.to_timedelta(relevant["time"], unit="s")
    relevant["time_bin"] = relevant["dt"].dt.floor(f"{bin_minutes}min")

    time_bins = pd.date_range("1980-07-10 00:00:00", "1980-07-11 00:00:00", freq=f"{bin_minutes}min")[:-1]
    rows = []
    for p in persons:
        pdata = relevant[relevant[person_col] == p].sort_values("time")
        if pdata.empty:
            continue
        for tb in time_bins:
            if tb <= pdata["time_bin"].min():
                act = "home"
            else:
                matches = pdata[pdata["time_bin"] <= tb]
                act = matches.iloc[-1]["activity"] if not matches.empty else "home"
            rows.append({"person": p, "time": tb, "activity": act})

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    act_types = ["home", "work", "shop", "leisure", "education", "escort", "business"]
    mode_types = ["car", "bike", "pt", "walk"]
    df["activity_type"] = df["activity"].apply(lambda x: x if x in act_types else "other")
    df["mode_type"] = df["activity"].apply(lambda x: x if x in mode_types else "other")
    return df


def plot_heatmap(df: pd.DataFrame, colour_col: str, colours: dict, title: str, subtitle: str, save_path: str, show: bool = False):
    """Plot heatmap matching R style."""
    if df.empty:
        print("No data to plot")
        return

    pivot = df.pivot_table(index="person", columns="time", values=colour_col, aggfunc="first")
    pivot = pivot.sort_index(ascending=False)

    # Filter to 06:00-18:00
    cols_06_18 = [c for c in pivot.columns if 6 <= pd.Timestamp(c).hour < 18]
    if cols_06_18:
        pivot = pivot[cols_06_18]

    cats = list(colours.keys())
    cat_to_idx = {c: i for i, c in enumerate(cats)}
    _map = getattr(pivot, "map", lambda f: pivot.applymap(f))
    mask = _map(lambda x: cat_to_idx.get(x, len(cats) - 1))

    fig, ax = plt.subplots(figsize=(11, 6))
    im = ax.imshow(mask.values, aspect="auto", cmap=plt.cm.colors.ListedColormap(list(colours.values())),
                   vmin=0, vmax=len(cats) - 1)

    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index, fontsize=8)
    ax.set_xticks(range(0, len(pivot.columns), max(1, len(pivot.columns) // 12)))
    ax.set_xticklabels([pd.Timestamp(c).strftime("%H:%M") for c in pivot.columns[::max(1, len(pivot.columns) // 12)]])
    ax.set_xlabel("Time of day")
    ax.set_ylabel("Agent")
    ax.set_title(f"{title}\n{subtitle}", fontsize=14)

    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=colours[c], label=c) for c in cats if c != "other"]
    ax.legend(handles=legend_elements, loc="upper left", bbox_to_anchor=(1.02, 1))
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches="tight")
    print(f"Saved {save_path}")
    if show:
        plt.show()
    plt.close()


def main():
    # Default: events.parquet next to this script (create with parse_matsim_events.py first)
    default_input = Path(__file__).resolve().parent / "events.parquet"
    parser = argparse.ArgumentParser(description="Plot events heatmaps from .rdata")
    parser.add_argument("-i", "--input", default=str(default_input), help="Path to events (parquet, csv, or .rdata)")
    parser.add_argument("-o", "--output-dir", default=str(Path(__file__).resolve().parent), help="Where to save PNGs")
    parser.add_argument("-n", "--sample-size", type=int, default=30)
    parser.add_argument("--bin-minutes", type=int, default=5)
    parser.add_argument("--show", action="store_true", help="Display plots in a window (blocks until closed)")
    args = parser.parse_args()

    if not Path(args.input).exists():
        print(f"Input file not found: {args.input}")
        print("Create it first: python parse_matsim_events.py path/to/X.events.xml.gz -o events.parquet")
        return

    events = load_events(args.input)
    df = build_timeline(events, sample_size=args.sample_size, bin_minutes=args.bin_minutes)

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    plot_heatmap(df, "activity_type", ACT_COLOURS,
                 "Agent Activity Plans", "(agent activities only)",
                 str(out / "agentActivityHeatmap.png"), show=args.show)
    plot_heatmap(df, "mode_type", MODE_COLOURS,
                 "Agent Activity Plans", "(travel modes only)",
                 str(out / "agentModeHeatmap.png"), show=args.show)

    print(f"\nPlots saved to: {out.resolve()}")
    print("  - agentActivityHeatmap.png")
    print("  - agentModeHeatmap.png")
    try:
        import os
        os.startfile(str(out.resolve()))  # Opens folder in File Explorer (Windows)
    except Exception:
        pass


if __name__ == "__main__":
    main()
