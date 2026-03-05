# Run all WECA analysis scripts
# Prerequisite: Install Python, then: pip install -r requirements.txt

$ErrorActionPreference = "Continue"
$base = "C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\WECA Model"
$pythonDir = "$base\linkFlow_lubridate\python"
$ticketing = "$base\all_ops_ticketer_feb_wk1.csv"
$network = "$base\WofEnet\WofEnet.xml"
$population = "$base\bus6or7\bus6or7_5k.xml"

Set-Location $pythonDir

Write-Host "=== 1. ticketing_analysis.py ===" -ForegroundColor Cyan
python ticketing_analysis.py $ticketing -o .

Write-Host "`n=== 2. map_stops_vs_network.py ===" -ForegroundColor Cyan
python map_stops_vs_network.py $ticketing $network -o stops_network_boundary.html

Write-Host "`n=== 3. apply_dp_population.py ===" -ForegroundColor Cyan
python apply_dp_population.py $population -o . -e 0.5 1.0 5.0

Write-Host "`n=== 4. apply_kanonymity_ticketing.py ===" -ForegroundColor Cyan
python apply_kanonymity_ticketing.py $ticketing -o .

Write-Host "`n=== 5. create_dashboard.py ===" -ForegroundColor Cyan
python create_dashboard.py --ticketing $ticketing --network $network --output-dir . -o weca_dashboard.html

Write-Host "`n=== 6. convert_rds_to_csv.py (skipped - no .rds files) ===" -ForegroundColor Yellow
Write-Host "    Run manually: python convert_rds_to_csv.py path/to/*.rds -o ."

Write-Host "`n=== 7. parse_matsim_events.py (skipped - no events file) ===" -ForegroundColor Yellow
Write-Host "    Run manually: python parse_matsim_events.py path/to/events.xml.gz -o events.parquet"

Write-Host "`n=== 8. extract_trip_stats.py (skipped - needs events) ===" -ForegroundColor Yellow
Write-Host "    Run manually: python extract_trip_stats.py events.parquet -o ."

Write-Host "`n=== 9. plot_activity_timeline.py (skipped - needs events) ===" -ForegroundColor Yellow
Write-Host "    Run manually: python plot_activity_timeline.py events.parquet -o ."

Write-Host "`n=== 10. plot_agent_map.py (skipped - needs events) ===" -ForegroundColor Yellow
Write-Host "    Run manually: python plot_agent_map.py events.parquet $network -o agent_map.html"

Write-Host "`n=== 11. compare_bus_frequency.py (skipped - needs events) ===" -ForegroundColor Yellow
Write-Host "    Run manually: python compare_bus_frequency.py events1.parquet events2.parquet -o comparison.png"

Write-Host "`n=== 12. plot_events_heatmaps.py (skipped - needs eventsDF.rdata) ===" -ForegroundColor Yellow
Write-Host "    Run manually: python plot_events_heatmaps.py -i path/to/eventsDF.rdata -o ."

Write-Host "`n=== 13. compare_temporal_patterns.py (skipped - needs events) ===" -ForegroundColor Yellow
Write-Host "    Run manually: python compare_temporal_patterns.py $ticketing events.parquet -o temporal.png"

Write-Host "`n=== 14. compare_simulated_patronage.py (skipped - needs .rds files) ===" -ForegroundColor Yellow
Write-Host "    Run manually: python compare_simulated_patronage.py boardingCount2bph.rds boardingCount4bph.rds -o ."

Write-Host "`nDone. Outputs are in: $pythonDir" -ForegroundColor Green
