# WECA-MATSIM

West of England Combined Authority (WECA) MATSim Transport Simulation and Analysis Pipeline.

Agent-based transport simulation for the West of England region using [MATSim](https://matsim.org/), with Python and R post-processing analysis, real bus ticketing validation, and privacy-enhancing techniques.

---

## Project Structure

```
WECA-MATSIM/
│
├── pom.xml                                ← Maven build (MATSim 2025.0, Java 21)
├── all_ops_ticketer_feb_wk1.csv           ← Real bus ticketing data (Feb week 1)
│
├── src/
│   ├── main/java/org/matsim/             ← MATSim Java simulation
│   │   ├── project/RunMatsim.java         ← Main entry point
│   │   ├── project/RunMatsimApplication.java
│   │   └── gui/MATSimGUI.java             ← GUI launcher
│   ├── main/R/                            ← R analysis scripts (22 scripts)
│   │   ├── linkFlow.R                     ← Link flow time-series (xts)
│   │   ├── linkFlow_lubridate.R           ← Link flow violin plots + traffic maps
│   │   ├── linkFlow2.R                    ← Updated link flow (excludes buses)
│   │   ├── agentPlansHeatmap.R            ← Agent activity heatmaps
│   │   ├── accessibilityAnalysis.R        ← Accessibility scoring
│   │   ├── popPlots.R / popGGmap.R        ← Population visualisation
│   │   ├── getEventsDF.R                  ← Events XML to dataframe
│   │   └── pt/                            ← Public transport analysis
│   │       ├── boardingCount.R            ← Bus boardings per stop
│   │       ├── bphComparison.R            ← Compare frequencies (2/4/6 bph)
│   │       ├── bubbleMap.R                ← Boarding bubble maps
│   │       └── modeShift.R               ← Mode shift analysis
│   ├── main/python/                       ← Placeholder (scripts in python/)
│   └── test/java/                         ← JUnit tests
│
├── python/                                ← Python analysis pipeline (21 scripts)
│   ├── run_analysis.py                    ← Master pipeline runner
│   ├── config_analysis.yaml               ← Pipeline configuration
│   ├── requirements.txt                   ← Python dependencies
│   ├── run_all.bat / run_all.ps1          ← Windows runners
│   │
│   ├── parse_matsim_events.py             ← Events XML/gz to parquet/CSV
│   ├── plot_link_flow.py                  ← Link flow violin (like R version)
│   ├── plot_simulation_outputs.py         ← Score, mode share, leg histogram graphs
│   ├── plot_events_heatmaps.py            ← Agent activity + mode heatmaps
│   ├── plot_activity_timeline.py          ← Individual agent timelines
│   ├── extract_trip_stats.py              ← Trips by mode, travel time, bus boardings
│   ├── plot_pt_graphs.py                  ← PT-specific analysis
│   │
│   ├── ticketing_analysis.py              ← Real ticketing: maps, charts, heatmaps
│   ├── compare_bus_frequency.py           ← Compare patronage across frequencies
│   ├── compare_simulated_patronage.py     ← Real vs simulated (reads R .rds)
│   ├── compare_temporal_patterns.py       ← Normalised temporal shape validation
│   ├── map_stops_vs_network.py            ← Real stops inside/outside model boundary
│   │
│   ├── apply_dp_population.py             ← Laplace differential privacy on coords
│   ├── apply_kanonymity_ticketing.py      ← k-anonymity grid snapping
│   ├── create_dashboard.py                ← HTML dashboard (real vs simulated)
│   └── create_matsim_interactive_html.py  ← Interactive visualisation
│
├── notebooks/                             ← Jupyter analysis notebooks
│   ├── 01_Demand_Operations.ipynb         ← Demand and operations analysis
│   ├── 02_Financial_Analysis.ipynb        ← Financial analysis
│   ├── 03_Geospatial_Analysis.ipynb       ← Geospatial analysis
│   ├── 04_Passenger_Demographics.ipynb    ← Passenger demographics
│   ├── 05_Network_OD_Analysis.ipynb       ← Network origin-destination analysis
│   ├── 06_Data_Privacy_Audit.ipynb        ← Data privacy audit
│   ├── Bus_Data_First_Look 1 (1).ipynb    ← Initial bus data exploration
│   └── 01 - Pseudonymization.ipynb        ← Event data pseudonymization
│
├── scenarios/                             ← MATSim input scenarios
│   ├── weca/                              ← West of England (main scenario)
│   │   ├── WofEnet.xml                    ← Road/transport network (21 MB)
│   │   ├── bus6or7_5k.xml                 ← Population: 5,000 agents
│   │   ├── bus6or7_config.xml             ← Config: 4 buses/hr
│   │   ├── bus6or7_config_6bph.xml        ← Config: 6 buses/hr variant
│   │   ├── PTschedule4bph.xml             ← PT schedule: 4 buses/hr
│   │   ├── PTschedule6bph.xml             ← PT schedule: 6 buses/hr
│   │   ├── vehicles4bph.xml               ← Vehicle definitions (4bph)
│   │   ├── vehicles6bph.xml               ← Vehicle definitions (6bph)
│   │   ├── run_matsim_weca.ps1            ← PowerShell run script
│   │   └── pt/                            ← Additional PT schedule variants
│   │       ├── PTschedule1bph.xml         ← 1 bus/hr
│   │       ├── PTschedule2bph.xml         ← 2 buses/hr
│   │       └── ...                        ← Other frequency variants
│   ├── weca-drt/                          ← Demand-responsive transport scenario
│   │   └── weca_bus_drt_config.xml
│   ├── wecan-scenarios/                   ← Alternative WECAN scenario files
│   └── equil/                             ← Simple test scenario
│
└── docs/                                  ← Setup guides and documentation
    ├── WECA_RUN_GUIDE.md
    ├── SETUP_STEPS.md
    ├── SETUP_WECA_DRT_STEPS.md
    ├── WECA_CORRECTIONS_FOR_STANDARD_MATSIM.md
    └── ...
```

---

## How the Simulation Works

MATSim uses a **co-evolutionary algorithm** where agents learn over iterations:

```
1. Load config, network, population, PT schedule
2. For each iteration (0 to N):
   a. Replanning: agents change mode/route/time (probabilistic)
   b. Mobsim: simulate all agents moving through the network
   c. Scoring: calculate utility for each agent's executed plan
   d. Output: write statistics, graphs, events
3. Agents converge toward user equilibrium
```

### Replanning Strategies (from config)

| Strategy | Weight | Probability | Action |
|----------|--------|-------------|--------|
| SubtourModeChoice | 0.5 | ~45% | Switch transport mode (car to bus, etc.) |
| SelectExpBeta | 0.5 | ~45% | Pick best known plan |
| ReRoute | 0.1 | ~9% | Find a new route |
| TimeAllocationMutator | 0.01 | ~1% | Shift departure time |

### Available Modes
`car`, `pt` (public transit), `walk`, `bike`

---

## Python Script Outputs

Each Python script produces outputs in its **working directory** (or specified with `-o`):

| Script | Output Files |
|--------|-------------|
| `parse_matsim_events.py` | `events.parquet` or `events.csv` |
| `plot_link_flow.py` | `linkViolin.png` |
| `plot_simulation_outputs.py` | `scorestats.png`, `modestats.png`, `legHistogram.png` |
| `plot_events_heatmaps.py` | `agentActivityHeatmap.png`, `agentModeHeatmap.png` |
| `extract_trip_stats.py` | `trips_by_mode.png/.csv`, `avg_travel_time_by_mode.png/.csv`, `bus_boardings_by_hour.png`, `bus_boardings_per_stop_per_hour.csv` |
| `ticketing_analysis.py` | `ticketing_stops_map.html`, `ticketing_boardings_by_hour.png`, `ticketing_by_passenger_type.png`, `ticketing_by_service.png`, `ticketing_heatmap_hour_dow.png` |
| `compare_bus_frequency.py` | `bus_frequency_comparison.png` |
| `compare_temporal_patterns.py` | `temporal_comparison.png` |
| `map_stops_vs_network.py` | `stops_network_boundary.html` |
| `apply_dp_population.py` | `population_eps{0.5,1.0,5.0}.xml`, `dp_displacement_map.html` |
| `apply_kanonymity_ticketing.py` | `kanonymity_summary.csv`, `privacy_utility_tradeoff.png` |
| `create_dashboard.py` | `weca_dashboard.html` |

### Running the Full Pipeline

```bash
# Step 1: Parse MATSim events
python python/parse_matsim_events.py path/to/output_events.xml.gz -o python/events.parquet

# Step 2: Run all analysis
python python/run_analysis.py

# Or run individual scripts:
python python/plot_simulation_outputs.py path/to/simulation_output/bus6or7_4bph
python python/extract_trip_stats.py -i python/events.parquet -o python/
```

---

## R Script Outputs

| Script | Output Files |
|--------|-------------|
| `linkFlow_lubridate.R` | `linkViolin.png`, `myMap.html` (traffic flow map) |
| `linkFlow2.R` | `_violinPlot.png`, hourly faceted traffic maps |
| `agentPlansHeatmap.R` | `agentActivityHeatmap.png` |
| `pt/boardingCount.R` | `boardingCount{N}bph.rds` per frequency |
| `pt/bphComparison.R` | `passengersBPH.html` (grouped bar chart by route and frequency) |
| `pt/bubbleMap.R` | Boarding bubble maps |
| `pt/modeShift.R` | Mode shift analysis |

---

## Prerequisites

### Java (MATSim simulation)
- Java 21+
- Maven 3.8+

### Python (analysis)
```bash
pip install -r python/requirements.txt
```

### R (analysis)
```r
install.packages(c("lubridate", "sf", "tmap", "tmaptools", "xts",
                    "ggplot2", "viridis", "plotly", "hrbrthemes",
                    "RColorBrewer", "janitor"))
```

---

## Running the Simulation

```bash
# Build
mvn clean package

# Run (default: WECA 4bph scenario)
java -cp target/*.jar org.matsim.project.RunMatsim

# Run with different config
java -cp target/*.jar org.matsim.project.RunMatsim scenarios/weca/bus6or7_config_6bph.xml
```

Or use the PowerShell script:
```powershell
.\scenarios\weca\run_matsim_weca.ps1
```
