"""
=====================================================================
 PURPOSE
=====================================================================
Compare MATSim's simulated bus boardings against real bus ticketing
data for Route 7. Tells you whether the simulation is producing a
realistic number of bus passengers at each stop and time of day.

HOW IT WORKS (5 numbered jobs, each clearly marked below)
  Job 1: Read PTschedule4bph.xml so we know each stop's name & coords
  Job 2: Read output_events.xml from the MATSim run, find every
         time someone boarded a bus, record it
  Job 3: Group those boardings into 15-minute time bins
  Job 4: Read the real ticketing CSV (already in 15-min bins per stop)
  Job 5: Match sim vs real on stop name, write CSVs + print summary

INPUTS
  - PTschedule4bph.xml      (stop_id -> name lookup)
  - output_events.xml.gz    (huge MATSim event log, ~100+ MB)
  - Ticket_7_260218_15min_counts.csv  (real boardings, pre-aggregated)

OUTPUTS (all written to .../boarding_comparison/)
  - boarding_comparison_by_stop_and_time.csv
  - boarding_comparison_by_stop.csv
  - boarding_comparison_by_time.csv
  - synthetic_ticket_data_route6.csv  (every sim boarding, route 6)
  - synthetic_ticket_data_route7.csv  (every sim boarding, route 7)
  - matching report printed to console

WHY STOP-NAME NORMALISATION MATTERS
  Real CSV says: "Old Market Street (M3)"
  MATSim says:   "Old Market Str"
  Without normalisation these don't match and the boardings get
  silently dropped from the comparison. The normalize_key() function
  below squashes both into "old market street" so they line up.

RUN
  python python/compare_boardings.py
  python python/compare_boardings.py --run-dir simulation_output/bus6or7_6bph
=====================================================================
"""

import xml.etree.ElementTree as ET
import csv
import os
import gzip
import argparse
from collections import defaultdict
import re

# ── Paths ──────────────────────────────────────────────────────────────
# Resolve every input/output path relative to this script's location so
# the script works no matter where Python is invoked from.
BASE    = os.path.dirname(os.path.abspath(__file__))   # python/
PROJECT = os.path.abspath(os.path.join(BASE, ".."))    # repo root

def parse_args():
    parser = argparse.ArgumentParser(description="Compare MATSim boardings vs real ticketing.")
    parser.add_argument(
        "--run-dir",
        default=os.path.join("simulation_output", "bus6or7_4bph"),
        help="Run output directory (relative to repo root or absolute). "
             "E.g. simulation_output/bus6or7_6bph",
    )
    return parser.parse_args()

ARGS = parse_args()

RUN_OUTPUT_DIR = ARGS.run_dir
if not os.path.isabs(RUN_OUTPUT_DIR):
    RUN_OUTPUT_DIR = os.path.join(PROJECT, RUN_OUTPUT_DIR)
RUN_OUTPUT_DIR = os.path.abspath(RUN_OUTPUT_DIR)

# Backward-compat fallback if the run folder sits under scenarios/weca/simulation_output
if not os.path.exists(RUN_OUTPUT_DIR):
    run_dir_name = os.path.basename(ARGS.run_dir.rstrip("\\/"))
    legacy = os.path.join(PROJECT, "scenarios", "weca", "simulation_output", run_dir_name)
    if os.path.exists(legacy):
        RUN_OUTPUT_DIR = legacy

# MATSim writes both output_events.xml AND output_events.xml.gz.
# Prefer the uncompressed one if it exists (faster to parse), else gz.
_events_base = os.path.join(RUN_OUTPUT_DIR, "output_events")
EVENTS_FILE = _events_base + ".xml" if os.path.exists(_events_base + ".xml") else _events_base + ".xml.gz"

# PT schedule = where stop names + coords live
SCHEDULE_FILE = os.path.join(PROJECT, "scenarios", "weca", "PTschedule4bph.xml")

# Real ticketing data, already aggregated into 15-min bins per stop.
REAL_DATA_FILE = os.path.join(PROJECT, "CSV files", "Ticket_7_260218_15min_counts.csv")

# Where to write all comparison CSVs and plots
OUTPUT_DIR = os.path.join(RUN_OUTPUT_DIR, "boarding_comparison")
os.makedirs(OUTPUT_DIR, exist_ok=True)


