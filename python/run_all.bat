@echo off
REM Run all WECA analysis scripts
REM First: pip install -r requirements.txt

cd /d "%~dp0"

set BASE=C:\Users\ek23960\OneDrive - University of Bristol\MaaS Research\Work\MATsim\WECA Model
set TICKETING=%BASE%\all_ops_ticketer_feb_wk1.csv
set NETWORK=%BASE%\WofEnet\WofEnet.xml
set POPULATION=%BASE%\bus6or7\bus6or7_5k.xml

echo === 1. ticketing_analysis.py ===
python ticketing_analysis.py "%TICKETING%" -o .

echo === 2. map_stops_vs_network.py ===
python map_stops_vs_network.py "%TICKETING%" "%NETWORK%" -o stops_network_boundary.html

echo === 3. apply_dp_population.py ===
python apply_dp_population.py "%POPULATION%" -o . -e 0.5 1.0 5.0

echo === 4. apply_kanonymity_ticketing.py ===
python apply_kanonymity_ticketing.py "%TICKETING%" -o .

echo === 5. create_dashboard.py ===
python create_dashboard.py --ticketing "%TICKETING%" --network "%NETWORK%" --output-dir . -o weca_dashboard.html

echo.
echo Done. Outputs in: %CD%
pause
