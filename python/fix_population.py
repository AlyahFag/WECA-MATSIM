"""
fix_population.py
Rewrites pop_5000_bus6and7.xml with realistic commute plans:
  - Morning departure ~07:45 (std 45 min, clipped 06:00-10:00)
  - City-centre work destination (Penn St / The Centre area)
  - Work end ~17:00 (std 60 min, clipped 14:00-20:00)
  - Both legs mode="pt"
Home coordinates and agent IDs are unchanged.
"""

import xml.etree.ElementTree as ET
import random
import math
import os

random.seed(42)

# ── paths ────────────────────────────────────────────────────────────────────
BASE    = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(BASE, ".."))
IN_FILE  = os.path.join(PROJECT, "scenarios", "weca", "pop_5000_bus6and7.xml")
OUT_FILE = os.path.join(PROJECT, "scenarios", "weca", "pop_5000_bus6and7.xml")  # overwrite

# ── city-centre destination stops (EPSG:27700, from PTschedule6bph.xml) ─────
# These are the inbound terminus / near-terminus stops on bus 6 & 7
DEST_STOPS = [
    (358596, 172845),   # The Centre
    (358923, 173254),   # Nelson Street
    (359094, 173442),   # The Horsefair
    (359358, 173367),   # Penn Street
    (359635, 173156),   # Old Market Street
    (359840, 173400),   # Lamb Street
    (358786, 173259),   # Rupert Street
    (359116, 173530),   # Bond Street
    (359479, 173244),   # Cabot Circus South
]

# ── helpers ──────────────────────────────────────────────────────────────────
def clamp(val, lo, hi):
    return max(lo, min(hi, val))

def rand_time_hms(mean_seconds, std_seconds, lo_seconds, hi_seconds):
    """Draw a random time (in seconds from midnight), return as HH:MM:SS."""
    t = int(random.gauss(mean_seconds, std_seconds))
    t = clamp(t, lo_seconds, hi_seconds)
    h = t // 3600
    m = (t % 3600) // 60
    s = t % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

def pick_destination():
    """Pick a city-centre stop + small random offset so not all agents go to same point."""
    sx, sy = random.choice(DEST_STOPS)
    # ±250 m noise so agents don't all pile on one link
    dx = random.uniform(-250, 250)
    dy = random.uniform(-250, 250)
    return round(sx + dx, 1), round(sy + dy, 1)

# morning peak  ~07:45  ±45 min,  clipped 06:00 – 10:00
DEPART_MEAN = 7 * 3600 + 45 * 60   # 07:45
DEPART_STD  = 45 * 60
DEPART_LO   = 6 * 3600              # 06:00
DEPART_HI   = 10 * 3600             # 10:00

# afternoon return  ~17:00  ±60 min,  clipped 14:00 – 20:00
RETURN_MEAN = 17 * 3600             # 17:00
RETURN_STD  = 60 * 60
RETURN_LO   = 14 * 3600             # 14:00
RETURN_HI   = 20 * 3600             # 20:00

# ── parse & rewrite ──────────────────────────────────────────────────────────
print(f"Reading  {IN_FILE}")
tree = ET.parse(IN_FILE)
root = tree.getroot()

persons = root.findall("person")
print(f"  {len(persons)} agents found")

for person in persons:
    plan = person.find("plan")
    if plan is None:
        continue

    acts = plan.findall("act")
    legs = plan.findall("leg")

    # We expect: home – leg – shop/work – leg – home
    if len(acts) < 3:
        continue

    home_act   = acts[0]
    middle_act = acts[1]
    return_act = acts[2]

    # 1. Realistic morning departure from home
    depart_time = rand_time_hms(DEPART_MEAN, DEPART_STD, DEPART_LO, DEPART_HI)
    home_act.set("end_time", depart_time)

    # 2. City-centre destination
    dest_x, dest_y = pick_destination()
    middle_act.set("type", "work")
    middle_act.set("x", str(dest_x))
    middle_act.set("y", str(dest_y))

    # 3. Realistic work end time
    work_end = rand_time_hms(RETURN_MEAN, RETURN_STD, RETURN_LO, RETURN_HI)
    middle_act.set("end_time", work_end)

    # 4. Both legs = pt
    for leg in legs:
        leg.set("mode", "pt")

# ── write out ────────────────────────────────────────────────────────────────
# Preserve the DOCTYPE declaration that ET strips out
header = ('<?xml version="1.0" encoding="utf-8"?>\n'
          '<!DOCTYPE plans SYSTEM "http://www.matsim.org/files/dtd/plans_v4.dtd">\n\n')

xml_body = ET.tostring(root, encoding="unicode")

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(header)
    f.write(xml_body)

print(f"Written  {OUT_FILE}")
print("Done — agents now have realistic morning departures and city-centre work destinations.")
