@echo off
setlocal EnableExtensions

title DaniClip Studio Launcher

set "ROOT=%~dp0.."
set "BACKEND=%ROOT%\backend"
set "PYTHON=%BACKEND%\.venv\Scripts\python.exe"
set "RUNTIME=%ROOT%\Runtime"
set "APP_URL=http://127.0.0.1:8000"

rem Prefer DaniClip's private runtimes; do not modify Windows system PATH.
set "PATH=%RUNTIME%\Python311;%RUNTIME%\node;%RUNTIME%\ffmpeg\bin;%PATH%"

echo.
echo ==========================================
echo          DANICLIP STUDIO
echo ==========================================
echo.

if not exist "%PYTHON%" (
    echo [ERROR] Backend Python environment missing.
    pause
    exit /b 1
)

if not exist "%ROOT%\frontend\dist\index.html" (
    echo [ERROR] Frontend production build missing.
    pause
    exit /b 1
)

netstat -ano | findstr /R /C:":8000 .*LISTENING" >nul

if not errorlevel 1 (
    echo Checking existing server...

    powershell.exe -NoProfile -Command "try { $r=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000' -TimeoutSec 5; if ($r.StatusCode -eq 200 -and $r.Content -match 'DaniClip Studio') { exit 0 } } catch {}; exit 1"

    if not errorlevel 1 (
        echo DaniClip Studio is already running!
        echo Opening browser...
        start "" "%APP_URL%"
        exit /b 0
    )

    echo.
    echo [ERROR] Port 8000 is being used by another application.
    echo No running process was stopped.
    echo.
    pause
    exit /b 1
)

echo Starting DaniClip Studio backend...
echo.

start "DaniClip Studio Backend" /D "%BACKEND%" "%PYTHON%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000

echo Waiting for DaniClip Studio...
echo.

powershell.exe -NoProfile -Command "$deadline=(Get-Date).AddSeconds(90); do { try { $r=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000' -TimeoutSec 3; if ($r.StatusCode -eq 200 -and $r.Content -match 'DaniClip Studio') { exit 0 } } catch {}; Start-Sleep -Seconds 1 } while ((Get-Date) -lt $deadline); exit 1"

if errorlevel 1 (
    echo.
    echo [ERROR] DaniClip Studio did not become ready.
    echo Check the backend window for errors.
    pause
    exit /b 1
)

echo.
echo DaniClip Studio is ready!
echo Opening your browser...
echo.

start "" "%APP_URL%"

echo Browser launched successfully.
echo Keep the backend window running.
echo.
exit /b 0
