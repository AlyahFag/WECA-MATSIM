@echo off
REM ====================================================================
REM  Run MATSim simulation, then archive the output to Code Runs\<date>
REM  so each run is preserved separately and doesn't pollute the git repo
REM ====================================================================

REM --- Configurable paths ---------------------------------------------
set REPO=C:\Users\ek23960\Documents\GitHub\WECA-MATSIM
set ARCHIVE_ROOT=C:\Users\ek23960\Documents\Code Runs
set CONFIG=scenarios\weca\bus6or7_config.xml
set RUN_OUTPUT=scenarios\weca\simulation_output\bus6or7_4bph

REM --- Build a date-stamped folder name --------------------------------
REM  Example: "28 April 2026"
for /f "tokens=2 delims==" %%a in ('"wmic os get LocalDateTime /value 2>NUL"') do set LDT=%%a
set YYYY=%LDT:~0,4%
set MM=%LDT:~4,2%
set DD=%LDT:~6,2%
set HH=%LDT:~8,2%
set MIN=%LDT:~10,2%
set RUN_NAME=%YYYY%-%MM%-%DD%_%HH%%MIN%_bus6or7

set ARCHIVE_DIR=%ARCHIVE_ROOT%\%RUN_NAME%

REM --- Run MATSim ------------------------------------------------------
cd /d "%REPO%"
echo.
echo === Running MATSim with %CONFIG% ===
call mvn -q exec:java -Dexec.mainClass="org.matsim.project.RunMatsim" -Dexec.args="%CONFIG%"
if errorlevel 1 (
    echo.
    echo MATSim run failed. Stopping before archive.
    exit /b 1
)

REM --- Archive ---------------------------------------------------------
echo.
echo === Archiving output to %ARCHIVE_DIR% ===
mkdir "%ARCHIVE_DIR%"
xcopy "%RUN_OUTPUT%" "%ARCHIVE_DIR%" /E /I /Q /Y

REM --- Optionally run the comparison script ---------------------------
echo.
echo === Running compare_boardings.py ===
python python\compare_boardings.py
if errorlevel 0 (
    REM Copy the comparison results into the archive too
    xcopy "%RUN_OUTPUT%\boarding_comparison" "%ARCHIVE_DIR%\boarding_comparison" /E /I /Q /Y
)

echo.
echo === Done. Run archived at: %ARCHIVE_DIR% ===
