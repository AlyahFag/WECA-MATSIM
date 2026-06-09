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

# Share of agents to convert from commuter plan to a non-commuter (off-peak)
# plan. Justified by ONS Census 2011 economic activity over the 128 OAs of the
# bus 6/7 corridor: retired + looking-after-family + active part-time + active
# FT student + inactive student = 12 323 / 29 579 = 41.7 % of residents aged
# 16-74 don't do a 9-to-5 fixed commute. We use that fraction as the chance
# each in-catchment agent is rewritten into an off-peak shopper/leisurer.
OFFPEAK_SHARE = 0.417

# Central-Bristol route-7 stops where the real ticket data shows heavy shop/
# leisure boardings (The Centre 329, Penn St 174, Horsefair 163, Nelson St 77,
# Old Market 68 etc). Coordinates lifted from route7_stops.csv via the
# EPSG:4326 -> EPSG:27700 transform; picked as the route-7 GTFS stops within
# ~1.1 km of (358700, 172800) (the geographic centre of the corridor's centre
# zone). Off-peak agents shop or do leisure at one of these.
CITY_CENTRE_DESTS: list[tuple[float, float]] = [
    (358596.0, 172845.1),   # The Centre (north side)
    (358609.0, 172802.1),   # The Centre (south side)
    (358923.0, 173254.4),   # Nelson Street
    (358786.0, 173259.3),   # Rupert Street
    (359094.0, 173442.2),   # The Horsefair
    (359358.0, 173367.1),   # Penn Street
    (359479.0, 173244.4),   # Cabot Circus South
    (359635.0, 173156.1),   # Old Market Street (west bay)
    (359706.0, 173174.3),   # Old Market Street (east bay)
]


def hms(seconds: int) -> str:
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def make_offpeak_plan(home_xy, dests, rng: random.Random) -> ET.Element:
    """Build a fresh <plan> with one of three off-peak shapes, pt legs only.

    Shape weights (sum to 1.0):
      0.45  home -> shop    -> home          (midday shopper)
      0.40  home -> leisure -> home          (afternoon/early-evening)
      0.15  home -> shop -> leisure -> home  (full day out)
    Departure times drawn uniformly inside windows that fill the 10:00-18:00
    hole the original commuter plans leave behind. Each non-home destination
    is sampled independently from `dests` so the shop and leisure in the
    full-day variant can be different central stops.
    """
    hx, hy = home_xy

    def d():
        x, y = rng.choice(dests)
        return f"{x}", f"{y}"

    plan = ET.Element("plan")
    shape_pick = rng.random()
    if shape_pick < 0.45:
        # midday shop
        dep = rng.randint(10 * 3600 + 30 * 60, 13 * 3600)
        dur = rng.randint(60 * 60, 120 * 60)
        dx, dy = d()
        ET.SubElement(plan, "act", type="home", x=f"{hx}", y=f"{hy}", end_time=hms(dep))
        ET.SubElement(plan, "leg", mode="pt")
        ET.SubElement(plan, "act", type="shop", x=dx, y=dy, end_time=hms(dep + dur))
        ET.SubElement(plan, "leg", mode="pt")
        ET.SubElement(plan, "act", type="home", x=f"{hx}", y=f"{hy}")
    elif shape_pick < 0.85:
        # afternoon leisure
        dep = rng.randint(13 * 3600 + 30 * 60, 16 * 3600 + 30 * 60)
        dur = rng.randint(90 * 60, 180 * 60)
        dx, dy = d()
        ET.SubElement(plan, "act", type="home", x=f"{hx}", y=f"{hy}", end_time=hms(dep))
        ET.SubElement(plan, "leg", mode="pt")
        ET.SubElement(plan, "act", type="leisure", x=dx, y=dy, end_time=hms(dep + dur))
        ET.SubElement(plan, "leg", mode="pt")
        ET.SubElement(plan, "act", type="home", x=f"{hx}", y=f"{hy}")
    else:
        # full day out: shop then leisure (potentially at different centre stops)
        dep1 = rng.randint(10 * 3600, 11 * 3600 + 30 * 60)
        dur1 = rng.randint(60 * 60, 90 * 60)
        dur2 = rng.randint(90 * 60, 150 * 60)
        sx, sy = d()
        lx, ly = d()
        ET.SubElement(plan, "act", type="home", x=f"{hx}", y=f"{hy}", end_time=hms(dep1))
        ET.SubElement(plan, "leg", mode="pt")
        ET.SubElement(plan, "act", type="shop", x=sx, y=sy, end_time=hms(dep1 + dur1))
        ET.SubElement(plan, "leg", mode="pt")
        ET.SubElement(plan, "act", type="leisure", x=lx, y=ly, end_time=hms(dep1 + dur1 + dur2))
        ET.SubElement(plan, "leg", mode="pt")
        ET.SubElement(plan, "act", type="home", x=f"{hx}", y=f"{hy}")
    return plan


