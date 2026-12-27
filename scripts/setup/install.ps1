param(
    [Parameter(Mandatory = $true)]
    [string]$InstallRoot
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$InstallRoot = [System.IO.Path]::GetFullPath($InstallRoot)
$Backend = Join-Path $InstallRoot "backend"
$Frontend = Join-Path $InstallRoot "frontend"
$Data = Join-Path $InstallRoot "DaniClip-Data"
$ModelsDirectory = Join-Path $Data "models"
$LogDirectory = Join-Path $Data "logs"
$LogFile = Join-Path $LogDirectory "setup.log"

$ModelName = "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
$Model = Join-Path $ModelsDirectory $ModelName
$ModelUrl = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/$ModelName.tar.bz2"

function Write-Step {
    param([string]$Message)

    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan

    Add-Content -Path $LogFile -Value "[$(Get-Date -Format s)] $Message"
}

function Stop-Setup {
    param([string]$Message)

    Write-Host ""
    Write-Host "[ERROR] $Message" -ForegroundColor Red

    try {
        Add-Content -Path $LogFile -Value "ERROR: $Message"
    }
    catch {}

    Write-Host ""
    Write-Host "Log file: $LogFile"
    exit 1
}

function Test-Command {
    param([string]$Name)

    return [bool](Get-Command $Name -ErrorAction SilentlyContinue)
}

function Refresh-Path {
    # Merge the latest system/user PATH values with the current process PATH.
    # This preserves paths already available to this installer process.
    $pathSources = @(
        [Environment]::GetEnvironmentVariable("Path", "Machine")
        [Environment]::GetEnvironmentVariable("Path", "User")
        $env:Path
    )

    $pathEntries = foreach ($source in $pathSources) {
        if (-not [string]::IsNullOrWhiteSpace($source)) {
            $source -split ';' |
                ForEach-Object { $_.Trim() } |
                Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
        }
    }

    $env:Path = ($pathEntries | Select-Object -Unique) -join ';'
}

function Get-Python311 {
    if (Test-Command "py") {
        try {
            $result = & py -3.11 --version 2>$null

            if ($LASTEXITCODE -eq 0 -and $result -match "Python 3\.11") {
                return "py -3.11"
            }
        }
        catch {}
    }

    if (Test-Command "python") {
        try {
            $path = (Get-Command python).Source
            $result = & $path --version 2>$null

            if ($LASTEXITCODE -eq 0 -and $result -match "Python 3\.11") {
                return $path
            }
        }
        catch {}
    }

    return $null
}

function Install-WingetPackage {
    param(
        [string]$PackageId,
        [string]$DisplayName
    )

    if (-not (Test-Command "winget")) {
        Stop-Setup "winget is unavailable. Install Microsoft App Installer, then run setup.bat again."
    }

    Write-Step "Installing missing component: $DisplayName"

    & winget install --id $PackageId --exact --silent `
        --accept-package-agreements `
        --accept-source-agreements `
        --disable-interactivity

    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Could not install $DisplayName."
    }

    Refresh-Path
}

function Test-ModelFiles {
    param([string]$Directory)

    $minimumSizes = @{
        "encoder.int8.onnx" = 500MB
        "decoder.int8.onnx" = 1MB
        "joiner.int8.onnx"  = 500KB
        "tokens.txt"        = 1KB
    }

    foreach ($file in $minimumSizes.Keys) {
        $path = Join-Path $Directory $file

        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
            return $false
        }

        $info = Get-Item -LiteralPath $path

        if ($info.Length -lt $minimumSizes[$file]) {
            return $false
        }
    }

    return $true
}

try {
    New-Item -ItemType Directory -Force -Path $LogDirectory | Out-Null
    Set-Location $InstallRoot

    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Magenta
    Write-Host "       DANICLIP STUDIO INSTALLER" -ForegroundColor Magenta
    Write-Host "==========================================" -ForegroundColor Magenta

    Write-Step "Checking Windows compatibility"

    $os = Get-CimInstance Win32_OperatingSystem

    if ($os.Caption -notmatch "Windows 10|Windows 11") {
        Stop-Setup "Windows 10 or Windows 11 is required."
    }

    if (-not [Environment]::Is64BitOperatingSystem) {
        Stop-Setup "64-bit Windows is required."
    }

    Write-Host "Windows: $($os.Caption)"
    Write-Host "Architecture: 64-bit"

    Write-Step "Checking internet connection"

    try {
        Invoke-WebRequest -Uri "https://github.com" `
            -Method Head -UseBasicParsing -TimeoutSec 30 | Out-Null
    }
    catch {
        Stop-Setup "Internet connection is required."
    }

    Write-Step "Checking available disk space"

    $drive = [System.IO.Path]::GetPathRoot($InstallRoot)
    $driveInfo = New-Object System.IO.DriveInfo($drive)
    $freeGB = [math]::Round($driveInfo.AvailableFreeSpace / 1GB, 2)

    Write-Host "Install drive: $drive"
    Write-Host "Available space: $freeGB GB"

    if ($driveInfo.AvailableFreeSpace -lt 5GB) {
        Stop-Setup "At least 5 GB free disk space is required on the drive containing DaniClip Studio."
    }

    foreach ($path in @($Backend, $Frontend)) {
        if (-not (Test-Path -LiteralPath $path -PathType Container)) {
            Stop-Setup "Required application folder is missing: $path"
        }
    }

    Write-Step "Checking Python 3.11"

    $python = Get-Python311

    if (-not $python) {
        Install-WingetPackage `
            -PackageId "Python.Python.3.11" `
            -DisplayName "Python 3.11"

        $python = Get-Python311
    }

    if (-not $python) {
        Stop-Setup "Python 3.11 was not detected."
    }

    Write-Host "Python detected: $python"

    Write-Step "Checking FFmpeg and FFprobe"

    if (-not (Test-Command "ffmpeg") -or
        -not (Test-Command "ffprobe")) {

        Install-WingetPackage `
            -PackageId "Gyan.FFmpeg.Shared" `
            -DisplayName "FFmpeg and FFprobe"
    }

    if (-not (Test-Command "ffmpeg") -or
        -not (Test-Command "ffprobe")) {
        Stop-Setup "FFmpeg or FFprobe is unavailable after installation."
    }

    $ffmpegVersion = & ffmpeg -version 2>&1

    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "FFmpeg version check failed."
    }

    Write-Host ($ffmpegVersion | Select-Object -First 1)

    $ffprobeVersion = & ffprobe -version 2>&1

    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "FFprobe version check failed."
    }

    Write-Host ($ffprobeVersion | Select-Object -First 1)

    Write-Step "Checking Node.js and npm"

    if (-not (Test-Command "node") -or
        -not (Test-Command "npm")) {

        Install-WingetPackage `
            -PackageId "OpenJS.NodeJS.LTS" `
            -DisplayName "Node.js LTS"
    }

    if (-not (Test-Command "node") -or
        -not (Test-Command "npm")) {
        Stop-Setup "Node.js or npm is unavailable."
    }

    Write-Host "Node: $(& node --version)"
    Write-Host "npm: $(& npm --version)"

    Write-Step "Preparing application data folders"

    foreach ($folder in @(
        $Data,
        $ModelsDirectory,
        (Join-Path $Data "projects"),
        (Join-Path $Data "backups"),
        (Join-Path $Data "exports"),
        $LogDirectory
    )) {
        New-Item -ItemType Directory -Force -Path $folder |
            Out-Null
    }

    Write-Step "Preparing backend Python environment"

    $VenvPython = Join-Path $Backend ".venv\Scripts\python.exe"
    $Requirements = Join-Path $Backend "requirements.txt"

    if (-not (Test-Path -LiteralPath $Requirements -PathType Leaf)) {
        Stop-Setup "backend\requirements.txt is missing."
    }

    if (-not (Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
        if ($python -eq "py -3.11") {
            & py -3.11 -m venv (Join-Path $Backend ".venv")
        }
        else {
            & $python -m venv (Join-Path $Backend ".venv")
        }

        if ($LASTEXITCODE -ne 0) {
            Stop-Setup "Could not create backend Python environment."
        }
    }

    $venvVersion = & $VenvPython --version 2>&1

    if ($LASTEXITCODE -ne 0 -or $venvVersion -notmatch "Python 3\.11") {
        Stop-Setup "Existing backend .venv is not using Python 3.11. It has been preserved. Please back it up and rename backend\.venv before retrying."
    }

    Write-Host "Backend environment: $venvVersion"

    Write-Step "Installing backend dependencies"

    & $VenvPython -m pip install --upgrade pip

    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Could not upgrade pip."
    }

    & $VenvPython -m pip install -r $Requirements

    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Backend dependency installation failed."
    }

    & $VenvPython -m pip check

    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Backend dependency validation failed."
    }

    Write-Step "Preparing frontend production build"

    Push-Location $Frontend

    if (-not (Test-Path -LiteralPath "package.json" -PathType Leaf)) {
        Pop-Location
        Stop-Setup "frontend\package.json is missing."
    }

    if (-not (Test-Path -LiteralPath "package-lock.json" -PathType Leaf)) {
        Pop-Location
        Stop-Setup "frontend\package-lock.json is missing. Cannot perform a reproducible npm ci installation."
    }

    & npm ci --no-audit --no-fund

    if ($LASTEXITCODE -ne 0) {
        Pop-Location
        Stop-Setup "Frontend dependency installation failed."
    }

    & npm run build

    if ($LASTEXITCODE -ne 0) {
        Pop-Location
        Stop-Setup "Frontend production build failed."
    }

    Pop-Location

    if (-not (Test-Path -LiteralPath (Join-Path $Frontend "dist\index.html") -PathType Leaf)) {
        Stop-Setup "Frontend production build output is missing."
    }

    Write-Step "Checking existing ASR model"

    if (Test-Path -LiteralPath $Model) {
        if (-not (Test-Path -LiteralPath $Model -PathType Container)) {
            Stop-Setup "The ASR model destination exists but is not a folder. No existing file was changed."
        }

        if (-not (Test-ModelFiles -Directory $Model)) {
            Stop-Setup "An incomplete ASR model folder already exists. It has been preserved. Repair or back it up manually before retrying."
        }

        Write-Host "Existing ASR model is present and required files passed size validation."
    }
    else {
        Write-Step "Downloading official Sherpa-ONNX ASR model"

        $WorkDirectory = Join-Path $ModelsDirectory (
            ".daniclip-model-download-" + [guid]::NewGuid().ToString("N")
        )

        New-Item -ItemType Directory -Path $WorkDirectory |
            Out-Null

        $Archive = Join-Path $WorkDirectory "$ModelName.tar.bz2"

        Write-Host "Downloading approximately 460 MB..."
        Write-Host "Source: official Sherpa-ONNX GitHub release"

        Invoke-WebRequest -Uri $ModelUrl `
            -OutFile $Archive `
            -UseBasicParsing `
            -TimeoutSec 1800

        if (-not (Test-Path -LiteralPath $Archive -PathType Leaf)) {
            Stop-Setup "Model archive download failed."
        }

        $archiveSize = (Get-Item -LiteralPath $Archive).Length

        if ($archiveSize -lt 100MB) {
            Stop-Setup "Downloaded model archive is unexpectedly small. It has been preserved for inspection."
        }

        Write-Step "Extracting ASR model archive"

        & tar -xjf $Archive -C $WorkDirectory

        if ($LASTEXITCODE -ne 0) {
            Stop-Setup "ASR model archive extraction failed. Temporary download has been preserved."
        }

        $ExtractedModel = Join-Path $WorkDirectory $ModelName

        if (-not (Test-ModelFiles -Directory $ExtractedModel)) {
            Stop-Setup "Extracted model did not pass required file validation. Temporary files have been preserved."
        }

        if (Test-Path -LiteralPath $Model) {
            Stop-Setup "ASR destination appeared during installation. Existing files have not been overwritten."
        }

        Move-Item -LiteralPath $ExtractedModel -Destination $Model

        if (-not (Test-ModelFiles -Directory $Model)) {
            Stop-Setup "Installed ASR model failed final validation."
        }

        Write-Host "ASR model installed successfully." -ForegroundColor Green

        # Only the uniquely generated temporary download directory is cleaned.
        Remove-Item -LiteralPath $WorkDirectory -Recurse -Force
    }

    Write-Step "Final installation checks"

    if (-not (Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
        Stop-Setup "Backend Python executable is missing."
    }

    if (-not (Test-Path -LiteralPath (Join-Path $Frontend "dist\index.html") -PathType Leaf)) {
        Stop-Setup "Frontend production build is missing."
    }

    if (-not (Test-ModelFiles -Directory $Model)) {
        Stop-Setup "ASR model final validation failed."
    }

    Write-Step "Creating DaniClip Studio Desktop shortcut"

    $Launcher = Join-Path $InstallRoot "scripts\start.bat"

    if (-not (Test-Path -LiteralPath $Launcher -PathType Leaf)) {
        Stop-Setup "scripts\start.bat is missing. Desktop shortcut cannot be created."
    }

    $Desktop = [Environment]::GetFolderPath("DesktopDirectory")

    if ([string]::IsNullOrWhiteSpace($Desktop)) {
        Stop-Setup "Could not locate the Windows Desktop folder."
    }

    $ShortcutPath = Join-Path $Desktop "DaniClip Studio.lnk"

    try {
        $Shell = New-Object -ComObject WScript.Shell
        $Shortcut = $Shell.CreateShortcut($ShortcutPath)

        # Launch batch files through cmd.exe for reliable handling of spaces in paths.
        $Shortcut.TargetPath = $env:ComSpec
        $Shortcut.Arguments = "/c `"$Launcher`""
        $Shortcut.WorkingDirectory = $InstallRoot
        $Shortcut.Description = "Launch DaniClip Studio"
        $Shortcut.WindowStyle = 1
        $Shortcut.Save()
    }
    catch {
        Stop-Setup "Could not create the Desktop shortcut: $($_.Exception.Message)"
    }

    if (-not (Test-Path -LiteralPath $ShortcutPath -PathType Leaf)) {
        Stop-Setup "Desktop shortcut creation failed."
    }

    Write-Host "Desktop shortcut created successfully." -ForegroundColor Green

    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host "       INSTALLATION PREPARATION COMPLETE" -ForegroundColor Green
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next step:"
    Write-Host "Double-click the DaniClip Studio shortcut on your Desktop."
    Write-Host ""
    Write-Host "Alternative launcher:"
    Write-Host "scripts\start.bat"
    Write-Host ""
    Write-Host "Application URL: http://127.0.0.1:8000"
    Write-Host ""
    Write-Host "Database initialization and migrations run automatically on first application startup."
    Write-Host "Your DaniClip-Data folder has been preserved."
    Write-Host ""
    Write-Host "Desktop shortcut: $ShortcutPath"
    Write-Host "Log file: $LogFile"
}
catch {
    Stop-Setup $_.Exception.Message
}
