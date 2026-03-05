#!/usr/bin/env python3
"""
View MATSim simulation outputs in Python.
Lists ITERS contents, parses events, and prints summary stats.
Adjust OUTPUT path below to your simulation output folder.
"""
import gzip
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

# Path to your simulation output (code in Downloads, output saved there)
OUTPUT = Path(r"C:\Users\ek23960\Downloads\Codes\matsim-example-project-master\matsim-example-project-master\simulation_output\bus6or7_4bph")


def main():
    iters_dir = OUTPUT / "ITERS"
    if not iters_dir.exists():
        print(f"ITERS folder not found: {iters_dir}")
        print("Check that OUTPUT path is correct and the simulation has run.")
        return

    # 1. List what's in ITERS
    print("--- ITERS contents ---")
    for d in sorted(iters_dir.iterdir(), key=lambda x: (0, x.name) if not x.name.startswith("it.") else (1, int(x.name.replace("it.", "")))):
        if d.is_dir():
            files = [f.name for f in d.glob("*")]
            print(f"  {d.name}: {files}")

    # 2. Find first events file
    events_path = None
    for it_dir in sorted(iters_dir.iterdir(), key=lambda x: int(x.name.replace("it.", "")) if x.name.startswith("it.") else -1):
        if not it_dir.is_dir() or not it_dir.name.startswith("it."):
            continue
        ev = list(it_dir.glob("*.events.xml.gz"))
        if ev:
            events_path = ev[0]
            break

    if not events_path:
        print("\nNo events file found in ITERS.")
        print("Events are written every writeEventsInterval iterations (e.g. 10).")
        print("If lastIteration=2, you won't have events. Increase lastIteration in config.")
        return

    # 3. Parse events (sample for quick look - increase or remove limit for full parse)
    SAMPLE_LIMIT = 100_000  # set to None to parse all
    print(f"\n--- Parsing events from {events_path.name} ---")
    events = []
    with gzip.open(events_path, "rt") as f:
        for event, elem in ET.iterparse(f, events=("end",)):
            if elem.tag == "event":
                events.append(dict(elem.attrib))
                elem.clear()
            if SAMPLE_LIMIT and len(events) >= SAMPLE_LIMIT:
                break

    df = pd.DataFrame(events)
    if df.empty:
        print("No events parsed.")
        return

    if "time" in df.columns:
        df["time"] = pd.to_numeric(df["time"], errors="coerce")

    print(f"Events parsed: {len(df)}")
    print("\nEvent types:")
    print(df["type"].value_counts().to_string())
    print("\nFirst 20 rows:")
    print(df.head(20).to_string())

    # 4. Score stats if present
    scorestats_path = OUTPUT / "scorestats.csv"
    if scorestats_path.exists():
        print("\n--- Score stats ---")
        ss = pd.read_csv(scorestats_path)
        print(ss.to_string())


if __name__ == "__main__":
    main()