def rewrite_to_offpeak(person: ET.Element, home_xy, rng: random.Random) -> bool:
    """Replace person's plan with an off-peak plan, in-place."""
    old_plan = person.find("plan")
    if old_plan is None:
        return False
    new_plan = make_offpeak_plan(home_xy, CITY_CENTRE_DESTS, rng)
    person.remove(old_plan)
    person.append(new_plan)
    return True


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


def copy_person(person: ET.Element, new_id: str) -> ET.Element:
    """Deep-copy a <person> element and give it a new id so MATSim accepts it
    as a distinct agent. Used when ONS duplication asks for >1 copy of an
    in-catchment person."""
    import copy as _copy
    dup = _copy.deepcopy(person)
    dup.set("id", new_id)
    return dup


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

    # Compute catchment mean no-car rate; it's the divisor that turns the
    # per-OA rate into a duplication multiplier centred on 1.0.
    catchment_rates = [no_car_rate.get(oa) for _, _, oa in in_catchment
                       if oa is not None and oa in no_car_rate]
    catchment_rates = [r for r in catchment_rates if r is not None]
    mean_rate = sum(catchment_rates) / len(catchment_rates) if catchment_rates else 1.0

    # ONS weighting via DUPLICATION + off-peak plan rewrite.
    # Every catchment person is kept at least once. They get an integer number
    # of copies = floor(rate / mean_rate), plus a probabilistic extra copy with
    # probability equal to the fractional part. So expected copies = rate/mean_rate,
    # which gives expected headcount ~= len(in_catchment) regardless of mean_rate.
    # Car-rich OAs contribute fewer copies; car-poor OAs contribute more, so the
    # ONS shape is encoded in copy counts rather than retention rates.
    kept_persons: list[ET.Element] = []
    kept_dists: list[float] = []
    rate_kept_sum = 0.0
    no_oa = 0
    no_rate = 0
    offpeak_rewritten = 0
    copies_total = 0
    for p, d, oa in in_catchment:
        if oa is None:
            no_oa += 1
            continue
        rate = no_car_rate.get(oa)
        if rate is None:
            no_rate += 1
            continue
        multiplier = rate / mean_rate if mean_rate > 0 else 1.0
        # at least one copy per catchment agent so headcount can never be 0
        n_copies = max(1, int(multiplier))
        if rng.random() < (multiplier - int(multiplier)):
            n_copies += 1
        base_id = p.get("id", "agent")
        for i in range(n_copies):
            copy = copy_person(p, f"{base_id}#{i}" if i else base_id)
            home = first_home_xy(copy)
            if home is not None and rng.random() < OFFPEAK_SHARE:
                if rewrite_to_offpeak(copy, home, rng):
                    offpeak_rewritten += 1
            kept_persons.append(copy)
            kept_dists.append(d)
            rate_kept_sum += rate
            copies_total += 1

    print(f"in 800 m catchment: {len(in_catchment)}  (mean no-car rate: {mean_rate:.3f})")
    print(f"  no OA match:           {no_oa}")
    print(f"  no rate for OA:        {no_rate}")
    print(f"kept after ONS duplication: {len(kept_persons)}  (copies generated: {copies_total})")
    if all_dists:
        print(f"median home->nearest stop (all 5000): {statistics.median(all_dists):.1f} m")
    if kept_dists:
        print(f"median home->nearest stop (kept):     {statistics.median(kept_dists):.1f} m")
    if kept_persons:
        avg_rate = rate_kept_sum / len(kept_persons)
        print(f"mean no-car rate among kept (weighted): {avg_rate:.3f}")
    print(f"off-peak plans rewritten:             {offpeak_rewritten}  (target share {OFFPEAK_SHARE:.1%})")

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