# =====================================================================
# JOB 1: Build a "stop ID -> stop name" lookup from PTschedule4bph.xml
# =====================================================================
# MATSim event records only contain stop IDs (e.g. "0100BRA10783").
# We need the human name (e.g. "Nelson Street") to compare against the
# ticketing data. So first we read the schedule once and build a dict.
# Also keep coords (x, y) for each stop in case we need to plot later.
print("Step 1: Reading PT schedule for stop names...")
stop_names  = {}   # "0100BRA10783" -> "Nelson Street"
stop_coords = {}   # "0100BRA10783" -> (358923, 173254)

# iterparse = stream-read XML element by element so we don't load the
# whole file into RAM (the schedule isn't huge but this is the
# standard pattern for big MATSim XMLs).
for event, elem in ET.iterparse(SCHEDULE_FILE, events=["end"]):
    if elem.tag == "stopFacility":
        sid  = elem.get("id")
        name = elem.get("name", sid)
        x    = float(elem.get("x", 0))
        y    = float(elem.get("y", 0))
        stop_names[sid]  = name
        stop_coords[sid] = (x, y)
    elem.clear()   # free memory after each element

print(f"   Loaded {len(stop_names)} stop facilities")


# =====================================================================
# STOP-NAME NORMALISATION
# =====================================================================
# The two data sources spell stop names differently. Without unifying
# them, matching breaks silently.
#
# Examples (real -> schedule):
#   "Old Market Street (M3)"        -> "Old Market Str"
#   "Whitehall, Crofts End (A)"     -> "Crofts End"
#   "City Centre, The Centre (C4)"  -> "The Centre"
#   "Nelson Street (B5)"            -> "Nelson Street"
#
# We squash both sides to a common lowercase key by:
#   1. removing any trailing parenthetical suffix     "(M3)" -> ""
#   2. removing any leading "Area, " prefix           "Whitehall, " -> ""
#   3. lowercasing everything
#   4. expanding abbreviations:  str -> street, rd -> road, etc.
#
# After normalisation:
#   "Old Market Street (M3)"        -> "old market street"
#   "Old Market Str"                -> "old market street"   (match!)

# Trailing paren tag like "(M3)", "(B15)" — these are ticket-side bay codes
# (always digit-bearing or 2+ chars) that don't appear in MATSim names: strip them.
# Single-letter tags like "(A)", "(C)" disambiguate two stops with the same base
# name (e.g. "Anchor Road (A)" near Mangotsfield vs "Anchor Road (C)" in town):
# keep these so they remain distinct keys.
_CODE_SUFFIX = re.compile(r"\s*\(\s*([A-Z]?\d+|[A-Z]{2,})\s*\)\s*$")
_AREA_PREFIX = re.compile(r"^[^,]+,\s*")
_ABBREV = {
    r"\bstr\b": "street",
    r"\brd\b":  "road",
    r"\bst\b":  "street",
    r"\bave\b": "avenue",
    r"\bsq\b":  "square",
}

# Manual stop aliases: sim/GTFS name -> ticket-data name (both pre-normalised).
# These cover stops where GTFS and the ticket dataset use different names for
# the SAME real-world stop. Verified by lat/lon proximity in stops.txt.
#   The Made For Ever (Mangotsfield pub, GTFS) == Anchor Road (A) (ticket)
_STOP_ALIASES = {
    "the made for ever": "anchor road (a)",
}

def normalize_key(name: str) -> str:
    """Squash a stop name into a common lowercase key for matching."""
    n = name.strip()
    n = _CODE_SUFFIX.sub("", n)
    n = _AREA_PREFIX.sub("", n)
    n = n.lower()
    for pat, rep in _ABBREV.items():
        n = re.sub(pat, rep, n)
    n = n.strip()
    return _STOP_ALIASES.get(n, n)


# =====================================================================
# JOB 2: Walk through MATSim's events file and find every bus boarding
# =====================================================================
# A MATSim run produces an XML file (output_events.xml or .gz) with
# every event that happened during the simulated day — tens of millions
# of lines.
#
# To detect a boarding we need TWO event types:
#   "waitingForPt"        -> agent has arrived at a stop and is waiting
#   "PersonEntersVehicle" -> agent has actually boarded a vehicle
#
# The trick: when we see PersonEntersVehicle, we look up the agent's
# most recent waitingForPt to find WHICH stop they boarded at (the
# vehicle event itself doesn't carry the stop ID).
#
# The vehicle ID encodes the route:
#   "bus7_..." = Route 7
#   "bus6_..." = Route 6
# Anything else (e.g. unrelated PT vehicles) we ignore.
print("Step 2: Parsing output_events.xml for PT boardings...")

