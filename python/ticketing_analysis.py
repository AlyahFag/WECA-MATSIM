#!/usr/bin/env python3
"""
Real bus ticketing data analysis.
Produces: (a) folium map of stops by boardings, (b) bar chart by hour,
(c) passenger type breakdown, (d) boardings per service, (e) heatmap hour x day of week.
"""
import argparse
from pathlib import Path

import folium
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def load_ticketing(path: str) -> pd.DataFrame:
    """Load ticketing CSV."""
    df = pd.read_csv(path)
    # Parse time and date
    df["hour"] = pd.to_datetime(df["Scheduled_Start_Time"], format="%H:%M", errors="coerce").dt.hour
    df["date"] = pd.to_datetime(df["Scheduled_Start_Date"], errors="coerce")
    df["day_of_week"] = df["date"].dt.dayofweek
    df["boardings"] = df.get("Passenger_Count", 1).fillna(1).astype(int)
    return df


def plot_map(df: pd.DataFrame, output: str):
    """Folium map: stops sized by boarding count."""
    # Aggregate by Bus_Stop (or Lat/Lon if Bus_Stop missing)
    if "Bus_Stop" in df.columns:
        agg = df.groupby(["Bus_Stop", "Latitude", "Longitude"]).agg({"boardings": "sum"}).reset_index()
    else:
        agg = df.groupby(["Latitude", "Longitude"]).agg({"boardings": "sum"}).reset_index()
        agg["Bus_Stop"] = "Stop"

    agg = agg.dropna(subset=["Latitude", "Longitude"])
    center_lat, center_lon = agg["Latitude"].mean(), agg["Longitude"].mean()
    m = folium.Map(location=[center_lat, center_lon], zoom_start=11, tiles="OpenStreetMap")

    max_b = agg["boardings"].max()
    for _, row in agg.iterrows():
        r = max(5, 5 + 20 * (row["boardings"] / max_b) if max_b > 0 else 5)
        folium.CircleMarker(
            location=[row["Latitude"], row["Longitude"]],
            radius=r,
            popup=f"{row.get('Bus_Stop', 'Stop')}: {int(row['boardings'])} boardings",
            color="blue",
            fill=True,
        ).add_to(m)
    m.save(output)
    print(f"Saved {output}")


def plot_hour_bar(df: pd.DataFrame, output: str):
    """Bar chart: boardings by hour of day."""
    by_hour = df.groupby("hour")["boardings"].sum().reindex(range(24), fill_value=0)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(by_hour.index, by_hour.values, color="#4e79a7")
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Boardings")
    ax.set_title("Boardings by Hour of Day")
    ax.set_xticks(range(0, 24, 2))
    plt.tight_layout()
    plt.savefig(output, dpi=150)
    plt.close()
    print(f"Saved {output}")


def plot_passenger_type(df: pd.DataFrame, output: str):
    """Breakdown by passenger type."""
    if "Passenger_Type" not in df.columns:
        print("No Passenger_Type column, skipping")
        return
    by_type = df.groupby("Passenger_Type")["boardings"].sum().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(range(len(by_type)), by_type.values, color="#e15759", tick_label=by_type.index)
    ax.set_xlabel("Passenger Type")
    ax.set_ylabel("Boardings")
    ax.set_title("Boardings by Passenger Type")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(output, dpi=150)
    plt.close()
    print(f"Saved {output}")


def plot_service_bar(df: pd.DataFrame, output: str):
    """Boardings per service route."""
    if "Service" not in df.columns:
        print("No Service column, skipping")
        return
    by_svc = df.groupby("Service")["boardings"].sum().sort_values(ascending=False).head(20)
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(range(len(by_svc)), by_svc.values, color="#76b7b2")
    ax.set_yticks(range(len(by_svc)))
    ax.set_yticklabels(by_svc.index)
    ax.set_xlabel("Boardings")
    ax.set_ylabel("Service (route)")
    ax.set_title("Boardings per Service Route (top 20)")
    plt.tight_layout()
    plt.savefig(output, dpi=150)
    plt.close()
    print(f"Saved {output}")


def plot_heatmap(df: pd.DataFrame, output: str):
    """Heatmap: boardings by hour x day of week."""
    pivot = df.pivot_table(index="day_of_week", columns="hour", values="boardings", aggfunc="sum", fill_value=0)
    dow_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    pivot = pivot.reindex(range(7)).fillna(0)
    pivot.index = [dow_names[i] for i in pivot.index]
    fig, ax = plt.subplots(figsize=(12, 4))
    sns.heatmap(pivot, ax=ax, cmap="YlOrRd", cbar_kws={"label": "Boardings"})
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Day of week")
    ax.set_title("Boardings by Hour and Day of Week")
    plt.tight_layout()
    plt.savefig(output, dpi=150)
    plt.close()
    print(f"Saved {output}")


def main():
    parser = argparse.ArgumentParser(description="Ticketing data analysis")
    parser.add_argument("input", nargs="?", default="all_ops_ticketer_feb_wk1.csv", help="Ticketing CSV path")
    parser.add_argument("-o", "--output-dir", default=".", help="Output directory")
    args = parser.parse_args()

    df = load_ticketing(args.input)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    plot_map(df, str(out / "ticketing_stops_map.html"))
    plot_hour_bar(df, str(out / "ticketing_boardings_by_hour.png"))
    plot_passenger_type(df, str(out / "ticketing_by_passenger_type.png"))
    plot_service_bar(df, str(out / "ticketing_by_service.png"))
    plot_heatmap(df, str(out / "ticketing_heatmap_hour_dow.png"))


if __name__ == "__main__":
    main()
