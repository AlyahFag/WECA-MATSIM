# WECA-MATSim

Agent-based transport simulation for the West of England (Bristol area), built on [MATSim](https://matsim.org/).  
Models bus routes 6 & 7 and validates simulated passenger boardings against real First West of England ticketing data.

---

## What this project does

1. **Generates a synthetic population** — agents living along the bus 6 & 7 corridor, each with a home location, a work destination in Bristol city centre, and a realistic morning commute time
2. **Runs the MATSim simulation** — agents travel through the West of England road and PT network, learning the best mode and route over many iterations
3. **Compares results against real data** — simulated bus boardings at each stop and time of day are compared against Route 7 ticketing records
4. **Tests frequency scenarios** — runs at 2, 4, and 6 buses per hour to see how patronage changes with frequency

---

## Folder guide

```
WECA-MATSIM/
│
├── scenarios/weca/              ← SIMULATION INPUTS — everything MATSim needs to run
│   │
│   ├── WofEnet.xml              ← Road and PT network for the whole West of England (21 MB)
│   │                               Contains every road link, junction, and bus stop
│   │                               coordinate (EPSG:27700 / British National Grid)
│   │
│   ├── pop_5000_bus6and7.xml    ← POPULATION — 5,000 synthetic agents
│   │                               Each agent has:
│   │                                 home location (along bus 6 & 7 corridor)
│   │                                 work destination (Bristol city centre bus stop)
│   │                                 morning departure ~07:45, return ~17:00
│   │                                 mode = pt (bus) for both trips
│   │                               Built by R scripts, finalised by fix_population.py
│   │
│   ├── population_newONS.xml    ← Alternative larger population (ONS-based, all modes)
│   │
│   ├── bus6or7_config.xml       ← MAIN CONFIG — 4 buses/hr (run this in Eclipse)
│   ├── bus6or7_config_2bph.xml  ← Config variant — 2 buses/hr
│   ├── bus6or7_config_6bph.xml  ← Config variant — 6 buses/hr
│   │
│   ├── PTschedule4bph.xml       ← Bus 6 & 7 timetable at 4 buses/hr
│   │                               Contains every stop name, stop coordinate,
│   │                               departure times, and route links
│   ├── PTschedule6bph.xml       ← Bus 6 & 7 timetable at 6 buses/hr
│   ├── vehicles4bph.xml         ← Bus vehicle definitions (capacity, type) — 4bph
│   ├── vehicles6bph.xml         ← Bus vehicle definitions — 6bph
│   │
│   └── pt/                      ← Additional timetable variants (provided by Tom)
│       ├── PTschedule1bph.xml   ← 1 bus/hr timetable
│       ├── PTschedule2bph.xml   ← 2 buses/hr timetable   ← used by 2bph config
│       ├── PTschedule6bph.xml   ← 6 buses/hr copy
│       ├── vehicles1bph.xml
│       ├── vehicles2bph.xml     ← used by 2bph config
│       └── vehicles6bph.xml
│
├── matsim_wofe/                 ← POPULATION BUILDER — how the agents were created
│   │
│   ├── r/                       ← R scripts that generate the population
│   │   ├── pop_plans.R          ← Step 1: samples agents from census Output Areas
│   │   │                           served by bus 6 & 7; assigns each a home coordinate
│   │   │                           and a daily plan (home → work → home)
│   │   ├── write_pop_xml.R      ← Step 2: exports the R dataframe to MATSim XML format
│   │   └── pop_expander.R       ← Scales population up or down in size
│   │
│   └── pop_data_frame/          ← Population data files
│       ├── pop_5000_bus6and7.rds    ← Population as R dataframe (R format, source data)
│       ├── pop_5000_bus6and7.xml    ← Same population as MATSim XML
│       └── population_newONS.xml    ← Full ONS-based population (all modes)
│
├── python/                      ← ANALYSIS SCRIPTS — run after the simulation
│   │
│   ├── fix_population.py        ← Step 3 of population build: sets realistic departure
│   │                               times (~07:45), moves work destinations to city-centre
│   │                               bus stops, sets mode = pt
│   │                               → writes to scenarios/weca/pop_5000_bus6and7.xml
│   │
│   ├── compare_boardings.py     ← MAIN COMPARISON: reads simulation events, counts bus
│   │                               boardings at each stop, compares to real ticketing data
│   │                               Usage: python compare_boardings.py --run-dir simulation_output/bus6or7_4bph
│   │                               Output: boarding_comparison/ folder inside the run directory
│   │
│   ├── plot_boarding_comparison.py  ← Generates 4 plots from the comparison CSVs:
│   │                                   - Boardings by time of day (15-min bars)
│   │                                   - Boardings by stop (top 25, horizontal bars)
│   │                                   - Scatter plot: sim vs real per stop (with r value)
│   │                                   - Cumulative boardings through the day
│   │
│   ├── compare_bph_scenarios.py ← Compares patronage across 2 / 4 / 6 bph scenarios
│   │                               Run after all three simulations are complete
│   │
│   ├── parse_matsim_events.py   ← Converts events XML to parquet/CSV for faster analysis
│   ├── plot_simulation_outputs.py   ← Score, mode share, leg distance graphs
│   ├── plot_link_flow.py        ← Traffic flow on individual road links
│   ├── plot_events_heatmaps.py  ← Agent activity heatmaps by time and mode
│   ├── extract_trip_stats.py    ← Trips by mode, travel times, bus boardings by hour
│   ├── plot_pt_graphs.py        ← Boardings per bus journey, patronage by route
│   │
│   ├── ticketing_analysis.py    ← Analyses the real ticketing CSV: maps, charts, heatmaps
│   ├── compare_temporal_patterns.py  ← Overlays normalised sim vs real time curves
│   ├── map_stops_vs_network.py  ← Shows which real bus stops are inside the model boundary
│   │
│   ├── apply_dp_population.py        ← Differential privacy noise on population coordinates
│   ├── apply_kanonymity_ticketing.py ← k-anonymity grid snapping on ticketing data
│   ├── create_dashboard.py           ← HTML dashboard: real bus data vs MATSim outputs
│   └── run_analysis.py               ← Runs the full analysis pipeline from one command
│
├── src/
│   ├── main/java/org/matsim/    ← JAVA SIMULATION CODE
│   │   ├── project/RunMatsim.java   ← Entry point — run this in Eclipse to start simulation
│   │   └── gui/MATSimGUI.java       ← GUI launcher
│   └── main/R/                  ← R ANALYSIS (post-simulation)
│       ├── linkFlow_lubridate.R ← Traffic flow violin plots
│       ├── agentPlansHeatmap.R  ← Agent activity heatmaps
│       └── pt/
│           ├── boardingCount.R  ← Bus boardings per stop (R version)
│           └── bphComparison.R  ← Compare bus frequencies (R version)
│
├── notebooks/                   ← JUPYTER NOTEBOOKS — exploratory analysis
│   ├── 01_Demand_Operations.ipynb
│   ├── 02_Financial_Analysis.ipynb
│   ├── 03_Geospatial_Analysis.ipynb
│   ├── 04_Passenger_Demographics.ipynb
│   ├── 05_Network_OD_Analysis.ipynb
│   └── 06_Data_Privacy_Audit.ipynb
│
├── docs/                        ← SETUP GUIDES
│   ├── WECA_RUN_GUIDE.md        ← How to run the simulation end to end
│   ├── SETUP_STEPS.md           ← First-time setup (Java, Maven, Eclipse)
│   └── COMPARISON_DIAGNOSIS.md  ← Notes on sim vs real comparison issues
│
├── CSV files/                   ← REAL BUS TICKETING DATA (not on GitHub — sensitive)
│   └── Ticket_7_260218_15min_counts.csv  ← Route 7 boardings per stop per 15-min slot
│
├── simulation_output/           ← SIMULATION RESULTS (not on GitHub — regenerable)
│   ├── bus6or7_4bph/            ← Output from 4 buses/hr run
│   ├── bus6or7_2bph/            ← Output from 2 buses/hr run
│   └── bus6or7_6bph/            ← Output from 6 buses/hr run
│
└── pom.xml                      ← Maven build file (MATSim 2025.0, Java 21)
```

---

## Key data locations

| What | Where |
|------|-------|
| **Synthetic population (XML)** | `scenarios/weca/pop_5000_bus6and7.xml` |
| **Population source data (R)** | `matsim_wofe/pop_data_frame/pop_5000_bus6and7.rds` |
| **Bus stop coordinates** | Inside `scenarios/weca/PTschedule4bph.xml` — each `<stopFacility>` tag has `x=` and `y=` in EPSG:27700 |
| **Full road + PT network** | `scenarios/weca/WofEnet.xml` |
| **Real ticketing data** | `CSV files/` — not on GitHub (sensitive), held locally |
| **Simulation outputs** | `simulation_output/` — not on GitHub (regenerable by running MATSim) |

---

## How the population was built

```
Step 1 — matsim_wofe/r/pop_plans.R
    Samples agents from census Output Areas along the bus 6 & 7 corridor
    Assigns each a home location (EPSG:27700 coordinates)
    Creates a daily plan: home → work → home

Step 2 — matsim_wofe/r/write_pop_xml.R
    Exports R dataframe → MATSim XML
    → matsim_wofe/pop_data_frame/pop_5000_bus6and7.xml

Step 3 — python/fix_population.py
    Sets realistic morning departure times (~07:45, std 45 min)
    Moves work destinations to city-centre bus stops (8–12 km from home)
    Sets both legs to mode = "pt"
    → scenarios/weca/pop_5000_bus6and7.xml  ← this is what MATSim reads
```

---

## How to run

### 1. Run the simulation (Eclipse)

Open Eclipse → run `RunMatsim.java` with config file as argument:

| Scenario | Config file |
|----------|------------|
| 4 buses/hr (main) | `scenarios/weca/bus6or7_config.xml` |
| 2 buses/hr | `scenarios/weca/bus6or7_config_2bph.xml` |
| 6 buses/hr | `scenarios/weca/bus6or7_config_6bph.xml` |

Output is written to `simulation_output/bus6or7_4bph/` (or 2bph / 6bph).

### 2. Compare against real ticketing data

```bash
cd C:\Users\ek23960\Documents\GitHub\WECA-MATSIM

python python/compare_boardings.py --run-dir simulation_output/bus6or7_4bph
python python/plot_boarding_comparison.py --run-dir simulation_output/bus6or7_4bph
```

Plots saved in `simulation_output/bus6or7_4bph/boarding_comparison/`.

### 3. Cross-scenario comparison (after all three runs)

```bash
python python/compare_bph_scenarios.py
```

---

## Key simulation settings

| Setting | Value | Why |
|---------|-------|-----|
| Population | 5,000 agents | Represents bus 6 & 7 corridor residents |
| Sample size | 10% (`flowCapacityFactor=0.1`) | Keeps road network manageable |
| Modes | `pt` and `walk` only | Like-for-like with bus ticketing data |
| Iterations | 50 | Agents converge on best plan |
| Coordinate system | EPSG:27700 (British National Grid) | Matches OS data |

---

## Prerequisites

**Java** (simulation)
- Java 21+, Maven 3.8+
- Build: `mvn clean package`

**Python** (analysis)
```bash
pip install -r python/requirements.txt
```

**R** (population generation)
```r
install.packages(c("sf", "dplyr", "ggplot2", "lubridate",
                   "tmap", "tmaptools", "xts", "plotly"))
```
