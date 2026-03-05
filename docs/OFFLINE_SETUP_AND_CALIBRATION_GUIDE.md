# WECA MATSim: Offline Setup & Calibration Guide

Complete steps to set up everything **offline** (no internet) and how to adjust transit frequencies and other parameters when demand is off.

---

# PART A: Adjusting Transit Frequencies & Other Parameters

## 1. Transit frequency (buses per hour)

**Where:** `PTschedule4bph.xml` – each route has a `<departures>` block.

**Current:** 4 departures per hour (every 15 min): 05:30, 05:45, 06:00, 06:15, …

**To increase frequency (e.g. 6 bph = every 10 min):**

1. Add more `<departure>` lines in each route’s `<departures>` block.
2. Add matching vehicles in `vehicles4bph.xml` (or use `vehicles6bph.xml` if you have it).
3. Each departure needs a unique `vehicleRefId` that exists in the vehicles file.

**Example – change 4bph to 6bph for one route:**

```xml
<!-- Before (4 per hour): -->
<departure id="7HWII" departureTime="05:30:00" vehicleRefId="bus7dwCLJ9"/>
<departure id="7LlBu" departureTime="05:45:00" vehicleRefId="bus7DEkD1G"/>
<departure id="79Yls" departureTime="06:00:00" vehicleRefId="bus7KAV5J2"/>
<departure id="7psrX" departureTime="06:15:00" vehicleRefId="bus7YafAQC"/>

<!-- After (6 per hour, every 10 min): add 05:40, 05:50, 06:10, 06:20, etc. -->
<departure id="7HWII" departureTime="05:30:00" vehicleRefId="bus7dwCLJ9"/>
<departure id="7NEW1" departureTime="05:40:00" vehicleRefId="bus7extra1"/>
<departure id="7LlBu" departureTime="05:45:00" vehicleRefId="bus7DEkD1G"/>
<departure id="7NEW2" departureTime="05:50:00" vehicleRefId="bus7extra2"/>
...
```

You must add `<vehicle id="bus7extra1" type="defaultTransitVehicleType"/>` etc. in the vehicles file.

**Shortcut:** You already have `PTschedule6bph.xml` and `vehicles6bph.xml` in `bus6or7/pt/`. Copy those and point the config to them:

```xml
<param name="transitScheduleFile" value="PTschedule6bph.xml"/>
<param name="vehiclesFile" value="vehicles6bph.xml"/>
```

---

## 2. Mode choice (car vs PT vs bike)

**Where:** `bus6or7_config.xml` → `planCalcScore` → `modeParams` and `strategy` → `SubtourModeChoice`.

**If too many people use car:**

- Increase PT utility: `planCalcScore` → `modeParams` for `pt` → raise `constant` or reduce `marginalUtilityOfTraveling_util_hr` (less negative).
- Increase car disutility: for `car` → make `marginalUtilityOfTraveling_util_hr` more negative.
- Adjust `SubtourModeChoice` weight (higher = more mode switching).

**If too few people use PT:**

- Do the opposite: make PT more attractive, car less attractive.

---

## 3. Population size (scaling)

**Where:** `bus6or7_5k.xml` – 5,000 agents.

**If modelled boardings are far below real:**

- Use a larger population (e.g. 10k, 50k) if you have one.
- Or apply a scale factor when comparing (e.g. real = 1000, model = 100 → scale model by 10).

---

## 4. Scoring (activity durations, travel time)

**Where:** `bus6or7_config.xml` → `planCalcScore` → `activityParams`, `scoringParameters`.

- `typicalDuration` for work, home, etc. – affects how long people stay.
- `marginalUtilityOfTraveling_util_hr` – affects sensitivity to travel time.
- `lateArrival`, `earlyDeparture` – affect punctuality.

---

# PART B: Offline Setup (Do This While You Have Internet)

## Step 1: Download software (one-time, with internet)

| Software | Where to get | Version |
|----------|--------------|---------|
| **Java JDK** | https://adoptium.net/ or Oracle | 11 or 17 |
| **Maven** | https://maven.apache.org/download.cgi | 3.8+ |
| **Eclipse** | https://www.eclipse.org/downloads/ | Latest |
| **Python** | https://www.python.org/downloads/ | 3.9+ |
| **Jupyter** | `pip install jupyter` | — |

---

## Step 2: Download MATSim (with internet)

**Option A – Git (if you have it):**
```bash
git clone https://github.com/matsim-org/matsim.git
```

**Option B – ZIP (no git):**
1. Go to https://github.com/matsim-org/matsim
2. Click **Code** → **Download ZIP**
3. Extract to e.g. `C:\MATsim\matsim`

