"""
=====================================================================
 PURPOSE
=====================================================================
Replicate Tom Alexander's 3-scenario frequency analysis:
  Scenario 1 - 2 buses per hour (every 30 min)
  Scenario 2 - 4 buses per hour (every 15 min)   ← main validation run
  Scenario 3 - 6 buses per hour (every 10 min)

Produces 4 plots (matching Tom's analysis):
  Plot 1: Patronage per individual bus journey (bar chart per vehicle)
  Plot 2: Stop-by-stop boarding totals (bar chart, all stops)
  Plot 3: Total boardings by scenario (grouped bar: route 6 vs route 7)
  Plot 4: Mode shift — % change in trips by mode between 2bph and 6bph

HOW IT WORKS
  For plots 1–3: reads output_events.xml(.gz) from each scenario folder,
    finds every bus boarding event, aggregates by vehicle / stop / scenario.
  For plot 4: reads output_trips.csv from 2bph and 6bph scenarios,
    counts trips per mode, calculates % change.

INPUTS (all under scenarios/weca/simulation_output/)
  bus6or7_2bph/output_events.xml(.gz)   ← run with bus6or7_config_2bph.xml
  bus6or7_4bph/output_events.xml(.gz)   ← current run (already done)
  bus6or7_6bph/output_events.xml(.gz)   ← run with bus6or7_config_6bph.xml
  bus6or7_2bph/output_trips.csv         ← for mode shift plot
  bus6or7_6bph/output_trips.csv         ← for mode shift plot

OUTPUTS (written to python/bph_comparison/)
  plot1_patronage_per_bus.html           ← interactive plotly
  plot2_boardings_by_stop.html
  plot3_patronage_by_scenario.html
  plot4_mode_shift.png

RUN
  cd C:\\Users\\ek23960\\Documents\\GitHub\\WECA-MATSIM
  python python\\compare_bph_scenarios.py
=====================================================================
"""

import xml.etree.ElementTree as ET
import csv
import os
import gzip
import re
from collections import defaultdict

# ── try importing plotly; fall back to matplotlib if not installed ──────
try:
    import plotly.graph_objects as go
    import plotly.express as px
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False
    print("WARNING: plotly not installed. Install with: pip install plotly")
    print("         Falling back to matplotlib for all plots.")

try:
    import matplotlib.pyplot as plt
    import matplotlib
    matplotlib.use("Agg")   # non-interactive backend (no window needed)
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

# ── Paths ───────────────────────────────────────────────────────────────
BASE    = os.path.dirname(os.path.abspath(__file__))   # python/
PROJECT = os.path.abspath(os.path.join(BASE, ".."))    # repo root
SIM_ROOT = os.path.join(PROJECT, "scenarios", "weca", "simulation_output")

# Three scenarios to compare
SCENARIOS = {
    "2bph (every 30 min)": "bus6or7_2bph",
    "4bph (every 15 min)": "bus6or7_4bph",
    "6bph (every 10 min)": "bus6or7_6bph",
}

# PT schedule (4bph used for stop name lookup — same stops across scenarios)
SCHEDULE_FILE = os.path.join(PROJECT, "scenarios", "weca", "PTschedule4bph.xml")

OUTPUT_DIR = os.path.join(BASE, "bph_comparison")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── Scale factor (13% sample → full population) ─────────────────────────
SCALE_FACTOR = 7.7

# =====================================================================
# HELPER: Stop-name normalisation (same logic as compare_boardings.py)
# =====================================================================
_PAREN_SUFFIX = re.compile(r"\s*\([^)]*\)\s*$")
_AREA_PREFIX  = re.compile(r"^[^,]+,\s*")
_ABBREV = {r"\bstr\b": "street", r"\brd\b": "road",
           r"\bst\b": "street", r"\bave\b": "avenue", r"\bsq\b": "square"}

def normalize_key(name: str) -> str:
    n = _PAREN_SUFFIX.sub("", name.strip())
    n = _AREA_PREFIX.sub("", n)
    n = n.lower()
    for pat, rep in _ABBREV.items():
        n = re.sub(pat, rep, n)
    return n.strip()

