@echo off
setlocal EnableExtensions

title DaniClip Studio Setup

for %%I in ("%~dp0.") do set "INSTALL_ROOT=%%~fI"
set "INSTALL_SCRIPT=%INSTALL_ROOT%\scripts\setup\install.ps1"

echo.
echo  ==========================================
echo          DANICLIP STUDIO SETUP
echo  ==========================================
echo.
echo  Welcome to DaniClip Studio!
echo.
echo  Preparing installation...
echo.

if not exist "%INSTALL_SCRIPT%" (
    echo [ERROR] Installer files are missing.
    echo.
    echo Expected file:
    echo scripts\setup\install.ps1
    echo.
    echo Please make sure you have the complete
    echo DaniClip Studio installation package.
    echo.
    pause
    exit /b 1
)

where powershell.exe >nul 2>&1

if errorlevel 1 (
    echo [ERROR] Windows PowerShell was not found.
    pause
    exit /b 1
)

echo Starting DaniClip Studio installer...
echo.

powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%INSTALL_SCRIPT%" -InstallRoot "%INSTALL_ROOT%"

if errorlevel 1 (
    echo.
    echo [ERROR] Installation failed.
    echo Please share the error shown above.
    echo.
    pause
    exit /b 1
)

echo.
echo  ==========================================
echo       INSTALLATION FINISHED
echo  ==========================================
echo.
pause
exit /b 0