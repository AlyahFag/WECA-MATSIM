#!/usr/bin/env python3
"""
Convert R .rds files to CSV using pyreadr.
"""
import argparse
from pathlib import Path

import pyreadr


def main():
    parser = argparse.ArgumentParser(description="Convert R .rds to CSV")
    parser.add_argument("inputs", nargs="+", help="Paths to .rds files")
    parser.add_argument("-o", "--output-dir", default=".", help="Output directory")
    args = parser.parse_args()

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    for path in args.inputs:
        path = Path(path)
        if not path.exists():
            print(f"Skip (not found): {path}")
            continue
        if path.suffix != ".rds":
            print(f"Skip (not .rds): {path}")
            continue
        data = pyreadr.read_r(str(path))
        for name, df in data.items():
            if name == "None":
                name = path.stem
            csv_path = out / f"{name}.csv"
            df.to_csv(csv_path, index=False)
            print(f"Saved {csv_path}")


if __name__ == "__main__":
    main()
