"""Extract stops served by Route 7 (GTFS, agency OP736) from GTFS/gtfs.zip.

Walks routes.txt -> trips.txt -> stop_times.txt -> stops.txt and writes
scenarios/weca/route7_stops.csv with stop_id, stop_name, stop_lat, stop_lon
(EPSG:4326). Prints the stop count.

Note: GTFS/pt_6and7.zip in this repo contains MATSim PT-schedule XMLs (not
GTFS), so we use GTFS/gtfs.zip — which holds the real GTFS feed. Route 7 in
the WECA scenario corresponds to short_name '7' under operator OP736
(route_ids 6515 + variants 6516/6517).
"""
from __future__ import annotations

import csv
import io
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GTFS_ZIP = REPO / "GTFS" / "gtfs.zip"
OUTPUT_CSV = REPO / "scenarios" / "weca" / "route7_stops.csv"

ROUTE_SHORT_NAME = "7"
ROUTE_AGENCY_ID = "OP736"


def read_csv(z: zipfile.ZipFile, name: str):
    with z.open(name) as raw:
        reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig"))
        return list(reader)


def main() -> int:
    if not GTFS_ZIP.exists():
        print(f"ERROR: {GTFS_ZIP} not found", file=sys.stderr)
        return 1

    with zipfile.ZipFile(GTFS_ZIP) as z:
        routes = read_csv(z, "routes.txt")
        route_ids = {
            r["route_id"]
            for r in routes
            if r.get("route_short_name", "").strip() == ROUTE_SHORT_NAME
            and r.get("agency_id", "").strip() == ROUTE_AGENCY_ID
        }
        if not route_ids:
            print(
                f"ERROR: no routes matched short_name={ROUTE_SHORT_NAME!r} "
                f"agency_id={ROUTE_AGENCY_ID!r}",
                file=sys.stderr,
            )
            return 1
        print(f"matched route_ids: {sorted(route_ids)}")

        trips = read_csv(z, "trips.txt")
        trip_ids = {t["trip_id"] for t in trips if t["route_id"] in route_ids}
        print(f"trips on route 7: {len(trip_ids)}")

        stop_ids = set()
        with z.open("stop_times.txt") as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig"))
            for row in reader:
                if row["trip_id"] in trip_ids:
                    stop_ids.add(row["stop_id"])
        print(f"unique stops on route 7: {len(stop_ids)}")

        stops = read_csv(z, "stops.txt")
        kept = [s for s in stops if s["stop_id"] in stop_ids]

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stop_id", "stop_name", "stop_lat", "stop_lon"])
        for s in kept:
            w.writerow([s["stop_id"], s.get("stop_name", ""), s["stop_lat"], s["stop_lon"]])

    print(f"wrote {len(kept)} stops -> {OUTPUT_CSV.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