# =====================================================================
# STEP 1: Load stop names from PT schedule
# =====================================================================
print("Loading stop names from PT schedule...")
stop_names = {}   # stop_id -> display name
for event, elem in ET.iterparse(SCHEDULE_FILE, events=["end"]):
    if elem.tag == "stopFacility":
        stop_names[elem.get("id")] = elem.get("name", elem.get("id"))
    elem.clear()
print(f"  {len(stop_names)} stops loaded")

# =====================================================================
# STEP 2: Parse boardings from each scenario's events file
# =====================================================================
# Returns two dicts:
#   boardings_by_stop[scenario]  = {stop_name: count}
#   boardings_by_vehicle[scenario] = {vehicle_id: {route, count}}

def get_events_file(scenario_folder):
    """Return path to output_events.xml or .gz, whichever exists."""
    base = os.path.join(SIM_ROOT, scenario_folder, "output_events")
    if os.path.exists(base + ".xml"):
        return base + ".xml"
    elif os.path.exists(base + ".xml.gz"):
        return base + ".xml.gz"
    return None

def parse_boardings(scenario_folder):
    """
    Walk the events file and collect every bus boarding.
    Returns (boardings_by_stop, boardings_by_vehicle) dicts.
    """
    events_file = get_events_file(scenario_folder)
    if events_file is None:
        print(f"  WARNING: No events file found for {scenario_folder}. Skipping.")
        return {}, {}

    print(f"  Parsing {scenario_folder}...")

    person_waiting_at = {}   # person -> (time, stop_id)
    by_stop    = defaultdict(int)    # stop_name -> count
    by_vehicle = defaultdict(lambda: {"route": "?", "count": 0})

    stream = gzip.open(events_file, "rb") if events_file.endswith(".gz") else open(events_file, "rb")
    n_events = 0

    for event, elem in ET.iterparse(stream, events=["end"]):
        if elem.tag != "event":
            elem.clear()
            continue

        etype = elem.get("type")

        if etype == "waitingForPt":
            # Agent waiting at a stop — remember which stop
            person_waiting_at[elem.get("person")] = (
                float(elem.get("time", 0)),
                elem.get("atStop")
            )

        elif etype == "PersonEntersVehicle":
            person  = elem.get("person")
            vehicle = elem.get("vehicle", "")

            # Only count passengers boarding our two routes
            if (vehicle.startswith("bus7") or vehicle.startswith("bus6")) and person in person_waiting_at:
                _, at_stop = person_waiting_at.pop(person)
                sname = stop_names.get(at_stop, at_stop)
                route = "Route 7" if vehicle.startswith("bus7") else "Route 6"

                by_stop[sname] += 1
                by_vehicle[vehicle]["route"] = route
                by_vehicle[vehicle]["count"] += 1

        n_events += 1
        elem.clear()

    print(f"    {n_events:,} events → {sum(by_stop.values())} boardings across {len(by_stop)} stops")
    return dict(by_stop), dict(by_vehicle)

# Parse all 3 scenarios
print("\nStep 2: Parsing events for all scenarios...")
boardings_by_stop    = {}
boardings_by_vehicle = {}
available_scenarios  = []

for label, folder in SCENARIOS.items():
    bstop, bveh = parse_boardings(folder)
    if bstop:
        boardings_by_stop[label]    = bstop
        boardings_by_vehicle[label] = bveh
        available_scenarios.append(label)

if not available_scenarios:
    print("\nERROR: No scenario outputs found. Run the simulations first.")
    raise SystemExit(1)

print(f"\nAvailable scenarios: {available_scenarios}")

# =====================================================================
# STEP 3: PLOT 1 — Patronage per individual bus journey
# =====================================================================
# Tom's plot 1: each bar = one bus vehicle, colour = route direction.
# The vehicle IDs encode the route/direction. We show top N vehicles.
print("\nPlot 1: Patronage per individual bus journey...")

