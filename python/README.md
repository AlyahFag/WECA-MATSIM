# WECA MATSim Analysis Scripts

## Setup

1. **Install Python** (if not installed): https://www.python.org/downloads/
   - During install, check "Add Python to PATH"

2. **Install dependencies:**
   ```powershell
   cd "C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\WECA Model\linkFlow_lubridate\python"
   pip install -r requirements.txt
   ```

## Run All Scripts (with available data)

Double-click `run_all.bat` or run:
```powershell
.\run_all.ps1
```

This runs scripts 1–5 (ticketing, map, DP, k-anonymity, dashboard). Scripts 6–14 need events/.rds files from MATSim runs.

## Run Individual Scripts

| Script | Command |
|--------|---------|
| Ticketing analysis | `python ticketing_analysis.py "..\..\all_ops_ticketer_feb_wk1.csv" -o .` |
| Stops vs network map | `python map_stops_vs_network.py "..\..\all_ops_ticketer_feb_wk1.csv" "..\..\WofEnet\WofEnet.xml" -o map.html` |
| DP on population | `python apply_dp_population.py "..\..\bus6or7\bus6or7_5k.xml" -o .` |
| k-anonymity | `python apply_kanonymity_ticketing.py "..\..\all_ops_ticketer_feb_wk1.csv" -o .` |
| Dashboard | `python create_dashboard.py --ticketing "..\..\all_ops_ticketer_feb_wk1.csv" --network "..\..\WofEnet\WofEnet.xml" -o .` |

## Outputs

- `ticketing_stops_map.html` – Folium map of stops
- `ticketing_boardings_by_hour.png` – Bar chart
- `ticketing_by_passenger_type.png` – Passenger breakdown
- `ticketing_by_service.png` – Boardings per route
- `ticketing_heatmap_hour_dow.png` – Heatmap
- `stops_network_boundary.html` – Real stops vs model boundary
- `population_eps*.xml` – Noised population files
- `dp_displacement_map.html` – Original vs noised locations
- `privacy_utility_tradeoff.png` – k-anonymity trade-off
- `weca_dashboard.html` – Presentation dashboard