# Holds the most recent stop where each agent was waiting.
# Key = personId, Value = (time_s, stopId).
person_waiting_at = {}

# Final list of boardings we'll write out as "synthetic ticket data".
# Each entry: (time_s, stop_id, stop_name, route).
boardings = []

print("   Scanning events (this may take a minute for 119MB file)...")
event_count   = 0
boarding_count = 0

# Open the events file. MATSim writes both plain XML and gzipped XML;
# handle either transparently.
_events_stream = (gzip.open(EVENTS_FILE, "rb")
                  if EVENTS_FILE.endswith(".gz")
                  else open(EVENTS_FILE, "rb"))

for event, elem in ET.iterparse(_events_stream, events=["end"]):
    if elem.tag != "event":
        elem.clear()
        continue

    etype = elem.get("type")

    if etype == "waitingForPt":
        # Agent has arrived at a stop. Remember it for when they board.
        person  = elem.get("person")
        at_stop = elem.get("atStop")
        time_s  = float(elem.get("time", 0))
        person_waiting_at[person] = (time_s, at_stop)

    elif etype == "PersonEntersVehicle":
        # Agent has boarded a vehicle. Check if it's one of our buses.
        person  = elem.get("person")
        vehicle = elem.get("vehicle", "")

        if vehicle.startswith("bus7") or vehicle.startswith("bus6"):
            if person in person_waiting_at:
                wait_time, at_stop = person_waiting_at[person]

                # Tag the route from the vehicle ID prefix
                route = "7" if vehicle.startswith("bus7") else "6"

                sname = stop_names.get(at_stop, at_stop)
                boardings.append((wait_time, at_stop, sname, route))
                boarding_count += 1
                # Forget this agent so we don't double-count if they
                # transfer immediately.
                del person_waiting_at[person]

    event_count += 1
    # Print progress every 500k events so the user knows it's still alive
    if event_count % 500000 == 0:
        print(f"   ... processed {event_count:,} events, {boarding_count} boardings so far")

    elem.clear()  # free memory after each element

print(f"   Total events processed: {event_count:,}")
print(f"   Total PT boardings found: {boarding_count}")


# =====================================================================
# JOB 3: Split boardings by route + bin into 15-minute time slots
# =====================================================================
# The real ticketing data is bucketed in 15-minute windows
# (00:00:00, 00:15:00, 00:30:00, ...). We have to bin the simulated
# boardings the same way before they can be compared.
route7_boardings = [b for b in boardings if b[3] == "7"]
route6_boardings = [b for b in boardings if b[3] == "6"]
print(f"\n   Route 7 boardings: {len(route7_boardings)}")
print(f"   Route 6 boardings: {len(route6_boardings)}")

