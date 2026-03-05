# Run MATSim WECA with custom population, network, and config
# Copies required files to scenario folder and invokes MATSim

$ErrorActionPreference = "Stop"
$sourceRoot = "C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\WECA Model"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# Destination: matsim-maas scenarios/weca (or MATsim folder if matsim-maas is there)
$matsimPaths = @(
    "C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\matsim-maas-master",
    "C:\Users\ek23960\Downloads\MAtsim examples\matsim-maas-master\matsim-maas-master",
    "C:\Users\ek23960\Downloads\MAtsim examples\matsim-maas-master"
)

$matsimRoot = $null
foreach ($p in $matsimPaths) {
    if (Test-Path (Join-Path $p "pom.xml")) {
        $matsimRoot = $p
        break
    }
}

if (-not $matsimRoot) {
    Write-Host "ERROR: matsim-maas not found. Expected one of:"
    foreach ($p in $matsimPaths) { Write-Host "  - $p" }
    Write-Host "`nCopy matsim-maas into the MATsim folder or update paths in this script."
    exit 1
}

$destRoot = Join-Path $matsimRoot "scenarios\weca"
if (-not (Test-Path $destRoot)) {
    New-Item -ItemType Directory -Path $destRoot -Force | Out-Null
    Write-Host "Created: $destRoot"
}

# Copy WECA input files
$files = @(
    @{ From = "$sourceRoot\WofEnet\WofEnet.xml"; To = "$destRoot\WofEnet.xml" },
    @{ From = "$scriptDir\bus6or7_5k.xml"; To = "$destRoot\bus6or7_5k.xml" },
    @{ From = "$scriptDir\PTschedule4bph.xml"; To = "$destRoot\PTschedule4bph.xml" },
    @{ From = "$scriptDir\vehicles4bph.xml"; To = "$destRoot\vehicles4bph.xml" },
    @{ From = "$scriptDir\bus6or7_config.xml"; To = "$destRoot\bus6or7_config.xml" }
)

foreach ($f in $files) {
    if (Test-Path $f.From) {
        Copy-Item $f.From -Destination $f.To -Force
        Write-Host "Copied: $(Split-Path $f.From -Leaf)"
    } else {
        Write-Host "WARNING: Not found: $($f.From)"
    }
}

Write-Host "`nRunning MATSim..."
Set-Location $matsimRoot

# Run MATSim with bus6or7 config (bus-only)
# Use RunMatsim if available, else RunWecaDrtExample with bus config
$configPath = "scenarios\weca\bus6or7_config.xml"
if (Test-Path $configPath) {
    mvn exec:java -Dexec.mainClass="org.matsim.run.RunMatsim" -Dexec.args="$configPath"
} else {
    Write-Host "Config not found. Trying alternative..."
    mvn exec:java -Dexec.mainClass="org.matsim.run.RunMatsim" -Dexec.args="scenarios/weca/bus6or7_config.xml"
}

Write-Host "`nDone. Check output in simulation_output/bus6or7_4bph (or path in config)."
