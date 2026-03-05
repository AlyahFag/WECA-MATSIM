# WECA MATSim Setup Steps

**Base path:** `C:\Users\ek23960\Downloads\Codes\WECA Model`

You have Java, Eclipse, and Python. Follow these steps.

---

## 1. Files Created / Updated

### New 6 bph schedule and config
- **`bus6or7/PTschedule6bph.xml`** – 6 buses per hour (every 10 min)
- **`bus6or7/vehicles6bph.xml`** – vehicles for 6 bph
- **`bus6or7/bus6or7_config_6bph.xml`** – config for 6 bph run

### Existing 4 bph
- **`bus6or7/PTschedule4bph.xml`** – 4 buses per hour
- **`bus6or7/vehicles4bph.xml`**
- **`bus6or7/bus6or7_config.xml`** – config for 4 bph run

---

## 2. Python & Jupyter

### Install (if not done)
```powershell
cd "C:\Users\ek23960\Downloads\Codes\WECA Model\linkFlow_lubridate\python"
py -m pip install -r requirements.txt
py -m pip install jupyter
```

### Run Jupyter
```powershell
cd "C:\Users\ek23960\Downloads\Codes\WECA Model\linkFlow_lubridate\python"
py -m jupyter notebook
```

---

## 3. MATSim in Eclipse

### 3.1 Get MATSim
- Download: https://github.com/matsim-org/matsim (Code → Download ZIP)
- Extract to e.g. `C:\MATsim\matsim`

### 3.2 Build (first time)
```powershell
cd C:\MATsim\matsim
mvn clean install -DskipTests
```

### 3.3 Import in Eclipse
1. **File → Import → Maven → Existing Maven Projects**
2. Root directory: `C:\MATsim\matsim`
3. Finish

### 3.4 Copy WECA scenario
Create `C:\MATsim\matsim\scenarios\weca\` and copy:
- `WofEnet.xml` from `WECA Model\WofEnet\`
- `bus6or7_5k.xml`, `bus6or7_config.xml`, `PTschedule4bph.xml`, `vehicles4bph.xml` from `WECA Model\bus6or7\`
- For 6 bph: also copy `PTschedule6bph.xml`, `vehicles6bph.xml`, `bus6or7_config_6bph.xml`

### 3.5 Run MATSim
1. Right‑click **`org.matsim.run.RunMatsim`** → **Run As → Java Application**
2. **Run Configurations** → **Arguments** → Program arguments:
   - 4 bph: `scenarios/weca/bus6or7_config.xml`
   - 6 bph: `scenarios/weca/bus6or7_config_6bph.xml`
3. **Working directory:** `${project_loc}` (MATSim project root)

---

## 4. Python analysis (after MATSim run)

```powershell
cd "C:\Users\ek23960\Downloads\Codes\WECA Model\linkFlow_lubridate\python"
```

### Ticketing (no MATSim output needed)
```powershell
py ticketing_analysis.py "..\..\all_ops_ticketer_feb_wk1.csv" -o .
```

### Parse events (after MATSim)
```powershell
py parse_matsim_events.py "path\to\10.events.xml.gz" -o events.parquet
```

### Temporal comparison
```powershell
py compare_temporal_patterns.py "..\..\all_ops_ticketer_feb_wk1.csv" events.parquet -o temporal.png
```

### Dashboard
```powershell
py create_dashboard.py --ticketing "..\..\all_ops_ticketer_feb_wk1.csv" --network "..\..\WofEnet\WofEnet.xml" -o weca_dashboard.html
```

---

## 5. Config summary

| Config | Schedule | Vehicles | Output folder |
|--------|----------|----------|---------------|
| 4 bph | PTschedule4bph.xml | vehicles4bph.xml | simulation_output/bus6or7_4bph |
| 6 bph | PTschedule6bph.xml | vehicles6bph.xml | simulation_output/bus6or7_6bph |

---

## 6. Ticketing data location

`all_ops_ticketer_feb_wk1.csv` should be in `C:\Users\ek23960\Downloads\Codes\WECA Model\`.  
If it is elsewhere, copy it there or adjust paths in the commands above.