def secs_to_15min_bin(secs):
    """Convert seconds-of-day to 15-minute bin label like '07:15:00'."""
    total_mins = int(secs) // 60
    bin_start  = (total_mins // 15) * 15
    h = bin_start // 60
    m = bin_start % 60
    return f"{h:02d}:{m:02d}:00"

def secs_to_hms(secs):
    """Convert seconds to HH:MM:SS."""
    h = int(secs) // 3600
    m = (int(secs) % 3600) // 60
    s = int(secs) % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

# Aggregate Route 7 boardings by (time_bin, normalised stop key).
# Keep a key→display-name map for output readability.
sim_counts      = defaultdict(int)   # (time_bin, stop_key) -> count
sim_key_to_name = {}                 # stop_key -> first-seen display name
for time_s, stop_id, stop_name, route in route7_boardings:
    tbin = secs_to_15min_bin(time_s)
    key  = normalize_key(stop_name)
    sim_counts[(tbin, key)] += 1
    sim_key_to_name.setdefault(key, stop_name)


# =====================================================================
# JOB 4: Load real ticketing data
# =====================================================================
print("\nStep 3: Loading real ticket data...")
real_counts      = defaultdict(int)   # (time_bin, stop_key) -> count
real_key_to_name = {}                 # stop_key -> first-seen real display name
real_total       = 0

try:
    with open(REAL_DATA_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        # Find the time column — first column whose header is blank
        time_col = next(
            (k for k in reader.fieldnames if k.strip() == ""),
            reader.fieldnames[0]
        )
        print(f"   Columns: {reader.fieldnames}")
        print(f"   Time column identified as: '{time_col}'")
        for row in reader:
            time_bin  = row[time_col].strip()
            stop_name = row["Bus_Stop"].strip()
            count     = int(row["count"])
            key       = normalize_key(stop_name)
            real_counts[(time_bin, key)] += count
            real_key_to_name.setdefault(key, stop_name)
            real_total += count
    print(f"   Loaded {real_total} real boardings across {len(real_counts)} (time, stop) bins")
except FileNotFoundError:
    print(f"   WARNING: Real data file not found at {REAL_DATA_FILE}")
    print("   Will only output simulated data.")
    real_counts = {}


# ── Diagnostic: name-matching report ──────────────────────────────────
print("\n--- Stop-name matching report ---")
sim_keys  = {k for (_, k) in sim_counts.keys()}
real_keys = {k for (_, k) in real_counts.keys()}
matched   = sim_keys & real_keys
sim_only  = sim_keys - real_keys
real_only = real_keys - sim_keys

print(f"   Stops in BOTH (matched):  {len(matched)}")
print(f"   Stops only in SIM:        {len(sim_only)}")
print(f"   Stops only in REAL:       {len(real_only)}")

# How many boardings retained / dropped on each side
sim_matched_total  = sum(c for (_, k), c in sim_counts.items()  if k in matched)
real_matched_total = sum(c for (_, k), c in real_counts.items() if k in matched)
sim_dropped_total  = sum(c for (_, k), c in sim_counts.items()  if k not in matched)
real_dropped_total = sum(c for (_, k), c in real_counts.items() if k not in matched)
sim_total_b  = sim_matched_total  + sim_dropped_total
real_total_b = real_matched_total + real_dropped_total
sim_pct  = (sim_matched_total  / sim_total_b  * 100) if sim_total_b  else 0
real_pct = (real_matched_total / real_total_b * 100) if real_total_b else 0
print(f"   SIM boardings kept by match:  {sim_matched_total}/{sim_total_b}  ({sim_pct:.1f}%)")
print(f"   REAL boardings kept by match: {real_matched_total}/{real_total_b}  ({real_pct:.1f}%)")

if sim_only:
    print("\n   Top SIM-only stops (need mapping into real):")
    sim_only_counts = defaultdict(int)
    for (_, k), c in sim_counts.items():
        if k in sim_only:
            sim_only_counts[k] += c
    for k, c in sorted(sim_only_counts.items(), key=lambda x: -x[1])[:10]:
        print(f"     {sim_key_to_name[k]!r:35}  key={k!r:30}  {c} boardings")

if real_only:
    print("\n   Top REAL-only stops (not boarded in sim — sim under-coverage):")
    real_only_counts = defaultdict(int)
    for (_, k), c in real_counts.items():
        if k in real_only:
            real_only_counts[k] += c
    for k, c in sorted(real_only_counts.items(), key=lambda x: -x[1])[:10]:
        print(f"     {real_key_to_name[k]!r:35}  key={k!r:30}  {c} boardings")
print("--- End matching report ---\n")


# =====================================================================
# JOB 5: Write comparison CSVs
# =====================================================================
print("\nStep 4: Creating comparison CSVs...")

all_stops_sim  = set(k for (_, k) in sim_counts.keys())
all_stops_real = set(k for (_, k) in real_counts.keys())
all_stops      = sorted(all_stops_sim | all_stops_real)
all_times_sim  = set(t for (t, _) in sim_counts.keys())
all_times_real = set(t for (t, _) in real_counts.keys())
all_times      = sorted(all_times_sim | all_times_real)

def display_name(key):
    """Prefer real dataset name; fall back to sim name."""
    return real_key_to_name.get(key) or sim_key_to_name.get(key, key)

# ── by stop + time ────────────────────────────────────────────────────
comp_file = os.path.join(OUTPUT_DIR, "boarding_comparison_by_stop_and_time.csv")
with open(comp_file, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["time_bin", "stop_name", "simulated_count", "real_count", "difference"])
    for t in all_times:
        for s in all_stops:
            sim  = sim_counts.get((t, s), 0)
            real = real_counts.get((t, s), 0)
            if sim > 0 or real > 0:
                writer.writerow([t, display_name(s), sim, real, sim - real])
print(f"   Written: {comp_file}")

# ── by stop only ──────────────────────────────────────────────────────
stop_comp_file = os.path.join(OUTPUT_DIR, "boarding_comparison_by_stop.csv")
sim_by_stop  = defaultdict(int)
real_by_stop = defaultdict(int)
for (t, s), c in sim_counts.items():  sim_by_stop[s]  += c
for (t, s), c in real_counts.items(): real_by_stop[s] += c

with open(stop_comp_file, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["stop_name", "simulated_boardings", "real_boardings", "difference", "ratio"])
    for s in all_stops:
        sim  = sim_by_stop.get(s, 0)
        real = real_by_stop.get(s, 0)
        ratio = f"{sim/real:.2f}" if real > 0 else "N/A"
        writer.writerow([display_name(s), sim, real, sim - real, ratio])
print(f"   Written: {stop_comp_file}")

# ── by time only ──────────────────────────────────────────────────────
time_comp_file = os.path.join(OUTPUT_DIR, "boarding_comparison_by_time.csv")
sim_by_time  = defaultdict(int)
real_by_time = defaultdict(int)
for (t, s), c in sim_counts.items():  sim_by_time[t]  += c
for (t, s), c in real_counts.items(): real_by_time[t] += c

with open(time_comp_file, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["time_bin", "simulated_boardings", "real_boardings", "difference"])
    for t in all_times:
        sim  = sim_by_time.get(t, 0)
        real = real_by_time.get(t, 0)
        writer.writerow([t, sim, real, sim - real])
print(f"   Written: {time_comp_file}")

# ── synthetic ticket data (one row per individual boarding) ──────────
for route_num, route_boardings, fname in [
    ("7", route7_boardings, "synthetic_ticket_data_route7.csv"),
    ("6", route6_boardings, "synthetic_ticket_data_route6.csv"),
]:
    fpath = os.path.join(OUTPUT_DIR, fname)
    with open(fpath, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["boarding_time", "stop_id", "stop_name", "route"])
        for time_s, stop_id, stop_name, _ in sorted(route_boardings):
            writer.writerow([secs_to_hms(time_s), stop_id, stop_name, route_num])
    print(f"   Written: {fpath}")


# ── Summary ───────────────────────────────────────────────────────────
print("\n" + "="*70)
print("SUMMARY: Simulated vs Real Boardings (Route 7)")
print("="*70)
print(f"{'Metric':<35} {'Simulated':>12} {'Real':>12}")
print("-"*60)
print(f"{'Total boardings':<35} {len(route7_boardings):>12} {real_total:>12}")
print(f"{'Unique stops with boardings':<35} {len(all_stops_sim):>12} {len(all_stops_real):>12}")
print(f"{'Active time bins':<35} {len(all_times_sim):>12} {len(all_times_real):>12}")

if route7_boardings:
    first_t = min(b[0] for b in route7_boardings)
    last_t  = max(b[0] for b in route7_boardings)
    print(f"{'First boarding':<35} {secs_to_hms(first_t):>12}")
    print(f"{'Last boarding':<35} {secs_to_hms(last_t):>12}")

print("\n" + "-"*70)
print("TOP 15 STOPS BY SIMULATED BOARDINGS:")
print(f"{'Stop Name':<40} {'Sim':>6} {'Real':>6} {'Ratio':>8}")
print("-"*65)
for s, c in sorted(sim_by_stop.items(), key=lambda x: -x[1])[:15]:
    real  = real_by_stop.get(s, 0)
    ratio = f"{c/real:.2f}" if real > 0 else "N/A"
    print(f"{display_name(s):<40} {c:>6} {real:>6} {ratio:>8}")

print(f"\nStops appearing in BOTH sim and real data (after normalisation): {len(matched)}")

# =====================================================================
# JOB 6: Pearson r + GEH per matched stop
# =====================================================================
# Pearson r: linear correlation between sim and real per-stop totals over
# matched stops — answers "does the SHAPE of the distribution line up?"
# (independent of overall scale).
# GEH:       sqrt( 2 * (M-C)^2 / (M+C) ). A stop is well-matched by the
#            traffic-engineering convention if GEH < 5.
import math

pairs = [(sim_by_stop.get(s, 0), real_by_stop.get(s, 0)) for s in matched]
pairs = [(m, c) for m, c in pairs if m + c > 0]

def pearson_r(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    denom = math.sqrt(sxx * syy)
    return sxy / denom if denom > 0 else None

r = pearson_r([p[0] for p in pairs], [p[1] for p in pairs])

geh_rows = []
for s in matched:
    m = sim_by_stop.get(s, 0)
    c = real_by_stop.get(s, 0)
    if m + c == 0:
        continue
    geh = math.sqrt(2.0 * (m - c) ** 2 / (m + c))
    geh_rows.append((display_name(s), m, c, geh))

geh_path = os.path.join(OUTPUT_DIR, "geh_by_stop.csv")
with open(geh_path, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["stop_name", "simulated", "real", "GEH"])
    for name, m, c, g in sorted(geh_rows, key=lambda r: -r[3]):
        writer.writerow([name, m, c, f"{g:.2f}"])
print(f"   Written: {geh_path}")

n_geh_lt5 = sum(1 for _, _, _, g in geh_rows if g < 5)
mean_geh = (sum(g for _, _, _, g in geh_rows) / len(geh_rows)) if geh_rows else 0.0
print("\n" + "-"*70)
print("DISTRIBUTION SHAPE METRICS (matched stops only)")
print("-"*70)
print(f"   Pearson r (sim vs real, per-stop totals):  {r:.3f}" if r is not None else "   Pearson r: N/A")
print(f"   matched stops scored:        {len(geh_rows)}")
print(f"   stops with GEH < 5:          {n_geh_lt5}")
print(f"   mean GEH:                    {mean_geh:.2f}")

# Dropped-stop accounting on the SIM side
print(f"   sim stops dropped (no real match): {len(sim_only)}  ({sim_dropped_total} boardings)")
print(f"   real stops dropped (no sim match): {len(real_only)} ({real_dropped_total} boardings)")

# =====================================================================
# JOB 7: Mode share (walk vs pt) from output_trips.csv[.gz]
# =====================================================================
trips_candidates = [
    os.path.join(RUN_OUTPUT_DIR, "output_trips.csv"),
    os.path.join(RUN_OUTPUT_DIR, "output_trips.csv.gz"),
]
trips_file = next((p for p in trips_candidates if os.path.exists(p)), None)
print("\n" + "-"*70)
print("MODE SHARE (output_trips.csv)")
print("-"*70)
if trips_file is None:
    print("   output_trips.csv not found in run dir; skipping mode share.")
else:
    mode_counts = defaultdict(int)
    opener = gzip.open if trips_file.endswith(".gz") else open
    with opener(trips_file, "rt", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        col = "main_mode" if "main_mode" in (reader.fieldnames or []) else None
        if col is None and reader.fieldnames and "longest_distance_mode" in reader.fieldnames:
            col = "longest_distance_mode"
        if col is None:
            print(f"   no mode column in {trips_file} (cols: {reader.fieldnames})")
        else:
            for row in reader:
                mode_counts[row.get(col, "")] += 1
    total = sum(mode_counts.values())
    if total:
        for m, n in sorted(mode_counts.items(), key=lambda x: -x[1]):
            print(f"   {m:<10} {n:>8}  ({n/total*100:5.1f}%)")

# =====================================================================
# Boardings-by-hour shape
# =====================================================================
print("\n" + "-"*70)
print("BOARDINGS BY HOUR (Route 7 only — does the afternoon fill in?)")
print("-"*70)
sim_by_hour = defaultdict(int)
real_by_hour = defaultdict(int)
for t, c in sim_by_time.items():
    sim_by_hour[int(t.split(":")[0])] += c
for t, c in real_by_time.items():
    real_by_hour[int(t.split(":")[0])] += c
print(f"   {'hr':>3}  {'sim':>5}  {'real':>5}  {'ratio':>6}")
for h in range(24):
    s = sim_by_hour.get(h, 0)
    r_ = real_by_hour.get(h, 0)
    if s == 0 and r_ == 0:
        continue
    ratio = f"{s/r_:.2f}" if r_ else "—"
    print(f"   {h:>3}  {s:>5}  {r_:>5}  {ratio:>6}")

# =====================================================================
# Final headline
# =====================================================================
print("\n" + "="*70)
print("HEADLINE (Route 7)")
print("="*70)
print(f"   total simulated boardings: {len(route7_boardings)}")
print(f"   real (ticket) boardings:   {real_total}")
print(f"   Pearson r (per stop):      " + (f"{r:.3f}" if r is not None else "N/A"))
print(f"   matched stops with GEH<5:  {n_geh_lt5} / {len(geh_rows)}")
print("="*70)
print(f"All output files saved to: {OUTPUT_DIR}")
print("="*70)
