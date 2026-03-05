# WECA MATsim Run Guide

## Iterations

Config has `firstIteration=0` and `lastIteration=2`, so **3 iterations** run (0, 1, 2). Change these in the config if you want more/fewer.

---

## Understanding exceptions

| Exception | Reason | Fix |
|-----------|--------|-----|
| `acttype "X" is not known in utility parameters` | Population has activity type X (e.g. leisure, escort) but config's planCalcScore doesn't define it | Add activityParams for X in config |
| `dvrp network is not fully connected` | Car network has disconnected components | Run RunWecaNetworkCleaner |
| `vehicles4bph.xml: FileNotFoundException` | File not in scenarios/weca/ | Run copy_to_downloads.ps1 |
| `scorestats.csv: file is being used by another process` | Excel or another program has output folder open | Close it, or use overwriteExistingFiles in config |
| `output_*_drt.csv did not work` | Simulation crashed before DRT ran – no DRT trips to analyze | Fix the crash first; these are follow-on errors |

---

## Quick fixes applied

### 1. Output folder "file in use" error
**Error:** `scorestats.csv: The process cannot access the file because it is being used by another process`

**Cause:** Excel, a previous run, or another program has a file open in `output/weca_bus_drt/`.

**Fix:** Configs now use `overwriteExistingFiles` instead of `deleteDirectoryIfExists` – overwrites files in place instead of deleting the folder first.

**If it still fails:** Close Excel and any program that might have the output folder open. Or manually delete `output/weca_bus_drt` before running.

---

### 2. Bus only – missing vehicles4bph.xml
**Error:** `FileNotFoundException: vehicles4bph.xml`

**Fix:** Run the copy script from the WECA Model folder:
```powershell
.\copy_to_downloads.ps1
```
This copies all 4 WECA files (including vehicles4bph.xml) to matsim-maas scenarios/weca/.

---

### 3. CreateWecaFleetVehicles "red" in Eclipse
If Eclipse shows a red underline but the class runs successfully, try:
- **Project → Clean** (rebuild)
- **Right-click project → Maven → Update Project**
- Check that `scenarios/weca/WofEnet_cleaned.xml` exists (run RunWecaNetworkCleaner first)

---

## How to know if a run is successful

### NetworkCleaner
- **Success:** Console shows `Network cleaned successfully` and `Links: 133533 -> 133076 (removed 457)`.
- **Stuck:** It can take 30–60 seconds for a large network; wait for the "done" message.

### CreateWecaFleetVehicles
- **Success:** `Created 100 DRT vehicles: ...\drtvehicles_weca.xml`

### Bus-only or DRT simulation
- **Success:** Console shows iteration progress, e.g.:
  ```
  INFO  Iteration 0
  INFO  Iteration 1
  INFO  Iteration 2
  INFO  Simulation successfully completed
  ```
- **Output folder** `output/weca_bus_only` or `output/weca_bus_drt` will contain:
  - `0.events.xml.gz`, `1.events.xml.gz`, `2.events.xml.gz` – event files
  - `ITERS/it.0/`, `ITERS/it.1/`, `ITERS/it.2/` – iteration outputs
  - `scorestats.csv` – scoring stats
  - `output_config.xml` – config used

### General rule
- **No exception** and **"Simulation successfully completed"** (or similar) = run succeeded.
- **Exception in thread "main"** = run failed; read the error message.

---

## Run order for DRT (MaaS)

1. Copy WECA files: `.\copy_to_downloads.ps1`
2. Run **RunWecaNetworkCleaner** → creates WofEnet_cleaned.xml
3. Run **CreateWecaFleetVehicles** → creates drtvehicles_weca.xml
4. Run **RunWecaDrtExample** → runs bus + DRT simulation
