# Setup WECA + DRT (matsim-maas in Downloads, no OneDrive)

Use matsim-maas in **Downloads** and add your WECA XML files to it.

---

## Step 1: Copy WECA XML files into matsim-maas

Copy these 4 files **from** your WECA Model **to** matsim-maas in Downloads:

| Copy FROM (OneDrive) | Copy TO (Downloads) |
|----------------------|----------------------|
| `WECA Model\WofEnet\WofEnet.xml` | `Downloads\MAtsim examples\matsim-maas-master\matsim-maas-master\scenarios\weca\WofEnet.xml` |
| `WECA Model\bus6or7\bus6or7_5k.xml` | `Downloads\MAtsim examples\matsim-maas-master\matsim-maas-master\scenarios\weca\bus6or7_5k.xml` |
| `WECA Model\bus6or7\PTschedule4bph.xml` | `Downloads\MAtsim examples\matsim-maas-master\matsim-maas-master\scenarios\weca\PTschedule4bph.xml` |
| `WECA Model\bus6or7\vehicles4bph.xml` | `Downloads\MAtsim examples\matsim-maas-master\matsim-maas-master\scenarios\weca\vehicles4bph.xml` |

**Full destination folder:**
```
C:\Users\ek23960\Downloads\MAtsim examples\matsim-maas-master\matsim-maas-master\scenarios\weca\
```

---

## Step 2: Run the copy script (PowerShell)

From **PowerShell**, run:

```powershell
& "C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\WECA Model\copy_to_downloads.ps1"
```

Or copy the 4 files manually using File Explorer.

---

## Step 3: Generate DRT vehicles

```powershell
cd "C:\Users\ek23960\Downloads\MAtsim examples\matsim-maas-master\matsim-maas-master"

"C:\Users\ek23960\Downloads\apache-maven-3.9.12-bin\apache-maven-3.9.12\bin\mvn.cmd" compile exec:java -Dexec.mainClass="org.matsim.maas.utils.CreateWecaFleetVehicles"
```

---

## Step 4: Run the simulation

```powershell
cd "C:\Users\ek23960\Downloads\MAtsim examples\matsim-maas-master\matsim-maas-master"

"C:\Users\ek23960\Downloads\apache-maven-3.9.12-bin\apache-maven-3.9.12\bin\mvn.cmd" exec:java -Dexec.mainClass="org.matsim.maas.drt.RunWecaDrtExample"
```

Output: `C:\Users\ek23960\Downloads\MAtsim examples\matsim-maas-master\matsim-maas-master\output\weca_bus_drt\`

---

## Summary

| Item | Location |
|------|----------|
| matsim-maas (run from here) | `C:\Users\ek23960\Downloads\MAtsim examples\matsim-maas-master\matsim-maas-master` |
| WECA XML files (copied into) | `...\scenarios\weca\` |
| Your WECA source files | OneDrive (read-only for this setup) |
| Simulation output | `...\output\weca_bus_drt\` |