for label in available_scenarios:
    veh_data = boardings_by_vehicle[label]
    if not veh_data:
        continue

    # Sort vehicles by boarding count, take top 40
    sorted_vehs = sorted(veh_data.items(), key=lambda x: -x[1]["count"])[:40]
    veh_ids  = [v for v, _ in sorted_vehs]
    counts   = [d["count"] for _, d in sorted_vehs]
    routes   = [d["route"] for _, d in sorted_vehs]
    colors   = ["#1f77b4" if r == "Route 7" else "#ff7f0e" for r in routes]

    short_label = label.replace(" ", "_").replace("(", "").replace(")", "").replace("/", "")

    if HAS_PLOTLY:
        fig = go.Figure(go.Bar(
            x=veh_ids, y=counts,
            marker_color=colors,
            text=routes,
            hovertemplate="<b>%{x}</b><br>Route: %{text}<br>Boardings: %{y}<extra></extra>"
        ))
        fig.update_layout(
            title=f"Patronage per bus journey — {label}",
            xaxis_title="Vehicle ID",
            yaxis_title="Total passengers boarding",
            xaxis_tickangle=45,
            template="plotly_white",
            height=500
        )
        out = os.path.join(OUTPUT_DIR, f"plot1_patronage_per_bus_{short_label}.html")
        fig.write_html(out)
        print(f"  Written: {out}")

    elif HAS_MATPLOTLIB:
        fig, ax = plt.subplots(figsize=(14, 5))
        ax.bar(range(len(veh_ids)), counts, color=colors)
        ax.set_xticks(range(len(veh_ids)))
        ax.set_xticklabels(veh_ids, rotation=45, ha="right", fontsize=7)
        ax.set_title(f"Patronage per bus journey — {label}")
        ax.set_ylabel("Total passengers boarding")
        out = os.path.join(OUTPUT_DIR, f"plot1_patronage_per_bus_{short_label}.png")
        plt.tight_layout()
        plt.savefig(out, dpi=150)
        plt.close()
        print(f"  Written: {out}")

# =====================================================================
# STEP 4: PLOT 2 — Stop-by-stop boarding totals
# =====================================================================
# Tom's plot 2: bar chart showing boardings per stop.
# Shows all scenarios side by side for easy comparison.
print("\nPlot 2: Stop-by-stop boarding totals...")

# Collect all stops that appear in any scenario
all_stops = set()
for label in available_scenarios:
    all_stops.update(boardings_by_stop[label].keys())

# Sort stops by 4bph boardings descending (or first available scenario)
ref_label = "4bph (every 15 min)" if "4bph (every 15 min)" in available_scenarios else available_scenarios[0]
sorted_stops = sorted(all_stops,
    key=lambda s: -boardings_by_stop.get(ref_label, {}).get(s, 0))[:30]

if HAS_PLOTLY:
    fig = go.Figure()
    colors_scenario = {"2bph (every 30 min)": "#d62728",
                       "4bph (every 15 min)": "#1f77b4",
                       "6bph (every 10 min)": "#2ca02c"}
    for label in available_scenarios:
        bdata = boardings_by_stop[label]
        fig.add_trace(go.Bar(
            name=label,
            x=sorted_stops,
            y=[bdata.get(s, 0) for s in sorted_stops],
            marker_color=colors_scenario.get(label, "#aaa")
        ))
    fig.update_layout(
        barmode="group",
        title="Stop-by-stop boarding totals (top 30 stops by 4bph)",
        xaxis_title="Stop",
        yaxis_title="Daily boardings (raw sim, 5000 agents)",
        xaxis_tickangle=45,
        template="plotly_white",
        height=550,
        legend_title="Scenario"
    )
    out = os.path.join(OUTPUT_DIR, "plot2_boardings_by_stop.html")
    fig.write_html(out)
    print(f"  Written: {out}")

elif HAS_MATPLOTLIB:
    fig, ax = plt.subplots(figsize=(16, 6))
    n = len(available_scenarios)
    width = 0.8 / n
    for i, label in enumerate(available_scenarios):
        bdata = boardings_by_stop[label]
        vals = [bdata.get(s, 0) for s in sorted_stops]
        xs = [j + i * width - (n - 1) * width / 2 for j in range(len(sorted_stops))]
        ax.bar(xs, vals, width=width, label=label)
    ax.set_xticks(range(len(sorted_stops)))
    ax.set_xticklabels(sorted_stops, rotation=45, ha="right", fontsize=8)
    ax.set_title("Stop-by-stop boarding totals (top 30 stops)")
    ax.set_ylabel("Daily boardings (raw sim)")
    ax.legend()
    out = os.path.join(OUTPUT_DIR, "plot2_boardings_by_stop.png")
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"  Written: {out}")

