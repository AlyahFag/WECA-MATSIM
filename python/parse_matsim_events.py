#!/usr/bin/env python3
"""
Parse MATSim events XML (or .xml.gz) into a pandas DataFrame using iterparse.
Efficient for large files (16M+ rows).
"""
import argparse
import gzip
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd


def parse_events(path: str, batch_size: int = 100_000) -> pd.DataFrame:
    """
    Parse MATSim events XML using iterparse for memory efficiency.
    Supports .xml and .xml.gz files.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Events file not found: {path}")

    is_gz = path.suffix == ".gz" or path.name.endswith(".xml.gz")
    open_fn = gzip.open if is_gz else open
    mode = "rb" if is_gz else "r"

    events = []
    context = ET.iterparse(open_fn(path, mode), events=("end",))
    context = iter(context)

    for event, elem in context:
        if elem.tag == "event":
            attrs = dict(elem.attrib)
            events.append(attrs)
            elem.clear()  # Free memory - release child nodes

        if len(events) >= batch_size:
            yield pd.DataFrame(events)
            events = []

    if events:
        yield pd.DataFrame(events)


def parse_events_to_dataframe(path: str, output: str = None) -> pd.DataFrame:
    """Parse events and return DataFrame. Optionally save to parquet/CSV."""
    dfs = list(parse_events(path))
    df = pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

    if not df.empty:
        # Convert time to numeric
        if "time" in df.columns:
            df["time"] = pd.to_numeric(df["time"], errors="coerce")

    if output:
        out_path = Path(output)
        if out_path.suffix == ".parquet":
            df.to_parquet(output, index=False)
        elif out_path.suffix == ".csv":
            df.to_csv(output, index=False)
        else:
            df.to_parquet(str(out_path) + ".parquet" if "." not in out_path.name else output, index=False)
        print(f"Saved {len(df)} events to {output}")

    return df


def main():
    parser = argparse.ArgumentParser(description="Parse MATSim events XML to DataFrame")
    parser.add_argument("input", help="Path to events.xml or events.xml.gz")
    parser.add_argument("-o", "--output", help="Output path (.parquet or .csv)")
    parser.add_argument("--batch-size", type=int, default=100_000, help="Batch size for yielding")
    args = parser.parse_args()

    df = parse_events_to_dataframe(args.input, args.output)
    print(f"Parsed {len(df)} events")
    if not df.empty:
        print(f"Event types: {df['type'].value_counts().head(10).to_dict()}")


if __name__ == "__main__":
    main()
