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
=====================================================================
"""

import xml.etree.ElementTree as ET
import csv
import os
import gzip
from collections import defaultdict
from datetime import timedelta
import re

# ── Paths ──────────────────────────────────────────────────────────────
# Resolve every input/output path relative to this script's location so
# the script works no matter where Python is invoked from.
BASE = os.path.dirname(os.path.abspath(__file__))           # python/
PROJECT = os.path.abspath(os.path.join(BASE, ".."))         # repo root

# MATSim writes both output_events.xml AND output_events.xml.gz.
# Prefer the uncompressed one if it exists (faster to parse), else gz.
_events_base = os.path.join(PROJECT, "scenarios", "weca", "simulation_output", "bus6or7_4bph", "output_events")
EVENTS_FILE = _events_base + ".xml" if os.path.exists(_events_base + ".xml") else _events_base + ".xml.gz"

# PT schedule = where stop names + coords live
SCHEDULE_FILE = os.path.join(PROJECT, "scenarios", "weca", "PTschedule4bph.xml")

# Real ticketing data, already aggregated into 15-min bins per stop.
# (To switch to the raw filtered CSV you'd need to re-add a counting step.)
REAL_DATA_FILE = os.path.join(PROJECT, "CSV files", "Ticket_7_260218_15min_counts.csv")

# Where to write all comparison CSVs and (later) plots
OUTPUT_DIR = os.path.join(PROJECT, "scenarios", "weca", "simulation_output", "bus6or7_4bph", "boarding_comparison")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── Scale factor ────────────────────────────────────────────────────────
# The simulation runs 5,000 agents drawn from a corridor population of
# ~38,000 people — a 13% sample.  To compare simulated boardings against
# real ticketing totals we multiply simulated counts by this factor.
#
# How it was derived:
#   - pop_5000_bus6and7.xml contains 5,000 synthetic agents
#   - The East Bristol corridor (routes 6 & 7 catchment) has ~38,000 residents
#   - 38,000 / 5,000 = 7.6  →  rounded to 7.7 to account for slight
#     under-coverage at corridor boundaries
#
# Usage: multiply any simulated count by SCALE_FACTOR before comparing
# to real boardings.  The CSVs below include both raw and scaled columns.
SCALE_FACTOR = 7.7

# =====================================================================
# JOB 1: Build a "stop ID -> stop name" lookup from PTschedule4bph.xml
# =====================================================================
# MATSim event records only contain stop IDs (e.g. "0100BRA10783").
# We need the human name (e.g. "Nelson Street") to compare against the
# ticketing data. So first we read the schedule once and build a dict.
# Also keep coords (x, y) for each stop in case we need to plot later.
print("Step 1: Reading PT schedule for stop names...")
stop_names = {}     # "0100BRA10783" -> "Nelson Street"
stop_coords = {}    # "0100BRA10783" -> (358923, 173254)

# iterparse = stream-read XML element by element so we don't load the
# whole file into RAM (the schedule isn't huge but this is the
# standard pattern for big MATSim XMLs).
for event, elem in ET.iterparse(SCHEDULE_FILE, events=["end"]):
    if elem.tag == "stopFacility":
        sid = elem.get("id")
        name = elem.get("name", sid)
        x = float(elem.get("x", 0))
        y = float(elem.get("y", 0))
        stop_names[sid] = name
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
import re

_PAREN_SUFFIX = re.compile(r"\s*\([^)]*\)\s*$")   # trailing "(X4)"
_AREA_PREFIX = re.compile(r"^[^,]+,\s*")          # leading "Area, "
_ABBREV = {
    r"\bstr\b": "street",
    r"\brd\b": "road",
    r"\bst\b": "street",
    r"\bave\b": "avenue",
    r"\bsq\b": "square",
}

def normalize_key(name: str) -> str:
    """Squash a stop name into a common key for matching."""
    n = name.strip()
    n = _PAREN_SUFFIX.sub("", n)
    n = _AREA_PREFIX.sub("", n)
    n = n.lower()
    for pat, rep in _ABBREV.items():
        n = re.sub(pat, rep, n)
    return n.strip()

# =====================================================================
# JOB 2: Walk through MATSim's events file and find every bus boarding
# =====================================================================
# A MATSim run produces an XML file (output_events.xml or .gz) with
# every event that happened during the simulated day - tens of millions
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
event_count = 0
boarding_count = 0

# Open the events file. MATSim writes both plain XML and gzipped XML;
# handle either transparently.
_events_stream = gzip.open(EVENTS_FILE, "rb") if EVENTS_FILE.endswith(".gz") else open(EVENTS_FILE, "rb")

for event, elem in ET.iterparse(_events_stream, events=["end"]):
    if elem.tag != "event":
        elem.clear()
        continue

    etype = elem.get("type")

    if etype == "waitingForPt":
        # Agent has arrived at a stop. Remember it for when they board.
        person = elem.get("person")
        at_stop = elem.get("atStop")
        time_s = float(elem.get("time", 0))
        person_waiting_at[person] = (time_s, at_stop)

    elif etype == "PersonEntersVehicle":
        # Agent has boarded a vehicle. Check if it's one of our buses.
        person = elem.get("person")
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
    """Convert seconds-of-day to 15-minute bin label like '07:15:00'"""
    total_mins = int(secs) // 60
    bin_start = (total_mins // 15) * 15
    h = bin_start // 60
    m = bin_start % 60
    return f"{h:02d}:{m:02d}:00"

def secs_to_hms(secs):
    """Convert seconds to HH:MM:SS"""
    h = int(secs) // 3600
    m = (int(secs) % 3600) // 60
    s = int(secs) % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

# Aggregate Route 7 boardings by (time_bin, normalised stop key).
# Keep a key→display-name map for output readability.
sim_counts = defaultdict(int)  # (time_bin, stop_key) -> count
sim_key_to_name = {}  # stop_key -> first-seen display name
for time_s, stop_id, stop_name, route in route7_boardings:
    tbin = secs_to_15min_bin(time_s)
    key = normalize_key(stop_name)
    sim_counts[(tbin, key)] += 1
    sim_key_to_name.setdefault(key, stop_name)

# ── Step 4: Load real ticket data ──────────────────────────────────
print("\nStep 3: Loading real ticket data...")
real_counts = defaultdict(int)  # (time_bin, stop_name) -> count
real_total = 0

real_key_to_name = {}  # stop_key -> first-seen real display name
try:
    with open(REAL_DATA_FILE, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        # Find the time column (first unnamed column)
        time_col = [k for k in reader.fieldnames if k.strip() == ''][0] if '' in [k.strip() for k in reader.fieldnames] else reader.fieldnames[0]
        print(f"   Columns: {reader.fieldnames}")
        print(f"   Time column identified as: '{time_col}'")
        for row in reader:
            time_bin = row[time_col].strip()
            stop_name = row['Bus_Stop'].strip()
            count = int(row['count'])
            key = normalize_key(stop_name)
            real_counts[(time_bin, key)] += count
            real_key_to_name.setdefault(key, stop_name)
            real_total += count
    print(f"   Loaded {real_total} real boardings across {len(real_counts)} (time, stop) bins")
except FileNotFoundError:
    print(f"   WARNING: Real data file not found at {REAL_DATA_FILE}")
    print("   Will only output simulated data.")
    real_counts = {}

# ── Diagnostic: name-matching report ──────────────────────────────
print("\n--- Stop-name matching report ---")
sim_keys = {k for (_, k) in sim_counts.keys()}
real_keys = {k for (_, k) in real_counts.keys()}
matched = sim_keys & real_keys
sim_only = sim_keys - real_keys
real_only = real_keys - sim_keys

print(f"   Stops in BOTH (matched):  {len(matched)}")
print(f"   Stops only in SIM:        {len(sim_only)}")
print(f"   Stops only in REAL:       {len(real_only)}")

# How many boardings retained / dropped on each side
sim_matched_total = sum(c for (_, k), c in sim_counts.items() if k in matched)
real_matched_total = sum(c for (_, k), c in real_counts.items() if k in matched)
sim_dropped_total = sum(c for (_, k), c in sim_counts.items() if k not in matched)
real_dropped_total = sum(c for (_, k), c in real_counts.items() if k not in matched)
sim_total_b = sim_matched_total + sim_dropped_total
real_total_b = real_matched_total + real_dropped_total
sim_pct = (sim_matched_total / sim_total_b * 100) if sim_total_b else 0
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

# ── Step 5: Write comparison CSV ──────────────────────────────────
print("\nStep 4: Creating comparison...")

# Get all unique stop keys and time bins
all_stops_sim = set(k for (_, k) in sim_counts.keys())
all_stops_real = set(k for (_, k) in real_counts.keys())
all_stops = sorted(all_stops_sim | all_stops_real)

# Build display-name map (prefer real name when both present, else sim name)
def display_name(key):
    return real_key_to_name.get(key) or sim_key_to_name.get(key, key)

all_times_sim = set(t for (t, _) in sim_counts.keys())
all_times_real = set(t for (t, _) in real_counts.keys())
all_times = sorted(all_times_sim | all_times_real)

# Write detailed comparison
comp_file = os.path.join(OUTPUT_DIR, "boarding_comparison_by_stop_and_time.csv")
with open(comp_file, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(["time_bin", "stop_name", "simulated_count", "real_count", "difference"])
    for t in all_times:
        for s in all_stops:
            sim = sim_counts.get((t, s), 0)
            real = real_counts.get((t, s), 0)
            if sim > 0 or real > 0:
                writer.writerow([t, display_name(s), sim, real, sim - real])

print(f"   Written: {comp_file}")

# Aggregate by stop only
stop_comp_file = os.path.join(OUTPUT_DIR, "boarding_comparison_by_stop.csv")
sim_by_stop = defaultdict(int)
real_by_stop = defaultdict(int)
for (t, s), c in sim_counts.items():
    sim_by_stop[s] += c
for (t, s), c in real_counts.items():
    real_by_stop[s] += c

with open(stop_comp_file, 'w', newline='') as f:
    writer = csv.writer(f)
    # simulated_scaled = simulated_boardings * SCALE_FACTOR
    # This is the apples-to-apples comparison column.
    writer.writerow(["stop_name", "simulated_boardings", "simulated_scaled", "real_boardings", "difference_scaled", "ratio_scaled"])
    for s in all_stops:
        sim = sim_by_stop.get(s, 0)
        sim_scaled = round(sim * SCALE_FACTOR)
        real = real_by_stop.get(s, 0)
        ratio = f"{sim_scaled/real:.2f}" if real > 0 else "N/A"
        writer.writerow([display_name(s), sim, sim_scaled, real, sim_scaled - real, ratio])

print(f"   Written: {stop_comp_file}")

# Aggregate by time only
time_comp_file = os.path.join(OUTPUT_DIR, "boarding_comparison_by_time.csv")
sim_by_time = defaultdict(int)
real_by_time = defaultdict(int)
for (t, s), c in sim_counts.items():
    sim_by_time[t] += c
for (t, s), c in real_counts.items():
    real_by_time[t] += c

with open(time_comp_file, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(["time_bin", "simulated_boardings", "simulated_scaled", "real_boardings", "difference_scaled"])
    for t in all_times:
        sim = sim_by_time.get(t, 0)
        sim_scaled = round(sim * SCALE_FACTOR)
        real = real_by_time.get(t, 0)
        writer.writerow([t, sim, sim_scaled, real, sim_scaled - real])

print(f"   Written: {time_comp_file}")

# Write all individual simulated boardings (synthetic ticket data)
synth_file = os.path.join(OUTPUT_DIR, "synthetic_ticket_data_route7.csv")
with open(synth_file, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(["boarding_time", "stop_id", "stop_name", "route"])
    for time_s, stop_id, stop_name, route in sorted(route7_boardings):
        writer.writerow([secs_to_hms(time_s), stop_id, stop_name, route])

print(f"   Written: {synth_file}")

# Also write Route 6 synthetic data
synth6_file = os.path.join(OUTPUT_DIR, "synthetic_ticket_data_route6.csv")
with open(synth6_file, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(["boarding_time", "stop_id", "stop_name", "route"])
    for time_s, stop_id, stop_name, route in sorted(route6_boardings):
        writer.writerow([secs_to_hms(time_s), stop_id, stop_name, route])

print(f"   Written: {synth6_file}")

# ── Step 6: Print summary comparison ──────────────────────────────
print("\n" + "="*70)
print("SUMMARY: Simulated vs Real Boardings (Route 7)")
print("="*70)
print(f"{'Metric':<35} {'Simulated':>12} {'Real':>12}")
print("-"*60)
sim_total_scaled = round(len(route7_boardings) * SCALE_FACTOR)
print(f"{'Total boardings (raw sim)':<35} {len(route7_boardings):>12}")
print(f"{'Total boardings (scaled x7.7)':<35} {sim_total_scaled:>12} {real_total:>12}")
print(f"{'Unique stops with boardings':<35} {len(all_stops_sim):>12} {len(all_stops_real):>12}")
print(f"{'Active time bins':<35} {len(all_times_sim):>12} {len(all_times_real):>12}")

if route7_boardings:
    first_t = min(b[0] for b in route7_boardings)
    last_t = max(b[0] for b in route7_boardings)
    print(f"{'First boarding':<35} {secs_to_hms(first_t):>12}")
    print(f"{'Last boarding':<35} {secs_to_hms(last_t):>12}")

# Top stops comparison
print("\n" + "-"*70)
print(f"TOP 15 STOPS BY SIMULATED BOARDINGS  (scale factor = {SCALE_FACTOR}):")
print(f"{'Stop Name':<40} {'Sim':>6} {'Scaled':>8} {'Real':>6} {'Ratio':>8}")
print("-"*65)
for s, c in sorted(sim_by_stop.items(), key=lambda x: -x[1])[:15]:
    real = real_by_stop.get(s, 0)
    scaled = round(c * SCALE_FACTOR)
    ratio = f"{scaled/real:.2f}" if real > 0 else "N/A"
    print(f"{display_name(s):<40} {c:>6} {scaled:>8} {real:>6} {ratio:>8}")

# Matching stops (already reported in detail above; brief recap here)
matching_stops = all_stops_sim & all_stops_real
print(f"\nStops appearing in BOTH sim and real data (after normalisation): {len(matching_stops)}")

print("\n" + "="*70)
print(f"All output files saved to: {OUTPUT_DIR}")
print("="*70)