# =====================================================================
# STEP 5: PLOT 3 — Total boardings by scenario (route 6 vs route 7)
# =====================================================================
# Tom's plot 3: grouped bar showing Route 6 + Route 7 totals per scenario.
# Shows whether more buses = more passengers.
print("\nPlot 3: Total boardings by scenario...")

scenario_totals = []
for label in available_scenarios:
    bveh = boardings_by_vehicle[label]
    r6 = sum(d["count"] for d in bveh.values() if d["route"] == "Route 6")
    r7 = sum(d["count"] for d in bveh.values() if d["route"] == "Route 7")
    scenario_totals.append({"scenario": label, "Route 6": r6, "Route 7": r7,
                             "Route 6 scaled": round(r6 * SCALE_FACTOR),
                             "Route 7 scaled": round(r7 * SCALE_FACTOR)})

if HAS_PLOTLY:
    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Route 6",
        x=[d["scenario"] for d in scenario_totals],
        y=[d["Route 6"] for d in scenario_totals],
        marker_color="#ff7f0e"
    ))
    fig.add_trace(go.Bar(
        name="Route 7",
        x=[d["scenario"] for d in scenario_totals],
        y=[d["Route 7"] for d in scenario_totals],
        marker_color="#1f77b4"
    ))
    fig.update_layout(
        barmode="group",
        title="Does patronage increase with more frequent buses?<br><sub>Raw sim counts (5000 agents; multiply by 7.7 for full-population estimate)</sub>",
        xaxis_title="Bus frequency scenario",
        yaxis_title="Passengers boarding per day (raw sim)",
        template="plotly_white",
        height=500,
        legend_title="Route"
    )
    out = os.path.join(OUTPUT_DIR, "plot3_patronage_by_scenario.html")
    fig.write_html(out)
    print(f"  Written: {out}")

elif HAS_MATPLOTLIB:
    fig, ax = plt.subplots(figsize=(8, 5))
    x = range(len(scenario_totals))
    width = 0.35
    ax.bar([i - width/2 for i in x], [d["Route 6"] for d in scenario_totals], width, label="Route 6", color="#ff7f0e")
    ax.bar([i + width/2 for i in x], [d["Route 7"] for d in scenario_totals], width, label="Route 7", color="#1f77b4")
    ax.set_xticks(list(x))
    ax.set_xticklabels([d["scenario"] for d in scenario_totals])
    ax.set_title("Patronage by scenario")
    ax.set_ylabel("Passengers boarding per day (raw sim)")
    ax.legend()
    out = os.path.join(OUTPUT_DIR, "plot3_patronage_by_scenario.png")
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"  Written: {out}")

# Print summary table
print("\n  Summary table:")
print(f"  {'Scenario':<25} {'Route 6':>10} {'Route 7':>10} {'Total':>10} {'Total scaled':>14}")
print(f"  {'-'*65}")
for d in scenario_totals:
    total     = d["Route 6"] + d["Route 7"]
    total_sc  = d["Route 6 scaled"] + d["Route 7 scaled"]
    print(f"  {d['scenario']:<25} {d['Route 6']:>10} {d['Route 7']:>10} {total:>10} {total_sc:>14}")

# =====================================================================
# STEP 6: PLOT 4 — Mode shift (2bph → 6bph)
# =====================================================================
# Tom's plot 4: % change in trips by mode when going from 2bph to 6bph.
# More buses should increase PT trips and decrease walk/car.
# Reads output_trips.csv which MATSim writes every writeTripsInterval iters.
print("\nPlot 4: Mode shift analysis (2bph vs 6bph)...")

def load_trips(scenario_folder):
    """Load output_trips.csv and return mode counts."""
    trips_path = os.path.join(SIM_ROOT, scenario_folder, "output_trips.csv")
    if not os.path.exists(trips_path):
        # MATSim uses semicolons as delimiter; also try .csv.gz
        gz_path = trips_path + ".gz"
        if os.path.exists(gz_path):
            import gzip as gz_mod
            import io
            with gz_mod.open(gz_path, "rt", encoding="utf-8") as f:
                lines = f.readlines()
        else:
            print(f"    WARNING: output_trips.csv not found in {scenario_folder}")
            return {}
    else:
        with open(trips_path, encoding="utf-8") as f:
            lines = f.readlines()

    # MATSim uses semicolons; detect delimiter
    delim = ";" if lines and ";" in lines[0] else ","
    reader = csv.DictReader(lines, delimiter=delim)
    mode_counts = defaultdict(int)

    for row in reader:
        # Normalise PT modes: "walk-pt-walk" → "pt"
        mode = row.get("modes", row.get("main_mode", "unknown")).strip()
        if "pt" in mode:
            mode = "pt"
        mode_counts[mode] += 1

    return dict(mode_counts)

