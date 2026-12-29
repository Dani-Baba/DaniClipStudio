param(
    [Parameter(Mandatory = $true)]
    [string]$InstallRoot
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$InstallRoot = [IO.Path]::GetFullPath($InstallRoot)
$Backend = Join-Path $InstallRoot "backend"
$Frontend = Join-Path $InstallRoot "frontend"
$Data = Join-Path $InstallRoot "DaniClip-Data"
$Runtime = Join-Path $InstallRoot "Runtime"
$PythonRoot = Join-Path $Runtime "Python311"
$NodeRoot = Join-Path $Runtime "node"
$FfmpegRoot = Join-Path $Runtime "ffmpeg"
$Cache = Join-Path $Runtime ".daniclip-downloads"
$ModelName = "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
$Model = Join-Path (Join-Path $Data "models") $ModelName
$LogDir = Join-Path $Data "logs"
$LogFile = Join-Path $LogDir "setup.log"
$AriaRoot = Join-Path $Runtime "aria2"
$AriaExe = Join-Path $AriaRoot "aria2c.exe"

$PythonUrl = "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.11.18+20261215-x86_64-pc-windows-msvc-install_only.tar.gz"
$PythonHash = "5a58e2f6b1dae96d8c6494b9d6452ef428498a6513a6097a157a6569f7aeb489"
$NodeUrl = "https://nodejs.org/dist/v24.24.0/node-v24.24.0-win-x64.zip"
$NodeHash = "97cde0e6f2bfc44422cdb37ea507ca06f257b8bd70852ee532d44684e46561fc"
$FfmpegUrl = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
$FfmpegHashUrl = "$FfmpegUrl.sha256"
$ModelUrl = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/$ModelName.tar.bz2"
$AriaUrl = "https://github.com/aria2/aria2/releases/download/release-1.37.0/aria2-1.37.0-win-64bit-build1.zip"
$AriaHash = "67d015301eef0b612191212d564c5bb0a14b5b9c4796b76454276a4d28d9b288"

function Write-Log {
    param([string]$Message, [string]$Color = "Gray")
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] $Message"
    Write-Host $Message -ForegroundColor $Color
    Add-Content -LiteralPath $LogFile -Value $line
}

function Stop-Setup {
    param([string]$Message)
    Write-Host ""
    Write-Host "[SETUP ERROR] $Message" -ForegroundColor Red
    try { Add-Content -LiteralPath $LogFile -Value "ERROR: $Message" } catch {}
    Write-Host "Log: $LogFile"
    exit 1
}

function Get-Sha256 {
    param([string]$Path)
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Download-File {
    param(
        [string]$Url,
        [string]$Destination,
        [string]$Name,
        [string]$ExpectedHash = ""
    )

    if ((Test-Path -LiteralPath $Destination -PathType Leaf) -and $ExpectedHash) {
        if ((Get-Sha256 $Destination) -eq $ExpectedHash.ToLowerInvariant()) {
            Write-Log "$Name already downloaded and checksum verified; skipping." "Green"
            return
        }
        Remove-Item -LiteralPath $Destination -Force
    }

    if (-not (Test-Path -LiteralPath $AriaExe -PathType Leaf)) {
        if ($Url -eq $AriaUrl) {
            $bootstrap = Join-Path $Cache "aria2.zip"
            Write-Log "Downloading aria2 downloader..."
            Invoke-WebRequest -Uri $Url -OutFile $bootstrap -UseBasicParsing
            if ((Get-Sha256 $bootstrap) -ne $AriaHash) {
                Stop-Setup "aria2 download checksum verification failed."
            }
            $ariaTemp = Join-Path $Runtime "aria2-extract"
            if (Test-Path $ariaTemp) { Remove-Item $ariaTemp -Recurse -Force }
            Expand-Archive -LiteralPath $bootstrap -DestinationPath $ariaTemp -Force
            $found = Get-ChildItem -LiteralPath $ariaTemp -Filter "aria2c.exe" -File -Recurse | Select-Object -First 1
            if (-not $found) { Stop-Setup "aria2 archive did not contain aria2c.exe." }
            New-Item -ItemType Directory -Force -Path $AriaRoot | Out-Null
            Copy-Item -LiteralPath $found.FullName -Destination $AriaExe -Force
            Remove-Item $ariaTemp -Recurse -Force
            Remove-Item $bootstrap -Force
        }
        else {
            Download-File -Url $AriaUrl -Destination (Join-Path $Cache "aria2.zip") -Name "aria2" -ExpectedHash $AriaHash
        }
    }

    $part = "$Destination.part"
    $directory = Split-Path -Parent $Destination
    New-Item -ItemType Directory -Force -Path $directory | Out-Null

    Write-Log "Downloading $Name (8 parallel connections)..." "Cyan"
    $ariaArgs = @(
        "--continue=true",
        "--allow-overwrite=true",
        "--auto-file-renaming=false",
        "--file-allocation=none",
        "--max-tries=3",
        "--retry-wait=3",
        "--connect-timeout=30",
        "--timeout=600",
        "--summary-interval=1",
        "--console-log-level=notice",
        "--download-result=full",
        "-x8",
        "-s8",
        "-k1M",
        "-d", $directory,
        "-o", (Split-Path -Leaf $part),
        $Url
    )

    & $AriaExe @ariaArgs 2>&1 | ForEach-Object { Write-Host $_ }
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $part -PathType Leaf)) {
        Stop-Setup "$Name download failed. aria2 exit code: $LASTEXITCODE"
    }

    Move-Item -LiteralPath $part -Destination $Destination -Force
    if ($ExpectedHash) {
        $actual = Get-Sha256 $Destination
        if ($actual -ne $ExpectedHash.ToLowerInvariant()) {
            Remove-Item -LiteralPath $Destination -Force
            Stop-Setup "$Name SHA-256 verification failed."
        }
    }
    Write-Log "$Name downloaded and verified." "Green"
}

