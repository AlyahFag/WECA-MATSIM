"""Filter pop_5000_bus6and7.xml to a route-7 catchment, weighted by ONS car-ownership.

Two-stage filter:
1. Spatial — keep persons whose first home act is within 800 m of any route-7
   GTFS stop (distance in EPSG:27700 metres).
2. ONS — within those, retain stochastically with probability equal to the
   no-car rate of the person's home OA from carAvailability.csv. Higher no-car
   OA -> more agents kept; car-rich OA -> more agents dropped. This biases the
   bus-only synthetic population toward the people who would actually take a
   bus, without touching any MATSim behaviour parameter.

The OA for each person is recovered by snapping their home x/y to the nearest
row in matsim_wofe/csv/HOME_points.csv (these are the points the R pop_expander
sampled from, so distances are normally < 1 m).

Outputs scenarios/weca/pop_route7_catchment.xml and prints kept/dropped counts
plus median home-to-nearest-stop distance before and after. Also rewrites
scenarios/weca/bus6or7_config.xml inputPlansFile -> pop_route7_catchment.xml.
"""
from __future__ import annotations

import csv
import random
import statistics
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from pyproj import Transformer
from scipy.spatial import cKDTree

REPO = Path(__file__).resolve().parent.parent
STOPS_CSV = REPO / "scenarios" / "weca" / "route7_stops.csv"
POP_IN = REPO / "scenarios" / "weca" / "pop_5000_bus6and7.xml"
POP_OUT = REPO / "scenarios" / "weca" / "pop_route7_catchment.xml"
CONFIG = REPO / "scenarios" / "weca" / "bus6or7_config.xml"
HOME_POINTS_CSV = REPO / "matsim_wofe" / "csv" / "HOME_points.csv"
CAR_AVAIL_CSV = REPO / "matsim_wofe" / "csv" / "carAvailability.csv"

CATCHMENT_M = 800.0
SEED = 99  # match global.randomSeed in the config


def load_stops_bng() -> list[tuple[float, float]]:
    transformer = Transformer.from_crs(4326, 27700, always_xy=True)
    pts: list[tuple[float, float]] = []
    with STOPS_CSV.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            lon = float(row["stop_lon"])
            lat = float(row["stop_lat"])
            x, y = transformer.transform(lon, lat)
            pts.append((x, y))
    return pts


def load_home_points() -> tuple[cKDTree, list[str]]:
    """Build KDTree over HOME_points and return (tree, oa_per_index)."""
    xs: list[float] = []
    ys: list[float] = []
    oas: list[str] = []
    with HOME_POINTS_CSV.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                xs.append(float(row["X"]))
                ys.append(float(row["Y"]))
                oas.append(row["homeOA"])
            except (KeyError, ValueError):
                continue
    return cKDTree(list(zip(xs, ys))), oas


def load_no_car_rate() -> dict[str, float]:
    """Return {homeOA: no_car_rate} from carAvailability.csv."""
    rates: dict[str, float] = {}
    with CAR_AVAIL_CSV.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            oa = row["homeOA"]
            try:
                total = float(row["All categories: Car or van availability"])
                no_cars = float(row["No cars or vans in household"])
            except (KeyError, ValueError):
                continue
            if total > 0:
                rates[oa] = no_cars / total
    return rates


def first_home_xy(person: ET.Element) -> tuple[float, float] | None:
    plan = person.find("plan")
    if plan is None:
        return None
    for act in plan.findall("act"):
        if act.get("type") == "home":
            try:
                return float(act.get("x")), float(act.get("y"))
            except (TypeError, ValueError):
                return None
    return None


def main() -> int:
    rng = random.Random(SEED)

    stops = load_stops_bng()
    if not stops:
        print("ERROR: no stops loaded", file=sys.stderr)
        return 1
    stop_tree = cKDTree(stops)
    print(f"stops loaded: {len(stops)}")

    home_tree, oa_per_idx = load_home_points()
    print(f"home points loaded: {len(oa_per_idx)}")

    no_car_rate = load_no_car_rate()
    print(f"OAs with car-availability rate: {len(no_car_rate)}")

    plans = ET.parse(POP_IN)
    root = plans.getroot()
    persons = list(root.findall("person"))
    print(f"persons in input: {len(persons)}")

    all_dists: list[float] = []
    in_catchment: list[tuple[ET.Element, float, str | None]] = []

    for p in persons:
        home = first_home_xy(p)
        if home is None:
            continue
        d, _ = stop_tree.query(home)
        all_dists.append(d)
        if d > CATCHMENT_M:
            continue
        # find OA from nearest home point
        _, hidx = home_tree.query(home)
        oa = oa_per_idx[hidx] if 0 <= hidx < len(oa_per_idx) else None
        in_catchment.append((p, d, oa))

    # ONS weighting
    kept_persons: list[ET.Element] = []
    kept_dists: list[float] = []
    rate_kept_sum = 0.0
    no_oa = 0
    no_rate = 0
    for p, d, oa in in_catchment:
        if oa is None:
            no_oa += 1
            continue
        rate = no_car_rate.get(oa)
        if rate is None:
            no_rate += 1
            continue
        if rng.random() < rate:
            kept_persons.append(p)
            kept_dists.append(d)
            rate_kept_sum += rate

    dropped = len(persons) - len(kept_persons)
    print(f"in 800 m catchment: {len(in_catchment)}")
    print(f"  no OA match:           {no_oa}")
    print(f"  no rate for OA:        {no_rate}")
    print(f"kept after ONS weighting: {len(kept_persons)}  dropped overall: {dropped}")
    if all_dists:
        print(f"median home->nearest stop (all 5000): {statistics.median(all_dists):.1f} m")
    if kept_dists:
        print(f"median home->nearest stop (kept):     {statistics.median(kept_dists):.1f} m")
    if kept_persons:
        avg_rate = rate_kept_sum / len(kept_persons)
        print(f"mean no-car rate among kept:          {avg_rate:.3f}")

    # rebuild plans
    new_root = ET.Element(root.tag, root.attrib)
    for p in kept_persons:
        new_root.append(p)
    ET.indent(new_root, space="    ")
    body = ET.tostring(new_root, encoding="unicode")

    POP_OUT.parent.mkdir(parents=True, exist_ok=True)
    with POP_OUT.open("w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n')
        f.write('<!DOCTYPE plans SYSTEM "http://www.matsim.org/files/dtd/plans_v4.dtd">\n\n')
        f.write(body)
        f.write("\n")
    print(f"wrote -> {POP_OUT.relative_to(REPO)}")

    # update config inputPlansFile
    cfg = CONFIG.read_text(encoding="utf-8")
    old = '<param name="inputPlansFile" value="pop_5000_bus6and7.xml"/>'
    new = '<param name="inputPlansFile" value="pop_route7_catchment.xml"/>'
    if old in cfg:
        CONFIG.write_text(cfg.replace(old, new), encoding="utf-8")
        print(f"updated inputPlansFile in {CONFIG.relative_to(REPO)}")
    elif new in cfg:
        print("inputPlansFile already points to pop_route7_catchment.xml")
    else:
        print("WARN: inputPlansFile line not found - please update by hand")
    return 0


if __name__ == "__main__":
    sys.exit(main())
