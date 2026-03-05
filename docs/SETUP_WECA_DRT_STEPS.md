# Setup WECA + DRT (Without Touching Original Cottbus)

Follow these steps. The original matsim-maas (Cottbus) stays unchanged.

---

## Step 1: Copy matsim-maas to a new folder (keeps original safe)

1. Open **File Explorer**
2. Go to: `C:\Users\ek23960\Downloads\MAtsim examples\matsim-maas-master`
3. Copy the **inner** folder `matsim-maas-master` (the one with pom.xml inside)
4. Paste it into: `C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\`
5. **Rename** the pasted folder to: `matsim-maas-weca`

Result: You now have a separate copy for WECA. The original in Downloads is untouched.

---

## Step 2: Copy WECA files into the weca scenario folder

Copy these files into `matsim-maas-weca\scenarios\weca\`:

| Copy FROM | Copy TO |
|-----------|---------|
| `WECA Model\WofEnet\WofEnet.xml` | `matsim-maas-weca\scenarios\weca\WofEnet.xml` |
| `WECA Model\bus6or7\bus6or7_5k.xml` | `matsim-maas-weca\scenarios\weca\bus6or7_5k.xml` |
| `WECA Model\bus6or7\PTschedule4bph.xml` | `matsim-maas-weca\scenarios\weca\PTschedule4bph.xml` |
| `WECA Model\bus6or7\vehicles4bph.xml` | `matsim-maas-weca\scenarios\weca\vehicles4bph.xml` |

**Using File Explorer:** Drag and drop each file, or Copy → Paste into the weca folder.

**Using PowerShell** (run from WECA Model folder):
```powershell
$weca = "C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\WECA Model"
$dest = "C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\matsim-maas-weca\scenarios\weca"

Copy-Item "$weca\WofEnet\WofEnet.xml" -Destination "$dest\WofEnet.xml"
Copy-Item "$weca\bus6or7\bus6or7_5k.xml" -Destination "$dest\bus6or7_5k.xml"
Copy-Item "$weca\bus6or7\PTschedule4bph.xml" -Destination "$dest\PTschedule4bph.xml"
Copy-Item "$weca\bus6or7\vehicles4bph.xml" -Destination "$dest\vehicles4bph.xml"
```

---

## Step 3: Generate DRT vehicles

1. Open **Command Prompt** or **PowerShell**
2. Run:

```powershell
cd "C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\matsim-maas-weca"

"C:\Users\ek23960\Downloads\apache-maven-3.9.12-bin\apache-maven-3.9.12\bin\mvn.cmd" compile exec:java -Dexec.mainClass="org.matsim.maas.utils.CreateWecaFleetVehicles"
```

3. Wait for it to finish. You should see: `Created 100 DRT vehicles: ...\scenarios\weca\drtvehicles_weca.xml`

---

## Step 4: Run the WECA simulation

```powershell
cd "C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\matsim-maas-weca"

"C:\Users\ek23960\Downloads\apache-maven-3.9.12-bin\apache-maven-3.9.12\bin\mvn.cmd" exec:java -Dexec.mainClass="org.matsim.maas.drt.RunWecaDrtExample"
```

Output goes to: `matsim-maas-weca\output\weca_bus_drt\`

---

## Using Eclipse instead

1. **File → Import → Maven → Existing Maven Projects**
2. Root: `C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\matsim-maas-weca`
3. Finish
4. Right-click `CreateWecaFleetVehicles.java` → **Run As → Java Application** (do Step 3 first)
5. Right-click `RunWecaDrtExample.java` → **Run As → Java Application**
6. In Run Configurations, set **Working directory** to `${project_loc}`

---

## Summary

| What | Where |
|------|-------|
| Original matsim-maas (Cottbus) | `Downloads\MAtsim examples\matsim-maas-master` — **unchanged** |
| Your WECA copy | `MATsim\matsim-maas-weca` — **all changes here** |
| WECA scenario files | `matsim-maas-weca\scenarios\weca\` |
| Simulation output | `matsim-maas-weca\output\weca_bus_drt\` |
