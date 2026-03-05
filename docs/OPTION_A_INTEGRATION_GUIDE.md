# Option A: Add DRT to WECA Model — Step-by-Step Guide

This guide walks you through integrating **matsim-maas** (DRT) with your existing **WECA bus model** so you can simulate both bus and Demand Responsive Transport together.

---

## Prerequisites

- **Java** (JDK 11 or 17)
- **Maven** (to build matsim-maas)
- Your existing WECA Model project
- matsim-maas downloaded from: `C:\Users\ek23960\Downloads\MAtsim examples\matsim-maas-master`

---

## Step 1: Copy matsim-maas into your MATsim folder

1. Open File Explorer and go to:
   ```
   C:\Users\ek23960\Downloads\MAtsim examples\matsim-maas-master
   ```

2. Copy the inner **matsim-maas-master** folder (the one containing `pom.xml`, `src`, `scenarios`, etc.)

3. Paste it into:
   ```
   C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\
   ```

4. Your structure should look like:
   ```
   MATsim\
   ├── WECA Model\           (existing)
   └── matsim-maas-master\   (copied)
       ├── pom.xml
       ├── src\
       ├── scenarios\
       └── ...
   ```

---

## Step 2: Create the WECA scenario folder

1. Inside `matsim-maas-master`, go to the `scenarios` folder

2. Create a new folder called **weca**

3. Path should be:
   ```
   matsim-maas-master\scenarios\weca\
   ```

---

## Step 3: Create DRT vehicles for WofEnet

The DRT fleet needs to know which links vehicles can start on. A `CreateWecaFleetVehicles` class is already included in matsim-maas.

1. **Copy WofEnet** into the scenario folder first:
   - Copy `WECA Model\WofEnet\WofEnet.xml` 
   - Paste into `matsim-maas-master\scenarios\weca\WofEnet.xml`

2. **Build and run** CreateWecaFleetVehicles:
   ```bash
   cd matsim-maas-master
   mvn compile exec:java -Dexec.mainClass="org.matsim.maas.utils.CreateWecaFleetVehicles"
   ```

3. Check that `scenarios/weca/drtvehicles_weca.xml` was created.

4. To change the number of DRT vehicles, edit `CreateWecaFleetVehicles.java` (line 28: `numberOfVehicles = 100`).

---

## Step 4: Build matsim-maas

The config (`weca_bus_drt_config.xml`) and run class (`RunWecaDrtExample.java`) are already in the matsim-maas project.

1. Open a terminal/command prompt

2. Navigate to matsim-maas (use the path where you copied it):
   ```bash
   cd "C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\matsim-maas-master"
   ```

3. Build the project:
   ```bash
   mvn clean package -DskipTests
   ```

4. Wait for the build to finish. You should see `BUILD SUCCESS`.

---

## Step 5: Copy WECA input files into the scenario folder

The config expects files relative to `scenarios/weca/`. Create this structure:

1. **Network** (already done in Step 3):
   - `scenarios/weca/WofEnet.xml`

2. **Population**:
   - Copy `WECA Model\bus6or7\bus6or7_5k.xml` → `scenarios/weca/bus6or7_5k.xml`

3. **Transit (bus)**:
   - Copy `WECA Model\bus6or7\PTschedule4bph.xml` → `scenarios/weca/PTschedule4bph.xml`
   - Copy `WECA Model\bus6or7\vehicles4bph.xml` → `scenarios/weca/vehicles4bph.xml`

4. **DRT vehicles** (created in Step 3):
   - `scenarios/weca/drtvehicles_weca.xml`

---

## Step 6: Run the simulation

1. From the matsim-maas-master folder, run:
   ```bash
   mvn exec:java -Dexec.mainClass="org.matsim.maas.drt.RunWecaDrtExample"
   ```

2. Or run the JAR directly:
   ```bash
   java -cp target/matsim-maas-*.jar org.matsim.maas.drt.RunWecaDrtExample
   ```

3. The simulation will run. Output will be written to:
   ```
   matsim-maas-master\output\weca_bus_drt\
   ```

4. For a quick test, you can reduce iterations in the config:
   - In `weca_bus_drt_config.xml`, set `lastIteration` to `1` or `2`.

---

## Step 7: Analyse results with your existing R scripts

1. Events will be in:
   ```
   output\weca_bus_drt\ITERS\it.X\X.events.xml
   ```

2. Update your `linkFlow_lubridate` scripts to point to this events path.

3. You can also add DRT-specific analysis (e.g. boardings, wait times) using the DRT output files:
   - `drt_boardings_drt.csv`
   - `drt_alightments_drt.csv`
   - `drt_legs_drt.csv`
   - `waitStats_drt.csv`

---

## Troubleshooting

| Problem | Solution |
|--------|----------|
| `FileNotFoundException` for network/plans | Check that all files are in `scenarios/weca/` and paths in the config match |
| `No link found for DRT vehicle` | DRT vehicles must start on links with `car` mode. Re-run CreateFleetVehicles |
| MATsim version mismatch | matsim-maas uses MATsim 16.0. Your bus6or7 may use a different version. Align versions if you get class errors |
| Simulation runs but no one uses DRT | Add `ChangeSingleTripMode` to strategies with `drt` in available modes, or use `SubtourModeChoice` with `drt` in the modes list |
| Out of memory | Reduce `numberOfVehicles` in CreateFleetVehicles, or use a smaller population sample |

---

## Summary of files created/modified

| File | Action |
|------|--------|
| `scenarios/weca/` | New folder |
| `scenarios/weca/WofEnet.xml` | Copy from WECA Model |
| `scenarios/weca/bus6or7_5k.xml` | Copy from WECA Model |
| `scenarios/weca/PTschedule4bph.xml` | Copy from WECA Model |
| `scenarios/weca/vehicles4bph.xml` | Copy from WECA Model |
| `scenarios/weca/drtvehicles_weca.xml` | Generated by CreateWecaFleetVehicles |
| `scenarios/weca/weca_bus_drt_config.xml` | Pre-created in matsim-maas |
| `CreateWecaFleetVehicles.java` | Pre-created in matsim-maas |
| `RunWecaDrtExample.java` | Pre-created in matsim-maas |