function Get-WorkingPython {
    $candidate = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($candidate) {
        $exe = $candidate.Source
        if ($exe -and $exe -notmatch "WindowsApps") {
            $version = (& $exe --version 2>&1 | Out-String).Trim()
            if ($LASTEXITCODE -eq 0 -and $version -match "^Python 3\.11\.") {
                & $exe -m pip --version *> $null
                if ($LASTEXITCODE -eq 0) {
                    $bits = (& $exe -c "import struct; print(struct.calcsize('P')*8)" 2>$null | Out-String).Trim()
                    if ($LASTEXITCODE -eq 0 -and $bits -eq "64") { return $exe }
                }
            }
        }
    }
    return $null
}

function Ensure-Python {
    if ((Test-Path -LiteralPath $PythonRoot) -and -not (Test-Path -LiteralPath (Join-Path $PythonRoot "python.exe") -PathType Leaf)) {
        Stop-Setup "Runtime\\Python311 exists but is incomplete. It was preserved."
    }
    if (Test-Path -LiteralPath (Join-Path $PythonRoot "python.exe") -PathType Leaf) {
        $portable = Join-Path $PythonRoot "python.exe"
        $version = (& $portable --version 2>&1 | Out-String).Trim()
        & $portable -m pip --version *> $null
        if ($LASTEXITCODE -eq 0 -and $version -match "^Python 3\.11\." ) {
            Write-Log "Using existing portable $version." "Green"
            return $portable
        }
        Stop-Setup "Runtime\Python311 exists but is incomplete or incompatible. It was preserved."
    }

    $systemPython = Get-WorkingPython
    if ($systemPython) {
        Write-Log "Using compatible system Python: $systemPython" "Green"
        return $systemPython
    }

    $archive = Join-Path $Cache "python-3.11.18.tar.gz"
    Download-File $PythonUrl $archive "Python 3.11.18" $PythonHash
    $temp = Join-Path $Runtime "python-extract"
    if (Test-Path $temp) { Remove-Item $temp -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $temp | Out-Null
    Write-Log "Extracting Python 3.11.18..."
    & tar.exe -xzf $archive -C $temp
    if ($LASTEXITCODE -ne 0) { Stop-Setup "Python archive extraction failed." }
    $source = Join-Path $temp "python"
    $exe = Join-Path $source "python.exe"
    if (-not (Test-Path $exe -PathType Leaf)) { Stop-Setup "Python archive is missing python.exe." }
    $version = (& $exe --version 2>&1 | Out-String).Trim()
    & $exe -m pip --version *> $null
    if ($LASTEXITCODE -ne 0 -or $version -notmatch "^Python 3\.11\.18") {
        Stop-Setup "Downloaded Python did not pass validation."
    }
    Move-Item -LiteralPath $source -Destination $PythonRoot
    Remove-Item $temp -Recurse -Force
    Remove-Item $archive -Force
    Write-Log "Portable Python installed." "Green"
    return (Join-Path $PythonRoot "python.exe")
}

function Get-WorkingNode {
    $candidate = Get-Command node.exe -ErrorAction SilentlyContinue
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if ($candidate -and $npm -and $candidate.Source -notmatch "WindowsApps") {
        $nodeVersion = (& $candidate.Source --version 2>&1 | Out-String).Trim()
        $npmVersion = (& $npm.Source --version 2>&1 | Out-String).Trim()
        if ($LASTEXITCODE -eq 0 -and $nodeVersion -eq "v24.24.0" -and $npmVersion -match "^11\.") {
            return @{ Node = $candidate.Source; Npm = $npm.Source }
        }
    }
    return $null
}

function Ensure-Node {
    if ((Test-Path -LiteralPath $NodeRoot) -and -not (Test-Path -LiteralPath (Join-Path $NodeRoot "node.exe") -PathType Leaf)) {
        Stop-Setup "Runtime\\node exists but is incomplete. It was preserved."
    }
    if (Test-Path -LiteralPath (Join-Path $NodeRoot "node.exe") -PathType Leaf) {
        $node = Join-Path $NodeRoot "node.exe"
        $npm = Join-Path $NodeRoot "npm.cmd"
        $nv = (& $node --version 2>&1 | Out-String).Trim()
        $np = (& $npm --version 2>&1 | Out-String).Trim()
        if ($LASTEXITCODE -eq 0 -and $nv -eq "v24.24.0" -and $np -match "^11\.") {
            Write-Log "Using existing portable Node $nv / npm $np." "Green"
            return @{ Node = $node; Npm = $npm }
        }
        Stop-Setup "Runtime\node exists but is incomplete or incompatible. It was preserved."
    }

    $system = Get-WorkingNode
    if ($system) {
        $systemNodeVersion = (& $system.Node --version 2>&1 | Out-String).Trim()
        Write-Log "Using compatible system Node.js: $systemNodeVersion" "Green"
        return $system
    }

    $archive = Join-Path $Cache "node-v24.24.0-win-x64.zip"
    Download-File $NodeUrl $archive "Node.js 24.24.0" $NodeHash
    $temp = Join-Path $Runtime "node-extract"
    if (Test-Path $temp) { Remove-Item $temp -Recurse -Force }
    Expand-Archive -LiteralPath $archive -DestinationPath $temp -Force
    $folder = Join-Path $temp "node-v24.24.0-win-x64"
    if (-not (Test-Path (Join-Path $folder "node.exe")) -or -not (Test-Path (Join-Path $folder "npm.cmd"))) {
        Stop-Setup "Node archive is missing node.exe or npm.cmd."
    }
    $nv = (& (Join-Path $folder "node.exe") --version 2>&1 | Out-String).Trim()
    $np = (& (Join-Path $folder "npm.cmd") --version 2>&1 | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $nv -ne "v24.24.0" -or $np -notmatch "^11\.") {
        Stop-Setup "Extracted Node.js failed validation."
    }
    if (Test-Path $NodeRoot) { Stop-Setup "Node destination already exists." }; Copy-Item -LiteralPath $folder -Destination $NodeRoot -Recurse -Force; if (-not (Test-Path (Join-Path $NodeRoot "node.exe")) -or -not (Test-Path (Join-Path $NodeRoot "npm.cmd"))) { Stop-Setup "Copied Node.js runtime failed validation." }
    Remove-Item $temp -Recurse -Force
    Remove-Item $archive -Force
    Write-Log "Portable Node.js installed." "Green"
    return @{ Node = (Join-Path $NodeRoot "node.exe"); Npm = (Join-Path $NodeRoot "npm.cmd") }
}

function Ensure-Ffmpeg {
    $ffmpeg = Join-Path $FfmpegRoot "bin\ffmpeg.exe"
    $ffprobe = Join-Path $FfmpegRoot "bin\ffprobe.exe"
    if (Test-Path $ffmpeg -PathType Leaf) {
        if (-not (Test-Path $ffprobe -PathType Leaf)) { Stop-Setup "Portable FFmpeg exists without ffprobe.exe." }
        & $ffmpeg -version *> $null
        if ($LASTEXITCODE -eq 0) { Write-Log "Using existing portable FFmpeg." "Green"; return }
        Stop-Setup "Existing portable FFmpeg failed validation."
    }

    $systemFfmpeg = Get-Command ffmpeg.exe -ErrorAction SilentlyContinue
    $systemProbe = Get-Command ffprobe.exe -ErrorAction SilentlyContinue
    if ($systemFfmpeg -and $systemProbe) {
        & $systemFfmpeg.Source -version *> $null
        $a = $LASTEXITCODE
        & $systemProbe.Source -version *> $null
        if ($a -eq 0 -and $LASTEXITCODE -eq 0) {
            Write-Log "Using compatible system FFmpeg and FFprobe." "Green"
            return
        }
    }

    $checksumFile = Join-Path $Cache "ffmpeg.sha256"
    if (Test-Path $checksumFile) { Remove-Item $checksumFile -Force }
    Invoke-WebRequest -Uri $FfmpegHashUrl -OutFile $checksumFile -UseBasicParsing
    $checksumText = Get-Content $checksumFile -Raw
    $hash = [regex]::Match($checksumText, "(?i)\b[0-9a-f]{64}\b").Value.ToLowerInvariant()
    if (-not $hash) { Stop-Setup "Could not read official FFmpeg checksum." }

    $archive = Join-Path $Cache "ffmpeg-release-essentials.zip"
    if ((Test-Path $archive) -and (Get-Sha256 $archive) -ne $hash) { Remove-Item $archive -Force }
    if ((Test-Path "$archive.part") -and -not (Test-Path $archive)) { Remove-Item "$archive.part" -Force }
    Download-File $FfmpegUrl $archive "FFmpeg essentials"
    if ((Get-Sha256 $archive) -ne $hash) { Stop-Setup "FFmpeg archive checksum verification failed." }

    $temp = Join-Path $Runtime "ffmpeg-extract"
    if (Test-Path $temp) { Remove-Item $temp -Recurse -Force }
    Expand-Archive -LiteralPath $archive -DestinationPath $temp -Force
    $found = Get-ChildItem -LiteralPath $temp -Filter "ffmpeg.exe" -File -Recurse | Select-Object -First 1
    if (-not $found) { Stop-Setup "FFmpeg archive did not contain ffmpeg.exe." }
    $probe = Join-Path $found.Directory.FullName "ffprobe.exe"
    if (-not (Test-Path $probe)) { Stop-Setup "FFmpeg archive did not contain ffprobe.exe." }
    $bin = Join-Path $FfmpegRoot "bin"
    New-Item -ItemType Directory -Force -Path $bin | Out-Null
    Copy-Item $found.FullName (Join-Path $bin "ffmpeg.exe")
    Copy-Item $probe (Join-Path $bin "ffprobe.exe")
    & (Join-Path $bin "ffmpeg.exe") -version *> $null
    if ($LASTEXITCODE -ne 0) { Stop-Setup "Installed FFmpeg failed validation." }
    Remove-Item $temp -Recurse -Force
    Remove-Item $archive -Force
    Remove-Item $checksumFile -Force
    Write-Log "Portable FFmpeg and FFprobe installed." "Green"
}

function Test-Model {
    param([string]$Path)
    foreach ($item in @(@("decoder.int8.onnx", 1MB), @("joiner.int8.onnx", 500KB), @("tokens.txt", 1KB), @("encoder.int8.onnx", 10MB))) {
        $file = Join-Path $Path $item[0]
        if (-not (Test-Path $file -PathType Leaf)) { return $false }
        if ((Get-Item $file).Length -lt $item[1]) { return $false }
    }
    $encoder = Join-Path $Path "encoder.int8.onnx"
    if ((Get-Item $encoder).Length -lt 500MB) {
        $weights = Join-Path $Path "encoder.int8.weights"
        if (-not (Test-Path $weights -PathType Leaf) -or (Get-Item $weights).Length -lt 500MB) { return $false }
    }
    return $true
}

try {
    New-Item -ItemType Directory -Force -Path $LogDir, $Runtime, $Cache, (Join-Path $Data "models"), (Join-Path $Data "projects"), (Join-Path $Data "exports"), (Join-Path $Data "backups") | Out-Null
    Write-Log "DaniClip Studio setup started in $InstallRoot" "Magenta"

    foreach ($folder in @($Backend, $Frontend)) {
        if (-not (Test-Path $folder -PathType Container)) { Stop-Setup "Required project folder is missing: $folder" }
    }
    if (-not (Test-Path (Join-Path $Backend "requirements.txt"))) { Stop-Setup "backend\requirements.txt is missing." }
    if (-not (Test-Path (Join-Path $Frontend "package-lock.json"))) { Stop-Setup "frontend\package-lock.json is missing." }
    if (-not (Test-Path (Join-Path $InstallRoot "scripts\start.bat"))) { Stop-Setup "scripts\start.bat is missing." }

    Write-Log "Checking Python runtime..." "Cyan"
    $python = Ensure-Python

    Write-Log "Checking Node.js runtime..." "Cyan"
    $nodeInfo = Ensure-Node
    $node = $nodeInfo.Node
    $npm = $nodeInfo.Npm

    Write-Log "Checking FFmpeg runtime..." "Cyan"
    Ensure-Ffmpeg

    if (Test-Path (Join-Path $PythonRoot "python.exe")) { $env:PATH = "$PythonRoot;$env:PATH" }
    if (Test-Path (Join-Path $NodeRoot "node.exe")) { $env:PATH = "$NodeRoot;$env:PATH" }
    if (Test-Path (Join-Path $FfmpegRoot "bin")) { $env:PATH = "$(Join-Path $FfmpegRoot 'bin');$env:PATH" }

    Write-Log "Checking backend virtual environment..." "Cyan"
    $venv = Join-Path $Backend ".venv"
    $venvPython = Join-Path $venv "Scripts\python.exe"
    $venvOkay = $false
    if (Test-Path $venvPython -PathType Leaf) {
        & $venvPython -c "import sys; print(sys.version_info[:2])" *> $null
        if ($LASTEXITCODE -eq 0) {
            $venvVersion = (& $venvPython --version 2>&1 | Out-String).Trim()
            if ($venvVersion -match "^Python 3\.11\.") { $venvOkay = $true }
        }
    }
    if (-not $venvOkay) {
        if (Test-Path $venv) { Remove-Item -LiteralPath $venv -Recurse -Force }
        & $python -m venv $venv
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path $venvPython)) { Stop-Setup "Could not create backend virtual environment." }
    }

    Write-Log "Checking backend Python requirements..." "Cyan"
    $requirements = Join-Path $Backend "requirements.txt"
    Write-Log 'Installing or verifying pinned backend packages...' 'Cyan'
    & $venvPython -m pip install --disable-pip-version-check --no-cache-dir -r $requirements
    if ($LASTEXITCODE -ne 0) { Stop-Setup 'Backend Python dependency installation failed. See setup.log.' }
    & $venvPython -m pip check
    if ($LASTEXITCODE -ne 0) { Stop-Setup "Backend Python dependency validation failed." }

    Write-Log "Checking frontend dependencies..." "Cyan"
    $npmCache = Join-Path $Runtime ".npm-cache"
    New-Item -ItemType Directory -Force -Path $npmCache | Out-Null
    $env:npm_config_cache = $npmCache
    $nodeModules = Join-Path $Frontend "node_modules"
    $lockPath = Join-Path $Frontend "package-lock.json"
    $lockHash = Get-Sha256 $lockPath
    $marker = Join-Path $nodeModules ".daniclip-lock-sha256"
    $installFrontend = $true
    if ((Test-Path (Join-Path $nodeModules ".bin\vite.cmd")) -and (Test-Path $marker)) {
        $savedLockHash = (Get-Content -LiteralPath $marker -Raw).Trim()
        if ($savedLockHash -eq $lockHash) {
            & $npm --prefix $Frontend ls --depth=0 *> $null
            if ($LASTEXITCODE -eq 0) { $installFrontend = $false }
        }
    }
    if ($installFrontend) {
        Write-Log "Installing frontend packages with npm ci..." "Cyan"
        & $npm --prefix $Frontend ci --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { Stop-Setup "Frontend dependency installation failed." }
        Set-Content -LiteralPath $marker -Value $lockHash -Encoding ASCII
    }
    else {
        Write-Log "Frontend dependencies match package-lock.json; npm install skipped." "Green"
    }

    Write-Log "Building DaniClip Studio frontend..." "Cyan"
    & $npm --prefix $Frontend run build
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path (Join-Path $Frontend "dist\index.html"))) {
        Stop-Setup "Frontend production build failed."
    }

    Write-Log "Checking Parakeet speech model..." "Cyan"
    if (Test-Path $Model) {
        if (-not (Test-Model $Model)) { Stop-Setup "Existing Parakeet model folder is incomplete. It has been preserved." }
        Write-Log "Existing Parakeet model validated; download skipped." "Green"
    }
    else {
        $modelArchive = Join-Path $Cache "$ModelName.tar.bz2"
        if (-not ((Test-Path -LiteralPath $modelArchive -PathType Leaf) -and (Get-Item -LiteralPath $modelArchive).Length -gt 400MB)) { Download-File $ModelUrl $modelArchive 'Parakeet TDT 0.6B INT8 model' } else { Write-Log 'Using existing cached Parakeet model archive.' 'Green' }
        $modelTemp = Join-Path $Runtime "model-extract"
        if (Test-Path $modelTemp) { Remove-Item $modelTemp -Recurse -Force }
        New-Item -ItemType Directory -Force -Path $modelTemp | Out-Null
        Write-Log "Extracting Parakeet model (this may take several minutes)..." "Cyan"
        $extractScript = Join-Path $Runtime 'extract-model.py'
        [IO.File]::WriteAllLines($extractScript, [string[]]@('import sys, tarfile','with tarfile.open(sys.argv[1], bytes([114,58,98,122,50]).decode()) as archive:','    archive.extractall(sys.argv[2])'), (New-Object Text.UTF8Encoding($false)))
        & $python $extractScript $modelArchive $modelTemp
        if ($LASTEXITCODE -ne 0) { Stop-Setup "Parakeet model extraction failed." }
        $tokensFile = Get-ChildItem -LiteralPath $modelTemp -Filter "tokens.txt" -File -Recurse | Select-Object -First 1
        if (-not $tokensFile) { Stop-Setup "Extracted Parakeet archive does not contain tokens.txt." }
        $modelFolder = $tokensFile.Directory.FullName
        if (-not (Test-Model $modelFolder)) { Stop-Setup "Extracted Parakeet model failed validation." }
        Move-Item -LiteralPath $modelFolder -Destination $Model
        Write-Log "Applying Parakeet model permissions..." "Cyan"
        & icacls.exe $Model /reset /T /C /Q
        if ($LASTEXITCODE -ne 0) { Stop-Setup "Could not apply Parakeet model permissions." }
        Remove-Item $modelTemp -Recurse -Force
        Remove-Item $modelArchive -Force
        Write-Log "Parakeet model installed and validated." "Green"
    }

    Write-Log "Running final installation checks..." "Cyan"
    if (-not (Test-Path $venvPython -PathType Leaf)) { Stop-Setup "Backend virtual environment is missing." }
    if (-not (Test-Path (Join-Path $Frontend "dist\index.html"))) { Stop-Setup "Frontend build is missing." }
    if (-not (Test-Model $Model)) { Stop-Setup "Parakeet model final validation failed." }

    $launcher = Join-Path $InstallRoot "scripts\start.bat"
    $desktop = [Environment]::GetFolderPath("DesktopDirectory")
    if ([string]::IsNullOrWhiteSpace($desktop)) { Stop-Setup "Could not locate the Desktop folder." }
    $shortcutPath = Join-Path $desktop "DaniClip Studio.lnk"
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = $env:ComSpec
    $shortcut.Arguments = "/c `"$launcher`""
    $shortcut.WorkingDirectory = $InstallRoot
    $shortcut.Description = "Launch DaniClip Studio"
    $shortcut.IconLocation = (Join-Path $InstallRoot "scripts\setup\daniclip.ico") + ",0"
    $shortcut.Save()

    Write-Log "INSTALLATION PREPARATION COMPLETE" "Green"
    Write-Host ""
    Write-Host "DaniClip Studio is ready." -ForegroundColor Green
    Write-Host "Desktop shortcut: $shortcutPath"
    Write-Host "Alternative: scripts\start.bat"
    Write-Host "App URL: http://127.0.0.1:8000"
    Write-Host "Your DaniClip-Data folder has been preserved."
    Write-Host "Setup log: $LogFile"
}
catch {
    Stop-Setup $_.Exception.Message
}
