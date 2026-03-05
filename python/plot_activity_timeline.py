#!/usr/bin/env python3
"""
Create agent activity timeline heatmaps from MATSim events.
Two heatmaps: (1) coloured by activity type, (2) coloured by travel mode.
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

# Activity colours (from agentPlansHeatmap.R)
ACT_COLOURS = {
    "home": "#e96b56",
    "work": "#fafa6e",
    "shop": "#ffc953",
    "leisure": "#fc994f",
    "education": "#9b2764",
    "escort": "#c8445f",
    "business": "#651962",
    "other": "grey90",
}

MODE_COLOURS = {
    "car": "#00a388",
    "bike": "#A8C545",
    "pt": "#006ca3",
    "walk": "#001ba3",
    "other": "grey90",
}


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


def build_timeline_df(events: pd.DataFrame, sample_size: int = 30, bin_minutes: int = 5) -> pd.DataFrame:
    """Build agent x time_bin dataframe with activity/mode per cell."""
    person_col = "person" if "person" in events.columns else "agentId"
    events = events[events[person_col].notna()].copy()
    events = events[~events[person_col].astype(str).str.startswith("pt_bus", na=False)]

    relevant = events[events["type"].isin(["departure", "actstart", "PersonDeparture", "ActivityStart"])]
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

    # Convert time (seconds) to datetime-like for binning
    base_date = pd.Timestamp("1980-07-10")
    relevant["dt"] = base_date + pd.to_timedelta(relevant["time"], unit="s")
    relevant["time_bin"] = relevant["dt"].dt.floor(f"{bin_minutes}min")

    # Combine legMode and actType into activity
    relevant["activity"] = relevant[act_col].fillna(relevant[mode_col])
    relevant["activity"] = relevant["activity"].fillna("other")
    relevant.loc[relevant["type"].isin(["departure", "PersonDeparture"]), "activity"] = (
        relevant.loc[relevant["type"].isin(["departure", "PersonDeparture"]), mode_col]
    ).fillna("other")

    # Build full grid: all time bins x all persons
    time_bins = pd.date_range("1980-07-10 00:00:00", "1980-07-11 00:00:00", freq=f"{bin_minutes}min")[:-1]
    rows = []
    for p in persons:
        pdata = relevant[relevant[person_col] == p].sort_values("time")
        if pdata.empty:
            continue
        # Map each time bin to activity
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

    # Categorise for heatmaps
    act_types = ["home", "work", "shop", "leisure", "education", "escort", "business"]
    mode_types = ["car", "bike", "pt", "walk"]
    df["activity_type"] = df["activity"].apply(lambda x: x if x in act_types else "other")
    df["mode_type"] = df["activity"].apply(lambda x: x if x in mode_types else "other")
    return df


def plot_heatmap(df: pd.DataFrame, colour_col: str, colours: dict, title: str, subtitle: str, save_path: str) -> None:
    """Plot heatmap and save."""
    if df.empty:
        print("No data to plot")
        return

    # Pivot for heatmap
    pivot = df.pivot_table(index="person", columns="time", values=colour_col, aggfunc="first")
    pivot = pivot.sort_index(ascending=False)

    # Map to numeric for colouring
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
    ax.set_xlim(-0.5, len(pivot.columns) - 0.5)

    # Legend
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=colours[c], label=c) for c in cats if c != "other"]
    ax.legend(handles=legend_elements, loc="upper left", bbox_to_anchor=(1.02, 1))
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved {save_path}")


def main():
    parser = argparse.ArgumentParser(description="Plot agent activity timeline heatmaps")
    parser.add_argument("input", help="Path to events (parquet, csv, rdata)")
    parser.add_argument("-o", "--output-dir", default=".", help="Output directory")
    parser.add_argument("-n", "--sample-size", type=int, default=30, help="Number of agents to sample")
    parser.add_argument("--bin-minutes", type=int, default=5, help="Time bin size (minutes)")
    args = parser.parse_args()

    events = load_events(args.input)
    df = build_timeline_df(events, sample_size=args.sample_size, bin_minutes=args.bin_minutes)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    plot_heatmap(df, "activity_type", ACT_COLOURS,
                 "Agent Activity Plans", "(agent activities only)",
                 str(out_dir / "agentActivityHeatmap.png"),)

    plot_heatmap(df, "mode_type", MODE_COLOURS,
                 "Agent Activity Plans", "(travel modes only)",
                 str(out_dir / "agentModeHeatmap.png"))


if __name__ == "__main__":
    main()
