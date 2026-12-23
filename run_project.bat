@echo off
setlocal EnableExtensions EnableDelayedExpansion
title ReviewIQ - Start and Validate
set "ROOT=%~dp0"
pushd "%ROOT%"

echo ==========================================================
echo   ReviewIQ - Starting the full local project
echo ==========================================================
echo.

echo [1/9] Checking required commands and Python environment...
where docker >nul 2>&1 || goto :missing_docker
where conda >nul 2>&1 || goto :missing_conda
where npm >nul 2>&1 || goto :missing_npm
call conda run -n ai_feedback python -c "import uvicorn, celery, fastapi" >nul 2>&1
if errorlevel 1 goto :missing_python

echo [2/9] Checking frontend dependencies...
set "FRONTEND_DEPS_READY=0"
set "FRONTEND_ALREADY_RUNNING=0"
call :frontend_ready
if not errorlevel 1 (
  set "FRONTEND_ALREADY_RUNNING=1"
  set "FRONTEND_DEPS_READY=1"
)
if exist "%ROOT%frontend\node_modules\vite\bin\vite.js" if exist "%ROOT%frontend\node_modules\.bin\vite.cmd" set "FRONTEND_DEPS_READY=1"
if "!FRONTEND_DEPS_READY!"=="1" (
  if "!FRONTEND_ALREADY_RUNNING!"=="1" (echo Frontend is already responding; leaving its running packages untouched.) else echo Frontend packages are already installed.
) else (
  echo Installing frontend packages from package-lock.json...
  pushd "%ROOT%frontend"
  if exist "node_modules" (
    call npm install --no-audit --no-fund
  ) else (
    call npm ci --no-audit --no-fund
  )
  set "NPM_EXIT=!errorlevel!"
  popd
  if not "!NPM_EXIT!"=="0" goto :npm_failed
)

echo [3/9] Starting Docker Desktop if needed...
docker info >nul 2>&1
if errorlevel 1 (
  if not exist "C:\Program Files\Docker\Docker\Docker Desktop.exe" goto :docker_missing
  start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
  call :wait_docker
  if errorlevel 1 goto :docker_timeout
)

echo [4/9] Validating Docker Compose configuration...
docker compose config --quiet
if errorlevel 1 goto :compose_invalid

echo [5/9] Starting PostgreSQL and Redis and waiting for healthy status...
docker compose up -d postgres redis --wait
if errorlevel 1 goto :db_failed

echo [6/9] Ensuring the demo customer exists...
call conda run -n ai_feedback python backend\seed_demo.py
if errorlevel 1 goto :seed_failed

echo [7/9] Starting backend API if it is not already responding...
call :api_ready
if errorlevel 1 (
  powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }" >nul 2>&1
  if not errorlevel 1 goto :api_port_busy
  start "ReviewIQ Backend" /D "%ROOT%backend" cmd /k "call conda run -n ai_feedback python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
  call :wait_api
  if errorlevel 1 goto :api_failed
)

echo [8/9] Starting the Celery AI worker if it is not already running...
call :worker_ready
if errorlevel 1 (
  start "ReviewIQ AI Worker" /D "%ROOT%" cmd /k "call conda run -n ai_feedback python -m celery -A workers.celery_app:celery_app worker --loglevel=info --pool=solo"
  timeout /t 6 /nobreak >nul
  call :worker_ready
  if errorlevel 1 goto :worker_failed
)

echo [9/9] Starting the frontend if it is not already responding...
call :frontend_ready
if errorlevel 1 (
  powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }" >nul 2>&1
  if not errorlevel 1 goto :frontend_port_busy
  start "ReviewIQ Frontend" /D "%ROOT%frontend" cmd /k "npm run dev -- --host localhost --port 5173 --strictPort"
  call :wait_frontend
  if errorlevel 1 goto :frontend_failed
)

