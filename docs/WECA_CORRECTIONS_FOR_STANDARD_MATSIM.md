# WECA Files: Corrections for Standard MATSim (Maven, no matsim-maas)

This guide lists what to correct in the WECA config and XML files so they run with **standard MATSim** (from matsim-org/matsim) in Eclipse with Maven—without matsim-maas.

---

## 1. Config file: `bus6or7_config.xml`

### 1.1 Remove or comment out `parkingCost` module (lines 697–704)

**Why:** The `parkingCost` module is from the **parking contrib** (or matsim-maas). Standard MATSim does not include it. Your network `WofEnet.xml` also has no link attributes `dailyPCost`, `oneHourPCost`, etc., so this will fail.

**Action:** Comment out or delete the entire block:

```xml
<!--
    <module name="parkingCost" >
        <param name="dailyParkingCostLinkAttributeName" value="dailyPCost" />
        <param name="extraHourParkingCostLinkAttributeName" value="extraHourPCost" />
        <param name="firstHourParkingCostLinkAttributeName" value="oneHourPCost" />
        <param name="homeActivityPrefixToBeExcludedFromParkingCost" value="home" />
        <param name="maxDailyParkingCostLinkAttributeName" value="maxDailyPCost" />
        <param name="mode" value="car" />
    </module>
-->
```

---

### 1.2 Change `handlingOfPlansWithoutRoutingMode` (plans module)

**Why:** `bus6or7_5k.xml` has plans with legs that have only `mode` (e.g. `<leg mode="pt" />`) and no routes. With `reject`, MATSim will reject these plans.

**Action:** Change:

```xml
<param name="handlingOfPlansWithoutRoutingMode" value="reject"/>
```

to:

```xml
<param name="handlingOfPlansWithoutRoutingMode" value="useMainModeIdentifier"/>
```

This makes MATSim use the leg’s mode as the routing mode and route them during preparation.

---

### 1.3 Simplify `swissRailRaptor` intermodal (optional but recommended)

**Why:** The config has `intermodalAccessEgress` for bike and car. The transit schedule and stops may not have `bikeAccess`, `isParkRide`, etc. If you get errors about missing stop attributes, simplify or remove them.

**Action:** Comment out the bike and car intermodal blocks (lines 598–621). Keep only walk:

```xml
<!--
        <parameterset type="intermodalAccessEgress">
            <param name="mode" value="bike" />
            ...
        </parameterset>
        <parameterset type="intermodalAccessEgress">
            <param name="mode" value="car" />
            ...
        </parameterset>
-->
```

If PT routing still works after this, you can leave it as is. If you see errors, add them back and fix the stop attributes.

---

### 1.4 Paths (relative vs absolute)

**Why:** All paths in the config are relative to the config file location (`WofEnet.xml`, `bus6or7_5k.xml`, etc.).

**Action:** Run MATSim with the working directory set to the folder containing the config. In Eclipse, set the working directory for the run configuration to the folder containing `bus6or7_config.xml` (e.g. `scenarios/weca/`).

---

### 1.5 Config version (optional)

**Current:** `insistingOnDeprecatedConfigVersion" value="true"` – keeps old config behaviour.

**Action:** Leave as is for now. If you later move to a newer config format, you can set it to `false` and update any deprecated parameters.

---

### 1.6 `controler` vs `controller`

**Note:** MATSim still uses the module name `controler` (typo) for compatibility. Do not change it to `controller`.

---

## 2. Population file: `bus6or7_5k.xml`

### 2.1 Format

- Uses `plans_v4.dtd` – still valid.
- Uses `x` and `y` for activity locations – fine.
- Legs have `mode` but no routes – fine if you set `handlingOfPlansWithoutRoutingMode="useMainModeIdentifier"` as above.

### 2.2 Activity types

The config’s `planCalcScore` defines: `home`, `work`, `education`, `shop`, `leisure`, `escort`, `business`, `freight_unloading`, `outside`, plus interaction types.

The population uses: `home`, `work`, `leisure`, `education`, `business`, etc. All are covered. No changes needed.

---

## 3. Transit schedule: `PTschedule4bph.xml`

### 3.1 Format

- Uses `transitSchedule_v2.dtd` – valid.
- Stops use `linkRefId` – these link IDs exist in `WofEnet.xml` (e.g. `L0BB72`, `L0EP9Q`).
- Routes use `routeProfile` and `route` – standard MATSim format.

No changes needed.

---

## 4. Vehicles: `vehicles4bph.xml`

### 4.1 Format

- Uses `vehicleDefinitions_v2.0.xsd` – valid.
- Vehicle IDs must match the departures in the transit schedule.

No changes needed.

---

## 5. Network: `WofEnet.xml`

### 5.1 Format

- Standard MATSim network format.
- Link IDs match the transit schedule’s `linkRefId`.
- EPSG:27700 (British National Grid) – matches config `global.coordinateSystem`.

No changes needed.

---

## 6. Eclipse + Maven setup (standard MATSim)

### 6.1 Clone MATSim

```bash
git clone https://github.com/matsim-org/matsim.git
```

### 6.2 Import into Eclipse

1. **File → Import → Maven → Existing Maven Projects**
2. Select the MATSim root folder.
3. Finish and wait for Maven to build.

### 6.3 Create scenario folder

1. Create `scenarios/weca/` in the MATSim project.
2. Copy:
   - `WofEnet.xml`
   - `bus6or7_5k.xml`
   - `PTschedule4bph.xml`
   - `vehicles4bph.xml`
   - `bus6or7_config.xml` (with the corrections above)

### 6.4 Run configuration

1. Right‑click `org.matsim.run.RunMatsim` → **Run As → Java Application**.
2. In **Run Configurations**:
   - **Arguments → Program arguments:** `scenarios/weca/bus6or7_config.xml`
   - **Working directory:** `\${project_loc}` (or the MATSim project root).

### 6.5 Alternative: minimal Maven project

If you prefer a small project that only runs WECA:

1. Create a new Maven project.
2. Add dependency:

```xml
<dependency>
    <groupId>org.matsim</groupId>
    <artifactId>matsim</artifactId>
    <version>15.0</version>
</dependency>
```

3. Create a main class that calls `RunMatsim.main(new String[]{"scenarios/weca/bus6or7_config.xml"})`.
4. Put the scenario files under `scenarios/weca/` in the project.

---

## 7. Summary of required edits

| File              | Change                                                                 |
|-------------------|------------------------------------------------------------------------|
| `bus6or7_config.xml` | 1. Comment out `parkingCost` module                                   |
|                   | 2. Set `handlingOfPlansWithoutRoutingMode` to `useMainModeIdentifier`  |
|                   | 3. (Optional) Simplify `swissRailRaptor` intermodal if you get errors |
| `bus6or7_5k.xml`  | None                                                                   |
| `PTschedule4bph.xml` | None                                                                |
| `vehicles4bph.xml`  | None                                                                |
| `WofEnet.xml`     | None                                                                   |

---

## 8. If you still get errors

- **Unknown config module:** A module is from a contrib or matsim-maas. Comment it out.
- **Link not found:** A transit stop’s `linkRefId` is missing in the network. Check the schedule and network.
- **Activity type not in scoring:** Add an `activityParams` block for that type in `planCalcScore`.
- **PT routing fails:** Simplify or remove the bike/car intermodal access in `swissRailRaptor`.