---

## Step 3: Build MATSim (with internet first time)

```powershell
cd C:\MATsim\matsim
mvn clean install -DskipTests
```

This downloads dependencies. After this, Maven can work offline if the local repo is populated.

---

## Step 4: Download Python packages (with internet)

```powershell
cd "C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\WECA Model\linkFlow_lubridate\python"
pip install -r requirements.txt
pip install jupyter
```

Or download wheels for offline install:
```powershell
pip download -r requirements.txt -d C:\offline_packages
pip download jupyter -d C:\offline_packages
```

**Offline install later:**
```powershell
pip install --no-index --find-links=C:\offline_packages -r requirements.txt
pip install --no-index --find-links=C:\offline_packages jupyter
```

---

## Step 5: Prepare WECA scenario folder

1. Create folder: `C:\MATsim\matsim\scenarios\weca\`
2. Copy these files into it:
   - `WofEnet\WofEnet.xml` → `weca\WofEnet.xml`
   - `bus6or7\bus6or7_5k.xml` → `weca\bus6or7_5k.xml`
   - `bus6or7\PTschedule4bph.xml` → `weca\PTschedule4bph.xml`
   - `bus6or7\vehicles4bph.xml` → `weca\vehicles4bph.xml`
   - `bus6or7\bus6or7_config.xml` → `weca\bus6or7_config.xml` (use the corrected version)

3. In `bus6or7_config.xml`, ensure paths are correct (they are relative, so they should work if the config is in `weca\`).

---

## Step 6: Copy analysis scripts and data

Copy the whole WECA Model folder (or at least):
- `linkFlow_lubridate\python\` – all Python scripts
- `all_ops_ticketer_feb_wk1.csv`
- `WofEnet\WofEnet.xml`

---

# PART C: Running Offline (No Internet)

## 1. Run MATSim in Eclipse

1. **Import MATSim:** File → Import → Maven → Existing Maven Projects → select `C:\MATsim\matsim`
2. Wait for Maven to finish (should use cached dependencies if offline).
3. **Run:** Right-click `org.matsim.run.RunMatsim` → Run As → Java Application
4. **Arguments:** In Run Configurations, set Program arguments: `scenarios/weca/bus6or7_config.xml`
5. **Working directory:** `${project_loc}` (MATSim project root)

---

## 2. Run Python analysis (Jupyter or script)

**From command line:**
```powershell
cd "C:\...\linkFlow_lubridate\python"

# Ticketing analysis (no MATSim output needed)
python ticketing_analysis.py "..\..\all_ops_ticketer_feb_wk1.csv" -o .

# After MATSim run – parse events
python parse_matsim_events.py "path\to\10.events.xml.gz" -o events.parquet

# Temporal comparison
python compare_temporal_patterns.py "..\..\all_ops_ticketer_feb_wk1.csv" events.parquet -o temporal.png

# Dashboard
python create_dashboard.py --ticketing "..\..\all_ops_ticketer_feb_wk1.csv" --network "..\..\WofEnet\WofEnet.xml" -o weca_dashboard.html
```

**In Jupyter:**
```powershell
cd "C:\...\linkFlow_lubridate\python"
jupyter notebook
```

Then in a notebook:
```python
import pandas as pd

# Load ticketing
ticketing = pd.read_csv("../all_ops_ticketer_feb_wk1.csv")

# Load MATSim events (after parsing)
events = pd.read_parquet("events.parquet")

# Compare boardings by hour
# ... (see earlier message for full example)
```

---

# PART D: Offline Checklist (Before Losing Internet)

- [ ] Java 11+ installed
- [ ] Maven installed
- [ ] Eclipse installed
- [ ] MATSim cloned/downloaded and built (`mvn clean install`)
- [ ] Python 3.9+ installed
- [ ] `pip install -r requirements.txt` and `pip install jupyter` done
- [ ] WECA scenario folder created with all XML files
- [ ] `bus6or7_config.xml` has parkingCost commented out and handlingOfPlansWithoutRoutingMode fixed
- [ ] `all_ops_ticketer_feb_wk1.csv` and analysis scripts copied
- [ ] (Optional) `pip download` packages to a folder for offline reinstall

---

# PART E: Quick Reference – File Locations

| Purpose | File |
|---------|------|
| Transit frequency | `PTschedule4bph.xml` – add/remove departures |
| Vehicles for new departures | `vehicles4bph.xml` |
| Mode choice / scoring | `bus6or7_config.xml` → planCalcScore, strategy |
| Population | `bus6or7_5k.xml` |
| Network | `WofEnet.xml` |
