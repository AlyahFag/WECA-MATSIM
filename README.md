# WECA-MATSim

Agent-based transport simulation for the West of England (Bristol area), built on [MATSim](https://matsim.org/).  
The project models bus routes 6 & 7 and validates simulated passenger boardings against real First West of England ticketing data.

---

## What this project does

1. **Generates a synthetic population** — 5,000 agents living along the bus 6 & 7 corridor, each with a home location, a work destination in Bristol city centre, and a realistic morning commute time
2. **Runs the MATSim simulation** — agents travel through the West of England road and PT network over 50 iterations, learning the best mode and route
3. **Compares results against real data** — simulated bus boardings at each stop and time of day are compared against Route 7 ticketing records (Feb 2018)
4. **Tests frequency scenarios** — runs at 2, 4, and 6 buses per hour to see how patronage changes with frequency

---

## Folder guide

```
WECA-MATSIM/
│
├── scenarios/weca/              ← SIMULATION INPUTS — everything MATSim needs to run
│   ├── WofEnet.xml              ← Road and PT network for West of England (21 MB)
│   │
│   ├── pop_5000_bus6and7.xml    ← POPULATION used by the simulation (5,000 agents)
│   │                               Each agent has: home location, work destination
│   │                               in city centre, morning departure time ~07:45,
│   │                               return time ~17:00, mode = bus both ways
│   │
│   ├── population_newONS.xml    ← Alternative larger population (ONS-based, all modes)
│   │
│   ├── bus6or7_config.xml       ← MAIN CONFIG — 4 buses/hr (run this in Eclipse)
│   ├── bus6or7_config_2bph.xml  ← Config variant — 2 buses/hr
│   ├── bus6or7_config_6bph.xml  ← Config variant — 6 buses/hr
│   │
│   ├── PTschedule4bph.xml       ← Bus 6 & 7 timetable at 4 buses/hr
│   ├── PTschedule6bph.xml       ← Bus 6 & 7 timetable at 6 buses/hr
│   ├── vehicles4bph.xml         ← Bus vehicle definitions (4bph)
│   ├── vehicles6bph.xml         ← Bus vehicle definitions (6bph)
│   │
│   └── pt/                      ← Additional timetable variants
│       ├── PTschedule2bph.xml   ← 2 buses/hr timetable
│       └── vehicles2bph.xml
│
├── matsim_wofe/                 ← POPULATION BUILDER — R scripts + population files
│   ├── r/                       ← R scripts that generate the population
│   │   ├── pop_plans.R          ← Main population generator (samples from census OAs,
│   │   │                           creates agent plans with home/work/other activities)
│   │   ├── write_pop_xml.R      ← Exports population from R (.rds) to MATSim XML
│   │   └── pop_expander.R       ← Scales population size
│   │
│   └── pop_data_frame/          ← Population files (source data)
│       ├── pop_5000_bus6and7.rds    ← Population as R dataframe (R format)
│       ├── pop_5000_bus6and7.xml    ← Same population as MATSim XML (copy of scenarios/weca/ version)
│       └── population_newONS.xml    ← Full ONS population
│
├── python/                      ← ANALYSIS SCRIPTS — run after the simulation
│   │
│   ├── fix_population.py        ← One-off script: gave agents realistic departure times
│   │                               and city-centre destinations (run once to fix the XML)
│   │
│   ├── compare_boardings.py     ← MAIN COMPARISON: reads simulation events, counts
│   │                               bus boardings at each stop, compares to real ticketing
│   │                               Output: boarding_comparison/ folder inside simulation_output/
│   │
│   ├── plot_boarding_comparison.py  ← Plots from boarding_comparison/ CSVs:
│   │                                   - bar chart: boardings per stop (sim vs real)
│   │                                   - line chart: boardings per 15-min slot
│   │                                   - scatter plot: sim vs real per stop
│   │                                   - cumulative boardings through the day
│   │
│   ├── compare_bph_scenarios.py ← Compares patronage across 2 / 4 / 6 bph scenarios
│   │                               (run after all three simulations are done)
│   │
│   ├── parse_matsim_events.py   ← Converts events XML to parquet/CSV for faster analysis
│   ├── plot_simulation_outputs.py   ← Score, mode share, leg distance graphs
│   ├── plot_link_flow.py        ← Traffic flow on individual links
│   ├── plot_events_heatmaps.py  ← Agent activity heatmaps by time and mode
│   ├── extract_trip_stats.py    ← Trips by mode, travel times, bus boardings by hour
│   ├── plot_pt_graphs.py        ← Boardings per bus journey, patronage by route
│   │
│   ├── ticketing_analysis.py    ← Analyses the real ticketing CSV: maps, charts, heatmaps
│   ├── compare_temporal_patterns.py  ← Overlays normalised sim vs real time curves
│   ├── map_stops_vs_network.py  ← Shows which real bus stops are inside the model boundary
│   │
│   ├── apply_dp_population.py   ← Adds differential privacy noise to population coordinates
│   ├── apply_kanonymity_ticketing.py  ← k-anonymity grid snapping on ticketing data
│   ├── create_dashboard.py      ← HTML dashboard: real bus data vs MATSim outputs
│   └── run_analysis.py          ← Runs the full analysis pipeline from one command
│
├── src/
│   ├── main/java/org/matsim/    ← JAVA SIMULATION CODE
│   │   ├── project/RunMatsim.java           ← Entry point (run this in Eclipse)
│   │   └── gui/MATSimGUI.java               ← GUI launcher
│   └── main/R/                  ← R ANALYSIS (post-simulation, link flows etc.)
│       ├── linkFlow_lubridate.R ← Traffic flow violin plots
│       ├── agentPlansHeatmap.R  ← Agent activity heatmaps
│       └── pt/                  ← PT-specific R analysis
│           ├── boardingCount.R  ← Bus boardings per stop (original R version)
│           └── bphComparison.R  ← Compare frequencies (R version)
│
├── notebooks/                   ← JUPYTER NOTEBOOKS — exploratory data analysis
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
├── CSV files/                   ← REAL BUS DATA (not on GitHub — too large / sensitive)
│   └── Ticket_7_260218_15min_counts.csv  ← Route 7 ticketing, 15-min bins per stop
│
├── simulation_output/           ← SIMULATION RESULTS (not on GitHub — regenerable)
│   ├── bus6or7_4bph/            ← Output from 4 buses/hr run
│   ├── bus6or7_2bph/            ← Output from 2 buses/hr run
│   └── bus6or7_6bph/            ← Output from 6 buses/hr run
│
└── pom.xml                      ← Maven build file (MATSim 2025.0, Java 21)
```

---

## How the population was built

```
1. matsim_wofe/r/pop_plans.R
      Samples 5,000 people from census Output Areas served by bus 6 & 7
      Assigns each a home location (EPSG:27700 coordinates)
      Creates a daily plan: home → work → home

2. matsim_wofe/r/write_pop_xml.R
      Exports the R dataframe to MATSim XML format
      → matsim_wofe/pop_data_frame/pop_5000_bus6and7.xml

3. python/fix_population.py
      Sets realistic departure times (morning peak ~07:45)
      Moves work destinations to city-centre bus stops (8–12 km from home)
      Sets both legs to mode = "pt"
      → scenarios/weca/pop_5000_bus6and7.xml  (the file MATSim actually reads)
```

---

## How to run

### 1. Run the simulation (Eclipse)

Open Eclipse → Run `RunMatsim.java` with config argument:

| Scenario | Config file |
|----------|------------|
| 4 buses/hr (main) | `scenarios/weca/bus6or7_config.xml` |
| 2 buses/hr | `scenarios/weca/bus6or7_config_2bph.xml` |
| 6 buses/hr | `scenarios/weca/bus6or7_config_6bph.xml` |

Output is written to `simulation_output/bus6or7_4bph/` (or 2bph / 6bph).

### 2. Compare against real ticketing data

```bash
cd C:\Users\ek23960\Documents\GitHub\WECA-MATSIM

# Generate comparison CSVs
python python/compare_boardings.py --run-dir simulation_output/bus6or7_4bph

# Generate comparison plots
python python/plot_boarding_comparison.py --scenario bus6or7_4bph
```

Plots are saved in `simulation_output/bus6or7_4bph/boarding_comparison/`.

### 3. Cross-scenario comparison (after running all three)

```bash
python python/compare_bph_scenarios.py
```

---

## Key simulation settings

| Setting | Value | Why |
|---------|-------|-----|
| Population | 5,000 agents | Bus 6 & 7 corridor residents |
| Sample size | 10% (`flowCapacityFactor=0.1`) | Keeps road network manageable |
| Modes | `pt` and `walk` only | Like-for-like comparison with bus ticketing data |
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
