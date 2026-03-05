# Fix WECA for MaaS/DRT – Network Connectivity

The error **"dvrp network is not fully connected"** happens because WofEnet has disconnected components. DRT needs a fully connected car network to build its travel time matrix.

## What to use from your WECA files

| File | Use |
|------|-----|
| `WofEnet/WofEnet.xml` | Input for the network cleaner |
| `bus6or7/bus6or7_5k.xml` | Population (unchanged) |
| `bus6or7/PTschedule4bph.xml` | Bus schedule (unchanged) |
| `bus6or7/vehicles4bph.xml` | Bus vehicles (unchanged) |
| `scenarios_weca/weca_bus_drt_config.xml` | Config (updated to use cleaned network) |

## Tiles / cellSize

**cellSize** controls zone size for DRT’s travel time matrix, not connectivity:

- Smaller cellSize (e.g. 2000) → more zones (“tiles”) → finer detail, more computation
- Larger cellSize (e.g. 10000) → fewer zones → coarser, faster

Changing cellSize does **not** fix disconnected networks. The fix is to clean the network.

## How to fix (3 steps)

### 1. Run the network cleaner

From the **matsim-maas** project folder (where `pom.xml` is):

```powershell
# Ensure WofEnet.xml is in scenarios/weca/ (copy from WECA Model if needed)
"C:\Users\ek23960\Downloads\apache-maven-3.9.12-bin\apache-maven-3.9.12\bin\mvn.cmd" exec:java -Dexec.mainClass="org.matsim.maas.utils.RunWecaNetworkCleaner"
```

This creates `scenarios/weca/WofEnet_cleaned.xml` (keeps only the largest connected component).

### 2. Regenerate DRT vehicles

```powershell
"C:\Users\ek23960\Downloads\apache-maven-3.9.12-bin\apache-maven-3.9.12\bin\mvn.cmd" exec:java -Dexec.mainClass="org.matsim.maas.utils.CreateWecaFleetVehicles"
```

### 3. Run the simulation

```powershell
"C:\Users\ek23960\Downloads\apache-maven-3.9.12-bin\apache-maven-3.9.12\bin\mvn.cmd" exec:java -Dexec.mainClass="org.matsim.maas.drt.RunWecaDrtExample"
```

## In Eclipse

1. Right‑click `RunWecaNetworkCleaner.java` → **Run As → Java Application**
2. Right‑click `CreateWecaFleetVehicles.java` → **Run As → Java Application**
3. Right‑click `RunWecaDrtExample.java` → **Run As → Java Application**

Set **Working directory** to `${project_loc}` in Run Configurations.

## If cleaning removes too much

The cleaner keeps only the **largest connected component**. If many links are removed:

- Check for small islands in WofEnet (e.g. separate towns)
- Consider restricting DRT to a smaller, connected area (e.g. Bristol only)
- Or use a different network source that is fully connected