folder_2bph = SCENARIOS["2bph (every 30 min)"]
folder_6bph = SCENARIOS["6bph (every 10 min)"]

trips_2bph = load_trips(folder_2bph)
trips_6bph = load_trips(folder_6bph)

if trips_2bph and trips_6bph:
    all_modes = sorted(set(trips_2bph) | set(trips_6bph))
    total_2bph = sum(trips_2bph.values())
    total_6bph = sum(trips_6bph.values())

    pct_change = {}
    for mode in all_modes:
        pct_2 = 100 * trips_2bph.get(mode, 0) / total_2bph if total_2bph else 0
        pct_6 = 100 * trips_6bph.get(mode, 0) / total_6bph if total_6bph else 0
        pct_change[mode] = round(pct_6 - pct_2, 2)

    # Print table
    print("\n  Mode shift table (percentage point change: 6bph minus 2bph):")
    print(f"  {'Mode':<20} {'2bph %':>8} {'6bph %':>8} {'Change':>8}")
    print(f"  {'-'*50}")
    for mode in all_modes:
        pct_2 = 100 * trips_2bph.get(mode, 0) / total_2bph if total_2bph else 0
        pct_6 = 100 * trips_6bph.get(mode, 0) / total_6bph if total_6bph else 0
        print(f"  {mode:<20} {pct_2:>7.1f}% {pct_6:>7.1f}% {pct_change[mode]:>+7.2f}%")

    modes_list   = list(pct_change.keys())
    change_list  = list(pct_change.values())
    bar_colors   = ["#2ca02c" if c > 0 else "#d62728" for c in change_list]

    if HAS_PLOTLY:
        fig = go.Figure(go.Bar(
            x=modes_list,
            y=change_list,
            marker_color=bar_colors,
            text=[f"{c:+.2f}%" for c in change_list],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Change: %{y:.2f} pp<extra></extra>"
        ))
        fig.update_layout(
            title="Mode shift: 2bph → 6bph<br><sub>Percentage-point change in share of trips per mode</sub>",
            xaxis_title="Transport mode",
            yaxis_title="Change in mode share (percentage points)",
            template="plotly_white",
            height=450
        )
        out = os.path.join(OUTPUT_DIR, "plot4_mode_shift.html")
        fig.write_html(out)
        print(f"\n  Written: {out}")

    if HAS_MATPLOTLIB:
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.bar(modes_list, change_list, color=bar_colors)
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_title("Mode shift: 2bph → 6bph\n% point change in mode share")
        ax.set_ylabel("Change in mode share (pp)")
        for i, (m, c) in enumerate(zip(modes_list, change_list)):
            ax.text(i, c + (0.05 if c >= 0 else -0.1), f"{c:+.2f}%", ha="center", fontsize=9)
        out = os.path.join(OUTPUT_DIR, "plot4_mode_shift.png")
        plt.tight_layout()
        plt.savefig(out, dpi=150)
        plt.close()
        print(f"  Written: {out}")
else:
    print("  Skipping plot 4 — need both 2bph and 6bph output_trips.csv files.")
    print("  Run the 2bph and 6bph simulations first.")

# =====================================================================
# FINAL SUMMARY
# =====================================================================
print("\n" + "="*70)
print("DONE. All outputs written to:")
print(f"  {OUTPUT_DIR}")
print()
print("Open these files in your browser:")
for f in sorted(os.listdir(OUTPUT_DIR)):
    if f.endswith(".html"):
        print(f"  {f}")
print()
print("Next steps:")
print("  1. Run 2bph: change config to bus6or7_config_2bph.xml in Eclipse")
print("  2. Run 6bph: change config to bus6or7_config_6bph.xml in Eclipse")
print("  3. Re-run this script → all 4 plots will populate")
print("="*70)
