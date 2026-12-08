@echo off
setlocal
cd /d "%~dp0"
title SmartKV Project Live Demonstration

set "JAVA_HOME=C:\Program Files\ANSYS Inc\ANSYS Student\v252\AnsysEM\tp\jdk\17"
set "PATH=%JAVA_HOME%\bin;%PATH%"
set "PYTHONPATH=%~dp0SmartKV\client-py;%~dp0SmartKV\optimizer-py;%~dp0SmartKV\extension"

if not "%~1"=="" (
    set "choice=%~1"
    goto handle_choice
)

:menu
cls
echo ===========================================================================
echo       SMARTKV: FUTURE SCOPE IMPLEMENTATION ^& COMPARISON SUITE
echo                 MINOR PROJECT DEMONSTRATION LAUNCHER
echo ===========================================================================
echo.
echo Please select a demonstration to run:
echo.
echo   [1] RUN FUTURE SCOPE SIMULATION ^& COMPARISON (TEACHER'S REQUIREMENT)
echo       (Simulates Base SmartKV vs Our Extension across all 4 Future Scopes)
echo.
echo   [2] Run Live SmartKV Cluster ^& Storage Demo
echo       (Starts Vert.x cluster, tests GET/SET, Active KV Counter, JSON, Locking)
echo.
echo   [3] Run Base Placement Optimizer Simulation
echo       (Tests Chameleon Edge-Cloud topology, latency ^& cost reduction models)
echo.
echo   [4] Run ALL Demonstrations sequentially
echo.
echo   [5] Exit
echo.
echo ===========================================================================
set /p choice="Enter your choice (1-5): "

:handle_choice
if "%choice%"=="1" goto run_future_scope
if "%choice%"=="2" goto run_cluster
if "%choice%"=="3" goto run_sim
if "%choice%"=="4" goto run_all
if "%choice%"=="5" goto end
goto menu

:run_future_scope
echo.
echo ===========================================================================
echo   RUNNING FUTURE SCOPE SIMULATION ^& QUANTITATIVE COMPARISON
echo ===========================================================================
python simulate_future_scope_comparison.py
echo.
if "%~1"=="" pause
if "%~1"=="" goto menu
goto end

:run_cluster
echo.
echo [+] Starting SmartKV Clustered Node in background...
taskkill /F /IM java.exe /T >nul 2>&1
cd SmartKV
set "VERTX_CONFIG_PATH=conf\config.json"
start /B "" "%JAVA_HOME%\bin\java.exe" -Dvertx.jgroups.config=conf/jgroups-local.xml --add-opens java.base/java.util=ALL-UNNAMED --add-opens java.base/java.lang=ALL-UNNAMED -Djdk.attach.allowAttachSelf -jar node\build\libs\node-1.0-SNAPSHOT-all.jar > "%TEMP%\smartkv_node.log" 2>&1
timeout /t 12 /nobreak >nul
echo [+] Cluster online! Executing test suite...
echo.
python demo_smartkv.py
taskkill /F /IM java.exe /T >nul 2>&1
cd ..
echo.
if "%~1"=="" pause
if "%~1"=="" goto menu
goto end

:run_sim
echo.
cd SmartKV
python demo_optimizer_sim.py
cd ..
echo.
if "%~1"=="" pause
if "%~1"=="" goto menu
goto end

:run_all
echo.
echo ===========================================================================
echo   PART 1: RUNNING FUTURE SCOPE SIMULATION ^& COMPARISON
echo ===========================================================================
python simulate_future_scope_comparison.py
echo.
echo ===========================================================================
echo   PART 2: RUNNING LIVE CLUSTER ^& ACTIVE KEY-VALUE DEMONSTRATION
echo ===========================================================================
taskkill /F /IM java.exe /T >nul 2>&1
cd SmartKV
set "VERTX_CONFIG_PATH=conf\config.json"
start /B "" "%JAVA_HOME%\bin\java.exe" -Dvertx.jgroups.config=conf/jgroups-local.xml --add-opens java.base/java.util=ALL-UNNAMED --add-opens java.base/java.lang=ALL-UNNAMED -Djdk.attach.allowAttachSelf -jar node\build\libs\node-1.0-SNAPSHOT-all.jar > "%TEMP%\smartkv_node.log" 2>&1
timeout /t 12 /nobreak >nul
python demo_smartkv.py
taskkill /F /IM java.exe /T >nul 2>&1
echo.
echo ===========================================================================
echo   PART 3: RUNNING BASE OPTIMIZER SIMULATION
echo ===========================================================================
python demo_optimizer_sim.py
cd ..
echo.
if "%~1"=="" pause
if "%~1"=="" goto menu
goto end

:end
exit /b
