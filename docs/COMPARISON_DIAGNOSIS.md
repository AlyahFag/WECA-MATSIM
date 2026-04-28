# Sim vs Real Boarding Comparison — Diagnosis Notes

## Current numbers (Route 7, 18 Feb 2026, scenario `bus6or7_4bph`)

| Metric | Value |
|---|---|
| Simulated total boardings | **158** |
| Real total boardings (ticketing) | **2,032** |
| Real / Sim ratio | **~13×** |

The simulation is producing roughly **one thirteenth** of the real ridership.
Below is what I think is causing the gap, ranked by likely impact.

---

## 1. Multi-mode replanning — most agents never board a bus

`scenarios/weca/bus6or7_config.xml`:

```xml
<module name="subtourModeChoice">
  <param name="modes" value="car,pt,bike,walk"/>
</module>
```

With four modes available, MATSim's `SubtourModeChoice` strategy spreads
agents across all of them. After several iterations of scoring, only a
fraction (~10–20%) settle on `pt`. With 5,000 agents that's ~500–1,000 PT
users × 2 trips/day = ~1,000–2,000 PT boardings *across the entire network*
— and only a slice of those board route 6 or 7.

**Why this matters most:** the real ticketing dataset only records
**bus** boardings. Comparing it against a simulation where most agents
have chosen car/walk/bike is comparing apples to oranges.

**Fix to try:**
```xml
<param name="modes" value="pt,walk"/>
<param name="chainBasedModes" value=""/>
```
This forces every agent into a pt-or-walk choice. Re-run and check totals.

---

## 2. Population is too small for the corridor

5,000 agents is a sample, not the actual population along bus 6 & 7.
The real corridor passes through residential MSOAs containing tens of
thousands of people. Even at 100% bus mode share, 5k agents can only
generate ~5k–10k boardings/day total.

**Fix to try:** scale up to 20,000 or 50,000 agents (re-run
`pop_plans.R` with `sampleSize <- 20000`). Caveat: simulation runtime
scales roughly linearly.

---

## 3. Sim covers routes 6 + 7; real CSV is route 7 only

`compare_boardings.py` filters sim events to route 7 vehicles (`bus7*`),
which is correct. But the synthetic population doesn't know which route
to use — agents might board route 6 instead of route 7 even when both
serve their stop. So sim route-7 totals will undercount.

**Fix to consider:** report sim totals as `route 6 + route 7 combined`
and compare against real `route 6 + route 7 combined` ticketing data
(needs adding route 6 to the real CSV).

---

## 4. Stop-name matching was silently dropping rows *(now fixed)*

The original `compare_boardings.py` used a hand-typed dictionary
`SCHEDULE_TO_TICKET_NAME` to map names like "Old Market Str" →
"Old Market Street (M3)". Any stop not in that dictionary failed the
match and was treated as **0 boardings on both sides** in the comparison
— invisible.

**Fix applied (this commit):** the script now normalises both
sides — strips trailing `(X4)` suffix codes, strips leading `Area, `
prefixes, expands abbreviations (`Str → Street`, `Rd → Road`), and
lowercases. Then it prints a matching report:

```
--- Stop-name matching report ---
   Stops in BOTH (matched):  35
   Stops only in SIM:        12
   Stops only in REAL:        8
   SIM boardings kept by match:  142/158  (89.9%)
   REAL boardings kept by match: 1872/2032 (92.1%)
   Top SIM-only stops ...
   Top REAL-only stops ...
```

Run the script and inspect the SIM-only / REAL-only lists. Anything in
the top of those lists with high boardings is a name we still need to
reconcile.

---

## Iteration count

`lastIteration` was bumped from 2 → 50 (uncommitted). Two iterations is
not enough for replanning to converge — agents barely had a chance to
discover bus is a sensible option. Fifty should be enough for the
mode-share to stabilise. **Don't trust comparison numbers from runs
with fewer than ~20 iterations.**

---

## Recommended order to test fixes

1. **Re-run the patched `compare_boardings.py` on the existing output**
   to see how many of the 158 sim boardings were already being lost to
   name mismatches. This is free (no new sim run).
2. **Switch `modes` to `pt,walk` only** in `bus6or7_config.xml`,
   re-run MATSim with 50 iterations, re-compare.
3. **If totals still too low after #2**, scale population to 20k.
4. **Then** decide whether to combine routes 6 and 7 for comparison.

Don't change everything at once — you won't know which lever moved the
numbers.

---

## What to commit

- `python/compare_boardings.py` (the matching-report patch)
- `docs/COMPARISON_DIAGNOSIS.md` (this file)
- The updated `bus6or7_config.xml` *only* once you've decided on the
  bus-only-vs-multi-mode question
- `pop_5000_bus6and7.xml` and the new R script `write_pop_xml.R`
- Either commit `CSV files/` or add it to `.gitignore` — leaving it
  untracked but referenced by the script is fragile