echo.
echo ==========================================================
echo   All checks passed. Project is ready.
echo   App:       http://localhost:5173
echo   API docs:  http://localhost:8000/docs
echo ==========================================================
if not defined REVIEWIQ_NO_BROWSER start "" "http://localhost:5173"
popd
pause
exit /b 0

:wait_docker
set /a TRY=0
:wait_docker_loop
docker info >nul 2>&1
if not errorlevel 1 exit /b 0
set /a TRY+=1
if !TRY! GEQ 30 exit /b 1
echo   Waiting for Docker Desktop... (!TRY!/30)
timeout /t 4 /nobreak >nul
goto :wait_docker_loop

:api_ready
powershell -NoProfile -Command "try { $r=Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 'http://127.0.0.1:8000/docs'; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
exit /b %errorlevel%

:wait_api
set /a TRY=0
:wait_api_loop
call :api_ready
if not errorlevel 1 exit /b 0
set /a TRY+=1
if !TRY! GEQ 30 exit /b 1
echo   Waiting for backend API... (!TRY!/30)
timeout /t 2 /nobreak >nul
goto :wait_api_loop

:worker_ready
powershell -NoProfile -Command "$p=Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*celery*workers.celery_app*' }; if ($p) { exit 0 } else { exit 1 }" >nul 2>&1
exit /b %errorlevel%

:frontend_ready
powershell -NoProfile -Command "try { $r=Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 'http://localhost:5173/'; if ($r.StatusCode -eq 200 -and $r.Content -match '/@vite/client' -and $r.Content -match 'src/main.jsx') { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
exit /b %errorlevel%

:wait_frontend
set /a TRY=0
:wait_frontend_loop
call :frontend_ready
if not errorlevel 1 exit /b 0
set /a TRY+=1
if !TRY! GEQ 30 exit /b 1
echo   Waiting for frontend... (!TRY!/30)
timeout /t 2 /nobreak >nul
goto :wait_frontend_loop

:missing_docker
echo [ERROR] Docker is not installed or is not on PATH.
goto :fail
:missing_conda
echo [ERROR] Conda is not on PATH. Install or initialize Anaconda/Miniconda first.
goto :fail
:missing_npm
echo [ERROR] Node.js/npm is not on PATH.
goto :fail
:missing_python
echo [ERROR] Conda environment ai_feedback is missing required backend packages.
echo Run: conda run -n ai_feedback python -m pip install -r backend\requirements.txt
goto :fail
:docker_missing
echo [ERROR] Docker Desktop was not found in Program Files.
goto :fail
:docker_timeout
echo [ERROR] Docker Desktop did not become ready within two minutes.
goto :fail
:compose_invalid
echo [ERROR] docker-compose.yml did not validate. Check the message above.
goto :fail
:db_failed
echo [ERROR] PostgreSQL or Redis failed to start. Check Docker Desktop.
goto :fail
:seed_failed
echo [ERROR] Demo account/product setup failed. Check the Python output above.
goto :fail
:api_port_busy
echo [ERROR] Port 8000 is occupied, but the backend API did not respond.
echo Close the process using port 8000, then click this file again.
goto :fail
:api_failed
echo [ERROR] Backend API did not respond at http://localhost:8000/docs.
goto :fail
:worker_failed
echo [ERROR] AI worker did not start. Check its terminal window.
goto :fail
:frontend_port_busy
echo [ERROR] Port 5173 is occupied, but the frontend did not respond.
echo Close the process using port 5173, then click this file again.
goto :fail
:frontend_failed
echo [ERROR] Frontend did not respond at http://localhost:5173.
goto :fail
:npm_failed
echo [ERROR] npm could not install or repair frontend packages.
echo Close any other Vite terminal using this project, then run this file again.
echo Existing node_modules folders use npm install so npm ci cannot delete files in use.
goto :fail
:fail
echo.
echo Startup stopped. Fix the item above and run this file again.
popd
pause
exit /b 1
